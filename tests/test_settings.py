import unittest
from dashboard import settings

class SettingsTests(unittest.TestCase):
    def test_bad_rule_skipped(self):
        config=settings.load(settings.DEFAULT); valid,invalid=settings.rules(config)
        self.assertEqual(len(valid),5); self.assertFalse(invalid)
        config['rules']['cpu_busy_pct']['warning']='bad'
        valid,invalid=settings.rules(config)
        self.assertEqual(invalid,['cpu_busy_pct']); self.assertNotIn('cpu_busy_pct',valid)
