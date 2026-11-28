"""Synthetic retention-sized SQLite test; writes only inside a new temporary directory."""
import argparse
import json
from datetime import date,timedelta
import tempfile
from pathlib import Path
from dashboard.storage import initialize


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--buckets',type=int,default=50);parser.add_argument('--output',required=True);args=parser.parse_args()
    if not 1<=args.buckets<=500:raise SystemExit('buckets out of range')
    with tempfile.TemporaryDirectory(prefix='seoul-capacity-') as temp:
        path=Path(temp)/'dashboard.db';db=initialize(path)
        db.execute("INSERT INTO project(repo_id,name,registered_path,first_seen_at,last_seen_at) VALUES ('synthetic','synthetic','/synthetic',0,0)")
        for i in range(args.buckets):
            wid='fixture:'+str(i)
            db.execute("INSERT INTO workspace(workspace_id,kind,repo_id,path,display_name,first_seen_at,last_seen_at) VALUES (?,'worktree','synthetic',?,?,0,0)",(wid,f'/synthetic/{i}',wid))
            db.execute("INSERT INTO usage_bucket(bucket_id,kind,workspace_id,label) VALUES (?,'workspace',?,?)",(i+1,wid,wid))
        db.commit()
        hostcols=['cpu_user_pct','cpu_system_pct','cpu_iowait_pct','cpu_steal_pct','cpu_busy_pct','mem_total_bytes','mem_available_bytes','psi_cpu_some_avg10','psi_cpu_some_avg60','psi_cpu_some_avg300','psi_cpu_full_avg10','psi_cpu_full_avg60','psi_cpu_full_avg300','psi_mem_some_avg10','psi_mem_some_avg60','psi_mem_some_avg300','psi_mem_full_avg10','psi_mem_full_avg60','psi_mem_full_avg300','psi_io_some_avg10','psi_io_some_avg60','psi_io_some_avg300','psi_io_full_avg10','psi_io_full_avg60','psi_io_full_avg300','load1','load5','load15','disk_total_bytes','disk_used_bytes','disk_avail_bytes','inode_used_pct','oom_kill_total']
        hostvals=[12.34,3.45,.22,.14,16.15,24000000000,12000000000]+[1.23]*18+[1.3,1.4,1.5,100000000000,35000000000,60000000000,8.2,2]
        hostsql=f"INSERT INTO host_sample(ts,{','.join(hostcols)}) VALUES ({','.join('?' for _ in range(len(hostcols)+1))})"
        for hour in range(14*24):
            for minute in range(60):
                ts=hour*3600+minute*60
                db.execute(hostsql,[ts,*hostvals])
                db.executemany('INSERT INTO net_sample VALUES(?,?,?,?,?,?)',[(ts,iface,100000000+ts,200000000+ts,123.4,234.5) for iface in ('eth0','tailscale0')])
                db.executemany('INSERT INTO usage_sample VALUES (?,?,?,?,?)',((ts,i+1,1.23+(i%10),100000000+i*1000,3) for i in range(args.buckets)))
            db.commit()
        for hour in range(90*24):
            ts=hour*3600
            db.execute('''INSERT INTO host_hourly(hour_ts,sample_count,cpu_busy_avg,cpu_busy_max,cpu_steal_avg,cpu_steal_max,cpu_iowait_avg,cpu_iowait_max,mem_available_avg,mem_available_min,mem_available_max,psi_cpu_some_avg60_avg,psi_cpu_some_avg60_max,psi_mem_some_avg60_avg,psi_mem_some_avg60_max,psi_io_some_avg60_avg,psi_io_some_avg60_max,load15_avg,load15_max,disk_used_avg,disk_used_max,inode_used_pct_max) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(ts,60,12.3,20.1,.1,.2,.2,.4,12000000000,10000000000,13000000000,1.2,2.3,.2,.3,.1,.2,1.2,2.3,35000000000,36000000000,8.2))
            db.executemany('INSERT INTO net_hourly VALUES(?,?,?,?,?,?,?)',[(ts,iface,60,123.4,234.5,345.6,456.7) for iface in ('eth0','tailscale0')])
            db.executemany('INSERT INTO usage_hourly VALUES(?,?,?,?,?,?,?)',((ts,i+1,60,1.23,4.56,100000000+i*1000,150000000+i*1000) for i in range(args.buckets)))
            if hour%24==23:db.commit()
        for i in range(200):
            path_name=f'/synthetic/workspaces/project-{i:03d}/repository-with-a-realistic-length'
            db.execute("INSERT INTO folder_size(path,category,bytes,file_count,newest_mtime,status,measured_at,duration_ms) VALUES (?,'unattributed',100000000,1000,1,'ok',1,300)",(path_name,))
            db.executemany('INSERT INTO folder_size_daily(day,path,category,bytes) VALUES (?,?,?,?)',(((date(2026,1,1)+timedelta(days=day)).isoformat(),path_name,'unattributed',100000000+day*1000) for day in range(90)))
        db.executemany("INSERT INTO alert(rule_id,level,opened_at,resolved_at,threshold,peak_value,last_value) VALUES ('synthetic','warning',?,?,80,82,75)",((i*8640,i*8640+600) for i in range(900)))
        db.commit();db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        report={'buckets':args.buckets,'rawDays':14,'hourlyDays':90,'usageRows':args.buckets*14*24*60,'folderDailyRows':18000,'closedAlerts':900,'databaseBytes':path.stat().st_size,'walBytes':Path(str(path)+'-wal').stat().st_size,'description':'synthetic full-density host, two network interfaces and bucket series; no actual 90-day operating history'}
        Path(args.output).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));db.close()

if __name__=='__main__':main()
