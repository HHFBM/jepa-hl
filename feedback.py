from judge import *
def feedback():
    data=get('round1/ranking.json')
    results=readrows(1,data['selected'])
    mistakes=[v for v in results if not v['passed']]
    cases=[(r['task'],r['seed']) for r in mistakes]
    for seed in range(177001,179001):
        g=gains(seed)
        if max(g)>1.039 and min(g)<.996:
            cases+=[('push' if len(cases)%2 else 'jepa',seed)]
            if len(cases)>=10:break
    out=dict(training_only=True,previous=data['results'][data['selected']],mistakes=mistakes,practice=cases[:14])
    for name in 'RSTU':
        folder=where(2)/name
        dump(folder/'previous.json',out)
        shutil.copyfile('hard.py',folder/'hard.py')
    print('shared development failures',len(mistakes),len(cases))
if __name__=='__main__':feedback()
