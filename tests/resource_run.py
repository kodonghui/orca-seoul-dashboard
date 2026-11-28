"""Measure a disposable loopback instance; no process environment files are read."""
import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def process_tree(root):
    processes={}
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            raw=(p/'stat').read_text();f=raw[raw.rindex(')')+2:].split()
            lines=(p/'status').read_text().splitlines()
            rss=next((int(line.split()[1])*1024 for line in lines if line.startswith('VmRSS:')),0)
            processes[int(p.name)]=(int(f[1]),sum(int(f[x]) for x in (11,12,13,14)),rss)
        except (OSError,ValueError,IndexError): continue
    included={root}
    for _ in range(32):
        new={pid for pid,(parent,_,_) in processes.items() if parent in included}
        if new<=included: break
        included|=new
    return sum(processes[p][1] for p in included if p in processes),sum(processes[p][2] for p in included if p in processes)


def main():
    def terminate(signum,frame): raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM,terminate)
    parser=argparse.ArgumentParser();parser.add_argument('--seconds',type=int,default=3600);parser.add_argument('--output',required=True);args=parser.parse_args()
    if args.seconds<60: raise SystemExit('minimum 60 seconds')
    with tempfile.TemporaryDirectory(prefix='seoul-resource-') as temp:
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
        cmd=[sys.executable,'-B','-m','dashboard','--bind','127.0.0.1','--port',str(port),'--host',f'127.0.0.1:{port}','--db',str(Path(temp)/'db')]
        app=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            start=time.monotonic();first=None;last=None;rss=[];last_heartbeat=-60
            while time.monotonic()-start<args.seconds:
                if app.poll() is not None: raise RuntimeError('test server stopped')
                point=process_tree(app.pid)
                if first is None:first=point[0]
                last=point[0];rss.append(point[1])
                elapsed_now=time.monotonic()-start
                if elapsed_now-last_heartbeat>=60:
                    Path(args.output).write_text(json.dumps({'status':'running','elapsedSeconds':round(elapsed_now,2),'samples':len(rss)})+'\n');last_heartbeat=elapsed_now
                time.sleep(min(10,max(0,args.seconds-(time.monotonic()-start))))
            elapsed=time.monotonic()-start;final=process_tree(app.pid);last=final[0];rss.append(final[1])
            report={'status':'complete','elapsedSeconds':round(elapsed,2),'samples':len(rss),'cpuPctAvg':round(max(0,last-first)/os.sysconf('SC_CLK_TCK')/elapsed*100,3),'rssBytesMax':max(rss),'note':'Live server and collector tree; 10-second sampled RSS. Short-lived processes are accounted when reaped by their parent.'}
            Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
            print(json.dumps(report))
        except BaseException as exc:
            Path(args.output).write_text(json.dumps({'status':'failed','errorType':type(exc).__name__,'serverExit':app.poll()})+'\n')
            raise
        finally:
            app.send_signal(signal.SIGTERM)
            try:app.wait(timeout=12)
            except subprocess.TimeoutExpired:app.kill();app.wait()

if __name__=='__main__':main()
