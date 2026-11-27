"""REQ-062: one loopback client requests the summary every 30 seconds."""
import argparse
import json
import math
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen


def main():
    def terminate(signum,frame): raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM,terminate)
    parser=argparse.ArgumentParser();parser.add_argument('--requests',type=int,default=20);parser.add_argument('--interval',type=float,default=30);parser.add_argument('--output',required=True);args=parser.parse_args()
    if args.requests<20 or args.interval<30: raise SystemExit('Need at least 20 requests at 30-second intervals')
    with tempfile.TemporaryDirectory(prefix='seoul-latency-') as temp:
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
        app=subprocess.Popen([sys.executable,'-B','-m','dashboard','--bind','127.0.0.1','--port',str(port),'--host',f'127.0.0.1:{port}','--db',str(Path(temp)/'db')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            url=f'http://127.0.0.1:{port}/api/summary'; ready=False
            for _ in range(100):
                try:
                    with urlopen(url,timeout=2) as response: body=json.load(response)
                    if body['asOf']: ready=True;break
                except OSError: pass
                if app.poll() is not None: raise RuntimeError('server stopped')
                time.sleep(.1)
            if not ready: raise RuntimeError('sample not ready')
            times=[];start=time.monotonic()
            for i in range(args.requests):
                remaining=start+i*args.interval-time.monotonic()
                if remaining>0: time.sleep(remaining)
                tick=time.perf_counter()
                with urlopen(url,timeout=10) as response:
                    if response.status!=200:raise RuntimeError('unexpected response')
                    response.read()
                times.append((time.perf_counter()-tick)*1000)
            p95=sorted(times)[math.ceil(.95*len(times))-1]
            result={'requests':len(times),'intervalSeconds':args.interval,'p95Milliseconds':round(p95,3),'maxMilliseconds':round(max(times),3),'measurement':'loopback client elapsed time includes local HTTP overhead'}
            Path(args.output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
        finally:
            app.send_signal(signal.SIGTERM)
            try:app.wait(timeout=12)
            except subprocess.TimeoutExpired:app.kill();app.wait()

if __name__=='__main__':main()
