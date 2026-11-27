"""Forecast when disk usage reaches 90% from hourly observations."""


def forecast(points, now, used, total):
    points = sorted((ts, value) for ts, value in points if value is not None and now-7*86400 <= ts <= now)
    days = (points[-1][0]-points[0][0])/86400 if len(points)>1 else 0
    result = dict(computed_at=now, history_days=days, used_bytes=used, total_bytes=total, growth_bytes_per_day=None, eta_90_at=None)
    if total and used/total >= 0.9:
        result['status']='already_over'
    elif days < 3:
        result['status']='insufficient_history'
    else:
        xs = [(ts-points[0][0])/86400 for ts,_ in points]
        ys = [value for _,value in points]
        mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
        denominator = sum((x-mx)**2 for x in xs)
        slope = sum((x-mx)*(y-my) for x,y in zip(xs,ys))/denominator if denominator else 0
        result['growth_bytes_per_day']=slope
        if slope <= 0:
            result['status']='not_growing'
        else:
            result['status']='ok'
            result['eta_90_at']=int(now+(0.9*total-used)/slope*86400)
    return result


def record(db, now):
    row=db.execute('SELECT disk_used_bytes,disk_avail_bytes FROM host_sample WHERE disk_used_bytes IS NOT NULL AND disk_avail_bytes IS NOT NULL ORDER BY ts DESC LIMIT 1').fetchone()
    if row is None:
        return
    points=db.execute('SELECT hour_ts,disk_used_avg FROM host_hourly WHERE hour_ts>=? AND hour_ts<=? ORDER BY hour_ts',(now-7*86400,now)).fetchall()
    result=forecast(points,now,row[0],row[0]+row[1])
    db.execute('INSERT OR REPLACE INTO disk_forecast VALUES (:computed_at,:status,:history_days,:used_bytes,:total_bytes,:growth_bytes_per_day,:eta_90_at)', result)
    db.commit()
