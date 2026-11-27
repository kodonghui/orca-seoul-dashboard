"""Refresh the Orca catalogue atomically, preserving removed entities."""
import json
import hashlib
import os
import subprocess
from pathlib import Path
from . import files


def cli(kind):
    result=subprocess.run(['orca',kind,'list','--json'],capture_output=True,text=True,timeout=30,check=True)
    value=json.loads(result.stdout)
    if value.get('ok') is not True or not isinstance(value.get('result',{}).get(kind+'s'),list):
        raise ValueError('bad cli response')
    return value['result'][kind+'s']


def bot_homes(base=None):
    base=Path(base or Path.home()/'.orca/bots')
    found={}
    for p in base.glob('*/bot.json'):
        try:
            canonical=Path(os.path.realpath(p.parent,strict=True))
            fd,info=files.safe_open(canonical,'bot.json',allowed_roots=[base])
            try:
                if info.st_size>65536:continue
                with os.fdopen(fd,'r',encoding='utf-8',closefd=False) as stream:
                    data=json.load(stream)
            finally:os.close(fd)
            if isinstance(data.get('id'),str): found[data['id']]=(p.parent.name,str(canonical))
        except (OSError,ValueError,TypeError,files.Unavailable,files.InvalidPath):
            continue
    return found


def refresh(db, now, repos=None, worktrees=None, bots=None, homes=None, mapping=None, allowed_roots=None):
    repos = cli('repo') if repos is None else repos
    worktrees = cli('worktree') if worktrees is None else worktrees
    bots = cli('bot') if bots is None else bots
    homes = bot_homes() if homes is None else homes
    allowed_roots=allowed_roots if allowed_roots is not None else (Path.home()/'.local/share/orca/workspaces',Path.home()/'orca/workspaces')
    # Validate entire input before replacing any current catalogue.
    if not all(isinstance(x,list) for x in (repos,worktrees,bots)):
        raise ValueError('invalid catalogue')
    warning = None
    with db:
        db.execute('UPDATE workspace SET removed_at=COALESCE(removed_at,?)',(now,))
        db.execute('UPDATE project SET removed_at=COALESCE(removed_at,?)',(now,))
        db.execute('UPDATE bot SET removed_at=COALESCE(removed_at,?)',(now,))
        for repo in repos:
            if repo.get('kind') != 'git': continue
            rid, path, name = repo['id'], repo['path'], repo['displayName']
            db.execute('''INSERT INTO project(repo_id,name,registered_path,first_seen_at,last_seen_at) VALUES (?,?,?,?,?)
                          ON CONFLICT(repo_id) DO UPDATE SET name=excluded.name,registered_path=excluded.registered_path,last_seen_at=excluded.last_seen_at,removed_at=NULL''',(rid,name,path,now,now))
        for item in worktrees:
            if item.get('hostId') != 'local' or not files.allowed_root(item.get('path',''),allowed_roots): continue
            path=os.path.realpath(item['path'],strict=True)
            rid=item.get('repoId')
            if not db.execute('SELECT 1 FROM project WHERE repo_id=? AND removed_at IS NULL',(rid,)).fetchone(): continue
            if item.get('isBare'):
                db.execute('UPDATE project SET bare_repo_path=? WHERE repo_id=?',(path,rid)); continue
            wid='wt:'+hashlib.sha256(item['id'].encode('utf-8')).hexdigest(); name=item.get('displayName') or os.path.basename(path)
            existing=db.execute('SELECT workspace_id FROM workspace WHERE path=?',(path,)).fetchone()
            if existing and existing['workspace_id'] != wid:
                warning = 'duplicate_path'
                continue
            db.execute('''INSERT INTO workspace(workspace_id,kind,repo_id,path,branch,display_name,is_archived,last_activity_at,first_seen_at,last_seen_at)
                          VALUES (?,'worktree',?,?,?,?,?,?,?,?) ON CONFLICT(workspace_id) DO UPDATE SET repo_id=excluded.repo_id,path=excluded.path,branch=excluded.branch,display_name=excluded.display_name,is_archived=excluded.is_archived,last_activity_at=excluded.last_activity_at,last_seen_at=excluded.last_seen_at,removed_at=NULL''',
                       (wid,rid,path,item.get('branch'),name,int(bool(item.get('isArchived'))),int(item.get('lastActivityAt',0)/1000) or None,now,now))
            db.execute("INSERT OR IGNORE INTO usage_bucket(kind,workspace_id,label) VALUES ('workspace',?,?)",(wid,name))
        for bot in bots:
            bid=bot['id']
            if bid not in homes: continue
            slug,path=homes[bid]; wid='bot:'+bid; name=bot['name']
            bot_base=Path.home()/'.orca/bots'
            if not files.allowed_root(path,[bot_base]): continue
            db.execute('''INSERT INTO bot(bot_id,slug,name,home_path,first_seen_at,last_seen_at) VALUES (?,?,?,?,?,?)
                          ON CONFLICT(bot_id) DO UPDATE SET slug=excluded.slug,name=excluded.name,home_path=excluded.home_path,last_seen_at=excluded.last_seen_at,removed_at=NULL''',(bid,slug,name,path,now,now))
            db.execute('''INSERT INTO workspace(workspace_id,kind,bot_id,path,display_name,first_seen_at,last_seen_at) VALUES (?,'folder',?,?,?,?,?)
                          ON CONFLICT(workspace_id) DO UPDATE SET bot_id=excluded.bot_id,path=excluded.path,display_name=excluded.display_name,last_seen_at=excluded.last_seen_at,removed_at=NULL''',(wid,bid,path,name,now,now))
            db.execute("INSERT OR IGNORE INTO usage_bucket(kind,workspace_id,label) VALUES ('workspace',?,?)",(wid,name))
        db.execute('UPDATE bot SET linked_repo_id=NULL')
        for bot_name,project_name in (mapping or {}).items():
            matched=db.execute('SELECT repo_id FROM project WHERE name=? AND removed_at IS NULL',(project_name,)).fetchall()
            bot_exists=db.execute('SELECT 1 FROM bot WHERE name=? AND removed_at IS NULL',(bot_name,)).fetchone()
            if len(matched)==1 and bot_exists:
                db.execute('UPDATE bot SET linked_repo_id=? WHERE name=? AND removed_at IS NULL',(matched[0]['repo_id'],bot_name))
            else:
                warning=warning or 'mapping_unknown'
    return warning
