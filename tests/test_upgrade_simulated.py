"""Exercise the actual upgrade script with paths and privileged commands redirected.

This is a simulation, not a root/systemd integration test.
"""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'deploy/upgrade-root.sh'

class UpgradeSimulation(unittest.TestCase):
    def run_case(self, scenario):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('opt/seoul-dashboard', 'etc/systemd/system', 'etc/seoul-dashboard', 'root/seoul-dashboard-release', 'bin', 'data'):
                (root/name).mkdir(parents=True)
            (root/'opt/seoul-dashboard/version').write_text('old')
            (root/'etc/systemd/system/seoul-dashboard.service').write_text('old unit')
            (root/'etc/seoul-dashboard/config.toml').write_text('config')
            (root/'etc/seoul-dashboard.nft').write_text('allowlist')
            (root/'data/dashboard.db').write_text('database')
            archive = root/'release.tar'
            with tarfile.open(archive, 'w') as tar:
                for name, data in {'dashboard/version':b'new', 'db/schema':b'db', 'config/config':b'config', 'web/index':b'web', 'deploy/seoul-dashboard.service':b'new unit @ORCA_UID@'}.items():
                    info=tarfile.TarInfo(name); info.size=len(data); tar.addfile(info,io.BytesIO(data))
            digest=hashlib.sha256(archive.read_bytes()).hexdigest()
            mock = root/'bin/systemctl'
            mock.write_text('''#!/bin/sh
printf '%s\\n' "$*" >> "$TEST_LOG"
if [ "$1" = stop ] && [ "$TEST_SCENARIO" = double_signal ] && [ -e "$TEST_LOG.signal" ]; then kill -TERM "$PPID"; fi
if [ "$1" = is-active ]; then
 count=0; [ ! -e "$TEST_LOG.active" ] || count=$(cat "$TEST_LOG.active"); count=$((count + 1)); echo "$count" > "$TEST_LOG.active"
 if [ "$TEST_SCENARIO" = active_fail ] || { [ "$TEST_SCENARIO" = active_stable_fail ] && [ "$count" -gt 1 ]; }; then exit 3; fi
fi
if [ "$1" = show ]; then
 count=0; [ ! -e "$TEST_LOG.count" ] || count=$(cat "$TEST_LOG.count"); count=$((count + 1)); echo "$count" > "$TEST_LOG.count"
 if { [ "$TEST_SCENARIO" = pid_change ] && [ "$count" -gt 2 ]; } || { [ "$TEST_SCENARIO" = pid_ready_change ] && [ "$count" -gt 1 ]; }; then echo 5678; else echo 1234; fi
fi
if [ "$1" = restart ]; then
 case "$TEST_SCENARIO" in fail) exit 1;; double_signal) touch "$TEST_LOG.signal"; kill -TERM "$PPID";; signal) kill -TERM "$PPID"; sleep 0.1;; esac
fi
exit 0
'''); mock.chmod(0o755)
            move = root/'bin/mv'
            move.write_text("""#!/bin/sh
/bin/mv "$@" || exit $?
case "$*" in *seoul-dashboard.previous*) if [ "$TEST_SCENARIO" = signal_move ] && [ ! -e "$TEST_LOG.signal" ]; then touch "$TEST_LOG.signal"; kill -TERM "$PPID"; fi;; esac
"""); move.chmod(0o755)
            fast_sleep=root/'bin/sleep'; fast_sleep.write_text('#!/bin/sh\nexit 0\n'); fast_sleep.chmod(0o755)
            health=root/'bin/healthcheck'; health.write_text('#!/bin/sh\necho health >> "$TEST_LOG"\necho simulated-error >&2\nif [ "$TEST_SCENARIO" = delayed ]; then count=$(grep -c health "$TEST_LOG"); [ "$count" -ge 3 ]; else [ "$TEST_SCENARIO" != health_fail ] && { [ "$TEST_SCENARIO" != stable_fail ] || [ "$(grep -c health "$TEST_LOG")" -lt 2 ]; }; fi\n'); health.chmod(0o755)
            source=SCRIPT.read_text().replace('/usr/bin/python3 -I -c', 'healthcheck')
            # The transformed copy cannot reach production paths or systemctl.
            source=source.replace('PATH=/usr/sbin:/usr/bin:/sbin:/bin', f'PATH={root}/bin:/usr/sbin:/usr/bin:/sbin:/bin')
            source=source.replace('[ "$(id -u)" -eq 0 ]', '[ 1 -eq 1 ]')
            source=source.replace('[ "$0" = /root/seoul-dashboard-release/upgrade-root.sh ] && [ "$(stat -c \'%u:%a\' "$0")" = \'0:700\' ] && [ "$(stat -c \'%u:%a\' /root/seoul-dashboard-release)" = \'0:700\' ]', '[ 1 -eq 1 ]')
            source=source.replace('id -u orca', 'id -u')
            for prefix in ('/opt/seoul-dashboard', '/etc/systemd/system/seoul-dashboard.service', '/root/seoul-dashboard-upgrade.'):
                source=source.replace(prefix, str(root)+prefix)
            script=root/'test.sh'; script.write_text(source)
            env={**os.environ,'TEST_LOG':str(root/'log'),'TEST_SCENARIO':scenario}
            p=subprocess.run(['/bin/sh',str(script),str(archive),'0'*64 if scenario=='hash' else digest],env=env,capture_output=True,text=True,timeout=10)
            opt=root/'opt/seoul-dashboard'
            if scenario in ('success', 'delayed'):
                self.assertEqual(p.returncode,0,p.stderr);
                if scenario == 'delayed': self.assertEqual(p.stderr, '')
                self.assertEqual((opt/'dashboard/version').read_text(),'new')
                self.assertEqual((root/'opt/seoul-dashboard.previous/version').read_text(),'old')
                self.assertEqual((root/'opt/seoul-dashboard.previous-service-unit').read_text(),'old unit')
                self.assertGreaterEqual((root/'log').read_text().count('is-active'), 5)
                self.assertGreaterEqual((root/'log').read_text().count('health'), 5)
            else:
                self.assertNotEqual(p.returncode,0,scenario)
                if scenario in ('active_fail', 'active_stable_fail', 'pid_change', 'pid_ready_change', 'health_fail', 'stable_fail'): self.assertIn({'active_fail':'Service inactive', 'active_stable_fail':'Service inactive', 'pid_change':'Service restarted', 'pid_ready_change':'Service restarted', 'health_fail':'HTTP readiness timed out', 'stable_fail':'HTTP health check failed'}[scenario], p.stderr)
                self.assertEqual((opt/'version').read_text(),'old')
                self.assertEqual((root/'etc/systemd/system/seoul-dashboard.service').read_text(),'old unit')
                self.assertFalse((root/'opt/seoul-dashboard.previous').exists())
            for name, expected in [('etc/seoul-dashboard/config.toml','config'),('etc/seoul-dashboard.nft','allowlist'),('data/dashboard.db','database')]:
                self.assertEqual((root/name).read_text(),expected)
            if scenario == 'hash': self.assertFalse((root/'log').exists())
            elif scenario not in ('success', 'delayed'): self.assertIn('start seoul-dashboard.service', (root/'log').read_text())
    def test_success_failure_signal_hash(self):
        for scenario in ('success', 'delayed', 'fail', 'signal', 'signal_move', 'double_signal', 'pid_change', 'pid_ready_change', 'active_fail', 'active_stable_fail', 'health_fail', 'stable_fail', 'hash'):
            with self.subTest(scenario=scenario): self.run_case(scenario)
