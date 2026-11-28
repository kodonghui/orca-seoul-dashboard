"""Exercise one scheduler slot against a disposable DB and a simulated clock."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from dashboard import collector, storage


class ScheduleTests(unittest.TestCase):
    def test_daily_prune_and_alert_evaluation_reach_database(self):
        # 19:30 UTC is the approved 04:30 KST daily prune slot.
        slot=1795807800
        self.assertEqual(slot % 86400,19*3600+30*60)
        with tempfile.TemporaryDirectory() as temp:
            dbpath=Path(temp)/'db';db=storage.initialize(dbpath)
            db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES (?,?)',(slot-15*86400,10))
            db.executemany('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES (?,?)',[(slot-i*60,90) for i in range(16)])
            db.commit();db.close()
            class OneTurn:
                def __init__(self):self.done=False
                def is_set(self):return self.done
                def wait(self,seconds):self.done=True
            fake_clock=SimpleNamespace(time=lambda:slot,monotonic=lambda:1.0)
            child=SimpleNamespace(poll=lambda:0)
            actual_run=collector.jobs.run_job;seen=[]
            def job(db,name,callback,error):
                seen.append(name)
                if name=='prune':actual_run(db,name,callback,error)
            args=['collector','--db',str(dbpath),'--config',str(Path('config/dashboard.toml').resolve())]
            with patch.object(sys,'argv',args),patch.object(collector,'time',fake_clock),patch.object(collector,'threading',SimpleNamespace(Event=OneTurn)),patch.object(collector.signal,'signal'),patch.object(collector.subprocess,'Popen',return_value=child),patch.object(collector.jobs,'run_job',side_effect=job):
                collector.main()
            db=storage.connect(dbpath)
            self.assertIn('prune',seen)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM host_sample WHERE ts=?',(slot-15*86400,)).fetchone()[0],0)
            self.assertEqual(db.execute("SELECT level FROM alert WHERE rule_id='cpu_busy_pct' AND resolved_at IS NULL").fetchone()[0],'warning')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM host_sample WHERE ts>=?',(slot-15*60,)).fetchone()[0],16)
            db.close()


if __name__=='__main__':unittest.main()
