"""JEPA HL arena derived from lite/benchmark.py. One candidate per process. No test keys embedded."""
from pathlib import Path
import argparse, hashlib, json, secrets, sys, time, os
from collections import deque
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
try:
    import torch  # local Windows DLL loader, no models
except ImportError:
    pass
import mujoco as mj
import numpy as np
R=Path(__file__).resolve().parent
import types
def activate(path):
    global policy
    raw=Path(path).read_bytes()
    policy=types.ModuleType('candidate')
    exec(compile(raw,str(path),'exec'),policy.__dict__)
    environment.cache_clear()
    return hashlib.sha256(raw).hexdigest()
def gains(seed):
    if seed%5==0:return np.ones(3)
    rnd=np.random.default_rng([int(seed),8649])
    return rnd.uniform(.48,1.04)*rnd.uniform(.87,1.08,3)
TASKS=['jepa','push','pen','cube','airpods']
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def step(m,d,command,pulse=None):
    start=d.ctrl.copy()
    delta=np.clip(np.clip(command,*m.actuator_ctrlrange.T)-start,-.22,.22)/5
    for i in range(1,6):
        d.ctrl[:]=start+i*delta
        if pulse and i==1:d.xfrc_applied[pulse[0],:2]=pulse[1:]
        mj.mj_step(m,d,nstep=4)
        if pulse and i==1:d.xfrc_applied[pulse[0],:2]=0
    mj.mj_fwdPosition(m,d)

def setup(m,task,seed,home):
    rng=np.random.default_rng(seed)
    d=mj.MjData(m)
    d.ctrl[:]=d.qpos[:16]=home
    def place(name,x,y,z,t):
        d.joint(name).qpos[:]=[x,y,z,np.cos(t/2),0,0,np.sin(t/2)]
    at=-1
    pulse=None
    idx=None
    fixed=[]
    if task in ('jepa','push','extra'):
        order=np.r_[rng.permutation(2),rng.permutation(2)+2]
        for i,c in enumerate('JEPA'):
            place(c,(order[i]-1.5)*.119+rng.uniform(-.019,.019),rng.uniform(-.14,-.05),.0121,rng.uniform(-.35,.35))
        if task!='jepa':
            idx=int(rng.choice([0,3,1,2]))
            at=[0,3,1,2].index(idx)*117+int(rng.integers(3,17))
            angle=rng.uniform(-.45,.45) if task=='push' else rng.uniform(-np.pi,np.pi)
            f=rng.uniform(1.6,2.05)
            pulse=(m.body('JEPA'[idx]).id,f*np.sin(angle),f*np.cos(angle))
    elif task=='cube':
        x,y,t=rng.uniform([-.018,-.012,-.08],[.018,.012,.08])
        d.qpos[16:18]=x,y
        d.qpos[19:23]=[np.cos(t/2),0,0,np.sin(t/2)]
    elif task=='airpods':
        fixed=np.array([-.034,.046])+rng.uniform(-.01,.01,2)
        m.body('case').pos[:2]=fixed
        x,y=np.array([.14,0])+rng.uniform(-.026,.026,2)
        place('ear',x,y,.009,rng.uniform(-.26,.26))
    elif task=='pen':
        fixed=np.array([0,.205])+rng.uniform(-.012,.012,2)
        m.body('cup').pos[:2]=fixed
        for s,c in [(-1,'pen'),(1,'red')]:
            place(c,s*.165+rng.uniform(-.022,.022),.005+rng.uniform(-.032,.032),.0105,np.pi/2+rng.uniform(-.28,.28))
    mj.mj_forward(m,d)
    for _ in range({'cube':0,'pen':10,'airpods':6}.get(task,4)):step(m,d,home)
    return d,at,pulse,idx,list(fixed)

