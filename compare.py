"""Render fresh paired physics episodes under identical camera gains. No external server."""
from judge import *
import base64, io
from PIL import Image
def version(who):
    if who=='seed':return R/'seed.py',get(R/'round1/manifest.json')['parent']['sha256']
    if who=='final':return R/'heldout/policy.py',get(R/'heldout/freeze.json')['policy']['sha256']
    if who=='first':return R/'round1/winner.py',get(R/'round1/ranking.json')['sha256']
    assert who in list('WXYZRSTU')
    stage=1 if who in list('WXYZ') else 2
    meta=get(where(stage)/'ranking.json')['results'][who]
    return R/meta['file'],meta['sha256']
def capture(who,task,seed,record_every=5):
    code,h=version(who)
    assert digest(code)==h and activate(code)==h
    actual=gains(seed)
    lut=np.clip(np.rint(np.arange(256)[:,None]*actual),0,255).astype('uint8')
    frames=[];chart=[];cam=None
    def snap(m,d,k):
        nonlocal cam
        if k>=0 and k%record_every:return
        if cam is None:cam=mj.Renderer(m,height=360,width=480)
        cam.update_scene(d,camera='head')
        cam.scene.flags[mj.mjtRndFlag.mjRND_SHADOW]=0
        a=cam.render()
        out=np.stack([lut[a[:,:,i],i] for i in range(3)],axis=2)
        file=io.BytesIO()
        Image.fromarray(out).save(file,format='JPEG',quality=78)
        frames.append(base64.b64encode(file.getvalue()).decode())
        chart.append([round(float(d.site(z).xpos[2]*1000),1) for z in 'LR'])
    try:r=trial(task,seed,record=snap)
    finally:
        if cam is not None:cam.close()
    return dict(who=who,step=record_every,frames=frames,height=chart,steps=r['steps'],shots=r['shots'],passed=r['passed'],error=r['error'],jump=round(r['jump_mm'],1),end=r['end'],at=r['at'],pushed=r['push'],raw_start=r['raw_start'],fixed=r['fixed'],force=r['force'],hash=h)
def pair(task,seed,left,right):
    a=capture(left,task,seed)
    b=capture(right,task,seed)
    for key in ('fixed','raw_start','at','pushed','force'):assert a[key]==b[key]
    return dict(task=task,seed=str(seed),gain=[round(float(x),3) for x in gains(seed)],a=a,b=b)
def makepair(idx):
    d=where(1)
    chosen=get(d/'ranking.json')['selected']
    candidates={v:readrows(1,v) for v in ['parent',chosen]}
    sample=sorted((r for r in candidates['parent'] if r['task']=='push'),key=lambda v:v['seed'])
    winners={r['seed']:r for r in candidates[chosen] if r['task']=='push'}
    if idx==1:
        good=next(r for r in sample if not r['passed'] and winners[r['seed']]['passed'] and r['jump_mm']>1 and r['steps']>250)
        left,right='seed','first'
    else:
        good=next(r for r in sample if not winners[r['seed']]['passed'])
        left,right='first','final'
    seed=good['seed']
    clip=pair('push',seed,left,right)
    for who,ref in ([('a',good),('b',winners[seed])] if idx==1 else [('a',winners[seed])]):
        assert all(clip[who][k]==ref[k] for k in ['passed','steps','shots','error','raw_start','end'])
    print(idx,seed,[(clip[k]['steps'],clip[k]['passed']) for k in ['a','b']],flush=True)
    (R/f'demo{idx}.json').write_text(json.dumps(clip,separators=(',',':')))
if __name__=='__main__':makepair(int(sys.argv[1]))

