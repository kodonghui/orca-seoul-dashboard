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

    def test_last_applied_line_wins_over_timestamp(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db'); path=Path(d)/'runs'
            rows=[{'at':'2026-11-27T12:00:00+00:00','apply':True,'freed_bytes':8,'categories':{},'worktrees_removed':[]}, {'at':'2026-11-26T12:00:00+00:00','apply':True,'freed_bytes':3,'categories':{},'worktrees_removed':[]}]
            path.write_text('\n'.join(json.dumps(x) for x in rows)); jobs.cleanup(db,path)
            self.assertEqual(db.execute('SELECT freed_bytes FROM cleanup_run WHERE applied=1').fetchone()[0],3)
            path.unlink();jobs.cleanup(db,path);self.assertEqual(db.execute('SELECT count(*) FROM cleanup_run').fetchone()[0],0);db.close()
