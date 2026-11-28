import tempfile
import unittest
from pathlib import Path
from dashboard import host, storage

class HostTests(unittest.TestCase):
    def test_counter_deltas_and_reset(self):
        self.assertEqual(host.cpu_percent([0]*8, [10,0,10,60,10,0,0,10])['cpu_busy_pct'], 30)
        self.assertEqual(host.cpu_percent([1]*8, [0]*8), {})
        self.assertEqual(host.cpu_percent(None, [1]*8), {})

    def test_initialization_and_missing_metrics(self):
        with tempfile.TemporaryDirectory() as temp:
            db = storage.initialize(Path(temp)/'state'/'db')
            db.close()
            db = storage.initialize(Path(temp)/'state'/'db')
            self.assertEqual(db.execute('SELECT count(*) FROM schema_version').fetchone()[0], 3)
            values, cpu = host.sample(Path(temp)/'missing', Path(temp)/'missing')
            host.record(db, 60, values, cpu, None, {}, {})
            self.assertIsNone(db.execute('SELECT mem_total_bytes FROM host_sample').fetchone()[0])
            self.assertEqual(db.execute('PRAGMA journal_mode').fetchone()[0], 'wal')
            db.close()

    def test_network_reset_and_rates(self):
        with tempfile.TemporaryDirectory() as temp:
            db = storage.initialize(Path(temp)/'db')
            parsed = host.networks('eth0: 100 0 0 0 0 0 0 0 300 0\ntailscale0: 5 0 0 0 0 0 0 0 9')
            host.record(db, 120, {}, None, None, parsed, {'eth0': (60, 40, 400)})
            row = db.execute("SELECT rx_bps,tx_bps FROM net_sample WHERE iface='eth0'").fetchone()
            self.assertEqual(tuple(row), (1, None))
            db.close()

class CollectorTests(unittest.TestCase):
    def test_unreadable_proc_becomes_graph_gap(self):
        from dashboard.collector import Collector
        from dashboard import metrics
        with tempfile.TemporaryDirectory() as temp:
            db=storage.initialize(Path(temp)/'db');slot=60*30000
            collector=Collector(db,proc=Path(temp)/'missing-proc',disk=Path(temp)/'missing-disk')
            collector.collect(slot)
            graph=metrics.series(db,'1h','cpu',slot)
            self.assertIsNone(graph['series'][0]['v'][-1])
            self.assertIsNone(db.execute('SELECT cpu_busy_pct FROM host_sample WHERE ts=?',(slot,)).fetchone()[0])
            db.close()

    def test_collector_real_proc_with_temporary_database(self):
        from dashboard.collector import Collector
        with tempfile.TemporaryDirectory() as temp:
            db = storage.initialize(Path(temp)/'db')
            collector = Collector(db)
            collector.collect(60)
            row = db.execute('SELECT ts, mem_total_bytes FROM host_sample').fetchone()
            self.assertEqual(row['ts'], 60)
            self.assertGreater(row['mem_total_bytes'], 0)
            db.close()
