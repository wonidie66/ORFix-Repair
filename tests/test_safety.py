import json,struct,os
from pathlib import Path
import pytest
from engine.transaction import commit,restore,manifest,merge,stamp,safe,sha,LATEST
from engine.service import run,material_plan,face_plan
from engine.parser import Doc,Patch
from legacy_migration import remap_blend,REMAP
from engine.rules.recipe import CIT_FIXED

def test_transaction_and_prior_stage(tmp_path):
    p=tmp_path/'m.ini';p.write_bytes(b'a');e=commit(tmp_path,[(p,b'a',b'b')],stamp());manifest(tmp_path,e,stamp());f=commit(tmp_path,[(p,b'b',b'c')],stamp());m=merge(e,f);manifest(tmp_path,m,stamp());n,_=restore(tmp_path);assert n==1 and p.read_bytes()==b'a'

def test_multi_file_atomic_restore(tmp_path):
    a=tmp_path/'a.ini';b=tmp_path/'b.buf';a.write_bytes(b'a');b.write_bytes(b'b');e=commit(tmp_path,[(a,b'a',b'A'),(b,b'b',b'B')],stamp());manifest(tmp_path,e,stamp());assert restore(tmp_path)[0]==2;assert a.read_bytes()==b'a' and b.read_bytes()==b'b'

def test_precheck_manual_edit(tmp_path):
    p=tmp_path/'m.ini';p.write_bytes(b'changed')
    with pytest.raises(ValueError):commit(tmp_path,[(p,b'a',b'b')],stamp())
    assert p.read_bytes()==b'changed'

def test_rollback_manual_edit(tmp_path):
    p=tmp_path/'m.ini';p.write_bytes(b'a');e=commit(tmp_path,[(p,b'a',b'b')],stamp());manifest(tmp_path,e,stamp());p.write_bytes(b'user')
    with pytest.raises(ValueError):restore(tmp_path)
    assert p.read_bytes()==b'user'

@pytest.mark.parametrize('path',['../escape','C:\\Windows\\file','/etc/passwd','\\\\host\\share\\x'])
def test_path_escape(tmp_path,path):
    with pytest.raises(ValueError):safe(tmp_path,path)

def test_symlink(tmp_path):
    p=tmp_path/'original';p.write_bytes(b'a');q=tmp_path/'link'
    try:q.symlink_to(p)
    except OSError:pytest.skip('symlink permission unavailable')
    with pytest.raises(ValueError):safe(tmp_path,'link')

def test_blend_validation():
    src=struct.pack('<4f4I',1,0,0,0,20,0,0,0);out,n=remap_blend(src);assert n==1 and struct.unpack_from('<I',out,16)[0]==REMAP[20]
    with pytest.raises(ValueError):remap_blend(struct.pack('<4f4I',1,0,0,0,800,0,0,0))
    with pytest.raises(ValueError):remap_blend(struct.pack('<4f4I',float('nan'),0,0,0,20,0,0,0))

def test_disabled_global_unchanged(tmp_path):
    for n in ['DISABLED_test.ini','ORFix.ini']:(tmp_path/n).write_bytes(b'[TextureOverrideXBody]\n')
    r=run(tmp_path,'normal');assert r.modified==0 and not r.errors

def test_exact_recipe_asset():
    p=Path(__file__).resolve().parents[1]/'engine/known_fixes/Citlali_high_priest_verified_v2.ini';assert sha(p.read_bytes())==CIT_FIXED

def test_face_confirmation_candidate(tmp_path,monkeypatch):
    from engine import identity
    import hashlib
    rows=[['12345678','PlayerCharacterData','demo','face_diffuse']]
    db=identity.Database({'schema':1,'revision':1,'entries':rows,'sha256':hashlib.sha256(identity.canonical(rows)).hexdigest()})
    monkeypatch.setattr(identity,'load_database',lambda:db)
    p=tmp_path/'m.ini';s=b'[TextureOverrideXFaceDiffuse]\nhash = 12345678\nps-t0 = ResourceXFaceDiffuse\n[ResourceXFaceDiffuse]\nfilename = f.dds\n';p.write_bytes(s);(tmp_path/'f.dds').write_bytes(b'test')
    r=run(tmp_path,'normal');assert p.read_bytes()==s and r.face_risks and r.modified==0
    f=run(tmp_path,'face',r.entries);assert f.modified==1 and b'this = ResourceXFaceDiffuse' in p.read_bytes()
    assert run(tmp_path,'rollback').modified==1 and p.read_bytes()==s

def test_report_fields(tmp_path):
    p=tmp_path/'m.ini';p.write_text('[TextureOverrideXBody]\nps-t0 = ResourceUnknown\n',encoding='utf8');r=run(tmp_path,'preview');j=json.loads(Path(r.log_path).with_suffix('.json').read_text(encoding='utf8'));assert j['version']=='5.1.2' and j['decisions'];d=j['decisions'][0];assert all(k in d for k in ('rule_id','decision','checks','mechanism','evidence','invariants','execution','validation_limit'))
