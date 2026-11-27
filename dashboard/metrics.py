"""Series from minute samples or hourly summaries, retaining gaps."""
from datetime import datetime, timezone

RANGES={'1h':3600,'24h':86400,'7d':7*86400,'14d':14*86400,'90d':90*86400}
GROUPS={
 'cpu':[('busy','CPU 사용률','pct','cpu_busy_pct','cpu_busy_avg','cpu_busy_max'),('steal','steal','pct','cpu_steal_pct','cpu_steal_avg','cpu_steal_max'),('iowait','I/O 대기','pct','cpu_iowait_pct','cpu_iowait_avg','cpu_iowait_max')],
 'memory':[('available','가용 메모리','bytes','mem_available_bytes','mem_available_avg','mem_available_max')],
 'disk':[('used','사용량','bytes','disk_used_bytes','disk_used_avg','disk_used_max')],
 'psi':[('cpu','CPU 압박','pct','psi_cpu_some_avg60','psi_cpu_some_avg60_avg','psi_cpu_some_avg60_max'),('memory','메모리 압박','pct','psi_mem_some_avg60','psi_mem_some_avg60_avg','psi_mem_some_avg60_max'),('io','I/O 압박','pct','psi_io_some_avg60','psi_io_some_avg60_avg','psi_io_some_avg60_max')],
 'load':[('load15','부하 15분','load','load15','load15_avg','load15_max')],
 'network':[(f'{iface}_{direction}',f'{iface} {direction}','bytes_per_s',f'{iface}:{direction}_bps',f'{iface}:{direction}_bps_avg',f'{iface}:{direction}_bps_max') for iface in ('eth0','tailscale0') for direction in ('rx','tx')],
}

def iso(ts): return datetime.fromtimestamp(ts,timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')

def series(db, period, group, now):
    step=3600 if period=='90d' else 600 if period in ('7d','14d') else 60
    start=(int(now)-RANGES[period])//step*step+step
    end=int(now)//step*step
    count=min(2160 if period=='90d' else 2016,max(0,(end-start)//step+1))
    times=[start+i*step for i in range(count)]
    ishour=step==3600
    table=('net_hourly' if ishour else 'net_sample') if group=='network' else ('host_hourly' if ishour else 'host_sample')
    tscol='hour_ts' if ishour else 'ts'
    columns=GROUPS[group]
    lines=[]
    any_data=False
    for key,label,unit,raw,avg,maximum in columns:
        column=avg if ishour else raw
        iface=None
        if ':' in column: iface,column=column.split(':')
        where=f'{tscol}>=? AND {tscol}<=?'
        params=[start,min(end+step-1,int(now))]
        if iface: where+=' AND iface=?'; params.append(iface)
        if ishour:
            query=f'SELECT {tscol}, {column}, {maximum.split(":")[-1]} FROM {table} WHERE {where}'
        else:
            if step==600:
                enough = f"COUNT({column})>=10" if group=='network' else f"COUNT({column})>=10 OR SUM(CASE WHEN source='sysstat' AND {column} IS NOT NULL THEN 1 ELSE 0 END)>0"
                query=f'SELECT ({tscol}/?)*?, CASE WHEN {enough} THEN AVG({column}) ELSE NULL END FROM {table} WHERE {where} GROUP BY 1'
            else:
                query=f'SELECT ({tscol}/?)*?, AVG({column}) FROM {table} WHERE {where} GROUP BY 1'
            params=[step,step]+params
        values={r[0]:tuple(r[1:]) for r in db.execute(query,params)}
        any_data = any_data or bool(values)
        line={'key':key,'label':label,'unit':unit,'t':[iso(t) for t in times], 'v':[values.get(t,(None,))[0] for t in times]}
        if ishour: line['vMax']=[values.get(t,(None,None))[1] for t in times]
        lines.append(line)
    if not any_data:
        count=0
        for line in lines:
            line['t']=[]; line['v']=[]
            if 'vMax' in line: line['vMax']=[]
    first=db.execute(f'SELECT MIN({tscol}) FROM {table}').fetchone()[0]
    return {'range':period,'group':group,'resolution':{60:'1m',600:'10m',3600:'1h'}[step], 'aggregate':{60:'raw',600:'avg10m',3600:'hourly'}[step], 'historyStart':iso(first) if first is not None else None,'points':count,'series':lines}
