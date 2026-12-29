"""Offline referee. Run in the hl directory. The authoring loop never receives test feedback."""
from arena import *
import ast, difflib, shutil, math, collections
from datetime import datetime,timezone
os.chdir(R)
phase_names={1:'round1',2:'round2',3:'heldout'}
counts={1:24,2:40,3:1000}
def get(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def dump(path,obj):
    path=Path(path)
    path.with_suffix('.tmp').write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
    path.with_suffix('.tmp').replace(path)
def stamp():return datetime.now(timezone.utc).isoformat()
def strategy(p):
    raw=p.read_bytes()
    assert len(raw)<=5000, (p,len(raw))
    root=ast.parse(raw)
    # Check the supplied, reviewed local strategies still have the intended numerical API.
    for n in ast.walk(root):
        if isinstance(n,ast.Import):assert all(i.name in ('numpy','mujoco','math') for i in n.names)
        if isinstance(n,ast.ImportFrom):assert n.module in ('numpy','mujoco','math')
        if isinstance(n,ast.Attribute):assert not n.attr.startswith('__')
        if isinstance(n,ast.Name):assert n.id not in ('eval','globals','open','exec','locals','getattr','setattr','compile','__import__','input')
    return {'file':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':digest(p)}
def files():
    return {p.relative_to(R).as_posix():digest(p) for p in [R/'arena.py',R/'judge.py',*sorted(f for f in (R/'scene').rglob('*') if f.is_file())]}
def where(i):return R/phase_names[i]
def parent(i):return R/'seed.py' if i==1 else where(i-1)/'winner.py'
def entries(i):
    if i==3:return {'seed':R/'seed.py','final':where(3)/'policy.py'}
    return dict(parent=parent(i),**{s:where(i)/s/'choice.py' for s in ('WXYZ' if i==1 else 'RSTU')})
def group_size(i,t):return 100 if i==3 and t=='seed' else counts[i]
def plan(i):
    dst=where(i);dst.mkdir(exist_ok=True)
    path=dst/'manifest.json'
    if path.exists():
        m=get(path);assert files()==m['files'];return m
    if i>1:assert get(where(i-1)/'ranking.json')['sha256']==digest(parent(i))
    if i==3:
        assert not (dst/'freeze.json').exists()
        shutil.copyfile(parent(i),dst/'policy.py')
        dump(dst/'freeze.json',dict(time=stamp(),policy=strategy(dst/'policy.py'),baseline=strategy(R/'seed.py'),files=files(),n=1000,paired_baseline=100))
    key=secrets.randbits(96)
    n=counts[i]
    samples={}
    for j,t in enumerate(TASKS):
        if t=='push':samples[t]=samples['jepa'];continue
        rng=np.random.default_rng([key,j])
        samples[t]=[((i*10+j)*2**52+int(x))*5+k%5 for k,x in enumerate(rng.choice(2**51,n,replace=False))]
    m=dict(phase=i,created=stamp(),files=files(),parent=strategy(parent(i)),seeds=samples,key=key,python=sys.version,numpy=np.__version__,mujoco=mj.__version__)
    dump(path,m)
    return m
def check_row(r):
    assert r['passed']==(r['last10']==[1]*10 and not r['error'] and r['peak']<=50)
    assert r['shots'] and r['shots'][0]==[0,'head']
    assert all(x in ('head','Lwrist','Rwrist') for k,x in r['shots'])
    if r['task'] not in ['push','jepa']:assert len(r['shots'])==1
    if r['passed'] and r['task']=='push':assert r['jump_mm']>=1
def logpath(i,tag):return where(i)/(tag+'.jsonl')
def readrows(i,tag):
    f=logpath(i,tag)
    return list(map(json.loads,f.read_text().splitlines())) if f.exists() else []
def locks(i,tag):
    p=entries(i)[tag]
    if i<3 and tag!='parent':
        d=p.parent
        assert (d/'ideas.md').is_file() and (d/'freeze.md').is_file()
        assert digest(d/'start.py')==digest(parent(i))
        assert any(get(f)['sha']==digest(p) for f in (d/'fit').glob('*.json')), 'choice must be a tested revision'
    v=strategy(p)
    lock=where(i)/(tag+'.lock.json')
    if lock.exists():assert get(lock)['code']==v
    else:dump(lock,dict(code=v,time=stamp()))
    if i==3:assert get(where(i)/'freeze.json')['baseline' if tag=='seed' else 'policy']==v
    return v
active=None
def batch(meta,task,seeds):
    global active
    if active!=meta['sha256']:
        active=activate(R/meta['file'])
        assert active==meta['sha256']
    out=[]
    for seed in seeds:
        r=trial(task,seed)
        check_row(r)
        out.append(r)
    return out
def run(i,tags,jobs):
    m=plan(i)
    work={}
    begin=time.monotonic()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        totals={}
        for tag in tags:
            who=locks(i,tag)
            rows=readrows(i,tag)
            seen=set((r['task'],r['seed']) for r in rows)
            assert len(rows)==len(seen)
            totals[tag]=[sum(r['passed'] for r in rows),len(rows)]
            for t in TASKS:
                sub=[s for s in m['seeds'][t][:group_size(i,tag)] if (t,s) not in seen]
                size=8 if i==3 else 4
                for off in range(0,len(sub),size):
                    work[pool.submit(batch,who,t,sub[off:off+size])]=tag
        for f in as_completed(work):
            tag=work[f];rows=f.result()
            with logpath(i,tag).open('a',encoding='utf8') as w:
                for r in rows:
                    w.write(json.dumps(r,separators=(',',':'))+'\n')
            v=totals[tag]
            v[0]+=sum(r['passed'] for r in rows);v[1]+=len(rows)
            if v[1]==5*group_size(i,tag) or i==3 and v[1]%200==0:
                print(tag,*v,round(time.monotonic()-begin,1),flush=True)
    assert files()==m['files']
    for t in tags:locks(i,t)
def lower(n,w,alpha=.01):
    if not w:return 0
    lo,hi=0.,1.
    for _ in range(70):
        p=(lo+hi)/2
        q=sum(math.comb(n,j)*(1-p)**j*p**(n-j) for j in range(n-w+1))
        if q<alpha:lo=p
        else:hi=p
    return lo
def rank(i):
    d=where(i);m=plan(i)
    results={};baseline={}
    choices=entries(i)
    for tag,file in choices.items():
        info=locks(i,tag);rows=readrows(i,tag)
        n=group_size(i,tag)
        assert len(rows)==n*len(TASKS),(tag,len(rows))
        by={(r['task'],r['seed']):r for r in rows}
        assert len(by)==len(rows)
        for r in rows:check_row(r)
        wins={};improved={};lost={};clear={};altered={}
        for t in TASKS:
            data=[by[t,s] for s in m['seeds'][t][:n]]
            wins[t]=sum(r['passed'] for r in data)
            clear[t]=sum(r['passed'] for r in data if r['seed']%5==0)
            altered[t]=wins[t]-clear[t]
            if t=='push':assert all(by['jepa',r['seed']]['raw_start']==r['raw_start'] for r in data)
            improved[t]=lost[t]=0
            for r in data:
                base=baseline.get((t,r['seed']))
                if base:
                    for fld in ('raw_start','fixed','force','at','gains'):
                        assert r[fld]==base[fld],(t,tag,fld)
                    improved[t]+=int(r['passed'] and not base['passed'])
                    lost[t]+=int(base['passed'] and not r['passed'])
        if not baseline:baseline=by
        results[tag]=dict(**info,wins=wins,n=n,total=sum(wins.values()),clean=clear,shifted=altered,improved=improved,lost=lost,
             errors=dict(collections.Counter(r['error'][:55] for r in rows if r['error'])),log_sha=digest(logpath(i,tag)),minimum=min(wins.values()))
        print(tag,wins,'total',sum(wins.values()),'/',5*n,info['bytes'],'B',flush=True)
    if i<3:
        best=max(results,key=lambda k:(results[k]['minimum'],results[k]['total'],-results[k]['bytes']))
        win=choices[best]
        if (d/'winner.py').exists():assert digest(d/'winner.py')==digest(win)
        else:shutil.copyfile(win,d/'winner.py')
    else:
        best='final';win=choices[best]
        results[best]['lower95_family']={t:lower(counts[i],w) for t,w in results[best]['wins'].items()}
    out=dict(stage=i,results=results,selected=best,sha256=digest(win))
    dest=d/'ranking.json'
    if dest.exists():assert get(dest)==out
    else:dump(dest,out)
    print('selected' if i<3 else 'sealed test',best,out['sha256'])
    return out
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('phase',type=int,choices=[1,2,3])
    ap.add_argument('--only',nargs='+')
    ap.add_argument('--jobs',type=int,default=10)
    ap.add_argument('--rank',action='store_true')
    ap.add_argument('--plan',action='store_true')
    a=ap.parse_args()
    if a.plan:plan(a.phase);return
    if not a.rank:run(a.phase,a.only or list(entries(a.phase)),a.jobs)
    if a.rank or not a.only:rank(a.phase)
if __name__=='__main__':main()

