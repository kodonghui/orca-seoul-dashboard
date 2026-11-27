"""Wait for a natural minute tick with synthetic prior data in a disposable DB."""
import argparse
import json
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from dashboard import storage


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    def stop(signum,frame):raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM,stop)
    with tempfile.TemporaryDirectory(prefix='seoul-alert-schedule-') as temp:
        dbpath=Path(temp)/'db';db=storage.initialize(dbpath)
        slot=int(time.time()//60)*60
        db.executemany('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES(?,100)',[(slot-i*60,) for i in range(1,16)])
        db.commit();db.close()
        sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
        app=subprocess.Popen([sys.executable,'-B','-m','dashboard','--bind','127.0.0.1','--port',str(port),'--host',f'127.0.0.1:{port}','--db',str(dbpath)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                db=storage.connect(dbpath)
                row=db.execute('SELECT cpu_busy_pct FROM host_sample WHERE ts=?',(slot,)).fetchone()
                if row is not None:
                    db.execute('UPDATE host_sample SET cpu_busy_pct=100 WHERE ts=?',(slot,));db.commit();db.close();break
                db.close();time.sleep(.1)
            else:raise RuntimeError('initial collector sample not found')
            deadline=time.monotonic()+95
            while time.monotonic()<deadline:
                if app.poll() is not None:raise RuntimeError('test server stopped')
                db=storage.connect(dbpath)
                row=db.execute("SELECT level,opened_at FROM alert WHERE rule_id='cpu_busy_pct' AND resolved_at IS NULL").fetchone()
                sample=db.execute('SELECT cpu_busy_pct FROM host_sample WHERE ts=?',(slot+60,)).fetchone()
                db.close()
                if row and sample and sample[0] is not None:
                    result={'status':'pass','scheduledSlot':slot+60,'alertOpenedAt':row['opened_at'],'level':row['level'],'currentCpuPct':round(sample[0],3),'fixture':'15 prior synthetic CPU samples and initial sample in temporary DB; next minute tick and CPU sample are natural'}
                    if row['opened_at']!=slot+60:raise RuntimeError('alert did not open on the natural next slot')
                    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result));return
                time.sleep(.25)
            raise RuntimeError('natural alert evaluation was not observed')
        finally:
            app.send_signal(signal.SIGTERM)
            try:app.wait(timeout=12)
            except subprocess.TimeoutExpired:app.kill();app.wait()


if __name__=='__main__':main()
