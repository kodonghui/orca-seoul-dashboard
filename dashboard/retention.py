"""Idempotent hourly aggregates and retention of the application's own data."""
from datetime import datetime, timezone, timedelta

HOUR_COLUMNS = {
    'cpu_busy': 'cpu_busy_pct', 'cpu_steal': 'cpu_steal_pct', 'cpu_iowait': 'cpu_iowait_pct',
    'psi_cpu_some_avg60':'psi_cpu_some_avg60', 'psi_mem_some_avg60':'psi_mem_some_avg60',
    'psi_io_some_avg60':'psi_io_some_avg60', 'load15':'load15', 'disk_used':'disk_used_bytes',
}


def rollup(db, hour):
    if hour % 3600:
        raise ValueError('hour must be aligned')
    with db:
        fields = ['hour_ts', 'sample_count']
        expr = ['?', 'COUNT(*)']
        for target, source in HOUR_COLUMNS.items():
            fields.extend([target+'_avg', target+'_max'])
            expr.extend([f'AVG({source})', f'MAX({source})'])
        fields.extend(['mem_available_avg', 'mem_available_min', 'mem_available_max', 'inode_used_pct_max'])
        expr.extend(['AVG(mem_available_bytes)', 'MIN(mem_available_bytes)', 'MAX(mem_available_bytes)', 'MAX(inode_used_pct)'])
        db.execute(f"INSERT OR IGNORE INTO host_hourly ({','.join(fields)}) SELECT {','.join(expr)} FROM host_sample WHERE ts>=? AND ts<? HAVING COUNT(*)>0", (hour, hour, hour+3600))
        db.execute('''INSERT OR IGNORE INTO net_hourly SELECT ?, iface, COUNT(*), AVG(rx_bps), MAX(rx_bps), AVG(tx_bps), MAX(tx_bps)
                      FROM net_sample WHERE ts>=? AND ts<? GROUP BY iface''', (hour,hour,hour+3600))
        db.execute('''INSERT OR IGNORE INTO usage_hourly SELECT ?, bucket_id, COUNT(*), AVG(cpu_pct), MAX(cpu_pct), AVG(rss_bytes), MAX(rss_bytes)
                      FROM usage_sample WHERE ts>=? AND ts<? GROUP BY bucket_id''', (hour,hour,hour+3600))


def prune(db, now):
    cutoff14, cutoff90 = now-14*86400, now-90*86400
    day = datetime.fromtimestamp(cutoff90, timezone(timedelta(hours=9))).date().isoformat()
    with db:
        for table in ('host_sample', 'net_sample', 'usage_sample'):
            db.execute(f'DELETE FROM {table} WHERE ts < ?', (cutoff14,))
        for table in ('host_hourly', 'net_hourly', 'usage_hourly'):
            db.execute(f'DELETE FROM {table} WHERE hour_ts < ?', (cutoff90,))
        db.execute('DELETE FROM alert WHERE resolved_at IS NOT NULL AND resolved_at < ?', (cutoff90,))
        db.execute('DELETE FROM disk_forecast WHERE computed_at < ?', (cutoff90,))
        db.execute('DELETE FROM folder_size_daily WHERE day < ?', (day,))
