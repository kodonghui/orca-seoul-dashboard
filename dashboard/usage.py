"""Attribute process CPU and RSS using cwd and parent chains; never read environ."""
import os
from pathlib import Path


def read_processes(proc=Path('/proc'), uid=None):
    uid = os.getuid() if uid is None else uid
    processes = {}
    for path in proc.iterdir():
        if not path.name.isdecimal():
            continue
        try:
            if path.stat().st_uid != uid:
                continue
            raw = (path/'stat').read_text()
            close = raw.rindex(')')
            name = raw[raw.index('(')+1:close]
            fields = raw[close+2:].split()
            pid = int(path.name)
            status = (path/'status').read_text().splitlines()
            rss = next((int(line.split()[1])*1024 for line in status if line.startswith('VmRSS:')), 0)
            try:
                cwd = os.readlink(path/'cwd')
            except OSError:
                cwd = None
            processes[pid] = {'pid': pid, 'name': name, 'ppid': int(fields[1]),
                              'ticks': int(fields[11])+int(fields[12]),
                              'start': int(fields[19]), 'rss': rss, 'cwd': cwd}
        except (OSError, ValueError, IndexError):
            continue
    return processes


def owner(pid, processes, paths, collector_pid):
    if pid == collector_pid:
        return 'collector'
    seen = set()
    current = pid
    orca = False
    for _ in range(32):
        if current in seen or current not in processes:
            break
        seen.add(current)
        p = processes[current]
        cwd = p['cwd']
        if cwd:
            for root, bucket in paths:
                if cwd == root or cwd.startswith(root.rstrip('/') + '/'):
                    return bucket
        if p['name'] == 'orcad' or p['name'].startswith('orca-'):
            orca = True
        current = p['ppid']
    return 'orca_common' if orca else 'system'


def aggregate(processes, previous, paths, elapsed, collector_pid, ticks_per_second=None):
    paths = sorted(paths, key=lambda item: len(item[0]), reverse=True)
    hz = ticks_per_second or os.sysconf('SC_CLK_TCK')
    result = {}
    for pid, p in processes.items():
        bucket = owner(pid, processes, paths, collector_pid)
        value = result.setdefault(bucket, {'cpu_pct': 0.0, 'rss_bytes': 0, 'process_count': 0})
        old = previous.get(pid)
        if old and old['start'] == p['start'] and p['ticks'] >= old['ticks'] and elapsed > 0:
            value['cpu_pct'] += 100 * (p['ticks'] - old['ticks']) / hz / elapsed
        value['rss_bytes'] += p['rss']
        value['process_count'] += 1
    return result


def record(db, ts, previous, elapsed, proc=Path('/proc'), collector_pid=None):
    collector_pid = os.getpid() if collector_pid is None else collector_pid
    rows = db.execute('SELECT path, bucket_id FROM workspace JOIN usage_bucket USING(workspace_id) WHERE removed_at IS NULL').fetchall()
    paths = [(row['path'], row['bucket_id']) for row in rows]
    processes = read_processes(proc)
    totals = aggregate(processes, previous, paths, elapsed, collector_pid)
    with db:
        for kind in ('orca_common', 'system', 'collector'):
            db.execute('INSERT OR IGNORE INTO usage_bucket(kind,label) VALUES (?,?)', (kind, {'orca_common':'Orca 공통','system':'시스템','collector':'수집기'}[kind]))
        ids = {r['kind']: r['bucket_id'] for r in db.execute('SELECT kind,bucket_id FROM usage_bucket WHERE kind != ?', ('workspace',))}
        # A known active bucket with no processes is a real zero, not a missing sample.
        for _,bucket_id in paths:
            totals.setdefault(bucket_id,{'cpu_pct':0.0,'rss_bytes':0,'process_count':0})
        for kind in ids:
            totals.setdefault(kind,{'cpu_pct':0.0,'rss_bytes':0,'process_count':0})
        for key, value in totals.items():
            bucket = ids[key] if isinstance(key, str) else key
            db.execute('INSERT OR IGNORE INTO usage_sample VALUES (?,?,?,?,?)', (ts, bucket, min(600, value['cpu_pct']), value['rss_bytes'], value['process_count']))
    return processes
