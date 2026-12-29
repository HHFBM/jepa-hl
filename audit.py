"""Verify the frozen HL archive with only Python's standard library; no candidate execution."""
import json,hashlib,ast,sys,math,collections,zipfile,base64
from pathlib import Path
R=Path(__file__).resolve().parent
def get(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(records_only=False):
    if not __debug__:
        raise RuntimeError('Re-run without -O so that all assertions execute.')
    if records_only:
        print('Records only: skipping external scene assets.')
    previous=R/'seed.py';all_ids=set();nev=0;index=[]
    for n,stage in enumerate(['round1','round2','heldout'],1):
        d=R/stage;m=get(d/'manifest.json');rank=get(d/'ranking.json')
        assert sha(previous)==m['parent']['sha256']
        for p,h in m['files'].items():
            if p.startswith('scene/'):
                if records_only:continue
                if not (R/p).is_file():raise FileNotFoundError('Run python fetch_scenes.py first or use --records-only')
            assert sha(R/p)==h
        ids=set()
        for t,l in m['seeds'].items():
            assert len(l)==len(set(l))
            if t=='push':assert l==m['seeds']['jepa']
            else:
                assert not set(l)&ids
                ids.update(l)
        assert not all_ids&ids
        all_ids.update(ids)
        scores=rank['results'];base={}
        if n==3:
            locked=get(d/'freeze.json')
            assert locked['time']<=m['created'] and locked['files']==m['files']
            assert sha(previous)==locked['policy']['sha256']==sha(d/'policy.py')
        for k,b in scores.items():
            f=R/b['file']
            assert sha(f)==b['sha256']==get(d/(k+'.lock.json'))['code']['sha256']
            assert f.stat().st_size==b['bytes']<=5000
            ast.parse(f.read_bytes())
            if n<3 and k!='parent':
                assert sha(d/k/'start.py')==sha(previous)
                fit=[]
                for j in (d/k/'fit').glob('*.json'):
                    a=get(j);fit.append(a['sha']);nev+=1
                    # Fit records can be saved from UTF-8-SIG or CRLF source on Windows.
                    code=a['source']
                    assert any(hashlib.sha256(x.encode(codec)).hexdigest()==a['sha'] for codec in ('utf-8','utf-8-sig') for x in (code,code.replace('\n','\r\n'))),j
                assert sha(f) in fit
            fp=d/(k+'.jsonl')
            assert sha(fp)==b['log_sha']
            logs=[json.loads(s) for s in fp.read_text().splitlines()]
            rows={(x['task'],x['seed']):x for x in logs}
            assert len(logs)==len(rows)==5*b['n']
            for t,sl in m['seeds'].items():
                win=clean=im=loss=0
                for s in sl[:b['n']]:
                    r=rows[t,s];ok=r['passed']
                    assert ok==(not r['error'] and r['last10']==[1]*10 and r['peak']<=50)
                    assert all(x in ['head','Lwrist','Rwrist'] for _,x in r['shots'])
                    assert r['shots'][0]==[0,'head']
                    if t not in ('jepa','push'):assert len(r['shots'])==1
                    if t=='push':
                        assert r['raw_start']==rows['jepa',s]['raw_start']
                        if ok:assert r['jump_mm']>=1
                    if s%5==0:assert r['gains']==[1,1,1]
                    if (t,s) in base:
                        p=base[t,s]
                        for field in ['raw_start','fixed','force','at','gains']:assert p[field]==r[field]
                        im+=int(ok and not p['passed']);loss+=int(not ok and p['passed'])
                    win+=int(ok);clean+=int(ok and s%5==0)
                assert [win,clean,win-clean,im,loss]==[b[key][t] for key in ['wins','clean','shifted','improved','lost']],(k,t)
            assert b['total']==sum(b['wins'].values()) and b['minimum']==min(b['wins'].values())
            if not base:base=rows
            index.append((stage,k,b['total'],5*b['n'],b['bytes']))
        if n<3:
            best=max(scores,key=lambda k:(scores[k]['minimum'],scores[k]['total'],-scores[k]['bytes']))
            assert best==rank['selected']
            previous=d/'winner.py'
            assert sha(previous)==scores[best]['sha256']==rank['sha256']
        else:
            assert rank['selected']=='final' and sha(previous)==rank['sha256']
        print(stage,rank['selected'],rank['sha256'][:16])
    print('fit evaluations',nev,'unique layouts',len(all_ids))
    if (R/'demo3.json').exists():
        clip=get(R/'demo3.json')
        for k,key in [('a','seed'),('b','final')]:
            row=next(r for r in map(json.loads,(R/'heldout'/(key+'.jsonl')).read_text().splitlines()) if r['task']=='push' and str(r['seed'])==clip['seed'])
            for attr in ('raw_start','fixed','force','at','shots','steps','end','passed','error'):assert row[attr]==clip[k][attr]
    print('independent recount',index)
    return index
if __name__=='__main__':
    import argparse
    options=argparse.ArgumentParser(description=__doc__)
    options.add_argument('--records-only',action='store_true',help='Skip the external scene downloads.')
    audit(options.parse_args().records_only)

