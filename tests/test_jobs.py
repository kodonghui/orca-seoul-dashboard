import json
import tempfile
import unittest
from pathlib import Path
from dashboard import jobs, storage

class JobsTests(unittest.TestCase):
    def test_cleanup_filters_invalid_lines_and_names(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            path=Path(d)/'runs'
            valid={'at':'2026-11-27T12:00:00+0000','apply':True,'freed_bytes':42,'categories':{},'worktrees_removed':['secret path']}
            path.write_text('invalid\n'+json.dumps(valid)+'\n'+json.dumps({'at':'bad','apply':True})+'\n')
            jobs.cleanup(db,path)
            row=db.execute('SELECT freed_bytes,worktrees_removed_count,categories_json FROM cleanup_run').fetchone()
            self.assertEqual(tuple(row),(42,1,'{}'))
            db.close()

    def test_failure_preserves_prior_units_and_records_safe_code(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            db.execute("INSERT INTO failed_unit VALUES ('system','old.service',NULL)")
            db.commit()
            def bad(*a,**k): raise RuntimeError('sensitive')
            jobs.run_job(db,'units',lambda:jobs.failed_units(db,bad),'systemctl_failed')
            self.assertEqual(db.execute('SELECT unit FROM failed_unit').fetchone()[0],'old.service')
            self.assertEqual(db.execute('SELECT last_error_code FROM collector_job').fetchone()[0],'systemctl_failed')
            db.close()
