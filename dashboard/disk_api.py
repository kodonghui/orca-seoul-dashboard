"""Disk breakdown and cleanup read model."""
import json
import time
from pathlib import Path
from .server import iso

LABELS={'workspace':'작업공간','bot_home':'봇 홈','claude_sessions':'Claude 기록','codex_sessions':'Codex 기록','orca_config':'Orca 설정','tmp':'임시 파일','unattributed':'귀속 불명','other_system':'그 밖의 시스템'}


def disk(db, summary):
    sample=db.execute('SELECT * FROM host_sample ORDER BY ts DESC LIMIT 1').fetchone()
    def sample_val(key): return sample[key] if sample else None
    used=sample_val('disk_used_bytes'); total=sample_val('disk_total_bytes'); avail=sample_val('disk_avail_bytes')
    card=summary['cards']['disk']
    usage={'usedBytes':used,'totalBytes':total,'availBytes':avail,'usedPct':card['usedPct'],'inodeUsedPct':sample_val('inode_used_pct'),'level':card['level'],'measuredAt':card['measuredAt']}
    f=db.execute('SELECT * FROM disk_forecast ORDER BY computed_at DESC LIMIT 1').fetchone()
    if f:
        eta=f['eta_90_at']; days=(eta-time.time())/86400 if eta is not None else None
        lvl='critical' if f['status']=='already_over' or (days is not None and days<=7) else 'warning' if days is not None and days<=30 else 'ok'
        forecast={'status':f['status'],'historyDays':f['history_days'],'growthBytesPerDay':f['growth_bytes_per_day'],'eta90At':iso(eta),'level':lvl,'computedAt':iso(f['computed_at'])}
    else: forecast={'status':'insufficient_history','historyDays':0,'growthBytesPerDay':None,'eta90At':None,'level':'ok','computedAt':None}
    rows=db.execute('SELECT * FROM folder_size').fetchall(); grouped={k:[] for k in LABELS if k!='other_system'}
    for r in rows:
        # chat-scratch is already contained in the measured Orca configuration.
        if r['path']==str(Path.home()/'.config/orca/chat-scratch'): continue
        cat='workspace' if r['category']=='bare_repo' else r['category']
        if cat in grouped: grouped[cat].append(r)
    cats=[]; complete=True; sumbytes=0
    for name,entries in grouped.items():
        valid=[r for r in entries if r['bytes'] is not None]
        amount=sum(r['bytes'] for r in valid) if entries and len(valid)==len(entries) else None
        if amount is None: complete=False
        else: sumbytes+=amount
        tops=[]
        if name!='tmp':
            for r in sorted(valid,key=lambda x:x['bytes'],reverse=True)[:5]:
                path=r['path']; home=str(Path.home()); display='~'+path[len(home):] if path.startswith(home+'/') else path
                top={'label':Path(path).name,'path':display,'bytes':r['bytes']}
                if r['owner_repo_id']: top['repoId']=r['owner_repo_id']
                tops.append(top)
        dates=[r['measured_at'] for r in entries if r['measured_at'] is not None]
        cats.append({'category':name,'label':LABELS[name],'bytes':amount,'pct':min(100,100*amount/used) if amount is not None and used else None,'measuredAt':iso(min(dates)) if dates else None,'top':tops})
    other=max(0,used-sumbytes) if complete and used is not None else None
    cats.append({'category':'other_system','label':LABELS['other_system'],'bytes':other,'pct':100*other/used if other is not None and used else None,'measuredAt':None,'top':[]})
    applied=db.execute('SELECT * FROM cleanup_run WHERE applied=1 ORDER BY run_at DESC LIMIT 1').fetchone()
    dry=db.execute('SELECT * FROM cleanup_run WHERE applied=0 ORDER BY run_at DESC LIMIT 1').fetchone()
    a={'at':iso(applied['run_at']),'freedBytes':applied['freed_bytes'],'categories':json.loads(applied['categories_json'] or '{}'),'worktreesRemovedCount':applied['worktrees_removed_count']} if applied else None
    d={'at':iso(dry['run_at']),'plannedBytes':dry['planned_bytes']} if dry and dry['planned_bytes'] is not None else None
    return {'usage':usage,'forecast':forecast,'breakdown':{'consistent':not (complete and used is not None and sumbytes>used),'categories':cats},'cleanup':{'lastApplied':a,'lastDryRun':d,'schedule':'이틀마다 04:00 KST'}}
