"""HTTP contract boundary tests against an isolated loopback server and database."""
import http.client
import base64
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from dashboard import server,storage

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name); self.db=root/'db'; work=root/'workspace';work.mkdir()
        (work/'hello.txt').write_text('hello'); (work/'secret.env').write_text('no')
        (work/'pic.png').write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/a7sAAAAASUVORK5CYII=')); (work/'token.json').write_text('secret')
        db=storage.initialize(self.db); now=int(time.time())//60*60
        db.execute("INSERT INTO project(repo_id,name,registered_path,first_seen_at,last_seen_at) VALUES ('r','Project',?,1,1)",(str(work),))
        db.execute("INSERT INTO workspace(workspace_id,kind,repo_id,path,display_name,first_seen_at,last_seen_at) VALUES ('w','worktree','r',?,'Workspace',1,1)",(str(work),))
        db.execute("INSERT INTO usage_bucket(bucket_id,kind,workspace_id,label) VALUES (1,'workspace','w','Workspace')")
        db.execute('INSERT INTO host_sample(ts,cpu_busy_pct,mem_total_bytes,mem_available_bytes,disk_total_bytes,disk_used_bytes,disk_avail_bytes) VALUES (?,?,?,?,?,?,?)',(now,10,100,50,100,20,80))
        db.execute('INSERT INTO usage_sample VALUES(?,?,?,?,?)',(now,1,10,20,1));db.commit();db.close()
        self.srv=server.make_server(self.db,'127.0.0.1',0,['localhost:9999'],roots=[root]);self.thread=threading.Thread(target=self.srv.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close();self.thread.join();self.tmp.cleanup()
    def request(self,path,method='GET',host='localhost:9999'):
        conn=http.client.HTTPConnection('127.0.0.1',self.srv.server_port,timeout=5);conn.request(method,path,headers={'Host':host});r=conn.getresponse();body=r.read();conn.close()
        if r.status>=400:
            self.assertTrue(r.getheader('Content-Type').startswith('application/problem+json'))
            obj=json.loads(body);self.assertEqual(obj['status'],r.status);self.assertIsInstance(obj['title'],str)
            self.assertRegex(obj['traceId'],r'^[0-9a-f]{16}$');self.assertTrue(set(obj)<= {'title','status','code','traceId','detail','type','instance'})
            self.assertIn(obj['code'],{'invalid_param','not_found','path_unavailable','not_previewable','method_not_allowed','misdirected_host','data_not_ready','internal'})
        return r,body
    def test_every_operation_success(self):
        paths=['/api/summary','/api/metrics?range=1h&group=cpu','/api/usage?range=1h','/api/usage/1?range=1h','/api/disk','/api/alerts','/api/services/failed','/api/projects','/api/projects/r','/api/bots','/api/browse/w?path=','/api/preview/w?path=hello.txt','/api/image/w?path=pic.png','/api/collector']
        for path in paths:
            with self.subTest(path=path):
                r,b=self.request(path);self.assertEqual(r.status,200)
                if '/api/image/' not in path: self.assertIsInstance(json.loads(b),dict)
                else:self.assertEqual(r.getheader('Content-Disposition'),'inline');self.assertIn('sandbox',r.getheader('Content-Security-Policy'));self.assertTrue(b.startswith(b'\x89PNG\r\n\x1a\n'))
        listing=json.loads(self.request('/api/browse/w?path=')[1]);self.assertNotIn('token.json',[x['name'] for x in listing['entries']])
    def test_database_values_reach_read_api(self):
        db=storage.connect(self.db);now=int(time.time())
        db.execute("INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES ('cpu_busy_pct','warning',?,85,90,88)",(now,));db.execute("INSERT INTO bot(bot_id,slug,name,home_path,linked_repo_id,first_seen_at,last_seen_at) VALUES ('b','b','Bot',?,'r',1,1)",(str(Path(self.tmp.name)/'bot'),));db.commit();db.close()
        summary=json.loads(self.request('/api/summary')[1]);self.assertEqual(summary['cards']['cpu']['busyPct'],10);self.assertEqual(summary['openAlerts'][0]['lastValue'],88)
        disk=json.loads(self.request('/api/disk')[1]);self.assertEqual(disk['usage']['usedPct'],20)
        metrics=json.loads(self.request('/api/metrics?range=1h&group=cpu')[1]);self.assertIn(10,metrics['series'][0]['v'])
        self.assertEqual(metrics['resolution'],'1m')
        hourly=json.loads(self.request('/api/metrics?range=90d&group=cpu')[1]);self.assertEqual(hourly['resolution'],'1h');self.assertIn('vMax',hourly['series'][0])
        projects=json.loads(self.request('/api/projects')[1]);self.assertEqual(projects['items'][0]['name'],'Project')
        bots=json.loads(self.request('/api/bots')[1]);self.assertEqual(bots['items'][0]['name'],'Bot');self.assertEqual(bots['items'][0]['linkedProject']['name'],'Project')
        alerts=json.loads(self.request('/api/alerts')[1]);self.assertEqual(alerts['open'][0]['lastValue'],88)

    def test_invalid_input_missing_and_hidden(self):
        cases=[('/api/metrics?range=bad&group=cpu',400,'invalid_param'),('/api/metrics?range=1h&group=bad',400,'invalid_param'),('/api/usage?range=1h&sort=bad',400,'invalid_param'),('/api/usage/xyz?range=1h',400,'invalid_param'),('/api/usage/42?range=1h',404,'not_found'),('/api/projects/missing',404,'not_found'),('/api/browse/w?path=../x',400,'invalid_param'),('/api/preview/w?path=token.json',404,'path_unavailable'),('/api/preview/w?path=missing',404,'path_unavailable'),('/api/image/w?path=hello.txt',415,'not_previewable'),('/api/alerts?limit=0',400,'invalid_param')]
        for path,status,code in cases:
            with self.subTest(path=path):
                r,b=self.request(path); self.assertEqual(r.status,status);data=json.loads(b);self.assertEqual(data['code'],code);self.assertEqual(len(data['traceId']),16)

    def test_hardlinks_and_secret_names_are_hidden_at_http_boundary(self):
        import os
        from urllib.parse import quote
        root=Path(self.tmp.name); work=root/'workspace'; outside=root/'outside'
        outside.write_text('secret value')
        os.link(outside,work/'ordinary.txt')
        for name in ('id_ed25519','.git-credentials','prod.env','.ENV','auth.json.old','server.key.orig','.pgpass.old','.htpasswd.old','.claude.json.backup','hosts.yml.old','.npmrc.old','server.key.swp','auth.json.1','auth.json.old.bak~','service-account.json.save.tmp','auth.json.swo','.auth.json.swp','hosts.yml_old','AUTH.JSON-OLD','#auth.json#','auth.json copy','auth (1).json','auth - Copy.json','Copy of auth.json','old-auth.json','backup_auth.json','auth.json,v'):
            (work/name).write_text('secret value')
        hidden={'ordinary.txt','id_ed25519','.git-credentials','prod.env','.ENV','auth.json.old','server.key.orig','.pgpass.old','.htpasswd.old','.claude.json.backup','hosts.yml.old','.npmrc.old','server.key.swp','auth.json.1','auth.json.old.bak~','service-account.json.save.tmp','auth.json.swo','.auth.json.swp','hosts.yml_old','AUTH.JSON-OLD','#auth.json#','auth.json copy','auth (1).json','auth - Copy.json','Copy of auth.json','old-auth.json','backup_auth.json','auth.json,v'}
        visible={'auth.json.example','secrets.md','credentials_test.py'}
        for name in visible: (work/name).write_text('ordinary')
        (work/'.claude-plugin').mkdir()
        listing=json.loads(self.request('/api/browse/w?path=')[1])
        self.assertTrue((visible | {'.claude-plugin'}).issubset(entry['name'] for entry in listing['entries']))
        for name in visible:
            response, body = self.request('/api/preview/w?path='+quote(name))
            self.assertEqual(response.status, 200)
            self.assertIn(b'ordinary', body)
        self.assertFalse(hidden.intersection(entry['name'] for entry in listing['entries']))
        for name in hidden:
            for endpoint in ('preview','image'):
                response,body=self.request('/api/'+endpoint+'/w?path='+quote(name))
                self.assertEqual(response.status,404)
                self.assertNotIn(b'secret value',body)
    def test_sensitive_directory_backups_are_hidden_at_http_boundary(self):
        from urllib.parse import quote
        work = Path(self.tmp.name)/'workspace'
        paths = ('.ssh.bak/config', 'secrets.old/db_password.txt', '.kube.bak/config',
                 '.docker.old/config.json', '.claude~/settings.json')
        for path in paths:
            target = work/path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('secret value')
        listing = json.loads(self.request('/api/browse/w?path=')[1])
        self.assertFalse({p.split('/')[0] for p in paths}.intersection(e['name'] for e in listing['entries']))
        for path in paths:
            for endpoint, argument in (('browse', path.split('/')[0]), ('preview', path)):
                response, body = self.request('/api/'+endpoint+'/w?path='+quote(argument))
                self.assertEqual(response.status, 404, path)
                self.assertNotIn(b'secret value', body)

    def test_hosts_methods_database_and_internal_failure(self):
        for path in ('/api/summary','/api/browse/w?path=','/api/image/w?path=pic.png'):
            with self.subTest(path=path):
                r,b=self.request(path,host='evil:80');self.assertEqual(r.status,421)
                self.assertEqual(json.loads(b)['code'],'misdirected_host');self.assertIsNone(r.getheader('Access-Control-Allow-Origin'))
        r,b=self.request('/api/summary',method='POST');self.assertEqual(r.status,405);self.assertEqual(r.getheader('Allow'),'GET, HEAD')
        with patch('dashboard.server.summary',side_effect=RuntimeError('secret')):
            r,b=self.request('/api/summary');self.assertEqual(r.status,500);self.assertNotIn(b'secret',b)
        self.db.unlink();r,b=self.request('/api/summary');self.assertEqual(r.status,503);self.assertEqual(r.getheader('Retry-After'),'10')

    def test_common_errors_for_every_operation(self):
        paths=['/api/summary','/api/metrics?range=1h&group=cpu','/api/usage?range=1h','/api/usage/1?range=1h','/api/disk','/api/alerts','/api/services/failed','/api/projects','/api/projects/r','/api/bots','/api/browse/w?path=','/api/preview/w?path=hello.txt','/api/image/w?path=pic.png','/api/collector']
        for path in paths:
            with self.subTest(path=path,kind='host'):
                r,b=self.request(path,host='unknown.invalid');self.assertEqual(r.status,421);self.assertEqual(json.loads(b)['code'],'misdirected_host')
            with self.subTest(path=path,kind='method'):
                r,b=self.request(path,method='POST');self.assertEqual(r.status,405);self.assertEqual(r.getheader('Allow'),'GET, HEAD')
            with self.subTest(path=path,kind='internal'),patch.object(server.Handler,'route',side_effect=RuntimeError('secret')):
                r,b=self.request(path);self.assertEqual(r.status,500);self.assertEqual(json.loads(b)['code'],'internal');self.assertNotIn(b'secret',b)
        self.db.unlink()
        for path in paths:
            with self.subTest(path=path,kind='database'):
                r,b=self.request(path);self.assertEqual(r.status,503);self.assertEqual(json.loads(b)['code'],'data_not_ready')

    def test_each_parameterized_operation_rejects_bad_input(self):
        paths=['/api/metrics?range=bad&group=cpu','/api/usage?range=bad','/api/usage/1?range=bad','/api/alerts?state=bad','/api/projects/%40bad','/api/browse/w?path=../x','/api/preview/w?path=../x','/api/preview/w?path=','/api/image/w?path=../x']
        for path in paths:
            with self.subTest(path=path):
                r,b=self.request(path);self.assertEqual(r.status,400);self.assertEqual(json.loads(b)['code'],'invalid_param')
        for path in ['/api/usage/99?range=1h','/api/projects/missing','/api/browse/nope?path=','/api/preview/nope?path=x','/api/image/nope?path=x']:
            with self.subTest(path=path):
                r,b=self.request(path);self.assertEqual(r.status,404);self.assertEqual(json.loads(b)['code'],'path_unavailable' if '/api/browse/' in path or '/api/preview/' in path or '/api/image/' in path else 'not_found')
        r,b=self.request('/api/image/w?path=hello.txt');self.assertEqual(r.status,415);self.assertEqual(json.loads(b)['code'],'not_previewable')

    def test_requests_do_not_change_database(self):
        import sqlite3
        def snapshot():
            db=sqlite3.connect(self.db);result='\n'.join(db.iterdump());db.close();return result
        before=snapshot()
        for path in ['/api/summary','/api/metrics?range=1h&group=cpu','/api/usage?range=1h','/api/usage/1?range=1h','/api/disk','/api/alerts','/api/services/failed','/api/projects','/api/projects/r','/api/bots','/api/browse/w?path=','/api/preview/w?path=hello.txt','/api/image/w?path=pic.png','/api/collector']:
            self.assertEqual(self.request(path)[0].status,200)
            self.assertEqual(self.request(path,method='POST')[0].status,405)
            self.assertEqual(self.request(path,host='unknown.invalid')[0].status,421)
        self.assertEqual(snapshot(),before)

    def test_collector_lists_all_jobs_before_first_run(self):
        r,b=self.request('/api/collector');data=json.loads(b)
        self.assertEqual(len(data['jobs']),10)
        self.assertTrue(all(item['lastOkAt'] is None for item in data['jobs']))

    def test_alert_history_recent_first_and_open_not_duplicated(self):
        db=storage.connect(self.db);now=int(time.time())
        for offset in (120,60,30):
            db.execute("INSERT INTO alert(rule_id,level,opened_at,resolved_at,threshold,peak_value,last_value) VALUES ('disk_used_pct','warning',?,?,80,82,74)",(now-offset,now-offset+10))
        db.execute("INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES ('disk_used_pct','warning',?,80,83,83)",(now,));db.commit();db.close()
        response,body=self.request('/api/alerts?state=all&limit=10');self.assertEqual(response.status,200);data=json.loads(body)
        self.assertEqual(len(data['open']),1);self.assertEqual(len(data['closed']),3)
        self.assertEqual([a['openedAt'] for a in data['closed']],sorted((a['openedAt'] for a in data['closed']),reverse=True))
        response,body=self.request('/api/alerts?state=open');self.assertEqual(json.loads(body)['closed'],[])

    def test_active_usage_bucket_has_browsable_root_and_removed_does_not(self):
        response,body=self.request('/api/usage/1?range=1h')
        self.assertEqual(response.status,200);self.assertEqual(json.loads(body)['bucket']['workspaceId'],'w')
        db=storage.connect(self.db);db.execute("UPDATE workspace SET removed_at=1 WHERE workspace_id='w'");db.commit();db.close()
        response,body=self.request('/api/usage/1?range=1h')
        self.assertEqual(response.status,200);self.assertIsNone(json.loads(body)['bucket']['workspaceId'])

    def test_response_uses_one_database_snapshot_during_collection(self):
        original=server.summary
        def concurrent_summary(db,now):
            before=db.execute('SELECT cpu_busy_pct FROM host_sample LIMIT 1').fetchone()[0]
            writer=storage.connect(self.db)
            try:
                writer.execute('UPDATE host_sample SET cpu_busy_pct=99');writer.commit()
            finally: writer.close()
            after=db.execute('SELECT cpu_busy_pct FROM host_sample LIMIT 1').fetchone()[0]
            if before!=after: raise AssertionError('mixed read snapshots')
            return original(db,now)
        with patch('dashboard.server.summary',side_effect=concurrent_summary):
            response,body=self.request('/api/summary')
        self.assertEqual(response.status,200)

    def test_symlinked_allowed_base_cannot_expose_folder(self):
        base=self.db.parent/'linked-base';base.symlink_to(self.db.parent,target_is_directory=True)
        self.srv.allowed_roots=(base,)
        response,body=self.request('/api/browse/w?path=');self.assertEqual(response.status,404)
        self.assertEqual(json.loads(body)['code'],'path_unavailable')

    def test_folder_acceptance_excludes_secret_and_confines_link(self):
        root=self.db.parent/'workspace';(root/'.env').write_text('not displayed')
        outside=self.db.parent/'outside';outside.mkdir();(outside/'file.txt').write_text('outside fixture')
        (root/'external-link').symlink_to(outside,target_is_directory=True)
        response,body=self.request('/api/browse/w?path=');self.assertEqual(response.status,200)
        entries={x['name']:x for x in json.loads(body)['entries']}
        self.assertNotIn('.env',entries);self.assertEqual(entries['external-link']['type'],'link')
        response,body=self.request('/api/browse/w?path=../../.ssh');self.assertEqual(response.status,400)
        response,body=self.request('/api/browse/w?path=external-link');self.assertEqual(response.status,404)
        self.assertEqual(json.loads(body)['code'],'path_unavailable')

    def test_preview_acceptance_rejects_large_and_hidden(self):
        root=self.db.parent/'workspace';(root/'large.log').write_bytes(b'x'*(2*1024*1024))
        response,body=self.request('/api/preview/w?path=large.log');self.assertEqual(response.status,200)
        result=json.loads(body);self.assertEqual((result['kind'],result['reason'],result['bytes']),('none','too_large',2*1024*1024))
        response,body=self.request('/api/preview/w?path=token.json');self.assertEqual(response.status,404)
        self.assertEqual(json.loads(body)['code'],'path_unavailable')
