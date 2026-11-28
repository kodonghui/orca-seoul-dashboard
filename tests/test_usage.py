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

    def test_inactive_bucket_records_zero_for_correct_average(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from dashboard import storage,usage,usage_api
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute("INSERT INTO project(repo_id,name,registered_path,first_seen_at,last_seen_at) VALUES('r','repo','/r',0,0)")
            db.execute("INSERT INTO workspace(workspace_id,kind,repo_id,path,display_name,first_seen_at,last_seen_at) VALUES('w','worktree','r','/w','w',0,0)")
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,workspace_id,label) VALUES(1,'workspace','w','w')")
            db.execute('INSERT INTO usage_sample VALUES(60,1,40,1000,1)');db.commit()
            with patch.object(usage,'read_processes',return_value={}):usage.record(db,120,{},60)
            row=db.execute('SELECT cpu_pct,rss_bytes,process_count FROM usage_sample WHERE ts=120 AND bucket_id=1').fetchone()
            self.assertEqual(tuple(row),(0,0,0))
            ranking=usage_api.ranking(db,'1h','cpu',120)
            item=next(x for x in ranking['items'] if x['bucketId']==1)
            self.assertEqual(item['cpuPctAvg'],20);self.assertEqual(item['rssBytesAvg'],500);db.close()

    def test_bot_cwd_and_orca_parent_are_separate_from_child_workspace(self):
        processes={1:p(1,0,'/','orca-provider-e'),2:p(2,1,'/home/orca/orca/workspaces/orca-seoul-dashboard/ddd'),3:p(3,1,'/home/orca/.orca/bots/bot-3','claude')}
        paths=[('/home/orca/orca/workspaces/orca-seoul-dashboard/ddd',2),('/home/orca/.orca/bots/bot-3',3)]
        self.assertEqual(owner(1,processes,paths,99),'orca_common')
        self.assertEqual(owner(2,processes,paths,99),2)
        self.assertEqual(owner(3,processes,paths,99),3)
