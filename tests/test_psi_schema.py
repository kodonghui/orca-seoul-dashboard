import sqlite3
import tempfile
import unittest
from pathlib import Path
from dashboard import host,storage

class PsiSchemaTests(unittest.TestCase):
    def test_all_psi_series_persist(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); proc=root/'proc'; (proc/'pressure').mkdir(parents=True)
            for kind in ('cpu','memory','io'):
                (proc/'pressure'/kind).write_text('some avg10=1.00 avg60=2.00 avg300=3.00 total=4\nfull avg10=4.00 avg60=5.00 avg300=6.00 total=7\n')
            db=storage.initialize(root/'db'); values,counters=host.sample(proc,root)
            host.record(db,60,values,counters,None,{}, {})
            row=db.execute('SELECT * FROM host_sample').fetchone()
            for prefix in ('cpu','mem','io'):
                for kind in ('some','full'):
                    for interval in ('avg10','avg60','avg300'):
                        self.assertIsNotNone(row[f'psi_{prefix}_{kind}_{interval}'])
            db.close()
