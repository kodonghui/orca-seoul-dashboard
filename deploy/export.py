"""Build a deterministic tar from committed blobs, as the unprivileged user.

The resulting SHA-256 must be independently approved before root installation.
"""
import io
import hashlib
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

PREFIXES = ('dashboard/', 'db/', 'config/', 'web/', 'deploy/')


def export(source, revision):
    if os.geteuid() == 0:
        raise ValueError('release export must not run as root')
    source = Path(source).resolve()
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('release commit must be a full lowercase SHA-1')
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null', GIT_NO_REPLACE_OBJECTS='1')
    git = ['/usr/bin/git', '-c', 'core.fsmonitor=false', '-C', str(source)]
    def run(*args):
        return subprocess.run([*git, *args], env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, check=True).stdout
    run('fsck', '--strict', '--no-dangling')
    if run('cat-file', '-t', revision).strip() != b'commit':
        raise ValueError('revision must name a commit')
    listing = run('ls-tree', '-rz', '--full-tree', revision, '--',
                  'dashboard', 'db', 'config', 'web', 'deploy')
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w', format=tarfile.USTAR_FORMAT) as tar:
        for entry in listing.split(b'\0'):
            if not entry:
                continue
            meta, raw_name = entry.split(b'\t', 1)
            mode, kind, oid = meta.split(b' ')
            name = raw_name.decode('utf-8')
            if (mode not in (b'100644', b'100755') or kind != b'blob'
                    or not name.startswith(PREFIXES)
                    or any(x in ('', '.', '..') for x in name.split('/'))):
                raise ValueError('unsupported release entry')
            data = run('cat-file', 'blob', oid.decode('ascii'))
            if hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest().encode() != oid:
                raise ValueError('blob hash mismatch')
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755 if mode == b'100755' else 0o644
            info.mtime = 0
            tar.addfile(info, io.BytesIO(data))
    return output.getvalue()


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: export.py CHECKOUT COMMIT')
    try:
        sys.stdout.buffer.write(export(sys.argv[1], sys.argv[2]))
    except (ValueError, subprocess.SubprocessError, OSError, UnicodeError):
        raise SystemExit('release export refused')


if __name__ == '__main__':
    main()
