import unittest
from dashboard.forecast import forecast

class ForecastTests(unittest.TestCase):
    def test_growth_and_boundaries(self):
        now=7*86400
        points=[(i*86400,(12+i)*10**9) for i in range(8)]
        result=forecast(points,now,19*10**9,90*10**9)
        self.assertEqual(result['status'],'ok')
        self.assertAlmostEqual((result['eta_90_at']-now)/86400,62)
        self.assertEqual(forecast(points[-3:],now,19,90)['status'],'insufficient_history')
        self.assertEqual(forecast([(0,10),(3*86400-1,13)],3*86400,13,100)['status'],'insufficient_history')
        self.assertEqual(forecast([(0,10),(3*86400,13)],3*86400,13,100)['status'],'ok')
        self.assertEqual(forecast([(t,20) for t,_ in points],now,19,90)['status'],'not_growing')
        self.assertEqual(forecast([],now,81,90)['status'],'already_over')

    def test_df_reserved_space_used_for_threshold(self):
        import tempfile
        from pathlib import Path
        from dashboard.storage import initialize
        from dashboard.forecast import record
        with tempfile.TemporaryDirectory() as d:
            db=initialize(Path(d)/'db')
            db.execute('INSERT INTO host_sample(ts,disk_total_bytes,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?,?)',(60,100,81,9));db.commit()
            record(db,60)
            self.assertEqual(db.execute('SELECT status FROM disk_forecast').fetchone()[0],'already_over');db.close()
