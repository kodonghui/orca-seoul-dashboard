import unittest
from dashboard.usage import aggregate, owner


def p(pid, parent, cwd, name='app', ticks=0, start=1, rss=10):
    return dict(pid=pid, ppid=parent, cwd=cwd, name=name, ticks=ticks, start=start, rss=rss)

class UsageTests(unittest.TestCase):
    def test_longest_path_parent_and_orca(self):
        processes = {1:p(1,0,'/','orcad'), 2:p(2,1,'/workspace/a/sub'), 3:p(3,2,'/'), 4:p(4,1,'/')}
        paths = [('/workspace/a', 1), ('/workspace/a/sub', 2)]
        self.assertEqual(owner(2, processes, list(reversed(paths)), 99), 2)
        self.assertEqual(owner(3, processes, list(reversed(paths)), 99), 2)
        self.assertEqual(owner(4, processes, paths, 99), 'orca_common')
        self.assertEqual(owner(2, processes, paths, 2), 'collector')

    def test_cpu_pid_reuse_and_rss(self):
        now = {1:p(1,0,'/w',ticks=160), 2:p(2,0,'/w',ticks=500,start=2)}
        old = {1:p(1,0,'/w',ticks=100), 2:p(2,0,'/w',ticks=100,start=1)}
        result = aggregate(now, old, [('/w', 7)], 60, 99, 100)
        self.assertEqual(result[7], {'cpu_pct': 1.0, 'rss_bytes': 20, 'process_count': 2})
