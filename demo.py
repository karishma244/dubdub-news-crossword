"""Local, loopback-only walkthrough UI. Run: python demo.py --open"""
from __future__ import annotations
import argparse
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import secrets
import subprocess
import sys
import threading
from urllib.parse import urlparse,parse_qs
import webbrowser

ROOT=Path(__file__).resolve().parent
TOKEN=secrets.token_urlsafe(32)
LOCK=threading.Lock()
JOB={'running':False,'kind':None,'log':'','exit_code':None}
EVENT_PATH=ROOT/'.cache/demo-output/events.jsonl'

def read_json(path): return json.loads(path.read_text(encoding='utf-8'))

def demo_data():
    base=ROOT/'submission'
    return {'puzzles':[read_json(base/f'final-{i}.json') for i in range(1,4)],
            'training':read_json(base/'improvement_log.json'),
            'evaluation':read_json(base/'evaluation.json')}

def launch_job(kind):
    commands={
        'test':[sys.executable,'-m','unittest','discover','-s','tests','-v'],
        'run':[sys.executable,'-u','-m','news_crossword','run','--out','.cache/demo-output',
               '--submission-date',demo_data()['evaluation']['submission_date'],'--events',str(EVENT_PATH)],
    }
    if kind not in commands: raise ValueError('Unknown action')
    with LOCK:
        if JOB['running']: return False
        if kind=='run':
            EVENT_PATH.parent.mkdir(parents=True,exist_ok=True); EVENT_PATH.write_text('',encoding='utf-8')
        JOB.update(running=True,kind=kind,log='Starting '+kind+'...\n',exit_code=None)
    def worker():
        try:
            with subprocess.Popen(commands[kind],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                  text=True,encoding='utf-8',errors='replace') as process:
                for line in process.stdout:
                    with LOCK: JOB['log']+=line
                result=process.wait()
        except Exception as exc:
            with LOCK: JOB['log']+='\n'+str(exc)
            result=1
        with LOCK: JOB.update(running=False,exit_code=result)
    threading.Thread(target=worker,daemon=True).start()
    return True

class Handler(BaseHTTPRequestHandler):
    server_version='NewsCrosswordDemo/1.0'
    def send(self,data,status=200,kind='application/json; charset=utf-8'):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def valid_host(self):
        return self.headers.get('Host') in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
    def do_GET(self):
        if not self.valid_host(): return self.send({'error':'Local host required'},403)
        path=urlparse(self.path).path
        if path=='/api/data': return self.send(demo_data())
        if path=='/api/status':
            with LOCK: status=dict(JOB)
            return self.send(status)
        if path=='/api/events':
            try: after=max(0,int(parse_qs(urlparse(self.path).query).get('after',['0'])[0]))
            except (ValueError,TypeError): return self.send({'error':'Invalid event cursor'},400)
            rows=[]
            if EVENT_PATH.exists():
                for line in EVENT_PATH.read_text(encoding='utf-8').splitlines():
                    try: row=json.loads(line)
                    except ValueError: continue
                    if row.get('sequence',0)>after: rows.append(row)
            return self.send({'events':rows})
        files={'/':('index.html','text/html; charset=utf-8'),'/demo.js':('demo.js','text/javascript; charset=utf-8'),
               '/demo.css':('demo.css','text/css; charset=utf-8'),'/live.js':('live.js','text/javascript; charset=utf-8'),
               '/live.css':('live.css','text/css; charset=utf-8')}
        if path not in files: return self.send({'error':'Not found'},404)
        name,kind=files[path]; data=(ROOT/'demo'/name).read_bytes()
        if path=='/': data=data.replace(b'__DEMO_TOKEN__',TOKEN.encode())
        self.send(data,kind=kind)
    def do_POST(self):
        if not self.valid_host() or self.headers.get('X-Demo-Token')!=TOKEN:
            return self.send({'error':'Use the local demo page'},403)
        origin=self.headers.get('Origin')
        if origin and origin not in {f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}:
            return self.send({'error':'Cross-origin request rejected'},403)
        route=urlparse(self.path).path
        if route not in {'/api/test','/api/run'}: return self.send({'error':'Not found'},404)
        if route=='/api/run':
            required=[ROOT/'.cache/news'/f'{d}.json' for d in demo_data()['evaluation']['training_dates']+demo_data()['evaluation']['final_dates']]
            if not all(p.exists() for p in required):
                return self.send({'error':'News cache missing. Run python -m news_crossword collect in the project folder first.'},409)
        started=launch_job(route.rsplit('/',1)[1])
        self.send({'started':started},202 if started else 409)

def main():
    p=argparse.ArgumentParser(description='Open the local crossword walkthrough')
    p.add_argument('--port',type=int,default=8765); p.add_argument('--open',action='store_true')
    args=p.parse_args(); server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    url=f'http://127.0.0.1:{server.server_port}'
    print('News Crossword demo: '+url,flush=True)
    print('Ctrl+C stops the local server. The full run writes only to .cache/demo-output.',flush=True)
    if args.open: threading.Timer(0.5,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__=='__main__': main()
