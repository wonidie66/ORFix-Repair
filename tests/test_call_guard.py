"""Synthetic material fixtures, no third-party model or texture assets."""
import json
from pathlib import Path
import pytest
from engine.parser import Doc, NNFIX, ORFIX
from engine.rules.material import enhanced
from engine.service import material_plan, run
from engine import identity
import hashlib

@pytest.fixture(autouse=True)
def synthetic_identity(monkeypatch):
    rows=[['12345678','PlayerCharacterData','demo','ib'],['23456789','PlayerCharacterData','demo','draw']]
    db=identity.Database({'schema':1,'revision':1,'entries':rows,'sha256':hashlib.sha256(identity.canonical(rows)).hexdigest()})
    monkeypatch.setattr(identity,'load_database',lambda:db)

def geom():
    return ['[TextureOverrideDemoIB]','hash = 12345678','[TextureOverrideDemoVertexLimitRaise]','hash = 23456789','']



def fixture(tmp_path, roots, sections, count=1, parts=('Body',), newline='\n', bom=False):
    resources=[]; commands=[]
    for part in parts:
        commands.append('[CommandListDemo'+part+']')
        for n in range(count):
            if count>1: commands.append(('if' if n==0 else 'else if')+f' $swap == {n}')
            for slot, typ in enumerate(('Diffuse','LightMap')):
                name=f'Demo{part}{typ}.{n}'
                commands.append(f'    ps-t{slot} = Resource{name}')
                resources.extend((f'[Resource{name}]', f'filename = {name}.dds'))
                (tmp_path/(name+'.dds')).write_bytes(b'synthetic')
        if count>1: commands.append('endif')
        commands.append('')
    a=(newline.join([*geom(),*roots,*commands,*sections,*resources,''])).encode('utf8')
    if bom:a=b'\xef\xbb\xbf'+a
    p=tmp_path/'merged.ini';p.write_bytes(a);return p,a


def root(part='Body', call=None, tail=()):
    return [f'[TextureOverrideDemo{part}]','hash = 12345678','match_first_index = 0',f'run = {call or "CommandListDemo"+part}',*tail,'']


def assert_veto(p,a,status='needs_diagnosis'):
    plan=material_plan(p,a)
    assert plan.patched==a
    logs=[r for r in plan.records if r.rule_id=='SAFE-002']
    assert logs and all(r.decision==status and not r.diff and r.execution=='not_written' for r in logs)
    return logs


@pytest.mark.parametrize('newline,bom',[('\n',False),('\r\n',True)])
def test_18_branches_three_parts_zero_write(tmp_path,newline,bom):
    parts=('Head','Body','Dress')
    roots=[line for part in parts for line in root(part,tail=(NNFIX,))]
    p,a=fixture(tmp_path,roots,[],18,parts,newline,bom)
    logs=assert_veto(p,a,'no_change');assert len(logs)==54
    for phase in ('preview','normal','normal'):
        r=run(tmp_path,phase);assert not r.errors and not r.modified and not r.entries and p.read_bytes()==a
        data=json.loads(Path(r.log_path).with_suffix('.json').read_text(encoding='utf-8'))
        assert data['version']=='5.1.2'
        assert len([x for x in data['decisions'] if x['rule_id']=='SAFE-002'])==54
    assert not list(tmp_path.glob('*.bak'))


def test_no_fix_still_repairs_and_rolls_back(tmp_path):
    p,a=fixture(tmp_path,root(),[],3)
    plan=material_plan(p,a);assert plan.patched.count(NNFIX.encode())==3
    r=run(tmp_path,'normal');assert r.modified==1 and not r.errors
    assert material_plan(p,p.read_bytes()).patched==p.read_bytes()
    assert run(tmp_path,'normal').modified==0
    assert run(tmp_path,'rollback').modified==1 and p.read_bytes()==a


@pytest.mark.parametrize('tail',[(ORFIX,),('if $x == 1',NNFIX,'endif'),('post '+NNFIX,),('drawindexed = auto',NNFIX),(NNFIX,'ps-t0 = ResourceOther')])
def test_ambiguous_caller(tmp_path,tail):
    p,a=fixture(tmp_path,root(tail=tail),[],2);assert_veto(p,a)


