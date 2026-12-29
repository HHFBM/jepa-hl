from numpy import *;W=arctan2;Z=1000
def I(i,x,y,z,t,w,a=pi/2,l=.221):
 x+=.246-.492*i;y+=.254;r=hypot(x,y)-l*cos(a);h=z+l*sin(a)-.135;d=hypot(r,h);u=W(h,r);p=W(-x,y);b=.28503;c=.25171;j=3.00585-u-arccos((d*d+b*b-c*c)/(2*d*b));k=.17472-u+arccos((d*d+c*c-b*b)/(2*d*c));return r_[p,j,k-j,0,.087266+a-k,p-t,w,w]
H=r_[I(0,-.36,-.05,.12,0,.016),I(1,.36,-.05,.12,0,.016)]
def V(m,h,w=0):
 y,x=nonzero(m);n=len(m);f=.890457/n;v=(n/2-y-.5)*f;z=h/(.871121-.491068*v);p=(x+.5-n*2/3)*f*z+1j*(z*(.491068+.871121*v)-.259);return (p,z**3/sum(z**3)) if w else p
def M(q,i,k):
 s=s_[i*8:i*8+8]
 for n,e in k:
  d=q*1;d[s]=e
  for j in range(n):yield q+(d-q)*(.5-.5*cos(pi*(j+1)/n))
  q[:]=d
def G(a):global r,g,b;r,g,b=moveaxis(a*255./a.max((0,1)),2,0)
def J(c=0):
 yield H
 for _ in 'abc':
  G(c('head'));D=[]
  for i,m in enumerate([(b-r>80)&(b-g>20),(g-r>90)&(g-b>40),(r-g>100)&(r-b>100),(r-b>100)&(g-b>80)]):
   p,w=V(m,.53,1);u=p@w;t=angle(((p-u)**2@w)/[-252+359j,-484,-172+211j,-162][i])/2;D.append((u-[8.1-9.06j,-5.48,-4.62+10j,-3.55j][i]/Z*exp(1j*t),t))
  for i in 0,3,1,2:
   x,t=D[i];y=(i-1.5)*.119+.08j
   if x.imag>.04:continue
   l=i<1 and abs(x-D[2][0])<.076;h=i//2;d=[-32j if l else 19+6j,-19-17j,-18-18j,20-27j][i]/Z
   def f(z,w,e=1):u=t*e;p=(x if e else y)+d*exp(1j*u);return I(h,p.real,p.imag,z/Z,u+(-1.57 if l else .313*(i==3)),w/Z)
   k=H*1;a=H[h*8:h*8+8];yield from M(k,h,[(21,f(65,11))]);G(c('LR'[h]+'wrist')[2::4,2::4]);p=argwhere([(b-r>50)&(b-g>18),(g-r>50)&(g-b>28),(r-g>70)&(r-b>70),(r-b>80)&(g-b>50)][i])
   print(i,len(p),p.mean(0),abs(p.mean(0)@[1,1j]-[67+77j,48+89j,45+90j,45+72j][i]),flush=True)
   if not l and (len(p)<80 or abs(p.mean(0)@[1,1j]-[67+77j,48+89j,45+90j,45+72j][i])>=6):
    yield from M(k,h,[(21,a)]);break
   yield from M(k,h,[(10,f(16,11)),(4,f(16,2)),(11,f(61,2)),(24,f(61,2,0)),(11,f(18,2,0)),(5,f(18,11,0)),(10,f(61,11,0)),(21,a)])
  else:return
def P(c=0):
 q=hstack([I(i,i*.62-.31,.018,.105,W(.064-.128*i,.272),.024,l=.2255)for i in (0,1)]);yield q;G(c);p=V((g-r>18)&(g-b>9),.468);p=p[(abs(p.real)<.06)&(p.imag>.07)];x=(p.real.min()+p.real.max())/2;y=p.imag.max()-.0377
 for i,m in enumerate([b<70,r-g>30]):
  s=2*i-1;p=V(m,.5442);p=p[(abs(p.real-s*.165)<.067)&(abs(p.imag)<.13)];u=p[p.imag>p.imag.max()-.035].mean();v=p[p.imag<p.imag.min()+.011].mean();a=angle(u-v);z=(u+v)/2+.0545*exp(1j*a);t=a-pi/2;h=W(s*.133,.37);j=W(s*.246-z.real,z.imag+.254);d=[(z.real,z.imag,H,t,pi/2)for H in [.11,.048,.0105]]+[(s*.113,.116,.241,h-(j-t)/2,.8)]+[(x+s*.014,y,H,W(s*.232-x,y+.254),0)for H in [.235,.151]]
  def f(k,w):X,Y,Z,T,A=d[int(k)];return I(i,X,Y,Z,T,w,A,.2255)
  yield from M(q,i,[(n,f(k,w/Z))for k,n,w in zip('012222103445555430',[20,12,10,4,6,5,10,14,27,26,6,28,6,5,4,24,28,25],[24]*4+[3]*9+[16]*4+[24])])
