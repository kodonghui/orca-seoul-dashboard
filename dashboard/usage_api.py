"""Read per-bucket resource statistics."""
from .metrics import RANGES, iso
from pathlib import Path

RSS_NOTE='작업공간별 메모리는 프로세스 RSS 합이라 공유 메모리 때문에 합이 서버 사용량보다 클 수 있습니다'


def bucket(row):
    path=row['path']
    home=str(Path.home())
    if path and path.startswith(home+'/'): path='~'+path[len(home):]
    return {'bucketId':row['bucket_id'],'kind':row['kind'],'label':row['label'],'projectName':row['project_name'],'botName':row['bot_name'],'path':path,'removedAt':iso(row['removed_at']) if row['removed_at'] else None,'workspaceId':row['workspace_id'] if not row['removed_at'] else None}

BASE='''SELECT b.*,w.path,w.removed_at,p.name AS project_name,bot.name AS bot_name
        FROM usage_bucket b LEFT JOIN workspace w ON b.workspace_id=w.workspace_id
        LEFT JOIN project p ON w.repo_id=p.repo_id LEFT JOIN bot ON w.bot_id=bot.bot_id'''


def ranking(db,period,sort,now):
    rows=db.execute(BASE).fetchall(); items=[]; latest=None
    for row in rows:
        stats=db.execute('SELECT AVG(cpu_pct),AVG(rss_bytes),MAX(rss_bytes),MAX(ts) FROM usage_sample WHERE bucket_id=? AND ts>=?',(row['bucket_id'],int(now)-RANGES[period])).fetchone()
        if stats[3] is None: continue
        item=bucket(row); item.update(cpuPctAvg=stats[0],rssBytesAvg=int(stats[1]),rssBytesMax=stats[2]); items.append(item)
        latest=max(latest or stats[3],stats[3])
    items.sort(key=lambda x:x['cpuPctAvg' if sort=='cpu' else 'rssBytesAvg'],reverse=True)
    return {'range':period,'sort':sort,'asOf':iso(latest) if latest else None,'rssNote':RSS_NOTE,'items':items}


def detail(db,ident,period,now):
    row=db.execute(BASE+' WHERE b.bucket_id=?',(ident,)).fetchone()
    if not row: return None
    step=3600 if period=='90d' else 600 if period in ('7d','14d') else 60
    table='usage_hourly' if step==3600 else 'usage_sample'
    ts='hour_ts' if step==3600 else 'ts'
    cpu='cpu_pct_avg' if step==3600 else 'cpu_pct'
    rss='rss_bytes_avg' if step==3600 else 'rss_bytes'
    start=(int(now)-RANGES[period])//step*step+step; end=int(now)//step*step
    maxima=',MAX(cpu_pct_max),MAX(rss_bytes_max)' if step==3600 else ''
    cpu_expr=f'CASE WHEN COUNT(*)>=10 THEN AVG({cpu}) ELSE NULL END' if step==600 else f'AVG({cpu})'
    rss_expr=f'CASE WHEN COUNT(*)>=10 THEN AVG({rss}) ELSE NULL END' if step==600 else f'AVG({rss})'
    data={r[0]:r[1:] for r in db.execute(f'SELECT ({ts}/?)*?,{cpu_expr},{rss_expr}{maxima} FROM {table} WHERE bucket_id=? AND {ts}>=? AND {ts}<=? GROUP BY 1',(step,step,ident,start,min(end+step-1,int(now))))}
    times=list(range(start,end+1,step))[:2160 if period=='90d' else 2016]
    lines=[{'key':key,'label':label,'unit':unit,'t':[iso(t) for t in times],'v':[data[t][index] if t in data else None for t in times]} for index,(key,label,unit) in enumerate([('cpu','CPU','pct'),('rss','메모리(RSS 합)','bytes')])]
    if step==3600:
        for index,line in enumerate(lines):
            line['vMax']=[data[t][index+2] if t in data else None for t in times]
    return {'bucket':bucket(row),'range':period,'resolution':{60:'1m',600:'10m',3600:'1h'}[step],'series':lines}
