"""Minute-aligned host sampling; no service installation is performed here."""
import argparse
import subprocess
import signal
import threading
import sys
import time
from pathlib import Path

from . import host, storage, usage, retention, jobs, forecast, catalog, alerts, backfill, settings, sizes


class Collector:
    def __init__(self, db, proc='/proc', disk='/'):
        self.db, self.proc, self.disk = db, Path(proc), disk
        self.cpu = None
        self.net = {}
        self.processes = {}
        self.previous_ts = None

    def collect(self, ts):
        if self.db.execute("SELECT 1 FROM host_sample WHERE ts=?", (ts,)).fetchone():
            return
        values, cpu = host.sample(self.proc, self.disk)
        net = host.networks(host.read_text(self.proc / 'net' / 'dev'))
        host.record(self.db, ts, values, cpu, self.cpu, net, self.net)
        self.cpu = cpu
        self.net = {name: (ts, rx, tx) for name, (rx, tx) in net.items()}

    def collect_usage(self, ts):
        self.processes = usage.record(self.db, ts, self.processes, ts-self.previous_ts if self.previous_ts else 0, self.proc)
        self.previous_ts = ts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', type=Path, default=Path.home()/'.local/state/seoul-dashboard/dashboard.db')
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    db = storage.initialize(args.db)
    config=settings.load(args.config)
    rules,invalid_rules=settings.rules(config)
    pressure,invalid_pressure=settings.pressure_rules(config)
    forecast_rule,invalid_forecast=settings.forecast_rule(config)
    invalid_rules += invalid_pressure + invalid_forecast
    jobs.run_job(db, 'backfill', lambda: backfill.backfill(db), 'proc_read_failed')
    collector = Collector(db)
    def update_catalog():
        warning=catalog.refresh(db, slot, mapping=config.get('bot_projects',{}))
        sizes.prepare(db)
        return warning
    size_process = None
    size_started = None
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())
    try:
        while not stop.is_set():
            now = time.time()
            slot = int(now // 60) * 60
            jobs.run_job(db, 'host', lambda: collector.collect(slot), 'proc_read_failed')
            jobs.run_job(db, 'usage', lambda: collector.collect_usage(slot), 'proc_read_failed')
            alerts.evaluate(db, slot, rules, pressure, forecast_rule)
            if invalid_rules:
                db.execute("UPDATE collector_job SET last_error_code='rule_invalid',last_error_at=? WHERE job='host'",(slot,)); db.commit()
            if size_process is not None and size_process.poll() is not None:
                code=size_process.returncode
                if code!=0:
                    db.execute('UPDATE collector_job SET last_error_code=?,last_error_at=?,last_duration_ms=? WHERE job=?',
                               ('internal',slot,int((time.monotonic()-size_started)*1000),'sizes'))
                    db.commit()
                size_process=None
            if slot % 1800 == 0 and size_process is None:
                try:
                    size_started=time.monotonic()
                    size_process=subprocess.Popen(['ionice','-c3','nice','-n19',sys.executable,'-s','-B','-m','dashboard.sizes','--db',str(args.db)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    db.execute("INSERT INTO collector_job(job,last_started_at) VALUES('sizes',?) ON CONFLICT(job) DO UPDATE SET last_started_at=excluded.last_started_at",(slot,))
                    db.commit()
                except OSError:
                    db.execute("INSERT INTO collector_job(job,last_error_code,last_error_at) VALUES ('sizes','internal',?) ON CONFLICT(job) DO UPDATE SET last_error_code='internal',last_error_at=excluded.last_error_at",(slot,)); db.commit()
            if slot % 300 == 0:
                jobs.run_job(db, 'catalog', update_catalog, 'orca_cli_failed')
                jobs.run_job(db, 'units', lambda: jobs.failed_units(db), 'systemctl_failed')
                jobs.run_job(db, 'cleanup', lambda: jobs.cleanup(db), 'file_unreadable')
            if slot % 3600 == 300:
                jobs.run_job(db, 'rollup', lambda: retention.rollup(db, slot - 3900), 'internal')
                jobs.run_job(db, 'forecast', lambda: forecast.record(db, slot), 'internal')
            if slot % 86400 == 19*3600 + 30*60:
                jobs.run_job(db, 'prune', lambda: retention.prune(db, slot), 'internal')
            stop.wait(max(0.01, slot + 60 - time.time()))
    except KeyboardInterrupt:
        pass
    finally:
        if size_process is not None and size_process.poll() is None:
            size_process.terminate()
            size_process.wait(timeout=10)
        db.close()


if __name__ == '__main__':
    main()
