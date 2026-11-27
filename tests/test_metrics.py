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

    def test_seven_day_series_has_gap_and_expected_bound(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db');now=7*86400
            for minute in range(20):
                if minute != 5:
                    db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES (?,?)',(now-1200+minute*60,50))
            db.commit();result=metrics.series(db,'7d','cpu',now)
            self.assertLessEqual(result['points'],1008)
            self.assertIn(None,result['series'][0]['v']);db.close()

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

    def test_network_counter_series_and_10min_gap(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for i in range(10):
                db.execute("INSERT INTO net_sample VALUES (?,'eth0',100,200,10,20)",(600+i*60,))
                db.execute("INSERT INTO net_sample VALUES (?,'eth0',200,300,30,40)",(1800+i*60,))
            db.commit()
            result=metrics.series(db,'7d','network',2340)
            self.assertEqual(result['series'][0]['v'][-3:],[10,None,30])
            self.assertLessEqual(result['points'],1008);db.close()

    def test_bucket_ranking_and_unknown_bucket(self):
        from dashboard import usage_api
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,label) VALUES(1,'system','시스템')")
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,label) VALUES(2,'collector','수집기')")
            db.execute('INSERT INTO usage_sample VALUES(?,?,?,?,?)',(60,1,10,100,1));db.execute('INSERT INTO usage_sample VALUES(?,?,?,?,?)',(120,1,30,300,1))
            db.execute('INSERT INTO usage_sample VALUES(?,?,?,?,?)',(120,2,30,50,1));db.commit()
            result=usage_api.ranking(db,'1h','memory',120)
            self.assertEqual(result['items'][0]['label'],'시스템');self.assertEqual(result['items'][0]['cpuPctAvg'],20)
            self.assertEqual(result['items'][0]['rssBytesAvg'],200);self.assertEqual(result['items'][0]['rssBytesMax'],300)
            self.assertTrue(result['rssNote']);self.assertIsNone(usage_api.detail(db,99,'1h',120));db.close()

    def test_partial_ten_minute_bucket_remains_gap(self):
        from dashboard import usage_api
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,label) VALUES(1,'system','시스템')")
            for m in range(5):
                db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES(?,?)',(600+m*60,20))
                db.execute('INSERT INTO usage_sample VALUES(?,?,?,?,?)',(600+m*60,1,10,100,1))
            db.commit()
            self.assertIsNone(metrics.series(db,'7d','cpu',1140)['series'][0]['v'][-1])
            self.assertIsNone(usage_api.detail(db,1,'7d',1140)['series'][0]['v'][-1])
            db.execute("INSERT INTO host_sample(ts,source,cpu_busy_pct) VALUES(1200,'sysstat',30)");db.commit()
            self.assertEqual(metrics.series(db,'7d','cpu',1200)['series'][0]['v'][-1],30);db.close()

    def test_missing_metric_inside_full_bucket_remains_gap(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for m in range(10):
                db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES(?,?)',(600+m*60,None if m==3 else 20))
                db.execute("INSERT INTO net_sample VALUES (?,'eth0',100,200,?,20)",(600+m*60,None if m==4 else 10))
            db.commit()
            self.assertIsNone(metrics.series(db,'7d','cpu',1140)['series'][0]['v'][-1])
            self.assertIsNone(metrics.series(db,'7d','network',1140)['series'][0]['v'][-1]);db.close()

    def test_bot_with_highest_cpu_comes_first(self):
        from dashboard import usage_api
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db');now=3600
            db.execute("INSERT INTO bot(bot_id,slug,name,home_path,first_seen_at,last_seen_at) VALUES ('b','sil','실장님','/bot',1,1)")
            db.execute("INSERT INTO workspace(workspace_id,kind,bot_id,path,display_name,first_seen_at,last_seen_at) VALUES ('w','folder','b','/bot','실장님',1,1)")
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,workspace_id,label) VALUES (1,'workspace','w','실장님')")
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,label) VALUES (2,'system','시스템')")
            for ident,cpu in [(1,40),(2,10)]:
                db.execute('INSERT INTO usage_sample VALUES(?,?,?,?,?)',(now,ident,cpu,100,1))
            db.commit();items=usage_api.ranking(db,'1h','cpu',now)['items']
            self.assertEqual((items[0]['label'],items[0]['cpuPctAvg']),('실장님',40));db.close()

    def test_five_missing_minutes_are_absent_and_remain_graph_gaps(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES (3600,20)')
            db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES (3960,30)');db.commit()
            self.assertEqual(db.execute('SELECT count(*) FROM host_sample WHERE ts>3600 AND ts<3960').fetchone()[0],0)
            result=metrics.series(db,'1h','cpu',3960)
            self.assertEqual(result['series'][0]['v'][-7:],[20,None,None,None,None,None,30]);db.close()
