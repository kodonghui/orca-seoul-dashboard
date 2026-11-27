import tempfile
import unittest
from pathlib import Path
from dashboard.storage import initialize
from dashboard.retention import rollup, prune

class RetentionTests(unittest.TestCase):
    def test_rollup_idempotent_and_prune(self):
        with tempfile.TemporaryDirectory() as d:
            db=initialize(Path(d)/'db')
            for i in range(3):
                db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES(?,?)',(3600+i*60, i*10))
            db.commit()
            rollup(db,3600)
            db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES(?,?)',(3780,100))
            db.commit()
            rollup(db,3600)
            self.assertEqual(tuple(db.execute('SELECT sample_count,cpu_busy_avg,cpu_busy_max FROM host_hourly').fetchone()), (3,10,20))
            prune(db, 15*86400)
            self.assertEqual(db.execute('SELECT count(*) FROM host_sample').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM host_hourly').fetchone()[0], 1)
            db.close()
