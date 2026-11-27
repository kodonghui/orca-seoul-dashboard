import os
import tempfile
import unittest
from pathlib import Path
from dashboard import files

class FilesTests(unittest.TestCase):
    def test_confinement_exclusions_and_preview(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'root'; root.mkdir()
            (root/'safe.txt').write_text('안녕')
            (root/'.env').write_text('secret')
            (root/'outside').symlink_to('/etc/passwd')
            (root/'inside').symlink_to('safe.txt')
            self.assertEqual(files.read_preview(root,'inside')[2],'안녕')
            for path in ('.env','outside'):
                with self.assertRaises(files.Unavailable): files.read_preview(root,path)
            with self.assertRaises(files.InvalidPath): files.read_preview(root,'../root/safe.txt')
            (root/'large').write_bytes(b'x'*(files.MAX_BYTES+1))
            self.assertEqual(files.read_preview(root,'large')[3],'too_large')
            (root/'binary').write_bytes(b'a\0b')
            self.assertEqual(files.read_preview(root,'binary')[3],'binary')
            (root/'fake.png').write_bytes(b'not an image')
            self.assertEqual(files.read_preview(root,'fake.png')[1],'text')

    def test_root_allowlist_rejects_external_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'allowed';base.mkdir();outside=Path(d)/'other';outside.mkdir()
            (base/'escape').symlink_to(outside,target_is_directory=True)
            (base/'work').mkdir()
            self.assertTrue(files.allowed_root(base/'work',[base]))
            self.assertFalse(files.allowed_root(base,[base]))
            self.assertFalse(files.allowed_root(outside,[base]))
            self.assertFalse(files.allowed_root(base/'escape',[base]))

    def test_open_rechecks_root_after_initial_allowlist_check(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'allowed';base.mkdir();root=base/'root';root.mkdir();outside=Path(d)/'other';outside.mkdir();(outside/'secret').write_text('secret')
            self.assertTrue(files.allowed_root(root,[base]))
            root.rmdir();root.symlink_to(outside,target_is_directory=True)
            with self.assertRaises(files.Unavailable):files.safe_open(root,'secret',allowed_roots=[base])
