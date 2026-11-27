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

    def test_90_days_preserves_all_hourly_points_and_latest(self):
        from dashboard import usage_api
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db'); now=180*86400
            start=now-90*86400+3600
            db.execute('INSERT INTO host_hourly(hour_ts,sample_count,cpu_busy_avg,cpu_busy_max) VALUES(?,?,?,?)',(start,60,12,15))
            db.execute('INSERT INTO host_hourly(hour_ts,sample_count,cpu_busy_avg,cpu_busy_max) VALUES(?,?,?,?)',(now,60,42,50))
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,label) VALUES(1,'system','시스템')")
            db.execute('INSERT INTO usage_hourly VALUES(?,?,?,?,?,?,?)',(now,1,60,4,5,6,7)); db.commit()
            series=metrics.series(db,'90d','cpu',now)
            self.assertEqual(series['points'],2160); self.assertEqual(series['series'][0]['v'][0],12);self.assertEqual(series['series'][0]['v'][-1],42)
            bucket=usage_api.detail(db,1,'90d',now)
            self.assertEqual(len(bucket['series'][0]['v']),2160);self.assertEqual(bucket['series'][0]['v'][-1],4);self.assertEqual(bucket['series'][0]['vMax'][-1],5);self.assertEqual(bucket['series'][1]['vMax'][-1],7)
            db.close()

    def test_empty_history_has_no_points(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db'); result=metrics.series(db,'1h','cpu',3600)
            self.assertEqual(result['points'],0); self.assertEqual(result['series'][0]['v'],[]);db.close()
