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

    def test_disk_warning_stays_single_for_twenty_minutes_then_escalates(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for minute in range(31):
                db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?)',(minute*60,81,19))
                if minute in (10,30):
                    db.commit();alerts.evaluate(db,minute*60)
                    self.assertEqual(tuple(db.execute("SELECT count(*),level FROM alert WHERE rule_id='disk_used_pct' AND resolved_at IS NULL").fetchone()),(1,'warning'))
            for minute in range(31,42):
                db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?)',(minute*60,91,9))
            db.commit();alerts.evaluate(db,41*60)
            self.assertEqual(tuple(db.execute("SELECT count(*),level FROM alert WHERE rule_id='disk_used_pct' AND resolved_at IS NULL").fetchone()),(1,'critical'))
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

    def test_disk_forecast_alert(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute("INSERT INTO disk_forecast VALUES (0,'ok',7,40,100,1,?)",(6*86400,)); db.commit()
            alerts.evaluate(db,60)
            row=db.execute("SELECT level,threshold FROM alert WHERE rule_id='disk_forecast'").fetchone()
            self.assertEqual(tuple(row),('critical',7))
            db.close()

    def test_oom_does_not_clear_across_missing_samples(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute("INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES('oom_kill','critical',0,1,1,1)")
            db.execute('INSERT INTO host_sample(ts,oom_kill_total) VALUES(?,?)',(1800,1));db.commit()
            alerts.evaluate(db,1800)
            self.assertIsNone(db.execute('SELECT resolved_at FROM alert').fetchone()[0])
            for m in range(1,30):db.execute('INSERT INTO host_sample(ts,oom_kill_total) VALUES(?,?)',(m*60,1))
            db.execute('INSERT INTO host_sample(ts,oom_kill_total) VALUES(0,1)');db.commit()
            alerts.evaluate(db,1800)
            self.assertEqual(db.execute('SELECT resolved_at FROM alert').fetchone()[0],1800)
            db.close()

    def test_invalid_rule_is_skipped_and_psi_hysteresis(self):
        from dashboard import settings
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db');config=settings.load(settings.DEFAULT)
            config['rules']['disk_used_pct']['warning']='bad'
            rules,invalid=settings.rules(config);self.assertIn('disk_used_pct',invalid)
            for m in range(6):
                db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes,psi_mem_some_avg60,psi_mem_full_avg60) VALUES(?,?,?,?,?)',(m*60,91,9,11,0))
            db.commit();alerts.evaluate(db,300,rules)
            self.assertIsNone(db.execute("SELECT * FROM alert WHERE rule_id='disk_used_pct'").fetchone())
            self.assertEqual(db.execute("SELECT level FROM alert WHERE rule_id='psi_memory'").fetchone()[0],'warning')
            for m in range(6,17):db.execute('INSERT INTO host_sample(ts,psi_mem_some_avg60,psi_mem_full_avg60) VALUES(?,?,?)',(m*60,7,0))
            db.commit();alerts.evaluate(db,960,rules)
            self.assertEqual(db.execute("SELECT resolved_at FROM alert WHERE rule_id='psi_memory'").fetchone()[0],960);db.close()

    def test_oom_counter_reset_does_not_open_alert(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute('INSERT INTO host_sample(ts,oom_kill_total) VALUES(?,?)',(0,10));db.execute('INSERT INTO host_sample(ts,oom_kill_total) VALUES(?,?)',(60,1));db.commit()
            alerts.evaluate(db,60);self.assertIsNone(db.execute("SELECT * FROM alert WHERE rule_id='oom_kill'").fetchone());db.close()

    def test_cpu_average_and_duplicate_warning(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for m in range(16):db.execute('INSERT INTO host_sample(ts,cpu_busy_pct) VALUES(?,?)',(m*60,100 if m%2==0 else 80))
            db.commit();alerts.evaluate(db,900);alerts.evaluate(db,900)
            row=db.execute("SELECT count(*),level FROM alert WHERE rule_id='cpu_busy_pct'").fetchone()
            self.assertEqual(tuple(row),(1,'warning'));db.close()

    def test_oom_increment_reports_count(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db');db.execute('INSERT INTO host_sample(ts,oom_kill_total) VALUES(0,0)');db.execute('INSERT INTO host_sample(ts,oom_kill_total) VALUES(60,1)');db.commit()
            alerts.evaluate(db,60);row=db.execute("SELECT level,detail FROM alert WHERE rule_id='oom_kill'").fetchone()
            self.assertEqual(tuple(row),('critical','강제 종료 1회'));db.close()

    def test_disk_76_does_not_clear_warning(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute("INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES ('disk_used_pct','warning',0,80,81,81)")
            for m in range(11):db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_avail_bytes) VALUES(?,?,?)',(m*60,76,24))
            db.commit();alerts.evaluate(db,600)
            self.assertIsNone(db.execute('SELECT resolved_at FROM alert').fetchone()[0]);db.close()

    def test_memory_pressure_critical_values_use_full_series_until_clear(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for minute in range(6):
                db.execute('INSERT INTO host_sample(ts,psi_mem_some_avg60,psi_mem_full_avg60) VALUES(?,?,?)',(minute*60,11,0))
            db.commit();alerts.evaluate(db,300)
            for minute in range(6,12):
                db.execute('INSERT INTO host_sample(ts,psi_mem_some_avg60,psi_mem_full_avg60) VALUES(?,?,?)',(minute*60,11,6))
            db.commit();alerts.evaluate(db,660)
            alert=db.execute("SELECT level,last_value,peak_value FROM alert WHERE rule_id='psi_memory' AND resolved_at IS NULL").fetchone()
            self.assertEqual(tuple(alert),('critical',6,6))
            for minute in range(12,18):
                db.execute('INSERT INTO host_sample(ts,psi_mem_some_avg60,psi_mem_full_avg60) VALUES(?,?,?)',(minute*60,11,1))
            db.commit();alerts.evaluate(db,1020)
            alert=db.execute("SELECT level,last_value,peak_value FROM alert WHERE rule_id='psi_memory' AND resolved_at IS NULL").fetchone()
            self.assertEqual(tuple(alert),('critical',1,6));db.close()

    def test_cpu_pressure_critical_uses_avg60_while_level_remains_critical(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            for minute in range(6):
                db.execute('INSERT INTO host_sample(ts,psi_cpu_some_avg300,psi_cpu_some_avg60) VALUES(?,?,?)',(minute*60,30,0))
            db.commit();alerts.evaluate(db,300)
            for minute in range(6,12):
                db.execute('INSERT INTO host_sample(ts,psi_cpu_some_avg300,psi_cpu_some_avg60) VALUES(?,?,?)',(minute*60,30,60))
            db.commit();alerts.evaluate(db,660)
            for minute in range(12,18):
                db.execute('INSERT INTO host_sample(ts,psi_cpu_some_avg300,psi_cpu_some_avg60) VALUES(?,?,?)',(minute*60,30,1))
            db.commit();alerts.evaluate(db,1020)
            alert=db.execute("SELECT level,last_value,peak_value FROM alert WHERE rule_id='psi_cpu' AND resolved_at IS NULL").fetchone()
            self.assertEqual(tuple(alert),('critical',1,60));db.close()
