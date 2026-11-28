import tempfile
import unittest
from pathlib import Path
from dashboard import catalog,storage

class CatalogTests(unittest.TestCase):
    def test_add_remove_reappear_and_failure_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            work=Path(d)/'work';work.mkdir()
            repo=[dict(id='r',path='/repo',displayName='repo',kind='git')]
            wt=[dict(id='w',repoId='r',hostId='local',path=str(work),displayName='work',isBare=False)]
            catalog.refresh(db,100,repo,wt,[],{},allowed_roots=[d])
            self.assertEqual(db.execute('SELECT removed_at FROM workspace').fetchone()[0],None)
            catalog.refresh(db,200,repo,[],[],{})
            self.assertEqual(db.execute('SELECT removed_at FROM workspace').fetchone()[0],200)
            with self.assertRaises(KeyError): catalog.refresh(db,300,[{'kind':'git'}],[],[],{})
            self.assertIsNone(db.execute('SELECT removed_at FROM project').fetchone()[0])
            catalog.refresh(db,400,repo,wt,[],{},allowed_roots=[d])
            self.assertIsNone(db.execute('SELECT removed_at FROM workspace').fetchone()[0])
            self.assertEqual(db.execute('SELECT first_seen_at FROM workspace').fetchone()[0],100)
            db.close()

    def test_pending_workspace_is_browsable(self):
        from dashboard.catalog_api import project
        with tempfile.TemporaryDirectory() as d:
            db=storage.initialize(Path(d)/'db')
            work=Path(d)/'work';work.mkdir()
            catalog.refresh(db,100,[dict(id='r',path='/r',displayName='r',kind='git')],[dict(id='w',repoId='r',hostId='local',path=str(work),displayName='w',isBare=False)],[],{},allowed_roots=[d])
            result=project(db,'r'); self.assertIsNone(result['footprintBytes']); self.assertTrue(result['paths'][0]['workspaceId'].startswith('wt:')); self.assertEqual(result['paths'][0]['status'],'pending')
            db.close()

    def test_catalog_rejects_worktree_outside_approved_roots(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'allowed';base.mkdir();outside=Path(d)/'outside';outside.mkdir();db=storage.initialize(Path(d)/'db')
            repo=[dict(id='r',path=str(outside),displayName='r',kind='git')]
            wt=[dict(id='w',repoId='r',hostId='local',path=str(outside),displayName='w',isBare=False)]
            catalog.refresh(db,100,repo,wt,[],{},allowed_roots=[base])
            self.assertEqual(db.execute('SELECT count(*) FROM workspace').fetchone()[0],0);db.close()

    def test_symlinked_base_cannot_register_external_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);outside=root/'outside';outside.mkdir();work=outside/'work';work.mkdir();base=root/'allowed';base.symlink_to(outside,target_is_directory=True)
            db=storage.initialize(root/'db');repos=[dict(id='r',path=str(work),displayName='r',kind='git')]
            worktrees=[dict(id='w',repoId='r',hostId='local',path=str(work),displayName='w',isBare=False)]
            catalog.refresh(db,100,repos,worktrees,[],{},allowed_roots=[base])
            self.assertEqual(db.execute('SELECT count(*) FROM workspace').fetchone()[0],0);db.close()

    def test_catalog_canonicalizes_a_valid_linked_workspace_root(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'allowed';base.mkdir();work=base/'work';work.mkdir();alias=base/'alias';alias.symlink_to(work,target_is_directory=True)
            db=storage.initialize(Path(d)/'db')
            repo=[dict(id='r',path=str(work),displayName='r',kind='git')]
            wt=[dict(id='w',repoId='r',hostId='local',path=str(alias),displayName='w',isBare=False)]
            catalog.refresh(db,100,repo,wt,[],{},allowed_roots=[base])
            self.assertEqual(db.execute('SELECT path FROM workspace').fetchone()[0],str(work));db.close()

    def test_bot_mapping_and_unmapped_bot(self):
        from unittest.mock import patch
        from dashboard import catalog_api
        with tempfile.TemporaryDirectory() as d:
            home=Path(d);base=home/'.orca/bots';(base/'marong').mkdir(parents=True);(base/'contractor').mkdir()
            db=storage.initialize(home/'db');repos=[dict(id='r',path='/r',displayName='marong2',kind='git')]
            bots=[dict(id='b1',name='마롱이'),dict(id='b2',name='외주가')]
            homes={'b1':('marong',str(base/'marong')),'b2':('contractor',str(base/'contractor'))}
            with patch('pathlib.Path.home',return_value=home):
                catalog.refresh(db,100,repos,[],bots,homes,mapping={'마롱이':'marong2'})
                rows={x['name']:x for x in catalog_api.bots(db,100)['items']}
            self.assertEqual(rows['마롱이']['linkedProject']['name'],'marong2');self.assertIsNone(rows['외주가']['linkedProject']);db.close()

    def test_project_footprint_includes_matching_claude_session_size(self):
        from unittest.mock import patch
        from dashboard import catalog_api,sizes
        import re
        with tempfile.TemporaryDirectory() as d:
            home=Path(d);work=home/'orca/workspaces/siljang/work';work.mkdir(parents=True)
            session=home/'.claude/projects'/re.sub(r'[^A-Za-z0-9]','-',str(work));session.mkdir(parents=True);(session/'data').write_bytes(b'x'*1024)
            db=storage.initialize(home/'db');repo=[dict(id='r',path=str(work),displayName='siljang.ai',kind='git')]
            wt=[dict(id='w',repoId='r',hostId='local',path=str(work),displayName='work',isBare=False)]
            catalog.refresh(db,100,repo,wt,[],{},allowed_roots=[home])
            with patch('pathlib.Path.home',return_value=home):
                targets=list(sizes.targets(db));target=next(x for x in targets if x[0]==str(session))
                self.assertEqual((target[1],target[2]),('claude_sessions','r'))
                size=sizes.measure(session)[1]
                db.execute("INSERT INTO folder_size(path,category,owner_repo_id,bytes,status) VALUES (?,'claude_sessions','r',?,'ok')",(str(session),size))
                db.execute("INSERT INTO folder_size(path,category,owner_repo_id,workspace_id,bytes,status) VALUES (?,'workspace','r',?,100,'ok')",(str(work),db.execute('SELECT workspace_id FROM workspace').fetchone()[0]));db.commit()
                detail=catalog_api.project(db,'r')
            self.assertEqual(detail['footprintBytes'],size+100);self.assertIn('claude_sessions',[x['kind'] for x in detail['paths']]);db.close()

    def test_three_workspaces_and_bare_are_separate_project_paths(self):
        from dashboard import catalog_api
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'workspaces';base.mkdir();db=storage.initialize(Path(d)/'db')
            repo=[dict(id='r',path=str(base),displayName='marong2',kind='git')];items=[]
            for i in range(3):
                path=base/f'work-{i}';path.mkdir()
                items.append(dict(id=f'w{i}',repoId='r',hostId='local',path=str(path),displayName=f'work-{i}',isBare=False))
            bare=base/'repository.git';bare.mkdir();items.append(dict(id='bare',repoId='r',hostId='local',path=str(bare),isBare=True))
            catalog.refresh(db,100,repo,items,[],{},allowed_roots=[base]);detail=catalog_api.project(db,'r')
            self.assertEqual(sum(x['kind']=='workspace' for x in detail['paths']),3)
            self.assertEqual(sum(x['kind']=='bare_repo' for x in detail['paths']),1);db.close()
