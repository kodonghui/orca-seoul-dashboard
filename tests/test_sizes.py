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
