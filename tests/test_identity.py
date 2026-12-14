"""SAFE-003 and database transport: typed fingerprints only, no network in tests."""
import hashlib,json
from pathlib import Path
import pytest
from engine import identity
from engine.service import material_plan,face_plan,run
from engine.parser import Doc,NNFIX

CHAR='PlayerCharacterData'; SCENE='MiscellaneousData'
ROWS=[['12345678',CHAR,'demo','ib'],['23456789',CHAR,'demo','draw'],['34567890',CHAR,'demo','position'],['abcdef01',SCENE,'door','ib'],['abcdef02',SCENE,'door','draw'],['abcdef03',CHAR,'demo','face_diffuse']]
def db_bytes(rows=ROWS,rev=1):
    rows=sorted(rows)
    return json.dumps({'schema':1,'revision':rev,'entries':rows,'sha256':hashlib.sha256(identity.canonical(rows)).hexdigest()},ensure_ascii=True).encode()
def db(rows=ROWS):return identity.Database.parse(db_bytes(rows))
def mesh(tmp_path,stem,ib,draw,cmd=None):
    lines=[f'[TextureOverride{stem}IB]',f'hash = {ib}','handling = skip',f'[TextureOverride{stem}VertexLimitRaise]',f'hash = {draw}']
    for part in ('Head','Body'):
        name=stem+part
        lines += [f'[TextureOverride{name}]',f'hash = {ib}','match_first_index = 0']
        if cmd:lines += ['run = '+cmd]
        else:lines += [f'ps-t0 = Resource{name}Diffuse',f'ps-t1 = Resource{name}LightMap']
    for part in ('Head','Body'):
        for t in ('Diffuse','LightMap'):
            name=stem+part+t;lines += [f'[Resource{name}]',f'filename = {name}.dds'];(tmp_path/(name+'.dds')).write_bytes(b'synthetic')
    return '\n'.join(lines)+'\n'
def plan(tmp_path,text,database=None):
    p=tmp_path/'mod.ini';a=text.encode();p.write_bytes(a);return material_plan(p,a,database or db())

@pytest.mark.parametrize('ib,draw', [('abcdef01','abcdef02'),('ffffffff','eeeeeeee'),('12345678','eeeeeeee'),('12345678','abcdef02')])
def test_negative_targets(tmp_path,ib,draw):
    p=plan(tmp_path,mesh(tmp_path,'Demo',ib,draw))
    assert p.original==p.patched and any(x.rule_id=='SAFE-003' for x in p.records)

def test_renamed_role_passes(tmp_path):
    p=plan(tmp_path,mesh(tmp_path,'UnrelatedName','12345678','23456789'))
    assert p.patched.count(NNFIX.encode())==2

def test_collision_veto(tmp_path):
    p=plan(tmp_path,mesh(tmp_path,'Demo','12345678','23456789'),db(ROWS+[['12345678',SCENE,'other','hint']]))
    assert p.original==p.patched

def test_hint_not_identity(tmp_path):
    d=db([['12345678','Characters','new','hint'],['23456789','Characters','new','hint']]);p=plan(tmp_path,mesh(tmp_path,'NewRole','12345678','23456789'),d);assert p.original==p.patched

def test_mixed_independent(tmp_path):
    role=mesh(tmp_path,'Demo','12345678','23456789');scene=mesh(tmp_path,'Door','abcdef01','abcdef02');p=plan(tmp_path,role+scene)
    assert p.patched.count(NNFIX.encode())==2 and p.patched.endswith(scene.encode())

def test_mixed_shared_command(tmp_path):
    role=mesh(tmp_path,'Demo','12345678','23456789','CommandListShared');scene=mesh(tmp_path,'Door','abcdef01','abcdef02','CommandListShared')
    cmd='[CommandListShared]\nps-t0 = ResourceDemoHeadDiffuse\nps-t1 = ResourceDemoHeadLightMap\n'
    d=Doc(tmp_path/'mod.ini',(role+scene+cmd).encode());assert not identity.Identity(d,db()).eligible('commandlistshared')
    p=plan(tmp_path,role+scene+cmd);assert p.original==p.patched

def test_post_run_caller_protected(tmp_path):
    role=mesh(tmp_path,'Demo','12345678','23456789','CommandListShared');cmd='[CommandListShared]\nps-t0 = ResourceDemoHeadDiffuse\nps-t1 = ResourceDemoHeadLightMap\n[Present]\npost run = CommandListShared\n'
    p=plan(tmp_path,role+cmd);assert p.original==p.patched

def test_face_typed_only(tmp_path):
    p=tmp_path/'mod.ini';(tmp_path/'f.dds').write_bytes(b'test');text='[TextureOverrideDemoFaceDiffuse]\nhash = {}\nps-t0 = ResourceDemoFaceDiffuse\n[ResourceDemoFaceDiffuse]\nfilename = f.dds\n'
    for h,ok in [('abcdef03',True),('ffffffff',False),('abcdef01',False)]:
        a=text.format(h).encode();f=face_plan(p,a,db());assert (f.patched!=a)==ok

@pytest.fixture
def cache(tmp_path,monkeypatch):
    seed=tmp_path/'seed.json';seed.write_bytes(db_bytes());monkeypatch.setattr(identity,'SEED',seed);monkeypatch.setattr(identity,'cache_dir',lambda:tmp_path/'cache');return tmp_path/'cache'

def test_update_offline_and_good(cache):
    assert identity.load_database().revision==1
    def offline():raise OSError('offline')
    assert identity.update_database(True,offline).startswith('retained:')
    assert identity.load_database().revision==1
    assert identity.update_database(True,lambda:db_bytes(rev=2))=='updated'
    assert identity.load_database().revision==2
    assert identity.update_database(True,offline).startswith('retained:')
    assert identity.load_database().revision==2

def test_update_reject_bad_and_rollback(cache):
    assert identity.update_database(True,lambda:db_bytes(rev=2))=='updated'
    before=(cache/'database.json').read_bytes()
    for raw in [b'invalid',db_bytes(rev=1),db_bytes(ROWS+[['deadbeef',CHAR,'other','ib']],2),b' '* (identity.MAX+1)]:
        assert identity.update_database(True,lambda:raw).startswith('retained:');assert (cache/'database.json').read_bytes()==before

def test_corrupt_cache_fallback(cache):
    cache.mkdir();(cache/'database.json').write_bytes(b'broken');assert identity.load_database().revision==1

def test_update_throttle(cache):
    assert identity.update_database(False,lambda:db_bytes(rev=2))=='updated'
    assert identity.update_database(False,lambda:db_bytes(rev=3))=='cached';assert identity.load_database().revision==2

@pytest.mark.parametrize('row',[['deadbeef','unknown','obj','ib'],['deadbeef',CHAR,'obj','script'],['xyz',CHAR,'obj','ib'],['deadbeef',CHAR,'','ib']])
def test_invalid_rows(row):
    with pytest.raises(ValueError):identity.Database.parse(db_bytes([row]))

def test_real_seed_stats_and_categories():
    d=identity.Database.parse(identity.SEED.read_bytes());assert d.objects('6bb79582','ib') and d.objects('9427917d','position');assert d.noncharacter('485ee530') and d.noncharacter('937a8633') and not d.objects('669be7b7','ib')

def test_verified_scene_veto_survives_remote_omission(tmp_path):
    # Even an erroneous positive association cannot override locally established scene targets.
    d=db([['937a8633',CHAR,'wrong','ib'],['23456789',CHAR,'wrong','draw']])
    p=plan(tmp_path,mesh(tmp_path,'Demo','937a8633','23456789'),d);assert p.original==p.patched
