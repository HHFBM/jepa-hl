"""Lesson from the first selection set. Prior round failures are training examples, never test."""
from arena import *
def main():
    cases=json.loads(Path('previous.json').read_text())
    Path('fit').mkdir(exist_ok=True)
    for fn in sys.argv[1:]:
        h=activate(fn)
        ts=time.perf_counter()
        rows=[]
        for t,s in cases['practice']:
            r=trial(t,s)
            rows.append(r)
            print(fn,t,s, 'ok' if r['passed'] else 'FAIL',r['steps'],r['error'][:50],flush=True)
        out=Path('fit')/(Path(fn).stem+'-hard-'+h[:10]+'-'+str(time.time_ns())+'.json')
        out.write_text(json.dumps(dict(sha=h,seconds=time.perf_counter()-ts,source=Path(fn).read_text(encoding='utf-8-sig'),rows=rows),ensure_ascii=False),encoding='utf-8')
        print(fn,len(Path(fn).read_bytes()),sum(r['passed'] for r in rows),'/',len(rows),flush=True)
if __name__=='__main__':main()

