"""Selected acceptance conditions from the approved functional specification."""
import tempfile
import unittest
from pathlib import Path
from dashboard import alerts,catalog,server,storage

class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.db=storage.initialize(Path(self.temp.name)/'db')
    def tearDown(self):self.db.close();self.temp.cleanup()
    def test_summary_alert_levels_and_stale(self):
        self.db.execute('INSERT INTO host_sample(ts) VALUES(1000)')
        for i,level in enumerate(('critical','warning','warning','warning')):
            self.db.execute('INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES(?,?,?,?,?,?)',(f'rule{i}',level,900+i,10,11,11))
        self.db.commit();value=server.summary(self.db,1000)
        self.assertEqual(value['status'],'critical');self.assertEqual(len(value['reasons']),3);self.assertEqual(value['moreReasons'],1)
        stale=server.summary(self.db,1240);self.assertEqual(stale['status'],'unknown');self.assertEqual(stale['staleMinutes'],4)
    def test_cards_keep_unreadable_metric_null(self):
        self.db.execute('INSERT INTO host_sample(ts,cpu_busy_pct,mem_total_bytes,mem_available_bytes,disk_total_bytes,disk_used_bytes,disk_avail_bytes,load1,load5,load15,psi_cpu_some_avg60) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(1000,None,100,20,100,37,63,1,2,3,4))
        self.db.commit();cards=server.summary(self.db,1000)['cards']
        self.assertIsNone(cards['cpu']['busyPct']);self.assertEqual(cards['memory']['availablePct'],20);self.assertEqual(cards['disk']['usedPct'],37);self.assertEqual(cards['load']['load15'],3);self.assertEqual(cards['pressure']['cpuSomeAvg60'],4)
        self.assertTrue(all(x['measuredAt'] for x in cards.values()))
    def test_memory_warning_clear_requires_below_hysteresis(self):
        for m in range(6):self.db.execute('INSERT INTO host_sample(ts,mem_total_bytes,mem_available_bytes) VALUES(?,?,?)',(m*60,100,14))
        self.db.commit();alerts.evaluate(self.db,300)
        self.assertEqual(self.db.execute("SELECT level FROM alert WHERE rule_id='mem_available_pct'").fetchone()[0],'warning')
        for m in range(6,17):self.db.execute('INSERT INTO host_sample(ts,mem_total_bytes,mem_available_bytes) VALUES(?,?,?)',(m*60,100,19))
        self.db.commit();alerts.evaluate(self.db,960)
        self.assertIsNone(self.db.execute("SELECT resolved_at FROM alert WHERE rule_id='mem_available_pct'").fetchone()[0])
        for m in range(17,28):self.db.execute('INSERT INTO host_sample(ts,mem_total_bytes,mem_available_bytes) VALUES(?,?,?)',(m*60,100,21))
        self.db.commit();alerts.evaluate(self.db,1620)
        self.assertEqual(self.db.execute("SELECT resolved_at FROM alert WHERE rule_id='mem_available_pct'").fetchone()[0],1620)
    def test_invalid_mapping_reported_without_losing_catalog(self):
        repos=[dict(id='r',path='/r',displayName='repo',kind='git')]
        warning=catalog.refresh(self.db,100,repos,[],[],{},mapping={'missing':'repo'})
        self.assertEqual(warning,'mapping_unknown');self.assertEqual(self.db.execute('SELECT count(*) FROM project').fetchone()[0],1)

    def test_failed_service_does_not_change_summary_status(self):
        self.db.execute('INSERT INTO host_sample(ts) VALUES(1000)');self.db.commit()
        before=server.summary(self.db,1000)['status']
        self.db.execute("INSERT INTO failed_unit(scope,unit,failed_since) VALUES ('system','example-failed.service',900)");self.db.commit()
        self.assertEqual(server.summary(self.db,1000)['status'],before)
