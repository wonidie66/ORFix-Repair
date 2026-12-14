import base64,gzip,json,os,shutil
from pathlib import Path
import pytest
from engine.parser import Doc
from engine.rules import material,complex,face,recipe
import legacy_migration
from engine.service import material_plan,face_plan,run,hash_unchanged
from engine.transaction import sha
HERE=Path(__file__).resolve().parent
with gzip.open(HERE/'legacy_golden.json.gz','rt',encoding='utf8') as f:CASES=json.load(f)
def dec(v):return base64.b64decode(v or '')
@pytest.mark.parametrize('c',CASES,ids=[c['ID']+'-'+c['Rule'] for c in CASES])
def test_legacy_exact(c,tmp_path):
    p=tmp_path/c['Name'];a=dec(c['Input']);p.write_bytes(a)
    for n,b in c['Files'].items():
        x=tmp_path/n;x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes(dec(b))
    d=Doc(p,a);rule=c['Rule']
    if rule=='basic':out=material.basic(d)[0]
    elif rule=='enhanced':out=material.enhanced(Doc(p,material.basic(d)[0]))[0]
    elif rule=='texfx':out=material.safe_texfx(d)[0]
    elif rule=='complex':out=complex.transform(d)[0]
    elif rule=='dynamic':out=complex.transform(d,True)[0]
    elif rule=='face':out=face.analyze(d)[0]
    elif rule=='pipeline':
        if c['Mode']=='safe':out=material.basic(d)[0]
        else:
            # Historical algorithm oracle only, not a runtime bypass of SAFE-003/004.
            out,_,companions=legacy_migration.migrate(d)
            out,_,handled=recipe.recipe(Doc(p,out))
            if not handled:
                for fn in (material.safe_texfx,material.basic,material.enhanced,complex.transform,lambda d:complex.transform(d,True)):
                    out=fn(Doc(p,out))[0]
            assert {str(x.relative_to(tmp_path)):b for x,_,b in companions}=={n:dec(b) for n,b in c['Companion'].items()}
            if c['Companion']:
                actual=material_plan(p,a)
                assert hash_unchanged(p,a,actual.patched) and not actual.companions
                assert not any(r.rule_id=='MIG-001' and r.decision=='auto_repair' for r in actual.records)
                result=run(tmp_path,'normal');assert not result.errors
                assert hash_unchanged(p,a,p.read_bytes())
                assert all((tmp_path/n).read_bytes()==dec(c['Files'][n]) for n in c['Companion'])
    else:pytest.fail('unexpected oracle rule')
    assert out==dec(c['Output'])

@pytest.mark.parametrize('env,name',[('ORFIX_V421_REAL_INI','Escoffier.ini'),('ORFIX_V421_INEFFA','Ineffa.ini')])
def test_private_real_workflow(env,name,tmp_path):
    src=os.environ.get(env)
    if not src:pytest.skip('original private Mod not distributed')
    src=Path(src)
    for p in src.parent.iterdir():
        if p.is_file():shutil.copy2(p,tmp_path/p.name)
    p=tmp_path/name;original=p.read_bytes();g=json.loads((HERE/'private_golden_hashes.json').read_text(encoding='utf-8'))[name]
    assert sha(original)==g['original']
    r=run(tmp_path,'preview');assert not r.errors and r.modified==0 and p.read_bytes()==original and r.changes
    r=run(tmp_path,'normal');assert not r.errors and r.modified==1 and sha(p.read_bytes())==g['normal']
    assert material_plan(p,p.read_bytes()).patched==p.read_bytes()
    normal=p.read_bytes();f=run(tmp_path,'face',r.entries);assert not f.errors and f.modified==1 and sha(p.read_bytes())==g['face']
    assert face_plan(p,p.read_bytes()).patched==p.read_bytes()
    rr=run(tmp_path,'rollback');assert not rr.errors and rr.modified==1 and p.read_bytes()==original
