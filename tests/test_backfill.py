import unittest
from datetime import datetime,timezone
from dashboard.backfill import parse

class BackfillTests(unittest.TestCase):
    def test_cpu_memory_sections_and_cutoff(self):
        text='''# hostname;interval;timestamp;CPU;%user;%nice;%system;%iowait;%steal;%idle
host;600;2026-11-27 00:10:03 UTC;-1;1;2;3;4;5;85
# hostname;interval;timestamp;kbmemfree;kbavail;kbmemused
host;600;2026-11-27 00:10:03 UTC;100;200;300
bad;row
'''
        ts=int(datetime(2026,11,27,0,10,tzinfo=timezone.utc).timestamp())
        value=parse(text,ts,ts)[ts]
        self.assertEqual(value['cpu_busy_pct'],11)
        self.assertEqual(value['mem_available_bytes'],204800)
        self.assertEqual(parse(text,ts+1,ts+60),{})

    def test_import_once_and_skip_missing_utility(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from dashboard.storage import initialize
        from dashboard.backfill import backfill
        ts=int(datetime(2026,11,27,0,10,tzinfo=timezone.utc).timestamp())
        data='# hostname;interval;timestamp;CPU;%user;%nice;%system;%iowait;%steal;%idle\nh;600;2026-11-27 00:10:03 UTC;-1;1;2;3;4;5;85\n'
        with tempfile.TemporaryDirectory() as d:
            db=initialize(Path(d)/'db')
            def missing(*args,**kwargs):raise FileNotFoundError()
            self.assertEqual(backfill(db,ts,['missing'],missing),0)
            self.assertEqual(db.execute('SELECT count(*) FROM host_sample').fetchone()[0],0)
            self.assertEqual(backfill(db,ts,['one'],lambda *a,**k:SimpleNamespace(stdout=data)),1)
            self.assertEqual(db.execute('SELECT source FROM host_sample').fetchone()[0],'sysstat')
            self.assertEqual(backfill(db,ts,['one'],lambda *a,**k:SimpleNamespace(stdout=data)),0)
            db.close()
