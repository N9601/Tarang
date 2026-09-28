"""CAP output and dispatch message building."""
import datetime as dt
import os
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tarang"))

import cap        # noqa: E402
import dispatch   # noqa: E402

NS = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}
WARNING = {"alert": "RED", "peak_discharge_m3s": 1100.0, "lead_time_min": 160.0}


class CapTest(unittest.TestCase):
    def build(self, **kw):
        xml = cap.build_cap("Kedarnath", 30.7346, 79.0669, 600, WARNING, "325 mm / 360 min", **kw)
        return ET.fromstring(xml.encode("utf-8"))

    def test_valid_cap_with_band_mapping(self):
        root = self.build()
        info = root.find("cap:info", NS)
        self.assertEqual(info.findtext("cap:severity", namespaces=NS), "Extreme")
        self.assertEqual(info.findtext("cap:urgency", namespaces=NS), "Immediate")
        self.assertEqual(info.find("cap:area/cap:circle", NS).text, "30.7346,79.0669 5")

    def test_times_are_converted_to_ist(self):
        sent = dt.datetime(2026, 6, 17, 1, 15, tzinfo=dt.timezone.utc)
        root = self.build(sent=sent)
        self.assertEqual(root.findtext("cap:sent", namespaces=NS), "2026-06-17T06:45:00+05:30")
        self.assertEqual(root.find("cap:info", NS).findtext("cap:expires", namespaces=NS),
                         "2026-06-17T12:45:00+05:30")

    def test_free_text_is_escaped(self):
        xml = cap.build_cap("A & B <village>", 30.0, 79.0, 10, WARNING, "x < y & z")
        root = ET.fromstring(xml.encode("utf-8"))
        self.assertIn("A & B <village>",
                      root.find("cap:info", NS).findtext("cap:headline", namespaces=NS))


class DispatchMessagesTest(unittest.TestCase):
    SITE = {"id": "wayanad", "name": "Meppadi (Wayanad)", "district": "Wayanad",
            "state": "Kerala", "band": "RED", "pop": 20000}

    def test_every_hazard_has_all_three_languages(self):
        for hazards, kind in ((["flood"], "flood"), (["landslide"], "landslide"),
                              (["flood", "landslide"], "flood and landslide")):
            m = dispatch.build_messages({**self.SITE, "hazards": hazards, "time_to_act_h": 3})
            self.assertEqual(m["hazard"], kind)
            for lg in ("en", "hi", "te"):
                self.assertTrue(m["headline_" + lg])
                self.assertEqual(len(m["steps_" + lg]), len(m["steps_en"]))
        glof = dispatch.build_messages({**self.SITE, "hazards": [], "type": "glof"})
        self.assertEqual(glof["hazard"], "glof")

    def test_sms_fits_one_message(self):
        m = dispatch.build_messages({**self.SITE, "hazards": ["flood", "landslide"],
                                     "time_to_act_h": 12})
        self.assertLessEqual(len(m["sms"]), 160)

    def test_time_to_act_wording(self):
        now = dispatch.build_messages({**self.SITE, "hazards": ["flood"], "time_to_act_h": 0})
        later = dispatch.build_messages({**self.SITE, "hazards": ["flood"], "time_to_act_h": 5})
        self.assertIn("Act now.", now["headline_en"])
        self.assertIn("About 5 hours to act.", later["headline_en"])

    def test_brief_without_rain_numbers_omits_the_rain_clause(self):
        m = dispatch.build_messages({**self.SITE, "hazards": ["flood"], "worst_24h": None})
        self.assertNotIn("Worst 24 h rain", m["brief"])
        self.assertIn("Raised by the live watch.", m["brief"])


if __name__ == "__main__":
    unittest.main()
