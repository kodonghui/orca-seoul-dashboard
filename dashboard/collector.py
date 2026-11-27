"""Minute-aligned host sampling; no service installation is performed here."""
import argparse
import time
from pathlib import Path

from . import host, storage, usage, retention, jobs, forecast, catalog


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
        self.processes = usage.record(self.db, ts, self.processes, ts-self.previous_ts if self.previous_ts else 0, self.proc)
        self.previous_ts = ts
        self.cpu = cpu
        self.net = {name: (ts, rx, tx) for name, (rx, tx) in net.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', type=Path, default=Path.home()/'.local/state/seoul-dashboard/dashboard.db')
    args = parser.parse_args()
    db = storage.initialize(args.db)
    collector = Collector(db)
    try:
        while True:
            now = time.time()
            slot = int(now // 60) * 60
            jobs.run_job(db, 'host', lambda: collector.collect(slot), 'proc_read_failed')
            if slot % 300 == 0:
                jobs.run_job(db, 'catalog', lambda: catalog.refresh(db, slot), 'orca_cli_failed')
                jobs.run_job(db, 'units', lambda: jobs.failed_units(db), 'systemctl_failed')
                jobs.run_job(db, 'cleanup', lambda: jobs.cleanup(db), 'file_unreadable')
            if slot % 3600 == 300:
                jobs.run_job(db, 'rollup', lambda: retention.rollup(db, slot - 3900), 'internal')
                jobs.run_job(db, 'forecast', lambda: forecast.record(db, slot), 'internal')
            if slot % 86400 == 19*3600 + 30*60:
                jobs.run_job(db, 'prune', lambda: retention.prune(db, slot), 'internal')
            time.sleep(max(0.01, slot + 60 - time.time()))
    except KeyboardInterrupt:
        pass
    finally:
        db.close()


if __name__ == '__main__':
    main()
