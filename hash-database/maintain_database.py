"""Standalone maintenance tool for schema 1. Requires only Python 3 stdlib.
Usage: python maintain_database.py validate database.json
       python maintain_database.py append database.json additions.csv --source "..."
CSV header: hash,category,object,role. Existing records are preserved; revision increments only on change.
"""
import argparse,csv,hashlib,json,os,re,tempfile
from pathlib import Path
CATEGORIES={'PlayerCharacterData','Characters','WeaponData','EnemyData','NPCData','MiscellaneousData','SkillData'}
ROLES={'position','draw','ib','face_diffuse','hint'}
MAX=4*1024*1024

def digest(rows):return hashlib.sha256(json.dumps(rows,ensure_ascii=True,separators=(',',':')).encode('ascii')).hexdigest()
def check(data):
    if not isinstance(data,dict) or type(data.get('schema')) is not int or data['schema']!=1 or type(data.get('revision')) is not int or not 1<=data['revision']<=2**31-1:raise ValueError('invalid schema/revision')
    rows=data.get('entries')
    if not isinstance(rows,list) or not 1<=len(rows)<=60000:raise ValueError('invalid entry count')
    seen=set()
    for r in rows:
        if not isinstance(r,list) or len(r)!=4 or not all(isinstance(x,str) for x in r):raise ValueError('invalid record')
        h,c,o,role=r
        if not re.fullmatch('[0-9a-f]{8}',h) or c not in CATEGORIES or not 1<=len(o)<=240 or any(ord(x)<32 for x in o) or role not in ROLES or tuple(r) in seen:raise ValueError('invalid/duplicate row: '+repr(r))
        seen.add(tuple(r))
    if digest(rows)!=data.get('sha256'):raise ValueError('digest mismatch')
    return data

def read(path):
    with path.open('rb') as f:b=f.read(MAX+1)
    if len(b)>MAX:raise ValueError('database too large')
    return check(json.loads(b.decode('utf-8')))

def write(path,data):
    check(data);raw=(json.dumps(data,ensure_ascii=True,separators=(',',':'))+'\n').encode('utf-8')
    if len(raw)>MAX:raise ValueError('database too large')
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.db-')
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='command',required=True)
    for name in ('validate','append'):
        cmd=sp.add_parser(name);cmd.add_argument('database',type=Path)
        if name=='append':cmd.add_argument('csv',type=Path);cmd.add_argument('--source',required=True,help='Provenance and verification description')
    a=p.parse_args();data=read(a.database)
    if a.command=='append':
        seen={tuple(r) for r in data['entries']};rows=set(seen)
        with a.csv.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=['hash','category','object','role']:raise ValueError('CSV header must be hash,category,object,role')
            for r in reader:
                if None in r or any(r[k] is None for k in reader.fieldnames):raise ValueError('invalid CSV row')
                rows.add((r['hash'].strip().lower(),r['category'].strip(),r['object'].strip(),r['role'].strip()))
        if rows!=seen:
            data['entries']=[list(x) for x in sorted(rows)];data['revision']+=1;data['sha256']=digest(data['entries']);data.setdefault('history',[]).append({'revision':data['revision'],'source':a.source,'added':len(rows-seen)});write(a.database,data)
        else:print('No changes; revision retained.')
    print('revision:',data['revision'],'records:',len(data['entries']),'hashes:',len({r[0] for r in data['entries']}),'sha256:',data['sha256'])
if __name__=='__main__':main()
