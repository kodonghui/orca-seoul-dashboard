"""Sequential size measurement, without following symlinks or other filesystems."""
import argparse
import os
import re
import stat
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from . import storage, jobs


def open_directory(path):
    """Open each directory component without following symlinks."""
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        for part in Path(os.path.abspath(path)).parts[1:]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd);fd=child
        return fd
    except BaseException:
        os.close(fd);raise


def measure(path, timeout=600, clock=time.monotonic):
    deadline=clock()+timeout
    try:
        root=os.lstat(path)
    except FileNotFoundError:
        return 'gone',None,None,None
    except OSError:
        return 'partial',0,0,None
    size=root.st_size;count=1;newest=root.st_mtime;partial=False
    if not stat.S_ISDIR(root.st_mode):
        return 'ok',size,count,int(newest)
    stack=[]
    try:
        try:
            fd=open_directory(path); info=os.fstat(fd)
            if (info.st_dev,info.st_ino)!=(root.st_dev,root.st_ino):
                os.close(fd);return 'partial',0,0,None
            stack.append((fd,os.scandir(fd)))
        except OSError:
            return 'partial',0,0,None
        while stack:
            if clock()>deadline:return 'timeout',None,None,None
            fd,entries=stack[-1]
            try:
                entry=next(entries)
            except StopIteration:
                entries.close();os.close(fd);stack.pop();continue
            except OSError:
                partial=True;entries.close();os.close(fd);stack.pop();continue
            try:
                info=entry.stat(follow_symlinks=False)
                if info.st_dev != root.st_dev:continue
                size+=info.st_size;count+=1;newest=max(newest,info.st_mtime)
                if stat.S_ISDIR(info.st_mode):
                    if len(stack)>=256:
                        partial=True;continue
                    child=os.open(entry.name,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW,dir_fd=fd)
                    opened=os.fstat(child)
                    if (opened.st_dev,opened.st_ino)!=(info.st_dev,info.st_ino):
                        os.close(child);partial=True;continue
                    try: stack.append((child,os.scandir(child)))
                    except BaseException: os.close(child);raise
            except OSError:
                partial=True
        return ('partial' if partial else 'ok'),size,count,int(newest)
    finally:
        for fd,entries in stack:
            entries.close();os.close(fd)


def targets(db):
    seen=set()
    def emit(path, category, repo=None, bot=None, workspace=None):
        if path and path not in seen:
            seen.add(path); return (path,category,repo,bot,workspace)
        return None
    for row in db.execute('SELECT path,kind,repo_id,bot_id,workspace_id FROM workspace WHERE removed_at IS NULL'):
        item=emit(row['path'],'bot_home' if row['bot_id'] else 'workspace',row['repo_id'],row['bot_id'],row['workspace_id'])
        if item: yield item
    for row in db.execute('SELECT bare_repo_path,repo_id FROM project WHERE removed_at IS NULL'):
        item=emit(row['bare_repo_path'],'bare_repo',row['repo_id'])
        if item: yield item
    home=Path.home()
    workspace_rows=db.execute('SELECT path,repo_id FROM workspace WHERE repo_id IS NOT NULL').fetchall()
    prefixes=sorted([(re.sub(r'[^A-Za-z0-9]', '-',row['path']),row['repo_id']) for row in workspace_rows],key=lambda x:len(x[0]),reverse=True)
    for entry in (home/'.claude/projects').glob('*'):
        match=next((repo for prefix,repo in prefixes if entry.name==prefix or entry.name.startswith(prefix+'-')),None)
        item=emit(str(entry),'claude_sessions',match)
        if item: yield item
    for path,category in [(home/'.codex/sessions','codex_sessions'),(home/'.config/orca','orca_config'),(home/'.config/orca/chat-scratch','unattributed'),(Path('/tmp'),'tmp'),(home/'.local/share/orca/workspaces/item202-standalone','unattributed'),(home/'.local/share/orca/workspaces/item202-history','unattributed')]:
        item=emit(str(path),category)
        if item: yield item


def prepare(db):
    planned=list(targets(db))
    with db:
        for path,category,repo,bot,workspace in planned:
            db.execute('''INSERT INTO folder_size(path,category,owner_repo_id,owner_bot_id,workspace_id,status) VALUES (?,?,?,?,?,'pending')
                          ON CONFLICT(path) DO UPDATE SET category=excluded.category,owner_repo_id=excluded.owner_repo_id,owner_bot_id=excluded.owner_bot_id,workspace_id=excluded.workspace_id''',
                       (path,category,repo,bot,workspace))
    return planned


def run(db):
    planned=prepare(db)
    sizes={r['path']: r['bytes'] or 0 for r in db.execute('SELECT path,bytes FROM folder_size')}
    planned.sort(key=lambda item:sizes.get(item[0],0),reverse=True)
    for path,category,repo,bot,workspace in planned:
        started=time.monotonic()
        status,size,count,newest=measure(path)
        now=int(time.time())
        # A timeout retains the previous measurement and changes only its status.
        old=db.execute('SELECT bytes,file_count,newest_mtime,measured_at FROM folder_size WHERE path=?',(path,)).fetchone()
        measured=now
        if status=='timeout' and old:
            size,count,newest,measured=tuple(old)
        db.execute('''INSERT INTO folder_size(path,category,owner_repo_id,owner_bot_id,workspace_id,bytes,file_count,newest_mtime,status,measured_at,duration_ms)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(path) DO UPDATE SET category=excluded.category,owner_repo_id=excluded.owner_repo_id,owner_bot_id=excluded.owner_bot_id,workspace_id=excluded.workspace_id,bytes=excluded.bytes,file_count=excluded.file_count,newest_mtime=excluded.newest_mtime,status=excluded.status,measured_at=excluded.measured_at,duration_ms=excluded.duration_ms''',
                   (path,category,repo,bot,workspace,size,count,newest,status,measured,int((time.monotonic()-started)*1000)))
        if size is not None and status in ('ok','partial'):
            day=datetime.fromtimestamp(now,timezone(timedelta(hours=9))).date().isoformat()
            db.execute('INSERT OR REPLACE INTO folder_size_daily(day,path,category,bytes) VALUES (?,?,?,?)',(day,path,category,size))
        db.commit()


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--db',required=True); args=parser.parse_args()
    db=storage.initialize(args.db)
    try: jobs.run_job(db,'sizes',lambda:run(db),'internal')
    finally: db.close()

if __name__=='__main__': main()
