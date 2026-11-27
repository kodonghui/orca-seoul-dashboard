"""Read host counters without treating missing data as zero."""
import os
from pathlib import Path


def read_text(path):
    try:
        return Path(path).read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return None


def cpu_counters(text):
    try:
        line = next(line for line in text.splitlines() if line.startswith('cpu '))
        values = [int(x) for x in line.split()[1:9]]
        if len(values) < 8:
            return None
        return values
    except (AttributeError, ValueError, StopIteration):
        return None


def cpu_percent(previous, current):
    if previous is None or current is None:
        return {}
    delta = [b-a for a, b in zip(previous, current)]
    total = sum(delta)
    if len(delta) != 8 or total <= 0 or any(v < 0 for v in delta):
        return {}
    return {'cpu_user_pct': 100*(delta[0]+delta[1])/total,
            'cpu_system_pct': 100*(delta[2]+delta[5]+delta[6])/total,
            'cpu_iowait_pct': 100*delta[4]/total,
            'cpu_steal_pct': 100*delta[7]/total,
            'cpu_busy_pct': 100*(total-delta[3]-delta[4])/total}


def sample(proc='/proc', disk='/'):
    proc = Path(proc)
    result = {}
    try:
        mem = dict(line.split(':', 1) for line in read_text(proc/'meminfo').splitlines() if ':' in line)
        for key, name in [('MemTotal','mem_total_bytes'), ('MemAvailable','mem_available_bytes')]:
            result[name] = int(mem[key].split()[0])*1024
    except (AttributeError, KeyError, ValueError):
        pass
    for kind, prefix in [('cpu','cpu'), ('memory','mem'), ('io','io')]:
        try:
            for line in read_text(proc/'pressure'/kind).splitlines():
                fields = line.split()
                values = dict(field.split('=', 1) for field in fields[1:])
                for interval in (('avg10','avg60','avg300') if kind == 'cpu' and fields[0] == 'some' else ('avg60',)):
                    column = f'psi_{prefix}_{fields[0]}_{interval}'
                    if fields[0] in ('some','full') and not (kind == 'cpu' and fields[0] == 'full'):
                        result[column] = float(values[interval])
        except (AttributeError, KeyError, ValueError):
            pass
    try:
        result.update(zip(('load1','load5','load15'), map(float, read_text(proc/'loadavg').split()[:3])))
    except (AttributeError, ValueError):
        pass
    try:
        stat = os.statvfs(disk)
        result.update(disk_total_bytes=stat.f_blocks*stat.f_frsize,
                      disk_used_bytes=(stat.f_blocks-stat.f_bfree)*stat.f_frsize,
                      disk_avail_bytes=stat.f_bavail*stat.f_frsize,
                      inode_used_pct=100*(stat.f_files-stat.f_ffree)/stat.f_files if stat.f_files else None)
    except OSError:
        pass
    try:
        vm = dict(line.split() for line in read_text(proc/'vmstat').splitlines() if len(line.split()) == 2)
        result['oom_kill_total'] = int(vm['oom_kill'])
    except (AttributeError, KeyError, ValueError):
        pass
    return result, cpu_counters(read_text(proc/'stat'))


def networks(text):
    result = {}
    if text is None:
        return result
    for line in text.splitlines():
        if ':' not in line:
            continue
        name, raw = line.split(':', 1)
        name = name.strip()
        if name not in ('eth0', 'tailscale0'):
            continue
        try:
            parts = raw.split()
            result[name] = (int(parts[0]), int(parts[8]))
        except (ValueError, IndexError):
            continue
    return result


def record(db, ts, values, counters, previous, net, prev_net):
    values = dict(values, **cpu_percent(previous, counters))
    columns = ['ts'] + list(values)
    db.execute(f"INSERT INTO host_sample ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", [ts]+list(values.values()))
    for name, (rx, tx) in net.items():
        old = prev_net.get(name)
        elapsed = ts-old[0] if old else 0
        rates = ((rx-old[1])/elapsed if elapsed > 0 and rx >= old[1] else None,
                 (tx-old[2])/elapsed if elapsed > 0 and tx >= old[2] else None) if old else (None, None)
        db.execute('INSERT INTO net_sample VALUES (?,?,?,?,?,?)', (ts,name,rx,tx,*rates))
    db.commit()
