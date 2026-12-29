"""Continue a local agent-authored HL search, or reproduce the submitted revisions.
No model is contacted in audit or replay mode. Only run trusted code.
"""
import os,sys,argparse,subprocess,json,shutil,concurrent.futures,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
def run(*args,wd=R):
    print(wd.name,*args,flush=True)
    subprocess.run([sys.executable,'-B',*args],cwd=wd,check=True)
def write_prompt(d):
    instructions='Work only in your current candidate directory. Read task.md and baseline.json (fit feedback), independently implement and test alternative policies. If previous.json is supplied this is round 2. Also use hard.py to compare on prior development mistakes. Keep ideas.md, experimental files, fit logs, freeze.md. Submit only a tested version as choice.py. Do not browse the internet, inspect other project files, send messages, or call other agents. Use this Python executable to run practice.py: '+sys.executable
    return instructions
def generate(d):
    cli=shutil.which('codex')
    if not cli:raise RuntimeError('Install and sign in to Codex CLI for a new generation, or supply your own trusted agent submissions.')
    (d/'assignment.txt').write_text(write_prompt(d),encoding='utf8')
    if (d/'choice.py').exists():raise FileExistsError('Refusing to overwrite an existing submission')
    subprocess.run([cli,'exec','--ephemeral','--skip-git-repo-check','-s','workspace-write','-C',str(d),'-o','author.md','-'],cwd=d,input=write_prompt(d).encode('utf8'),check=True)
def study(dest,jobs,parallel,generate_new):
    dest.mkdir(parents=True,exist_ok=False)
    for f in ['seed.py','arena.py','prepare.py','practice.py','judge.py','pipeline.py','feedback.py','hard.py']:
        shutil.copyfile(R/f,dest/f)
    shutil.copytree(R/'scene',dest/'scene')
    for idx,slots in [(1,'WXYZ'),(2,'RSTU')]:
        start='seed.py' if idx==1 else 'round1/winner.py'
        out='baseline.json' if idx==1 else 'round1/fit_feedback.json'
        run('practice.py',start,'--n','6',wd=dest)
        logs=sorted((dest/'fit').glob('*.json'),key=lambda f:f.stat().st_mtime_ns)
        shutil.copyfile(logs[-1],dest/out)
        run('prepare.py',str(idx),wd=dest)
        if idx==2:run('feedback.py',wd=dest)
        if generate_new:
            with concurrent.futures.ThreadPoolExecutor(max_workers=parallel) as pool:
                list(pool.map(generate,[dest/f'round{idx}'/s for s in slots]))
        else:
            # Re-evaluate the recorded solutions with their original parent, not an invented trace.
            ref=R/f'round{idx}'
            orig=json.loads((ref/'manifest.json').read_text())
            assert hashlib.sha256((dest/start).read_bytes()).hexdigest()==orig['parent']['sha256']
            shutil.copyfile(ref/'manifest.json',dest/f'round{idx}'/'manifest.json')
            for s in slots:
                d=dest/f'round{idx}'/s
                for f in ['ideas.md','choice.py','freeze.md']:shutil.copyfile(ref/s/f,d/f)
                shutil.copytree(ref/s/'fit',d/'fit')
        run('judge.py',str(idx),'--jobs',str(jobs),wd=dest)
    run('judge.py','3','--jobs',str(jobs),wd=dest)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['audit','replay','generate'])
    p.add_argument('new_directory',nargs='?')
    p.add_argument('--jobs',type=int,default=8)
    p.add_argument('--parallel',type=int,default=2)
    a=p.parse_args()
    if a.mode=='audit':
        for i in (1,2,3):
            assert (R/('heldout' if i==3 else 'round'+str(i))/'ranking.json').is_file()
            run('judge.py',str(i),'--rank')
    else:
        if not a.new_directory:p.error('Choose a fresh directory')
        study(Path(a.new_directory).resolve(),a.jobs,a.parallel,a.mode=='generate')

