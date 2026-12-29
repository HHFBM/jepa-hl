"""Local, single-trial MuJoCo viewer for registered frozen submissions only."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
import json,webbrowser,secrets,sys,time,os,argparse,traceback
root=Path(__file__).resolve().parent
os.chdir(root)
from compare import pair
class Request(BaseHTTPRequestHandler):
    def send_body(self,code,body,mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path in ('/','/index.html'):
            self.server.last=time.monotonic()
            page = root/'index.html'
            if not page.is_file(): page = root/'JEPA-Lab.html'
            self.send_body(200,page.read_bytes(),'text/html')
        elif self.path=='/mode':self.send_body(200,b'{"engine":"MuJoCo"}')
        else:self.send_body(404,b'{}')
    def do_POST(self):
        if (self.path!='/compare' or self.headers.get('Origin')!=self.server.url
            or self.headers.get('Content-Type')!='application/json'):
            return self.send_body(403,b'{}')
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<1 or n>256:raise ValueError()
            spec=json.loads(self.rfile.read(n))
            task=spec['task'];left=spec['left'];right=spec['right']
            choices=['seed','first','final',*'WXYZRSTU']
            if task not in ['jepa','push','pen','cube','airpods'] or left not in choices or right not in choices or left==right:raise ValueError()
        except (KeyError,TypeError,ValueError):
            return self.send_body(400,b'{}')
        self.server.last=time.monotonic()
        try:
            trial_seed=2**62+secrets.randbits(55)
            result=pair(task,trial_seed,left,right)
            body=json.dumps(result,separators=(',',':'),allow_nan=False).encode('utf8')
            self.send_body(200,body)
        except (ConnectionError,OSError) as e:print(str(e),flush=True)
        except Exception:
            traceback.print_exc()
            self.send_body(500,b'{"error":"Simulation failed. Check console."}')
        self.server.last=time.monotonic()
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--no-open',action='store_true')
    p.add_argument('--port',type=int,default=0)
    p.add_argument('--idle',type=int,default=3600)
    a=p.parse_args()
    with HTTPServer(('127.0.0.1',a.port),Request) as srv:
        srv.last=time.monotonic()
        srv.url='http://127.0.0.1:'+str(srv.server_port)
        print(srv.url,flush=True)
        srv.timeout=5
        if not a.no_open:webbrowser.open(srv.url)
        while time.monotonic()-srv.last<a.idle:srv.handle_request()
if __name__=='__main__':main()
