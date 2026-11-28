"""Observe two real five-minute catalogue slots using a disposable CLI fixture."""
import hashlib
import json
import os
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from dashboard import storage


def main():
    def terminate(signum, frame): raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, terminate)
    with tempfile.TemporaryDirectory(prefix='seoul-catalog-schedule-') as temp:
        root=Path(temp); db_path=root/'dashboard.db'; state=root/'present'; state.write_text('yes')
        fixture_path=str(Path.cwd())
        cli=root/'orca'
        cli.write_text('''#!/usr/bin/python3
import json,sys
from pathlib import Path
kind=sys.argv[1]
rows={'repo':[{'id':'tc-repo','path':%r,'displayName':'tc-repo','kind':'git'}], 'worktree':[{'id':'tc-work','repoId':'tc-repo','path':%r,'displayName':'tc-work','hostId':'local','isBare':False}] if Path(%r).read_text()=='yes' else [], 'bot':[]}
print(json.dumps({'ok':True,'result':{kind+'s':rows[kind]}}))
''' % (fixture_path,fixture_path,str(state)))
        cli.chmod(0o700)
        env=os.environ.copy();env['PATH']=str(root)+os.pathsep+env.get('PATH','/usr/bin:/bin')
        process=subprocess.Popen([sys.executable,'-B','-m','dashboard.collector','--db',str(db_path)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        start=time.monotonic(); deadline=start+650
        try:
            first=None;bucket=None;inserted=False
            while time.monotonic()<deadline:
                if process.poll() is not None: raise RuntimeError('collector stopped')
                if db_path.exists():
                    try:
                        db=storage.connect(db_path)
                        try:
                            job=db.execute("SELECT last_ok_at FROM collector_job WHERE job='catalog'").fetchone()
                            active=db.execute("SELECT workspace_id,removed_at FROM workspace WHERE display_name='tc-work'").fetchone()
                            if first is None and job and job[0] and active and active[1] is None:
                                first=job[0];bucket=db.execute('SELECT bucket_id FROM usage_bucket WHERE workspace_id=?',(active[0],)).fetchone()[0]
                                db.execute('INSERT OR REPLACE INTO usage_sample VALUES (?,?,?,?,?)',(1,bucket,40,100,1));db.commit();state.write_text('no');inserted=True
                            elif first is not None and job and job[0] and job[0]>first and active and active[1] is not None:
                                sample=db.execute('SELECT cpu_pct FROM usage_sample WHERE ts=1 AND bucket_id=?',(bucket,)).fetchone()
                                if not sample or sample[0]!=40:raise RuntimeError('historic sample lost')
                                result={'status':'pass','firstCatalogAt':first,'secondCatalogAt':job[0],'elapsedSeconds':round(time.monotonic()-start,2),'historicSampleRetained':True}
                                print(json.dumps(result));return
                        finally: db.close()
                    except (sqlite3.OperationalError,FileNotFoundError):
                        pass
                time.sleep(2)
            raise TimeoutError('two scheduled catalogue runs not observed')
        finally:
            if process.poll() is None:process.send_signal(signal.SIGTERM)
            try:process.wait(timeout=12)
            except subprocess.TimeoutExpired:process.kill();process.wait()

if __name__=='__main__': main()
