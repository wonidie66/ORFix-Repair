"""Production contract: hashes authorize only, never change game resource hashes.
All fixtures are synthetic; historical migration fixture remains a separate oracle.
"""
from pathlib import Path
import pytest
from engine import identity,service
from engine.diagnostics import Decision
from engine.parser import Doc, NNFIX
from engine.rules import material,face,recipe
from test_identity import db,mesh,ROWS

BASE=b'\xef\xbb\xbf[TextureOverrideA]\r\nHash = AbCd0123 ; preserve\r\nhash = 12345678\r\n[TextureOverrideB]\r\nhash = malformed\r\n; hash = inactive\r\n'
@pytest.mark.parametrize('changed',[
    BASE.replace(b'AbCd0123',b'00000000'),
    BASE.replace(b'Hash = AbCd0123 ; preserve\r\n',b''),
    BASE.replace(b'hash = malformed',b'hash = 12345678\r\nhash = malformed'),
    BASE.replace(b'[TextureOverrideB]',b'[TextureOverrideC]'),
    BASE.replace(b'Hash =',b'hash ='),
    BASE.replace(b'hash = malformed',b'hash = corrected'),
    BASE.replace(b'; hash = inactive',b'hash = inactive'),
])
def test_hash_signature_rejects_changes(tmp_path,changed):
    assert not service.hash_unchanged(tmp_path/'m.ini',BASE,changed)

def test_hash_signature_accepts_only_material_insertion(tmp_path):
    assert service.hash_unchanged(tmp_path/'m.ini',BASE,BASE+b'run = test\r\n')

