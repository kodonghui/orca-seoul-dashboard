import configparser
import unittest
from pathlib import Path

class DeploymentTests(unittest.TestCase):
    def test_server_is_gated_on_active_firewall_and_read_only_home(self):
        service=configparser.ConfigParser(interpolation=None,strict=False)
        service.read(Path('deploy/seoul-dashboard.service'))
        self.assertIn('seoul-dashboard-firewall.service',service['Unit']['Requires'])
        self.assertIn('seoul-dashboard-firewall.service',service['Unit']['BindsTo'])
        self.assertEqual(service['Service']['ExecStartPre'],'/usr/bin/systemctl is-active --quiet seoul-dashboard-firewall.service')
        self.assertEqual(service['Service']['ProtectSystem'],'strict')
        self.assertEqual(service['Service']['ProtectHome'],'read-only')
        self.assertEqual(service['Service']['ReadWritePaths'],'/home/orca/.local/state/seoul-dashboard')
        self.assertEqual(service['Service']['NoNewPrivileges'],'yes')

    def test_first_device_promotion_has_guarded_transaction_and_restore(self):
        import subprocess
        paths=[Path('deploy/install-root.sh'),Path('deploy/promote-root.sh'),Path('deploy/rollback-root.sh')]
        for path in paths:subprocess.run(['sh','-n',str(path)],check=True)
        install,promote,rollback=(path.read_text() for path in paths)
        self.assertIn("'--first-device'",install)
        self.assertIn('allowed_ips="$1"',install)
        self.assertIn('/etc/seoul-dashboard-canary',install)
        self.assertIn('/etc/seoul-dashboard-canary',rollback)
        self.assertIn("read_text().splitlines()!=list(map(str,ips))",promote)
        self.assertIn('nft -c -f "$transaction"',promote)
        self.assertIn('nft -f "$restore"',promote)
        self.assertIn('mv -f -- "$new_config" /etc/seoul-dashboard.nft',promote)

    def test_release_export_uses_only_reviewed_clean_commit(self):
        import importlib.util,io,subprocess,tarfile,tempfile
        spec=importlib.util.spec_from_file_location('release_export',Path('deploy/export.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def git(*args):return subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True,text=True).stdout.strip()
            git('init');git('config','user.name','QA');git('config','user.email','qa@example.invalid')
            for folder in ('dashboard','db','config','web','deploy'):
                (root/folder).mkdir();(root/folder/'tracked').write_text(folder)
            git('add','.');git('commit','-m','fixture');revision=git('rev-parse','HEAD')
            (root/'dashboard/untracked').write_text('do not deploy')
            archive=module.export(root,revision)
            with tarfile.open(fileobj=io.BytesIO(archive)) as tar:names=tar.getnames()
            self.assertIn('dashboard/tracked',names);self.assertNotIn('dashboard/untracked',names)
            (root/'dashboard/tracked').write_text('modified')
            with self.assertRaises(ValueError):module.export(root,revision)
            with self.assertRaises(ValueError):module.export(root,'0'*40)
