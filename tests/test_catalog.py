import tempfile
import unittest
from pathlib import Path
from dashboard import catalog,storage

class CatalogTests(unittest.TestCase):
    def test_add_remove_reappear_and_failure_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            repo=[dict(id='r',path='/repo',displayName='repo',kind='git')]
            wt=[dict(id='w',repoId='r',hostId='local',path='/work',displayName='work',isBare=False)]
            catalog.refresh(db,100,repo,wt,[],{})
            self.assertEqual(db.execute('SELECT removed_at FROM workspace').fetchone()[0],None)
            catalog.refresh(db,200,repo,[],[],{})
            self.assertEqual(db.execute('SELECT removed_at FROM workspace').fetchone()[0],200)
            with self.assertRaises(KeyError): catalog.refresh(db,300,[{'kind':'git'}],[],[],{})
            self.assertIsNone(db.execute('SELECT removed_at FROM project').fetchone()[0])
            catalog.refresh(db,400,repo,wt,[],{})
            self.assertIsNone(db.execute('SELECT removed_at FROM workspace').fetchone()[0])
            self.assertEqual(db.execute('SELECT first_seen_at FROM workspace').fetchone()[0],100)
            db.close()

    def test_pending_workspace_is_browsable(self):
        from dashboard.catalog_api import project
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            catalog.refresh(db,100,[dict(id='r',path='/r',displayName='r',kind='git')],[dict(id='w',repoId='r',hostId='local',path='/w',displayName='w',isBare=False)],[],{})
            result=project(db,'r'); self.assertIsNone(result['footprintBytes']); self.assertTrue(result['paths'][0]['workspaceId'].startswith('wt:')); self.assertEqual(result['paths'][0]['status'],'pending')
            db.close()