def test_unknown_never_enters_material_rules(tmp_path,monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('unknown input entered material rules')
    for module,name in [(material,'basic'),(material,'enhanced'),(material,'safe_texfx'),(recipe,'recipe'),(face,'analyze')]:
        monkeypatch.setattr(module,name,forbidden)
    p=tmp_path/'mod.ini';a=mesh(tmp_path,'Unknown','ffffffff','eeeeeeee').encode();p.write_bytes(a)
    for fn in (service.material_plan,service.face_plan):
        out=fn(p,a,db());assert out.patched==a and not out.companions and out.records[-1].rule_id=='SAFE-003'

def test_same_prefix_not_same_geometry(tmp_path):
    role=mesh(tmp_path,'Demo','12345678','23456789')
    other=mesh(tmp_path,'DemoDoor','12345678','eeeeeeee')
    p=tmp_path/'m.ini';a=(role+other).encode();p.write_bytes(a)
    plan=service.material_plan(p,a,db());assert plan.patched.count(NNFIX.encode())==2 and plan.patched.endswith(other.encode())

def test_known_role_material_hash_preserved(tmp_path,monkeypatch):
    monkeypatch.setattr(identity,'load_database',db)
    p=tmp_path/'m.ini';a=mesh(tmp_path,'Demo','12345678','23456789').encode();p.write_bytes(a)
    r=service.run(tmp_path,'normal');assert not r.errors and r.modified==1
    b=p.read_bytes();assert b.count(NNFIX.encode())==2 and service.hash_unchanged(p,a,b)
    assert service.run(tmp_path,'normal').modified==0
    assert service.run(tmp_path,'rollback').modified==1 and p.read_bytes()==a

def test_stage_rejects_mutating_rule(tmp_path,monkeypatch):
    p=tmp_path/'m.ini';a=mesh(tmp_path,'Demo','12345678','23456789').encode();p.write_bytes(a)
    def bad(d):
        return d.data.replace(b'hash = 12345678',b'hash = deadbeef'),[Decision('MAT-001','TextureOverrideDemoHead','auto_repair',file=str(p))]
    monkeypatch.setattr(material,'basic',bad)
    out=service.material_plan(p,a,db());assert service.hash_unchanged(p,a,out.patched)
    assert any(r.rule_id=='SAFE-004' and r.decision=='blocked' for r in out.records)
    assert any(r.rule_id=='MAT-001' and r.decision=='blocked' for r in out.records)

def test_face_guard_rejects_mutating_rule(tmp_path,monkeypatch):
    p=tmp_path/'f.ini';a=b'[TextureOverrideDemoFaceDiffuse]\nhash = abcdef03\nps-t0 = ResourceDemoFaceDiffuse\n';p.write_bytes(a)
    monkeypatch.setattr(face,'analyze',lambda d:(a.replace(b'abcdef03',b'00000000'),[Decision('FACE-001','TextureOverrideDemoFaceDiffuse','requires_confirmation',file=str(p))]))
    out=service.face_plan(p,a,db());assert out.patched==a and any(r.rule_id=='SAFE-004' for r in out.records)

def test_exact_recipe_not_exempt_from_hash_guard(tmp_path,monkeypatch):
    p=tmp_path/'Citlali.ini';a=mesh(tmp_path,'Demo','12345678','23456789').encode();p.write_bytes(a)
    monkeypatch.setattr(recipe,'recipe',lambda d:(a.replace(b'12345678',b'00000000'),[Decision('TEX-RECIPE-001','recipe','auto_repair',file=str(p))],True))
    out=service.material_plan(p,a,db());assert out.patched==a and any(r.rule_id=='SAFE-004' for r in out.records)

@pytest.mark.parametrize('bad_kind',['hash','companion','non_ini'])
@pytest.mark.parametrize('phase',['normal','face'])
def test_final_commit_guard_blocks_entire_batch(tmp_path,monkeypatch,bad_kind,phase):
    monkeypatch.setattr(identity,'load_database',db)
    p=tmp_path/'a.ini';q=tmp_path/'b.ini';buf=tmp_path/'model.buf';a=b'[TextureOverrideDemoHead]\nhash = 12345678\n';b=a+b'run = test\n'
    p.write_bytes(a);q.write_bytes(a);buf.write_bytes(b'unchanged')
    good=service.Plan(p,a,b,[Decision('MAT-001','TextureOverrideDemoHead','auto_repair',file=str(p))])
    bad=service.Plan(q,a,b,[])
    if bad_kind=='hash':bad.patched=b.replace(b'12345678',b'deadbeef')
    elif bad_kind=='companion':bad.companions=[(buf,b'unchanged',b'changed')]
    else:bad=service.Plan(buf,b'unchanged',b'changed',[])
    monkeypatch.setattr(service,'scan',lambda *args:([good,bad],2,[]))
    r=service.run(tmp_path,phase);assert r.errors and r.modified==0 and not r.entries
    assert p.read_bytes()==q.read_bytes()==a and buf.read_bytes()==b'unchanged' and not list(tmp_path.glob('*.bak'))
    assert any(x.rule_id=='SAFE-004' for x in r.records)

def test_update_does_not_edit_mod(tmp_path,monkeypatch):
    from test_identity import db_bytes
    seed=tmp_path/'seed.json';seed.write_bytes(db_bytes());monkeypatch.setattr(identity,'SEED',seed);monkeypatch.setattr(identity,'cache_dir',lambda:tmp_path/'cache')
    p=tmp_path/'m.ini';a=mesh(tmp_path,'Demo','12345678','23456789').encode();p.write_bytes(a)
    before={f:f.read_bytes() for f in tmp_path.iterdir() if f.is_file()}
    assert identity.update_database(True,lambda:db_bytes(ROWS+[['deadbeef','PlayerCharacterData','new','ib']],2))=='updated'
    assert all(f.read_bytes()==content for f,content in before.items())

def test_new_database_recognizes_new_character_without_code_update(tmp_path,monkeypatch):
    from test_identity import db_bytes,CHAR
    seed=tmp_path/'seed.json';seed.write_bytes(db_bytes());monkeypatch.setattr(identity,'SEED',seed);monkeypatch.setattr(identity,'cache_dir',lambda:tmp_path/'cache')
    p=tmp_path/'new.ini';a=mesh(tmp_path,'RenamedNew','deadbeef','aabbccdd').encode();p.write_bytes(a)
    assert service.material_plan(p,a).patched==a
    rows=ROWS+[['deadbeef',CHAR,'new','ib'],['aabbccdd',CHAR,'new','draw']]
    assert identity.update_database(True,lambda:db_bytes(rows,2))=='updated'
    b=service.material_plan(p,a).patched
    assert b.count(NNFIX.encode())==2 and service.hash_unchanged(p,a,b) and p.read_bytes()==a
    assert identity.update_database(True,lambda:db_bytes(ROWS,3))=='updated'
    assert service.material_plan(p,a).patched==a