def test_fix_before_call(tmp_path):
    r=root();r.insert(3,NNFIX)
    p,a=fixture(tmp_path,r,[],2);assert_veto(p,a)


def test_nested_parent(tmp_path):
    p,a=fixture(tmp_path,root(call='CommandListWrapper',tail=(NNFIX,)),['[CommandListWrapper]','run = CommandListDemoBody',''],2);assert_veto(p,a)


def test_shared_mixed_callers(tmp_path):
    p,a=fixture(tmp_path,root(tail=(NNFIX,))+root('Dress',call='CommandListDemoBody'),[],2);assert_veto(p,a)


def test_shared_all_callers(tmp_path):
    p,a=fixture(tmp_path,root(tail=(NNFIX,))+root('Dress',call='CommandListDemoBody',tail=(NNFIX,)),[],2);assert_veto(p,a,'no_change')


def test_sibling_with_fix(tmp_path):
    p,a=fixture(tmp_path,root(tail=('run = CommandListFixWrapper',)),['[CommandListFixWrapper]',NNFIX,''],2);assert_veto(p,a)


def test_unknown_call(tmp_path):
    p,a=fixture(tmp_path,root(tail=('run = CommandListUnknown',)),[],2);assert_veto(p,a)


def test_cycle(tmp_path):
    p,a=fixture(tmp_path,root(call='CommandListWrapper'),['[CommandListWrapper]','run = CommandListDemoBody','run = CommandListWrapper',''],2);assert_veto(p,a)


def test_unrelated_fix_does_not_block(tmp_path):
    p,a=fixture(tmp_path,root()+root('Dress',call='CommandListUnrelated',tail=(NNFIX,)),['[CommandListUnrelated]',''],2)
    plan=material_plan(p,a);assert plan.patched.count(NNFIX.encode())==3
    assert not any(r.rule_id=='SAFE-002' for r in plan.records)


def test_child_existing_fix_stays_unchanged(tmp_path):
    p,a=fixture(tmp_path,root(),[],1)
    a=a.replace(b'ps-t1 = ResourceDemoBodyLightMap.0\n',b'ps-t1 = ResourceDemoBodyLightMap.0\n'+NNFIX.encode()+b'\n');p.write_bytes(a)
    assert material_plan(p,a).patched==a


def test_comment_is_not_fix(tmp_path):
    p,a=fixture(tmp_path,root(tail=('; '+NNFIX,)),[],1)
    out=material_plan(p,a).patched;assert out!=a and out.count(NNFIX.encode())==2


def test_case_insensitive_call_and_fix(tmp_path):
    p,a=fixture(tmp_path,root(call='cOmMaNdLiStDeMoBoDy',tail=(NNFIX.upper(),)),[],1);assert_veto(p,a,'no_change')


@pytest.mark.parametrize('types,fix',[(['NormalMap','Diffuse','LightMap'],ORFIX),(['Diffuse','LightMap','MetalMap','ShadowRamp'],NNFIX)])
def test_three_and_four_slot_protection(tmp_path,types,fix):
    lines=geom()+root(tail=(fix,))+['[CommandListDemoBody]']
    for i,t in enumerate(types):lines.append(f'ps-t{i} = ResourceDemoBody{t}')
    for t in types:
        lines.extend((f'[ResourceDemoBody{t}]',f'filename = {t}.dds'))
        (tmp_path/(t+'.dds')).write_bytes(b'synthetic')
    a=('\n'.join(lines)+'\n').encode();p=tmp_path/'m.ini';p.write_bytes(a)
    assert_veto(p,a,'no_change')


def test_enhanced_root_with_fix_in_child(tmp_path):
    lines=geom()+['[TextureOverrideDemoBody]','hash = 12345678','match_first_index = 0',
           'ps-t0 = ResourceDemoBodyDiffuse','ps-t1 = ResourceDemoBodyLightMap','run = CommandListFixWrapper',
           '[CommandListFixWrapper]',NNFIX]
    for t in ('Diffuse','LightMap'):
        lines.extend((f'[ResourceDemoBody{t}]',f'filename = {t}.dds'))
        (tmp_path/(t+'.dds')).write_bytes(b'synthetic')
    a=('\n'.join(lines)+'\n').encode();p=tmp_path/'m.ini';p.write_bytes(a)
    assert_veto(p,a)
