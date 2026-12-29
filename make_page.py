"""Build an offline record of all submitted code and the two selection rounds plus sealed test."""
import difflib,hashlib,json,base64,ast,collections
from pathlib import Path
R=Path(__file__).resolve().parent
def txt(p):return p.read_text(encoding='utf-8-sig')
def get(p):return json.loads(txt(p))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def source(p):
    return dict(code=txt(p),bytes=p.stat().st_size,sha=sha(p))
def diff(p,q):
    a=ast.unparse(ast.parse(txt(p))).splitlines()
    b=ast.unparse(ast.parse(txt(q))).splitlines()
    return list(difflib.unified_diff(a,b,n=1))[2:]
def data(partial=False):
    menus={};stages=[]
    p=R/'seed.py'
    menus['seed']=source(p)
    for i in [1,2]:
        d=R/('round'+str(i))
        rank=get(d/'ranking.json')
        assert sha(d/'winner.py')==rank['sha256']
        for k,r in rank['results'].items():
            if k=='parent':continue
            base=d/k
            assert sha(base/'choice.py')==r['sha256']
            assert sha(base/'start.py')==sha(p)
            menu=menus[k]=source(base/'choice.py')
            menu.update(ideas=txt(base/'ideas.md'),freeze=txt(base/'freeze.md'),diff=diff(p,base/'choice.py'),tests=[])
            for f in sorted((base/'fit').glob('*.json'),key=lambda t:t.name.rsplit('-',1)[-1]):
                t=get(f);rows=t['rows']
                if not rows:continue
                wins=sum(q['passed'] for q in rows)
                label=f.name.rsplit('-',2)[0]
                menu['tests'].append([label,wins,len(rows),t['sha'][:10]])
        stages.append(rank)
        p=d/'winner.py'
    menus['first']=source(R/'round1/winner.py')
    menus['final']=source(p)
    clips=[get(R/f'demo{i}.json') for i in (1,2)]
    if not partial:
        m=get(R/'heldout/ranking.json')
        assert m['sha256']==sha(p)
        stages.append(m)
        clips.append(get(R/'demo3.json'))
    return dict(stages=stages,menus=menus,clips=clips)
def build(partial=False):
    a=data(partial)
    template=txt(R/'template.html')
    html=template.replace('/*STYLE*/',txt(R/'view.css')).replace('/*APP*/',txt(R/'view.js')).replace('@@JSON@@',json.dumps(a,separators=(',',':'),ensure_ascii=False).replace('</','<\\/'))
    assert html.count('</script>')==2
    (R/('preview.html' if partial else 'index.html')).write_text(html,encoding='utf8')
    print('report',len(html))
if __name__=='__main__':
    import sys
    build('--preview' in sys.argv)

