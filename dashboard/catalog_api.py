"""Read catalogue and latest size measurements."""
from pathlib import Path
from .server import iso


def short(path):
    if path is None: return None
    home=str(Path.home())
    return '~'+path[len(home):] if path.startswith(home+'/') else path


def stamp(db):
    row=db.execute("SELECT last_ok_at FROM collector_job WHERE job='catalog'").fetchone()
    return iso(row[0]) if row else None


def projects(db):
    items=[]
    for repo in db.execute('SELECT * FROM project WHERE removed_at IS NULL').fetchall():
        ws=db.execute('SELECT * FROM workspace WHERE repo_id=? AND removed_at IS NULL',(repo['repo_id'],)).fetchall()
        sizes=db.execute('SELECT * FROM folder_size WHERE owner_repo_id=?',(repo['repo_id'],)).fetchall()
        # Unknown size is never reported as zero.
        expected={x['path'] for x in ws}
        if repo['bare_repo_path']: expected.add(repo['bare_repo_path'])
        measured_paths={x['path'] for x in sizes if x['bytes'] is not None}
        amount=sum(x['bytes'] for x in sizes) if sizes and all(x['bytes'] is not None for x in sizes) and expected.issubset(measured_paths) else None
        dates=[x['measured_at'] for x in sizes if x['measured_at'] is not None]
        newest=[x['newest_mtime'] for x in sizes if x['newest_mtime'] is not None]
        names=[x[0] for x in db.execute('SELECT name FROM bot WHERE linked_repo_id=? AND removed_at IS NULL',(repo['repo_id'],))]
        items.append({'repoId':repo['repo_id'],'name':repo['name'],'footprintBytes':amount,'workspaceCount':len(ws),'archivedCount':sum(x['is_archived'] for x in ws),'newestChangeAt':iso(max(newest)) if newest else None,'measuredAt':iso(min(dates)) if dates else None,'botNames':names})
    items.sort(key=lambda x: x['footprintBytes'] if x['footprintBytes'] is not None else -1,reverse=True)
    un=[]
    for row in db.execute("SELECT * FROM folder_size WHERE category IN ('codex_sessions','unattributed') OR (category='claude_sessions' AND owner_repo_id IS NULL)"):
        un.append({'label':Path(row['path']).name,'path':short(row['path']),'bytes':row['bytes'],'status':row['status']})
    return {'catalogAsOf':stamp(db),'items':items,'unattributed':{'bytes':sum(x['bytes'] or 0 for x in un),'items':un}}


def project(db,ident):
    repo=db.execute('SELECT * FROM project WHERE repo_id=?',(ident,)).fetchone()
    if repo is None:return None
    rows=db.execute('SELECT * FROM folder_size WHERE owner_repo_id=?',(ident,)).fetchall()
    paths=[]
    for r in rows:
        workspace=db.execute('SELECT display_name,is_archived FROM workspace WHERE workspace_id=?',(r['workspace_id'],)).fetchone() if r['workspace_id'] else None
        paths.append({'kind':r['category'],'label':workspace['display_name'] if workspace else Path(r['path']).name,'path':short(r['path']),'workspaceId':r['workspace_id'],'archived':bool(workspace['is_archived']) if workspace else False,'bytes':r['bytes'],'newestChangeAt':iso(r['newest_mtime']),'status':r['status'],'measuredAt':iso(r['measured_at'])})
    # A workspace remains visible and browsable before its first size measurement.
    present={p['workspaceId'] for p in paths if p['workspaceId']}
    for ws in db.execute('SELECT * FROM workspace WHERE repo_id=? AND removed_at IS NULL',(ident,)):
        if ws['workspace_id'] not in present:
            paths.append({'kind':'workspace','label':ws['display_name'],'path':short(ws['path']),'workspaceId':ws['workspace_id'],'archived':bool(ws['is_archived']),'bytes':None,'newestChangeAt':None,'status':'pending','measuredAt':None})
    if repo['bare_repo_path'] and not any(p['kind']=='bare_repo' for p in paths):
        paths.append({'kind':'bare_repo','label':'repository.git','path':short(repo['bare_repo_path']),'workspaceId':None,'archived':False,'bytes':None,'newestChangeAt':None,'status':'pending','measuredAt':None})
    bots=[{'botId':r['bot_id'],'name':r['name']} for r in db.execute('SELECT bot_id,name FROM bot WHERE linked_repo_id=? AND removed_at IS NULL',(ident,))]
    size=sum(p['bytes'] for p in paths) if paths and all(p['bytes'] is not None for p in paths) else None
    return {'project':{'repoId':ident,'name':repo['name'],'removedAt':iso(repo['removed_at'])},'footprintBytes':size,'bots':bots,'paths':paths}


def bots(db,now):
    items=[]
    for bot in db.execute('SELECT b.*,p.name AS project_name FROM bot b LEFT JOIN project p ON b.linked_repo_id=p.repo_id WHERE b.removed_at IS NULL').fetchall():
        ws=db.execute('SELECT workspace_id FROM workspace WHERE bot_id=? AND removed_at IS NULL',(bot['bot_id'],)).fetchone()
        size=db.execute('SELECT * FROM folder_size WHERE owner_bot_id=?',(bot['bot_id'],)).fetchone()
        usage=db.execute('SELECT AVG(cpu_pct),AVG(rss_bytes) FROM usage_sample JOIN usage_bucket USING(bucket_id) JOIN workspace USING(workspace_id) WHERE bot_id=? AND ts>=?',(bot['bot_id'],int(now)-3600)).fetchone()
        items.append({'botId':bot['bot_id'],'name':bot['name'],'homePath':short(bot['home_path']),'homeWorkspaceId':ws['workspace_id'] if ws else None,'homeBytes':size['bytes'] if size else None,'newestChangeAt':iso(size['newest_mtime']) if size else None,'linkedProject':{'repoId':bot['linked_repo_id'],'name':bot['project_name']} if bot['linked_repo_id'] and bot['project_name'] else None,'cpuPctAvg1h':usage[0],'rssBytesAvg1h':int(usage[1]) if usage[1] is not None else None})
    return {'catalogAsOf':stamp(db),'items':items}
