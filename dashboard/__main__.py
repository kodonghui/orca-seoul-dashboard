"""Start the HTTP server and the collector as one supervised service."""
import argparse
import signal
import subprocess
import sys
import threading
from pathlib import Path
from .server import make_server
from . import settings


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--db',type=Path,default=Path.home()/'.local/state/seoul-dashboard/dashboard.db')
    parser.add_argument('--bind',default='100.106.175.110')
    parser.add_argument('--port',type=int,default=8790)
    parser.add_argument('--host',action='append')
    parser.add_argument('--config',type=Path)
    args=parser.parse_args()
    # Bind before starting the collector; never fall back to an unrestricted address.
    config=settings.load(args.config)
    hosts,cap=settings.server_settings(config)
    kwargs={'hosts':args.host or hosts, 'preview_max':cap, 'clients':settings.allowed_clients(config)}
    with make_server(args.db,args.bind,args.port,**kwargs) as server:
        worker_args=[sys.executable,'-s','-B','-m','dashboard.collector','--db',str(args.db)]
        if args.config: worker_args.extend(['--config',str(args.config)])
        worker=subprocess.Popen(worker_args)
        stopped=threading.Event()
        def supervise():
            worker.wait()
            if not stopped.is_set(): server.shutdown()
        threading.Thread(target=supervise,daemon=True).start()
        def stop(signum,frame):
            stopped.set()
            threading.Thread(target=server.shutdown,daemon=True).start()
        signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
        try: server.serve_forever()
        finally:
            stopped.set()
            if worker.poll() is None:
                worker.terminate()
                try: worker.wait(timeout=10)
                except subprocess.TimeoutExpired: worker.kill(); worker.wait()
        if worker.returncode and worker.returncode != -signal.SIGTERM:
            raise SystemExit(worker.returncode)

if __name__=='__main__': main()
