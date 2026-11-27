"""Export only the reviewed commit's tracked deployment files."""
import re
import subprocess
import sys
from pathlib import Path


def export(source,revision):
    source=Path(source).resolve()
    if not re.fullmatch(r'[0-9a-f]{40}',revision):
        raise ValueError('release commit must be a full lowercase SHA-1')
    git=['git','-c',f'safe.directory={source}','-C',str(source)]
    head=subprocess.run([*git,'rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip()
    dirty=subprocess.run([*git,'status','--porcelain','--untracked-files=no'],capture_output=True,text=True,check=True).stdout
    if head!=revision or dirty:
        raise ValueError('checkout is dirty or does not match the approved commit')
    return subprocess.run([*git,'archive','--format=tar',revision,'dashboard','db','config','web','deploy'],capture_output=True,check=True).stdout


def main():
    if len(sys.argv)!=3:raise SystemExit('usage: export.py CHECKOUT COMMIT')
    try:sys.stdout.buffer.write(export(sys.argv[1],sys.argv[2]))
    except (ValueError,subprocess.SubprocessError,OSError):raise SystemExit('release export refused')

if __name__=='__main__':main()
