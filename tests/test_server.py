import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from dashboard import server, storage

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.db=Path(self.temp.name)/'db'
        storage.initialize(self.db).close()
        self.srv=server.make_server(self.db,'127.0.0.1',0,['localhost:9999'])
        self.thread=threading.Thread(target=self.srv.serve_forever,daemon=True); self.thread.start()
    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close(); self.thread.join(); self.temp.cleanup()
    def req(self,method,path,host='localhost:9999'):
        conn=http.client.HTTPConnection('127.0.0.1',self.srv.server_port,timeout=3)
        conn.request(method,path,headers={'Host':host}); response=conn.getresponse(); data=response.read(); conn.close(); return response,data
    def test_host_method_empty_and_head(self):
        response,body=self.req('GET','/api/summary','attacker.invalid'); self.assertEqual(response.status,421)
        self.assertEqual(json.loads(body)['code'],'misdirected_host')
        response,body=self.req('POST','/api/summary'); self.assertEqual(response.status,405); self.assertEqual(response.getheader('Allow'),'GET, HEAD')
        response,body=self.req('PROPFIND','/api/summary'); self.assertEqual(response.status,405); self.assertEqual(response.getheader('Allow'),'GET, HEAD')
        response,body=self.req('GET','/api/summary'); self.assertEqual(response.status,200); self.assertEqual(json.loads(body)['unknownReason'],'no_samples')
        response,body=self.req('HEAD','/api/summary'); self.assertEqual(response.status,200); self.assertEqual(body,b'')
    def test_absent_db(self):
        self.db.unlink(); response,body=self.req('GET','/api/summary'); self.assertEqual(response.status,503)
        self.assertEqual(json.loads(body)['code'],'data_not_ready')

    def test_slow_connections_are_bounded_and_timeout_releases_slot(self):
        import socket, time
        self.srv.slots=threading.BoundedSemaphore(1)
        original=server.Handler.timeout
        server.Handler.timeout=0.3
        first=socket.create_connection(('127.0.0.1',self.srv.server_port),timeout=2)
        try:
            first.sendall(b'GET / HTTP/1.1\r\n')
            deadline=time.monotonic()+2
            while self.srv.slots._value and time.monotonic()<deadline: time.sleep(0.01)
            self.assertEqual(self.srv.slots._value,0)
            second=socket.create_connection(('127.0.0.1',self.srv.server_port),timeout=2)
            try:
                second.sendall(b'GET / HTTP/1.0\r\n\r\n')
                try: response=second.recv(32)
                except ConnectionResetError: response=b''
                self.assertEqual(response,b'')
            finally: second.close()
            deadline=time.monotonic()+2
            while not self.srv.slots._value and time.monotonic()<deadline: time.sleep(0.01)
            self.assertEqual(self.srv.slots._value,1)
            response,_=self.req('GET','/api/summary');self.assertEqual(response.status,200)
        finally:
            first.close();server.Handler.timeout=original

    def test_stale_after_three_minutes_not_four(self):
        db=storage.connect(self.db); db.execute('INSERT INTO host_sample(ts) VALUES(100)'); db.commit()
        self.assertEqual(server.summary(db,280)['status'],'ok')
        result=server.summary(db,281); self.assertEqual(result['status'],'unknown'); self.assertEqual(result['unknownReason'],'collector_stale')
        db.close()

    def test_sitemap_paths_load_directly(self):
        for path in ['/','/resources?range=7d&group=cpu','/resources/1','/disk','/projects','/projects/r','/browse/w?path=','/file/w?path=README.md','/alerts','/collector']:
            with self.subTest(path=path):
                response,body=self.req('GET',path)
                self.assertEqual(response.status,200)
                self.assertTrue(response.getheader('Content-Type').startswith('text/html'))

    def test_approved_hosts_and_no_cors(self):
        self.srv.allowed_hosts=server.HOSTS
        for host in ('orca-seoul.tail59da22.ts.net:8790','100.106.175.110:8790'):
            response,body=self.req('GET','/api/summary',host);self.assertEqual(response.status,200);self.assertIsNone(response.getheader('Access-Control-Allow-Origin'))
        response,body=self.req('GET','/api/summary','attacker.example:8790');self.assertEqual(response.status,421)

    def test_client_allowlist_and_first_device_fail_closed(self):
        import socket
        canary=Path(self.temp.name)/'canary';self.srv.canary_file=canary
        first,second,third=server.CLIENTS
        self.assertTrue(self.srv.verify_request(None,(first,1)))
        self.assertFalse(self.srv.verify_request(None,('100.100.100.100',1)))
        canary.write_text('\n'.join(server.CLIENTS)+'\n')
        self.assertTrue(self.srv.verify_request(None,(first,1)))
        self.assertFalse(self.srv.verify_request(None,(second,1)))
        canary.write_text('invalid\n')
        self.assertFalse(self.srv.verify_request(None,(first,1)))
        self.assertTrue(self.srv.verify_request(None,('127.0.0.1',1)))
        # A different loopback source exercises the actual TCP accept boundary.
        with socket.socket() as conn:
            conn.settimeout(2);conn.bind(('127.0.0.2',0))
            conn.connect(('127.0.0.1',self.srv.server_port))
            conn.sendall(b'GET / HTTP/1.0\r\nHost: localhost:9999\r\n\r\n')
            try: response=conn.recv(256)
            except ConnectionResetError: response=b''
            self.assertEqual(response,b'')