def A(c=0):
 q=H*1;yield q;G(c);a,j=ogrid[:720,:960];y=nonzero(r[210:320,330:530]>155)[0].min()+210;c=V((a>=y)&(a<y+4)&(abs(j-430)<100)&(r>155),.457);c=c.real.mean()+1j*c.imag.max()-.0281j;p=V((r>92)&(abs(a-420)<80)&(abs(j-665)<95),.546);u=p.mean();t=angle(sum((p-u)**2))/2-.11;u+=.00041+.00031j+.0004j*t+.005*exp(1j*t)
 def d(x,y,h,w,a):return I(1,x,y,h,W(.246-x,.254+y),w,a)
 yield from M(q,1,[(n,I(1,u.real,u.imag,h/Z,t-pi/2,w/Z))for n,h,w in [(26,70,16),(12,13,16),(6,13,4),(15,109,4)]]+[(n,d(c.real-.0155,c.imag,h/Z,w/Z,.36)if h else d(.051,.009,.183,w/Z,.81))for n,h,w in [(24,0,4),(18,146,4),(10,74,4),(11,39,4),(7,39,14),(12,78,14),(12,146,14),(18,0,14)]]+[(25,H[8:])]);yield from M(q,0,[(n,I(0,c.real,c.imag+y/Z,z/Z,0,.004))for n,y,z in [(22,55,95),(13,50,78),(15,-2,78),(12,-12,63),(14,-12,110)]]+[(25,H[:8])])
import mujoco as j;O=j.MjModel.from_xml_path("scene/cube.xml")
def C(c=0):
 D=j.MjData(O);X=r_[.25,1.73,-.75,-1.2,.95,-.85,.044,.044,-.25,1.63,-.85,.95,1,1.16,.044,.044];yield X;G(c);p,w=V((g>180)&(r<90)&(b<162),.490326,1);u=p@w;a=angle(-((p-u)**2@w))/2;u-=.021*exp(1j*a);x,y=u.real,u.imag
 def F(a,i=0):c,s=cos(a),sin(a);return roll([[c,0,s],[0,1,0],[-s,0,c]],(i,i),(0,1))
 A=F(a,1);H=A@F(-.78);E=empty;J=E((6,O.nv));q=E(4);v=E(3)
 for i in range(1,185):
  I=lambda *t:interp(i,*t);z=I([13,29,35,59,128,152,158,174],[.092,.0315,.0315,.104,.104,.032,.032,.092]);B=A@F(-.78*clip((z-.036)/.068,0,1));L=B@F(-.25)*[1,-1,-1]
  for h,P,R in [(0,[x,y,z]-.016*B[:,0]-1.25*maximum(z-.043,0)*(i>158)*L[:,2],L),(1,[x,y,.104]+I([59,73,116,128],[.055,.021,.021,.055])*H[:,0],H@F(-I([79,111],[0,1.57]),-1)@F(-pi/2))]:
   S=s_[h*8:h*8+6]
   for _ in range(9):
    D.qpos[S]=X[S];j.mj_kinematics(O,D);j.mj_comPos(O,D);b0=D.body("LR"[h]+"tool");T=b0.xmat.reshape(3,3);p=b0.xpos+.13*T[:,2];j.mju_mat2Quat(q,(R@T.T).ravel());j.mju_quat2Vel(v,q,1.);e=r_[P-p,v]
    if e@e<1e-12:break
    j.mj_jac(O,D,J[:3],J[3:],p,b0.id);K=J[:,S];d=linalg.solve(K.T@K+eye(6)*1e-5,K.T@e);X[S]=clip(X[S]+d/maximum(1,abs(d).max()/.3),*O.jnt_range[:6].T)
  for t,m in [(6,[29,35,152,158]),(14,[73,79,111,116])]:X[t:t+2]=I(m,[.044,.023,.023,.044])
  yield X
def controller(t):
 f=dict(jepa=J,pen=P,cube=C,airpods=A)[t]
 def run(c):k=f(c);next(k);return k
 return lambda:next(f()),run
