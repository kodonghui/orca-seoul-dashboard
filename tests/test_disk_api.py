import tempfile
import unittest
from pathlib import Path
from dashboard import disk_api, server, storage

class DiskTests(unittest.TestCase):
    def test_missing_measurement_and_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_total_bytes,disk_avail_bytes) VALUES (?,?,?,?)',(100,40,100,60))
            db.execute("INSERT INTO cleanup_run(run_at,applied,freed_bytes,categories_json,worktrees_removed_count) VALUES (90,1,4,'{}',3)")
            db.commit()
            result=disk_api.disk(db,server.summary(db,100))
            self.assertEqual(result['usage']['usedPct'],40)
            self.assertEqual(result['cleanup']['lastApplied']['worktreesRemovedCount'],3)
            self.assertIsNone(result['breakdown']['categories'][-1]['bytes'])
            db.close()

    def test_workspace_top_links_to_owning_project(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute('INSERT INTO host_sample(ts,disk_used_bytes,disk_total_bytes,disk_avail_bytes) VALUES (?,?,?,?)',(100,40,100,60))
            db.execute("INSERT INTO project(repo_id,name,registered_path,first_seen_at,last_seen_at) VALUES ('r','Project','/repo',1,1)")
            db.execute("INSERT INTO folder_size(path,category,owner_repo_id,bytes,status) VALUES ('/repo/work','workspace','r',20,'ok')")
            db.commit();result=disk_api.disk(db,server.summary(db,100))
            category=next(x for x in result['breakdown']['categories'] if x['category']=='workspace')
            self.assertEqual(category['top'][0]['repoId'],'r')
            self.assertEqual(category['pct'],50);db.close()
