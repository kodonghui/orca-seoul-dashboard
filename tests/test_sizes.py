import tempfile
import unittest
from pathlib import Path
from dashboard.sizes import measure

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
