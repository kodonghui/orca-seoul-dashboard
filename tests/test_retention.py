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

    def test_available_memory_hourly_max_is_maximum(self):
        from dashboard.metrics import series
        with tempfile.TemporaryDirectory() as d:
            db=initialize(Path(d)/'db')
            for i,v in enumerate([10,80,30]):db.execute('INSERT INTO host_sample(ts,mem_available_bytes) VALUES(?,?)',(3600+i*60,v))
            db.commit();rollup(db,3600)
            self.assertEqual(db.execute('SELECT mem_available_min,mem_available_max FROM host_hourly').fetchone()[:],(10,80))
            chart=series(db,'90d','memory',3600)
            self.assertEqual(chart['series'][0]['vMax'][-1],80)
            db.close()

    def test_migration_preserves_existing_hourly_data(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db';old=sqlite3.connect(path)
            for name in ('0001_init.sql','0002_psi_detail.sql'):
                old.executescript((Path('db/migrations')/name).read_text())
            old.execute('INSERT INTO host_hourly(hour_ts,sample_count,mem_available_min) VALUES (?,?,?)',(3600,1,10));old.commit();old.close()
            db=initialize(path);row=db.execute('SELECT mem_available_min,mem_available_max FROM host_hourly').fetchone()
            self.assertEqual(tuple(row),(10,None));db.close()

    def test_network_and_bucket_hourly_averages_maxima_and_counts(self):
        with tempfile.TemporaryDirectory() as d:
            db=initialize(Path(d)/'db')
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,label) VALUES(1,'system','system')")
            for i,v in enumerate((10,20,30)):
                ts=3600+i*60
                db.execute('INSERT INTO usage_sample VALUES(?,?,?,?,?)',(ts,1,v,v*100,1))
                db.execute("INSERT INTO net_sample VALUES (?,'eth0',100,200,?,?)",(ts,v,v*2))
            db.commit();rollup(db,3600)
            self.assertEqual(tuple(db.execute('SELECT sample_count,cpu_pct_avg,cpu_pct_max,rss_bytes_avg,rss_bytes_max FROM usage_hourly').fetchone()),(3,20,30,2000,3000))
            self.assertEqual(tuple(db.execute('SELECT sample_count,rx_bps_avg,rx_bps_max,tx_bps_avg,tx_bps_max FROM net_hourly').fetchone()),(3,20,30,40,60));db.close()

    def test_old_hourly_and_alert_pruning_preserves_open_alert(self):
        with tempfile.TemporaryDirectory() as d:
            db=initialize(Path(d)/'db');now=100*86400
            db.execute('INSERT INTO host_hourly(hour_ts,sample_count) VALUES(?,1)',(9*86400,));db.execute('INSERT INTO host_hourly(hour_ts,sample_count) VALUES(?,1)',(11*86400,))
            db.execute("INSERT INTO alert(rule_id,level,opened_at,resolved_at,threshold,peak_value,last_value) VALUES ('old','warning',1,2,1,2,2)")
            db.execute("INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES ('open','warning',1,1,2,2)")
            db.commit();prune(db,now)
            self.assertEqual(db.execute('SELECT count(*) FROM host_hourly').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT rule_id FROM alert').fetchone()[0],'open');db.close()
