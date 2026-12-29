"""Fit experiments only. No hidden seeds or final results."""
from arena import *
import warnings
def main():
    p=argparse.ArgumentParser()
    p.add_argument('policies',nargs='+')
    p.add_argument('--n',type=int,default=4)
    p.add_argument('--offset',type=int,default=0)
    p.add_argument('--tasks',nargs='+',default=TASKS,choices=TASKS)
    a=p.parse_args()
    for src in a.policies:
        h=activate(src)
        t=time.perf_counter()
        rows=[]
        print(src,Path(src).stat().st_size,'B',flush=True)
        for task in a.tasks:
            data=[]
            for i in range(a.offset,a.offset+a.n):
                seed=10000000+(0 if task in ('push','jepa') else TASKS.index(task))*10000+i
                r=trial(task,seed)
                data.append(r)
            rows.extend(data)
            print(task,sum(r['passed'] for r in data),'/',len(data),'failed indexes',[(i+a.offset,r['error'][:32]) for i,r in enumerate(data) if not r['passed']][:6],flush=True)
        Path('fit').mkdir(exist_ok=True)
        out=Path('fit')/(Path(src).stem+'-'+h[:10]+'-'+str(time.time_ns())+'.json')
        out.write_text(json.dumps(dict(sha=h,seconds=time.perf_counter()-t,source=Path(src).read_text(encoding='utf-8-sig'),rows=rows),ensure_ascii=False),encoding='utf-8')
        print(str(out),sum(x['passed'] for x in rows),'/',len(rows),flush=True)
if __name__=='__main__':main()
