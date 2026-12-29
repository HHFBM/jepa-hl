from pathlib import Path
s=Path('a.py').read_text()
for a,b in [
 ('(p.min(0)+p.max(0))/2','p.max(0)'),('63+70j','83+86j'),
 ("for _ in '123':","for _ in 'abc':"),('H[h*8:h*8+8]','H[h*8:][:8]'),
 ('pi/2','U'),('Z=1000','Z=1000;U=pi/2'),
 ('for j in range(n):yield q+(d-q)*(.5-.5*cos(pi*(j+1)/n))','for j in arange(n)+1:yield q+(d-q)*(.5-.5*cos(pi*j/n))'),
 ('I=lambda *t:interp(i,*t)','I=lambda*t:interp(i,*t)')]:
 s=s.replace(a,b)
Path('c.py').write_bytes(s.encode())
