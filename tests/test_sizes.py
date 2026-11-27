import tempfile
import unittest
from pathlib import Path
from dashboard.sizes import measure
from dashboard import sizes, storage

class SizesTests(unittest.TestCase):
    def test_no_follow_and_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'tree'; p.mkdir(); (p/'f').write_text('abc'); (p/'link').symlink_to('/etc')
            status,size,count,modified=measure(p)
            self.assertEqual(status,'ok'); self.assertEqual(count,3); self.assertIsNotNone(modified)
            times=iter([0,601]); self.assertEqual(measure(p,clock=lambda:next(times))[0],'timeout')
            self.assertEqual(measure(p/'absent')[0],'gone')

    def test_directory_swap_cannot_make_walker_follow_symlink(self):
        from unittest.mock import patch
        import os
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'root';root.mkdir();child=root/'child';child.mkdir();(child/'small').write_text('ok')
            outside=Path(d)/'outside';outside.mkdir();(outside/'large').write_bytes(b'x'*1000000)
            moved=root/'moved'; original=os.scandir
            def swap(target):
                if isinstance(target,str) and target==str(child) and not moved.exists():
                    child.rename(moved);child.symlink_to(outside,target_is_directory=True)
                return original(target)
            with patch('dashboard.sizes.os.scandir',side_effect=swap):
                status,size,count,newest=measure(root)
            self.assertIn(status,('ok','partial'));self.assertLess(size,1000000)

    def test_timeout_retains_previous_measurement(self):
        from unittest.mock import patch
        from dashboard import sizes,storage
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db');path=str(Path(d)/'target')
            db.execute("INSERT INTO folder_size(path,category,bytes,file_count,newest_mtime,status,measured_at) VALUES (?,'tmp',42,3,88,'ok',100)",(path,));db.commit()
            with patch.object(sizes,'targets',return_value=iter([(path,'tmp',None,None,None)])),patch.object(sizes,'measure',return_value=('timeout',None,None,None)):
                sizes.run(db)
            row=db.execute('SELECT bytes,file_count,newest_mtime,status,measured_at FROM folder_size WHERE path=?',(path,)).fetchone()
            self.assertEqual(tuple(row),(42,3,88,'timeout',100));db.close()

    def test_permission_error_marks_partial(self):
        from unittest.mock import patch
        import os
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'root';root.mkdir();(root/'child').write_text('readable')
            original=os.scandir
            class BadEntry:
                def stat(self,**kwargs):raise PermissionError()
            class Wrapper:
                def __init__(self,fd):self.inner=original(fd);self.used=False
                def __iter__(self):return self
                def __next__(self):
                    if not self.used:self.used=True;return BadEntry()
                    return next(self.inner)
                def close(self):self.inner.close()
            with patch('dashboard.sizes.os.scandir',side_effect=lambda fd:Wrapper(fd)):
                result=measure(root)
            self.assertEqual(result[0],'partial');self.assertIsNotNone(result[1])

    def test_size_job_records_duration(self):
        from unittest.mock import patch
        from dashboard import sizes,storage,jobs
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            with patch.object(sizes,'targets',return_value=iter([])):
                jobs.run_job(db,'sizes',lambda:sizes.run(db),'internal')
            row=db.execute("SELECT last_started_at,last_ok_at,last_duration_ms FROM collector_job WHERE job='sizes'").fetchone()
            self.assertTrue(all(x is not None for x in row));db.close()

    def test_targets_are_pending_before_any_measurement(self):
        from unittest.mock import patch
        from dashboard import sizes,storage
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db');path=str(Path(d)/'target')
            with patch.object(sizes,'targets',return_value=iter([(path,'tmp',None,None,None)])):
                sizes.prepare(db)
            row=db.execute('SELECT status,bytes FROM folder_size WHERE path=?',(path,)).fetchone()
            self.assertEqual(tuple(row),('pending',None));db.close()

    def test_chat_scratch_is_size_only_unattributed_target(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            with patch('pathlib.Path.home',return_value=Path(d)):
                rows=list(sizes.targets(db))
            self.assertIn((str(Path(d)/'.config/orca/chat-scratch'),'unattributed',None,None,None),rows)
            db.close()
