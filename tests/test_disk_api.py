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
