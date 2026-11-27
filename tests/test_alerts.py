import tempfile
import unittest
from pathlib import Path
from dashboard import storage,alerts

class AlertsTests(unittest.TestCase):
    def test_dwell_gap_escalate_and_clear(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for minute in range(11):
                if minute != 5:
                    db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?)',(minute*60,81,19))
            db.commit(); alerts.evaluate(db,600)
            self.assertEqual(db.execute('SELECT count(*) FROM alert').fetchone()[0],0)
            db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?)',(300,81,19)); db.commit()
            alerts.evaluate(db,600)
            self.assertEqual(db.execute('SELECT level FROM alert').fetchone()[0],'warning')
            for m in range(11,22): db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?)',(m*60,91,9))
            db.commit(); alerts.evaluate(db,1260)
            self.assertEqual(tuple(db.execute('SELECT count(*),level FROM alert').fetchone()),(1,'critical'))
            for m in range(22,33): db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?)',(m*60,74,26))
            db.commit(); alerts.evaluate(db,1920)
            self.assertEqual(db.execute('SELECT resolved_at FROM alert').fetchone()[0],1920)
            db.close()

    def test_psi_gap_and_oom(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for m in range(6):
                db.execute('INSERT INTO host_sample(ts,psi_mem_some_avg60,psi_mem_full_avg60,oom_kill_total) VALUES (?,?,?,?)',(m*60,11,0,1 if m==5 else 0))
            db.commit(); alerts.evaluate(db,300)
            rows={x['rule_id']:x['level'] for x in db.execute('SELECT * FROM alert')}
            self.assertEqual(rows['psi_memory'],'warning'); self.assertEqual(rows['oom_kill'],'critical')
            db.close()
