"""Alert evaluation: complete minute windows only; no gaps are treated as zeros."""

RULES = {
 'disk_used_pct': (10,80,90,'all'),
 'inode_used_pct': (10,80,90,'all'),
 'mem_available_pct': (5,15,8,'below'),
 'cpu_busy_pct': (15,85,95,'avg'),
 'cpu_steal_pct': (15,10,25,'all'),
}


def value(row, rule):
    if rule == 'disk_used_pct':
        used,avail=row['disk_used_bytes'],row['disk_avail_bytes']
        return 100*used/(used+avail) if used is not None and avail is not None and used+avail else None
    if rule == 'mem_available_pct':
        total,avail=row['mem_total_bytes'],row['mem_available_bytes']
        return 100*avail/total if total and avail is not None else None
    return row[rule]


def complete(db, ts, minutes, rule):
    rows=db.execute('SELECT * FROM host_sample WHERE ts BETWEEN ? AND ? ORDER BY ts',(ts-minutes*60,ts)).fetchall()
    if len(rows)!=minutes+1 or any(row['ts'] != ts-minutes*60+i*60 for i,row in enumerate(rows)):
        return None
    values=[value(row,rule) for row in rows]
    return values if all(v is not None for v in values) else None


def evaluate(db, ts, rules=None, pressure=None, forecast_rule=(30,7)):
    with db:
        for rule,(minutes,warning,critical,method) in (RULES if rules is None else rules).items():
            window=complete(db,ts,minutes,rule)
            clear=complete(db,ts,10,rule)
            current=db.execute('SELECT * FROM alert WHERE rule_id=? AND resolved_at IS NULL',(rule,)).fetchone()
            if window is None: continue
            last=window[-1]
            def meets(threshold):
                if method == 'below': return all(v < threshold for v in window)
                return sum(window)/len(window)>=threshold if method=='avg' else all(v>=threshold for v in window)
            desired='critical' if meets(critical) else 'warning' if meets(warning) else None
            if current:
                is_clear = clear is not None and (all(v > warning+5 for v in clear) if method == 'below' else all(v < warning-5 for v in clear))
                if is_clear:
                    db.execute('UPDATE alert SET resolved_at=?,last_value=? WHERE alert_id=?',(ts,last,current['alert_id']))
                else:
                    upgrade=current['level']=='warning' and desired=='critical'
                    peak = min(current['peak_value'],last) if method == 'below' else max(current['peak_value'],last)
                    db.execute('UPDATE alert SET last_value=?,peak_value=?,level=?,threshold=?,escalated_at=? WHERE alert_id=?',
                               (last,peak,'critical' if upgrade else current['level'],critical if upgrade else current['threshold'],ts if upgrade else current['escalated_at'],current['alert_id']))
            elif desired:
                db.execute('INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES(?,?,?,?,?,?)',
                           (rule,desired,ts,critical if desired=='critical' else warning,min(window) if method=='below' else max(window),last))
        # PSI warning and critical use different kernel series, each with a complete five-minute window.
        psi_rules=pressure if pressure is not None else {'psi_memory':('psi_mem_some_avg60','psi_mem_full_avg60',5,10,5),'psi_cpu':('psi_cpu_some_avg300','psi_cpu_some_avg60',5,25,50)}
        for rule,(warn_col,crit_col,minutes,warn,crit) in psi_rules.items():
            w=complete(db,ts,minutes,warn_col); c=complete(db,ts,minutes,crit_col); clear=complete(db,ts,10,warn_col)
            current=db.execute('SELECT * FROM alert WHERE rule_id=? AND resolved_at IS NULL',(rule,)).fetchone()
            if w is None or c is None: continue
            desired='critical' if all(x>=crit for x in c) else 'warning' if all(x>=warn for x in w) else None
            last=c[-1] if desired=='critical' or (current and current['level']=='critical') else w[-1]
            if current:
                if clear is not None and all(x < warn*0.8 for x in clear):
                    db.execute('UPDATE alert SET resolved_at=?,last_value=? WHERE alert_id=?',(ts,last,current['alert_id']))
                else:
                    upgrade=current['level']=='warning' and desired=='critical'
                    # Warning and critical PSI use different kernel series.
                    # Start a new peak when escalation changes the series.
                    peak=last if upgrade else max(current['peak_value'],last)
                    db.execute('UPDATE alert SET level=?,escalated_at=?,threshold=?,last_value=?,peak_value=? WHERE alert_id=?',('critical' if upgrade else current['level'],ts if upgrade else current['escalated_at'],crit if upgrade else current['threshold'],last,peak,current['alert_id']))
            elif desired:
                db.execute('INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES (?,?,?,?,?,?)',(rule,desired,ts,crit if desired=='critical' else warn,last,last))
        forecast=db.execute('SELECT * FROM disk_forecast WHERE computed_at<=? ORDER BY computed_at DESC LIMIT 1',(ts,)).fetchone()
        current=db.execute("SELECT * FROM alert WHERE rule_id='disk_forecast' AND resolved_at IS NULL").fetchone()
        if forecast_rule and forecast and forecast['status'] in ('ok','already_over'):
            warning_days,critical_days=forecast_rule
            days=max(0,(forecast['eta_90_at']-ts)/86400) if forecast['eta_90_at'] is not None else 0
            desired='critical' if days<=critical_days else 'warning' if days<=warning_days else None
            if current:
                if days>warning_days*1.2 and ts-forecast['computed_at']>=600:
                    db.execute('UPDATE alert SET resolved_at=?,last_value=? WHERE alert_id=?',(ts,days,current['alert_id']))
                else:
                    upgrade=current['level']=='warning' and desired=='critical'
                    db.execute('UPDATE alert SET level=?,threshold=?,escalated_at=?,last_value=?,peak_value=MIN(peak_value,?) WHERE alert_id=?',('critical' if upgrade else current['level'],critical_days if upgrade else current['threshold'],ts if upgrade else current['escalated_at'],days,days,current['alert_id']))
            elif desired:
                db.execute("INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value) VALUES ('disk_forecast',?,?,?,?,?)",(desired,ts,critical_days if desired=='critical' else warning_days,days,days))
        rows=db.execute('SELECT ts,oom_kill_total FROM host_sample WHERE ts<=? AND oom_kill_total IS NOT NULL ORDER BY ts DESC LIMIT 2',(ts,)).fetchall()
        current=db.execute("SELECT * FROM alert WHERE rule_id='oom_kill' AND resolved_at IS NULL").fetchone()
        if len(rows)==2 and rows[0]['ts']==ts and rows[0]['oom_kill_total']>rows[1]['oom_kill_total']:
            delta=rows[0]['oom_kill_total']-rows[1]['oom_kill_total']
            if current:
                db.execute('UPDATE alert SET escalated_at=?,last_value=?,peak_value=MAX(peak_value,?),detail=? WHERE alert_id=?',(ts,delta,delta,f'강제 종료 {delta}회',current['alert_id']))
            else:
                db.execute("INSERT INTO alert(rule_id,level,opened_at,threshold,peak_value,last_value,detail) VALUES ('oom_kill','critical',?,1,?,?,?)",(ts,delta,delta,f'강제 종료 {delta}회'))
        elif current and ts-(current['escalated_at'] or current['opened_at'])>=1800:
            observed=complete(db,ts,30,'oom_kill_total')
            if observed is not None and all(a==b for a,b in zip(observed,observed[1:])):
                db.execute('UPDATE alert SET resolved_at=? WHERE alert_id=?',(ts,current['alert_id']))
