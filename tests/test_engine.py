"""Valley engine regression checks on the shipped Mandakini pickle."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import engine as core   # noqa: E402
import glof             # noqa: E402

DOWNSTREAM = ["Kedarnath", "Gaurikund", "Sonprayag", "Rudraprayag"]


class EngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eng = core.Engine.load(os.path.join(ROOT, "data", "engine_mandakini.pkl"))

    def run_storm(self, **kw):
        res = self.eng.run(core.Scenario(**kw))
        return res, {w["settlement"]: w for w in res["settlements"]}

    def test_2013_style_cloudburst_raises_red_at_kedarnath(self):
        res, by = self.run_storm(total_mm=325, duration_min=360, centre="Kedarnath",
                                 soil_moisture=0.8)
        self.assertEqual(len(res["settlements"]), 8)
        self.assertEqual(res["worst"], "RED")
        self.assertEqual(by["Kedarnath"]["alert"], "RED")
        self.assertGreater(by["Kedarnath"]["lead_time_min"], 0)

    def test_lead_time_grows_downstream(self):
        _, by = self.run_storm(total_mm=325, duration_min=360, centre="Kedarnath",
                               soil_moisture=0.8)
        leads = [by[n]["lead_time_min"] for n in DOWNSTREAM]
        self.assertEqual(leads, sorted(leads))
        self.assertLess(leads[0], leads[-1])

    def test_light_rain_stays_green(self):
        res, _ = self.run_storm(total_mm=5, duration_min=60, centre="Kedarnath",
                                soil_moisture=0.2)
        self.assertEqual(res["worst"], "GREEN")

    def test_glof_source_has_no_warning_and_downstream_gains_time(self):
        rows = glof.run_glof(source="Kedarnath", eng=self.eng)
        by = {r["settlement"]: r for r in rows}
        self.assertEqual(by["Kedarnath"]["lead_time_min"], 0.0)
        self.assertEqual(by["Kedarnath"]["alert"], "RED")
        leads = [by[n]["lead_time_min"] for n in DOWNSTREAM]
        self.assertEqual(leads, sorted(leads))

    def test_unknown_glof_source_is_rejected(self):
        with self.assertRaises(ValueError):
            glof.run_glof(source="Atlantis", eng=self.eng)


if __name__ == "__main__":
    unittest.main()
