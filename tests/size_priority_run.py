"""Observe the next natural size job's nice and I/O class in a test process tree."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def children(pid):
    try:return [int(x) for x in (Path('/proc')/str(pid)/'task'/str(pid)/'children').read_text().split()]
    except (OSError,ValueError):return []


def descendants(pid):
    found=set();pending=[pid]
    while pending:
        current=pending.pop()
        if current in found:continue
        found.add(current);pending.extend(children(current))
    return found


def main():
    if len(sys.argv)!=2:raise SystemExit('supply the disposable resource runner PID')
    root=int(sys.argv[1]);target=(int(time.time())//1800+1)*1800
    while time.time()<target-5:
        if not Path('/proc',str(root)).exists():raise SystemExit('resource runner stopped')
        time.sleep(min(30,max(.1,target-5-time.time())))
    deadline=target+40
    while time.time()<deadline and Path('/proc',str(root)).exists():
        for pid in descendants(root):
            try:
                proc=Path('/proc')/str(pid);command=(proc/'cmdline').read_bytes()
                if b'dashboard.sizes' not in command:continue
                stat=(proc/'stat').read_text();fields=stat[stat.rindex(')')+2:].split();nice=int(fields[16])
                output=subprocess.run(['ionice','-p',str(pid)],capture_output=True,text=True,timeout=2,check=True).stdout.strip()
                result={'status':'pass' if nice==19 and output.lower()=='idle' else 'fail','nice':nice,'ioClass':output,'observedAt':int(time.time())}
                print(json.dumps(result));return 0 if result['status']=='pass' else 1
            except (OSError,ValueError,IndexError,subprocess.SubprocessError):continue
        time.sleep(.2)
    raise SystemExit('scheduled size process not observed')

if __name__=='__main__':sys.exit(main())
