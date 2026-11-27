import unittest
from dashboard.forecast import forecast

class ForecastTests(unittest.TestCase):
    def test_growth_and_boundaries(self):
        now=7*86400
        points=[(i*86400,(12+i)*10**9) for i in range(8)]
        result=forecast(points,now,19*10**9,90*10**9)
        self.assertEqual(result['status'],'ok')
        self.assertAlmostEqual((result['eta_90_at']-now)/86400,62)
        self.assertEqual(forecast(points[-3:],now,19,90)['status'],'insufficient_history')
        self.assertEqual(forecast([(t,20) for t,_ in points],now,19,90)['status'],'not_growing')
        self.assertEqual(forecast([],now,81,90)['status'],'already_over')
