import arena as a
from arena import *
src=Path('start.py').read_text().replace('  for i in 0,3,1,2:',"  print('D', D[0],flush=True)\n  for i in 0,3,1,2:").replace('   if not l and', "   if i==0:print('p',len(p),p.mean(0),p.min(0),p.max(0),median(p,0),flush=True)\n   if not l and")
Path('trace.py').write_bytes(src.encode());activate('trace.py')
def photos(k,n,im):
 if k in (0,21,42,63):print(k,n,im.max((0,1)),flush=True);np.save(str(idx)+'_'+str(k),im)
for idx,(t,s) in enumerate(json.loads(Path('previous.json').read_text())['practice'][:5]):
 print(idx,t,flush=True);rr=trial(t,s,photos=photos);print(rr['passed'],rr['error'],rr['steps'],flush=True)