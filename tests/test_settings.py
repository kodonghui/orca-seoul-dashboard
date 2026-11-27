import unittest
from dashboard import settings

class SettingsTests(unittest.TestCase):
    def test_bad_rule_skipped(self):
        config=settings.load(settings.DEFAULT); valid,invalid=settings.rules(config)
        self.assertEqual(len(valid),5); self.assertFalse(invalid)
        config['rules']['cpu_busy_pct']['warning']='bad'
        valid,invalid=settings.rules(config)
        self.assertEqual(invalid,['cpu_busy_pct']); self.assertNotIn('cpu_busy_pct',valid)

    def test_host_list_and_preview_limit_fail_closed(self):
        config=settings.load(settings.DEFAULT);hosts,cap=settings.server_settings(config)
        self.assertIn('100.106.175.110:8790',hosts);self.assertEqual(cap,1048576)
        for change in ({'allowed_hosts':[],'preview_max_bytes':1},{'allowed_hosts':['bad\r\nHeader: x'],'preview_max_bytes':1},{'allowed_hosts':['host:8790'],'preview_max_bytes':1048577}):
            with self.assertRaises(ValueError):settings.server_settings({'server':change})
