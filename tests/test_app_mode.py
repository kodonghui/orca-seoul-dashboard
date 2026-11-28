import http.client
import json
import socket
import threading
import time
import unittest
from dashboard import files, server

class AppMode(unittest.TestCase):
    def test_assets_obey_host_and_methods(self):
        with server.make_server('/nonexistent', '127.0.0.1', 0, hosts=['allowed']) as srv:
            t = threading.Thread(target=srv.serve_forever, daemon=True); t.start()
            try:
                for path in ('/manifest.webmanifest', '/icon-180.png', '/icon-192.png', '/icon-512.png'):
                    for host, method, expected in [('allowed', 'GET', 200), ('bad', 'GET', 421), ('allowed', 'POST', 405)]:
                        conn = http.client.HTTPConnection('127.0.0.1', srv.server_port)
                        conn.request(method, path, headers={'Host':host}); resp = conn.getresponse()
                        self.assertEqual(resp.status, expected); body = resp.read(); conn.close()
                        if path.endswith('webmanifest') and expected == 200:
                            self.assertEqual(json.loads(body)['display'], 'standalone')
            finally: srv.shutdown(); t.join()
    def test_sensitive_backups(self):
        for name in ('prod.env.bak', '.git-credentials.bak', '.netrc~', '.bash_history', '.zsh_history', 'terraform.tfstate', 'service-account.json', '.s3cfg', '.my.cnf', '.boto', 'kubeconfig.yaml', 'private.key.bak'):
            self.assertTrue(files.excluded(name), name)

    def test_secret_backup_suffixes_and_ordinary_names(self):
        for name in ('auth.json.swo', 'AUTH.JSON-bak1', 'hosts.yml_old', '.auth.json.swp', '#auth.json#', 'server.key.rej', 'auth.json.un~', 'auth.json.2024-11-28', 'auth.json.copy'):
            self.assertTrue(files.excluded(name), name)
        for name in ('report.old', 'main.py.orig', 'auth.jsonology', 'my-auth.json-notes', '.report.swp'):
            self.assertFalse(files.excluded(name), name)

    def test_copy_names_and_unrelated_names(self):
        hidden = ('auth.json copy', 'auth (1).json', 'auth copy.json', 'auth - Copy.json',
                  'Copy of auth.json', 'old-auth.json', 'backup_auth.json', 'auth.json,v',
                  '.env copy', 'hosts.yml copy', '.pgpass copy', '.htpasswd copy')
        visible = ('.claude-plugin', '.codex-plugin', '.orca-preparing', '.venv-topic10',
                   'secrets.md', 'venv.md', '.git-blame-ignore-revs', 'credentials_test.py',
                   'auth.json.example', 'hosts.yml.example', 'x.pem-guide.md', '.claude.json.md')
        for name in hidden:
            with self.subTest(name=name): self.assertTrue(files.excluded(name))
        for name in visible:
            with self.subTest(name=name): self.assertFalse(files.excluded(name))
        for name in ('.claude', '.git', '.venv', 'secrets', 'venv'):
            self.assertTrue(files.excluded(name + '/anything'))

    def test_sensitive_directory_backup_suffixes(self):
        names = ('.ssh', '.aws', '.gnupg', '.kube', '.docker', '.config', '.claude',
                 '.codex', '.orca', 'secrets', '.git', '.venv', 'venv', 'node_modules')
        suffixes = ('~', '.bak', '.old', '.orig', '.backup', '.swp', '.save', '.tmp',
                    '.1', '.2024', '.bak~', '.old.bak', '.bak.1', '.old~')
        for name in names:
            for suffix in suffixes:
                with self.subTest(name=name, suffix=suffix):
                    self.assertTrue(files.excluded(name + suffix + '/config'))
