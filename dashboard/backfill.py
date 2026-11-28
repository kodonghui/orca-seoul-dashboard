"""Import available sysstat history once, without inventing missing metrics."""
import csv
import glob
import io
import subprocess
import time
from datetime import datetime, timezone


def parse(text, cutoff, now):
    records={}; header=None
    for row in csv.reader(io.StringIO(text),delimiter=';'):
        if not row: continue
        if row[0].startswith('#'):
            header=[row[0].lstrip('# ').strip(),*row[1:]]
            continue
        if header is None or len(row)!=len(header): continue
        fields=dict(zip(header,row))
        try:
            ts=int(datetime.strptime(fields['timestamp'],'%Y-%m-%d %H:%M:%S UTC').replace(tzinfo=timezone.utc).timestamp())
            ts=round(ts/60)*60
            if not cutoff<=ts<=now: continue
            values=records.setdefault(ts,{})
            if fields.get('CPU')=='-1':
                values.update(cpu_user_pct=float(fields['%user'])+float(fields['%nice']),cpu_system_pct=float(fields['%system']),cpu_iowait_pct=float(fields['%iowait']),cpu_steal_pct=float(fields['%steal']))
                values['cpu_busy_pct']=max(0,100-float(fields['%idle'])-float(fields['%iowait']))
            elif 'kbavail' in fields:
                values['mem_available_bytes']=int(float(fields['kbavail'])*1024)
        except (ValueError,KeyError,OverflowError):
            continue
    return records


def backfill(db, now=None, paths=None, execute=subprocess.run):
    if db.execute('SELECT 1 FROM host_sample LIMIT 1').fetchone(): return 0
    now=int(time.time()) if now is None else now
    paths=glob.glob('/var/log/sysstat/sa[0-9][0-9]') if paths is None else paths
    records={}
    for path in paths:
        try:
            result=execute(['sadf','-d',str(path),'--','-u','-r'],capture_output=True,text=True,timeout=30,check=True)
            for ts,values in parse(result.stdout,now-7*86400,now).items(): records.setdefault(ts,{}).update(values)
        except (OSError,subprocess.SubprocessError):
            continue
    with db:
        for ts,values in sorted(records.items()):
            if not values: continue
            cols=['ts','source',*values]
            db.execute(f"INSERT OR IGNORE INTO host_sample ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",[ts,'sysstat',*values.values()])
    return len(records)
