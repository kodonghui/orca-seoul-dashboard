"""Independent jobs update their status without exposing raw exceptions."""
from datetime import datetime, timezone
import json
import subprocess
import time
from pathlib import Path


def run_job(db, job, callback, error):
    started = int(time.time())
    begin = time.monotonic()
    db.execute('''INSERT INTO collector_job(job,last_started_at) VALUES (?,?)
                  ON CONFLICT(job) DO UPDATE SET last_started_at=excluded.last_started_at''', (job,started))
    db.commit()
    try:
        warning=callback()
    except Exception:
        db.rollback()
        db.execute('UPDATE collector_job SET last_error_code=?,last_error_at=?,last_duration_ms=? WHERE job=?',
                   (error, int(time.time()), int((time.monotonic()-begin)*1000), job))
    else:
        if warning not in ('duplicate_path','mapping_unknown'):
            warning=None
        db.execute('UPDATE collector_job SET last_ok_at=?,last_error_code=?,last_error_at=CASE WHEN ? IS NULL THEN last_error_at ELSE ? END,last_duration_ms=? WHERE job=?',
                   (int(time.time()),warning,warning,int(time.time()),int((time.monotonic()-begin)*1000),job))
    db.commit()


def cleanup(db, path=None):
    path = Path(path) if path else Path.home()/'.local/state/seoul-cleanup/runs.jsonl'
    if not path.exists():
        with db:
            db.execute('DELETE FROM cleanup_run')
        return
    last = {}
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            try:
                item = json.loads(line)
                if type(item['apply']) is not bool:
                    continue
                parsed=datetime.fromisoformat(item['at'])
                if parsed.utcoffset() is None: continue
                timestamp = int(parsed.timestamp())
                applied = int(item['apply'])
                freed = item['freed_bytes'] if applied else 0
                planned = item.get('planned_bytes') if applied else item['planned_bytes']
                categories = item['categories'] if applied else item.get('categories',{})
                removed = item['worktrees_removed'] if applied else item.get('worktrees_removed',[])
                if type(freed) is not int or freed < 0 or (planned is not None and (type(planned) is not int or planned < 0)) or not isinstance(categories, dict) or not isinstance(removed, list):
                    continue
                categories = {str(k): {'count': v.get('count', 0), 'bytes': v.get('bytes', 0)}
                              for k,v in categories.items() if k in {'tmp','scratch','cache','logs','worktrees'}
                              and isinstance(v,dict) and type(v.get('count',0)) is int and type(v.get('bytes',0)) is int
                              and v.get('count',0)>=0 and v.get('bytes',0)>=0}
                if not applied:
                    freed = 0
                last[applied] = (timestamp, applied, freed, planned, json.dumps(categories, ensure_ascii=False), len(removed))
            except (ValueError, TypeError, KeyError, json.JSONDecodeError):
                continue
    with db:
        db.execute('DELETE FROM cleanup_run')
        for row in last.values():
            db.execute('INSERT OR IGNORE INTO cleanup_run(run_at,applied,freed_bytes,planned_bytes,categories_json,worktrees_removed_count) VALUES (?,?,?,?,?,?)', row)


def failed_units(db, execute=subprocess.run):
    entries = []
    for scope, args in [('system', []), ('user', ['--user'])]:
        result = execute(['systemctl', *args, '--failed', '--plain', '--no-legend', '--no-pager'], capture_output=True, text=True, timeout=30, check=True)
        for line in result.stdout.splitlines():
            fields = line.lstrip('● ').split()
            if fields:
                failed_since=None
                try:
                    detail=execute(['systemctl',*args,'show',fields[0],'--property=InactiveEnterTimestamp','--value'],capture_output=True,text=True,timeout=5,check=True).stdout.strip()
                    failed_since=int(datetime.strptime(detail,'%a %Y-%m-%d %H:%M:%S %Z').replace(tzinfo=timezone.utc).timestamp())
                except (ValueError,subprocess.SubprocessError,OSError):
                    pass
                entries.append((scope, fields[0], failed_since))
    with db:
        db.execute('DELETE FROM failed_unit')
        db.executemany('INSERT INTO failed_unit(scope,unit,failed_since) VALUES (?,?,?)', entries)
