"""National watch risk logic on synthetic hourly series (no network)."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import national   # noqa: E402

NOW = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
HOURS = 120                                    # 72 h past + 48 h ahead
START = NOW - timedelta(hours=72)
TIMES = [(START + timedelta(hours=k)).strftime("%Y-%m-%dT%H:00") for k in range(HOURS)]
IDX = TIMES.index(NOW.strftime("%Y-%m-%dT%H:00"))

PLAIN = {"id": "p", "name": "Plainsville", "state": "S", "district": "D",
         "lat": 25.0, "lon": 80.0, "pop": 1000, "terrain": "plain", "ls": 0}


def series(rain_at_hour, soil=0.25):
    """rain_at_hour(h) -> mm in the hour starting h hours from now."""
    return {"times": TIMES, "precip": [rain_at_hour(k - IDX) for k in range(HOURS)],
            "soil": [soil] * HOURS}


class AssessTest(unittest.TestCase):
    def test_dry_site_is_green_with_nothing_to_act_on(self):
        r = national.assess(PLAIN, series(lambda h: 0.0), (), NOW)
        self.assertEqual(r["band"], "GREEN")
        self.assertIsNone(r["time_to_act_h"])
        self.assertEqual(r["people_at_risk"], 0)

    def test_observed_extreme_rain_is_red_and_act_now(self):
        r = national.assess(PLAIN, series(lambda h: 12.0 if -24 <= h < 0 else 0.0), (), NOW)
        self.assertEqual(r["band"], "RED")            # 288 mm in 24 h
        self.assertEqual(r["time_to_act_h"], 0)
        self.assertEqual(r["people_at_risk"], 1000)
        self.assertEqual(r["hazards"], ["flood"])

    def test_forecast_exceedance_reports_hours_left_not_now(self):
        # 144 mm forecast, starting 10 h from now: ORANGE, but nothing has
        # fallen yet, so the time to act is when the threshold is crossed
        r = national.assess(PLAIN, series(lambda h: 12.0 if 10 <= h < 22 else 0.0), (), NOW)
        self.assertEqual(r["band"], "ORANGE")
        self.assertEqual(r["rain_24h"], 0.0)
        self.assertEqual(r["time_to_act_h"], 20)

    def test_mountains_flood_on_less_rain_than_plains(self):
        rain = series(lambda h: 4.0 if -24 <= h < 0 else 0.0)     # 96 mm
        plain = national.assess(PLAIN, rain, (), NOW)
        mountain = national.assess({**PLAIN, "terrain": "mountain"}, rain, (), NOW)
        self.assertEqual(plain["band"], "YELLOW")
        self.assertEqual(mountain["band"], "ORANGE")

    def test_landslide_band_and_time_to_act_agree(self):
        slope = {**PLAIN, "terrain": "hill", "ls": 1, "slope": 32}
        r = national.assess(slope, series(lambda h: 8.0 if 3 <= h < 9 else 0.0), (), NOW)
        self.assertIn("landslide", r["hazards"])
        self.assertGreaterEqual(national.RANK[r["band"]], 2)
        self.assertIsNotNone(r["time_to_act_h"])
        self.assertGreater(r["time_to_act_h"], 0)

    def test_drill_injects_a_burst(self):
        # 35 mm/h for 5 h from the next hour: 175 mm, crossed after the 4th hour
        r = national.assess(PLAIN, series(lambda h: 0.0), (), NOW, drill={"mm_hr": 35, "hours": 5})
        self.assertEqual(r["band"], "ORANGE")
        self.assertEqual(r["time_to_act_h"], 5)
        self.assertTrue(r["drill"])
        self.assertIn("DRILL: synthetic burst injected", r["notes"])

    def test_no_weather_is_green(self):
        r = national.assess(PLAIN, {"times": [], "precip": [], "soil": []}, (), NOW)
        self.assertEqual(r["band"], "GREEN")

    def test_caine_threshold(self):
        self.assertAlmostEqual(national.caine_mm(1), 14.82)
        self.assertLess(national.caine_mm(24) / 24, national.caine_mm(1))


class LocateTest(unittest.TestCase):
    def setUp(self):
        self._fetch = national.fetch_weather
        national.fetch_weather = lambda pts, **kw: [
            {"times": TIMES, "precip": [0.0] * HOURS, "soil": [0.2] * HOURS, "elevation": 2000}]

    def tearDown(self):
        national.fetch_weather = self._fetch

    def test_coordinates_from_a_query_string(self):
        r = national.locate(None, "30.73", "79.06")
        self.assertEqual(r["name"], "30.730, 79.060")
        self.assertEqual(r["terrain"], "mountain")
        self.assertEqual(r["lat"], 30.73)
        self.assertIn("series", r)


if __name__ == "__main__":
    unittest.main()
