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
            self.assertEqual(module.export(root,revision),archive)
            with self.assertRaises(subprocess.CalledProcessError):module.export(root,'0'*40)

    def test_hostile_git_settings_and_python_modules_cannot_change_export(self):
        import io, os, subprocess, tarfile, tempfile
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); marker=root/'executed'
            def git(*args):
                return subprocess.run(['/usr/bin/git','-C',str(root),*args],check=True,capture_output=True,text=True).stdout.strip()
            git('init');git('config','user.name','QA');git('config','user.email','qa@example.invalid')
            for folder in ('dashboard','db','config','web','deploy'):
                (root/folder).mkdir(); (root/folder/'tracked').write_text('reviewed')
            git('add','.');git('commit','-m','fixture');revision=git('rev-parse','HEAD')
            git('config','core.fsmonitor',f'touch {marker}')
            git('config','filter.evil.smudge',f'touch {marker}; cat')
            (root/'.git/info/attributes').write_text('* filter=evil\n')
            for module in (root/'json.py',root/'deploy/re.py'):
                module.write_text(f"open({str(marker)!r},'w').write('executed')\n")
            exporter=Path('deploy/export.py').resolve()
            result=subprocess.run(['/usr/bin/python3','-I',str(exporter),str(root),revision],cwd=root,check=True,capture_output=True)
            with tarfile.open(fileobj=io.BytesIO(result.stdout)) as tar:
                self.assertEqual(tar.extractfile('dashboard/tracked').read(),b'reviewed')
            self.assertFalse(marker.exists())

    def test_root_extraction_refuses_tampering_links_and_traversal(self):
        import hashlib, io, subprocess, tarfile, tempfile
        script=Path('deploy/install-root.sh').read_text()
        extraction=script.split("<<'PY'",2)[2].split('\nPY\n',1)[0]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);archive=root/'archive.tar'; stage=root/'stage';stage.mkdir()
            def run(digest):
                return subprocess.run(['/usr/bin/python3','-I','-',str(archive),digest,str(stage)],input=extraction,text=True,capture_output=True,cwd=root)
            (root/'hashlib.py').write_text("raise RuntimeError('shadowed')")
            for name,kind in (('../escape',tarfile.REGTYPE),('dashboard/link',tarfile.SYMTYPE)):
                with tarfile.open(archive,'w') as tar:
                    item=tarfile.TarInfo(name);item.type=kind;item.linkname='/etc/passwd';tar.addfile(item)
                digest=hashlib.sha256(archive.read_bytes()).hexdigest()
                self.assertNotEqual(run(digest).returncode,0)
                import shutil
                shutil.rmtree(stage/'tree',ignore_errors=True)
            self.assertNotEqual(run('0'*64).returncode,0)
            self.assertFalse((root/'escape').exists())
            # A valid tar is extracted as data without importing from cwd.
            with tarfile.open(archive,'w') as tar:
                for folder in ('dashboard','db','config','web','deploy'):
                    data=b'reviewed content'
                    item=tarfile.TarInfo(folder+'/tracked');item.size=len(data)
                    tar.addfile(item,io.BytesIO(data))
            valid=run(hashlib.sha256(archive.read_bytes()).hexdigest())
            self.assertEqual(valid.returncode,0,valid.stderr)
            self.assertEqual((stage/'tree/dashboard/tracked').read_bytes(),b'reviewed content')

    def test_signals_run_failure_cleanup_and_rollback_retains_code_for_reinstall(self):
        import os, signal, subprocess, tempfile, time
        install=Path('deploy/install-root.sh').read_text()
        self.assertIn("trap 'exit 1' HUP INT TERM",install)
        self.assertLess(install.index("trap 'exit 1' HUP INT TERM"),install.index('mutated=1'))
        rollback=Path('deploy/rollback-root.sh').read_text()
        self.assertIn('mv -- /opt/seoul-dashboard "$backup/code"',rollback)
        self.assertIn('mv -- /etc/seoul-dashboard "$backup/config"',rollback)
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/'cleaned'; ready=Path(d)/'ready'
            script="trap 'echo cleaned > \"$1\"' EXIT; trap 'exit 1' HUP INT TERM; echo ready > \"$2\"; while :; do :; done"
            process=subprocess.Popen(['/bin/sh','-c',script,'signal-test',str(marker),str(ready)])
            try:
                deadline=time.monotonic()+3
                while not ready.exists() and time.monotonic()<deadline: time.sleep(.01)
                self.assertTrue(ready.exists()); process.send_signal(signal.SIGTERM);process.wait(timeout=3)
                self.assertEqual(marker.read_text().strip(),'cleaned')
            finally:
                if process.poll() is None: process.kill();process.wait()
