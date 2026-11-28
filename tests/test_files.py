import os
import tempfile
import unittest
from pathlib import Path
from dashboard import files

class FilesTests(unittest.TestCase):
    def test_hardlinks_and_sensitive_names_are_not_readable(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'root';root.mkdir()
            outside=Path(d)/'outside';outside.write_text('PRIVATE')
            os.link(outside,root/'ordinary.txt')
            for name in ('ordinary.txt','id_ed25519','.git-credentials','prod.env','.ENV','ID_RSA','hosts.yml','.claude.json'):
                if name != 'ordinary.txt': (root/name).write_text('PRIVATE')
                with self.subTest(name=name), self.assertRaises(files.Unavailable):
                    files.read_preview(root,name)
            (root/'readme.txt').write_text('safe')
            self.assertEqual(files.read_preview(root,'readme.txt')[2],'safe')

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

    def test_allowed_base_symlink_cannot_extend_workspace_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'allowed';outside=Path(d)/'outside';outside.mkdir();root=outside/'work';root.mkdir()
            base.symlink_to(outside,target_is_directory=True)
            self.assertFalse(files.allowed_root(root,[base]))

    def test_session_roots_are_not_browsable(self):
        home=Path.home()
        roots=(home/'.local/share/orca/workspaces',home/'orca/workspaces',home/'.orca/bots')
        self.assertFalse(files.allowed_root(home/'.claude/projects',roots))
        self.assertFalse(files.allowed_root(home/'.codex/sessions',roots))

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

    def test_repeated_root_swap_never_reads_outside(self):
        import threading
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'allowed';base.mkdir();root=base/'root';root.mkdir();(root/'target').write_text('inside')
            stored=base/'stored';outside=Path(d)/'outside';outside.mkdir();(outside/'target').write_text('outside')
            stop=threading.Event()
            def swap():
                while not stop.is_set():
                    try:
                        root.rename(stored);root.symlink_to(outside,target_is_directory=True);root.unlink();stored.rename(root)
                    except OSError:
                        pass
            worker=threading.Thread(target=swap);worker.start()
            try:
                for _ in range(300):
                    try:
                        _,kind,data,_=files.read_preview(root,'target',allowed_roots=[base])
                        self.assertEqual((kind,data),('text','inside'))
                    except files.Unavailable:
                        pass
            finally:
                stop.set();worker.join()
                if root.is_symlink():root.unlink()
                if stored.exists() and not root.exists():stored.rename(root)

    def test_root_swap_to_another_approved_workspace_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'allowed';base.mkdir();root=base/'root';root.mkdir();other=base/'other';other.mkdir();(other/'target').write_text('other workspace')
            root.rmdir();root.symlink_to(other,target_is_directory=True)
            with self.assertRaises(files.Unavailable): files.read_preview(root,'target',allowed_roots=[base])
