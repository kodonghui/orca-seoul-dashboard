"""Minute-aligned host sampling; no service installation is performed here."""
import argparse
import time
from pathlib import Path

from . import host, storage


class Collector:
    def __init__(self, db, proc='/proc', disk='/'):
        self.db, self.proc, self.disk = db, Path(proc), disk
        self.cpu = None
        self.net = {}

    def collect(self, ts):
        values, cpu = host.sample(self.proc, self.disk)
        net = host.networks(host.read_text(self.proc / 'net' / 'dev'))
        host.record(self.db, ts, values, cpu, self.cpu, net, self.net)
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
            collector.collect(slot)
            time.sleep(max(0.01, slot + 60 - time.time()))
    except KeyboardInterrupt:
        pass
    finally:
        db.close()


if __name__ == '__main__':
    main()
