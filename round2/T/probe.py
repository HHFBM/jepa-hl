import arena as a, numpy as np, json
a.activate("start.py")
s=a.policy
def view(k,name,img):
 if name=="head":
  s.G(img);p,w=s.V((s.b-s.r>80)&(s.b-s.g>20),.53,1);u=p@w;t=np.angle(((p-u)**2@w)/(-252+359j))/2
  print(k, np.round([u-(8.1-9.06j)*np.exp(1j*t)/1000,t],4),end=" ")
 elif k in [21,63,105]:
  s.G(img[2::4,2::4]);p=np.argwhere((s.b-s.r>50)&(s.b-s.g>18))
  if len(p):print(k,len(p),np.round(p.mean(0),2),np.median(p,axis=0), np.min(p,axis=0),np.max(p,axis=0), 'diff',np.round(np.linalg.norm(p.mean(0)-[67,77]),1))
  else:print(0)
for t,i in json.load(open('previous.json'))['practice']+[('jepa',10000000),('jepa',10000002)]:
 r=a.trial(t,i,photos=view)
 print(t,i,r['passed'],r['push'],r['steps'],np.round(r['raw_start'][:2],4),flush=True)
