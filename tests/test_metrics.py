import tempfile
import unittest
from pathlib import Path
from dashboard import metrics, storage

class MetricsTests(unittest.TestCase):
    def test_missing_minute_and_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES (?,?)',(3540,20))
            db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES (?,?)',(3660,30)); db.commit()
            result=metrics.series(db,'1h','cpu',3660)
            self.assertEqual(result['series'][0]['v'][-3:],[20,None,30])
            self.assertLessEqual(metrics.series(db,'14d','cpu',3660)['points'],2016)
            db.close()
