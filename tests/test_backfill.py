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