def reached(t,d):
    if t in ('jepa','push','extra'):
        for i,c in enumerate('JEPA'):
            b=d.body(c)
            if np.linalg.norm(b.xpos-[(i-1.5)*.119,.08,.012])>=.02 or abs(np.arctan2(b.xmat[3],b.xmat[0]))>=np.pi/9:return False
        return True
    objects={'cube':('cube','face'),'airpods':('ear','case','lid'),'pen':('pen','red','cup')}[t]
    if any(np.linalg.norm(d.site(s).xpos-d.body(o).xpos)<=.067 for s in 'LR' for o in objects):return False
    if t=='cube':
        b=d.body('cube')
        return abs(d.joint('twist').qpos[0]+np.pi/2)<.11 and b.xmat[8]>.97 and .028<b.xpos[2]<.036
    if t=='airpods':
        b=d.body('ear')
        return np.linalg.norm(b.xpos[:2]-d.body('case').xpos[:2]+[.0155,0])<.012 and .022<b.xpos[2]<.038 and d.joint('hinge').qpos[0]>1.48 and b.xmat[6]>.85
    for name in ('pen','red'):
        b=d.body(name)
        a=b.xmat[::3]
        foot=b.xpos-.077*a
        if not (np.linalg.norm((foot-d.body('cup').xpos)[:2])<.029 and .002<foot[2]<.016 and a[2]>.91):return False
    return True

@lru_cache(None)
def environment(task):
    path=R/'scene'/(task+'.xml')
    m=mj.MjModel.from_xml_path(str(path))
    h=480 if task in ('jepa','pen') else 720
    r=mj.Renderer(m,height=h,width=h*4//3)
    home,solve=policy.controller(task)
    return m,r,home(),solve

def trial(task,seed,record=None,photos=None):
    gain=gains(seed)
    lut=np.clip(np.rint(np.arange(256)[:,None]*gain),0,255).astype('uint8')
    def photometry(img):
        if seed%5==0:return img
        return np.stack([lut[img[:,:,i],i] for i in range(3)],axis=2)
    scene='jepa' if task in ('push','extra') else task
    m,r,home,solve=environment(scene)
    d,at,pulse,idx,fixed=setup(m,task,seed,home)
    init=d.qpos[16:].copy()
    views=[]
    k=-1
    def camera(name):
        views.append([k+1,name])
        r.update_scene(d,camera=name)
        r.scene.flags[mj.mjtRndFlag.mjRND_SHADOW]=0
        image=photometry(r.render())
        if photos:photos(k+1,name,image.copy())
        return image
    flags=deque(maxlen=10)
    jump=peak=0.
    error=''
    cmd=home
    try:
        if record:record(m,d,0)
        stream=solve(camera if scene=='jepa' else camera('head'))
        for k,cmd in enumerate(stream):
            if k>=970:raise ValueError('timeout')
            if np.shape(cmd)!=(16,) or not np.isfinite(cmd).all():raise ValueError('bad action')
            step(m,d,cmd,pulse if k==at else None)
            if record:record(m,d,k+1)
            peak=max(peak,float(np.max(abs(d.qvel))))
            if peak>50 or not np.isfinite(d.qpos).all():raise ValueError('velocity/state')
            if pulse and k==at+4:
                jump=float(np.linalg.norm(d.body('JEPA'[idx]).xpos[:2]-init[idx*7:idx*7+2])*1000)
        if pulse and (k<at+4 or jump<1):raise ValueError('missing perturbation')
        for _ in range(25 if task=='pen' else 10):
            step(m,d,cmd)
            flags.append(int(reached(task,d)))
            peak=max(peak,float(np.max(abs(d.qvel))))
        if record:record(m,d,-1)
        if peak>50 or not np.isfinite(d.qpos).all(): raise ValueError('velocity/state')
    except Exception as exc:
        error=type(exc).__name__+' '+str(exc)[:160]
    return dict(task=task,seed=seed,steps=k+1,passed=bool(not error and sum(flags)==10),error=error,
        gains=gain.tolist(),raw_start=init.tolist(),fixed=fixed,push='JEPA'[idx] if pulse else '',at=at,
        force=pulse[1:] if pulse else [],jump_mm=jump,shots=views,peak=peak,
        last10=list(flags),end=d.qpos[16:].tolist())


