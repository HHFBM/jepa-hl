from pathlib import Path
s=Path('start.py').read_text().replace("for _ in 'abc':","for _ in '123':").replace("X,Y,Z,T,A=d[int(k)];return I(i,X,Y,Z,T,w,A,.2255)","x,y,z,t,a=d[int(k)];return I(i,x,y,z,t,w,a,.2255)")
a=s.replace("p.mean(0)@","(p.mean(0)if i else (p.min(0)+p.max(0))/2)@").replace('67+77j','63+70j')
b=s.replace('>=6):','>=(6 if i else 13)):')
for name,data in zip('ab',[a,b]):Path(name+'.py').write_bytes(data.encode())
