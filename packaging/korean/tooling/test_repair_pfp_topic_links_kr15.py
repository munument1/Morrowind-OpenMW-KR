import json
import re
import struct
import unittest

import repair_pfp_topic_links_kr15 as r


def sub(tag, value):
    return struct.pack("<4sI", tag, len(value)) + value


def rec(kind, body):
    return kind + struct.pack("<I", len(body)) + b"\0" * 8 + body


def info(inam, name):
    return rec(b"INFO", sub(b"INAM", inam.encode() + b"\0") + sub(b"DATA", b"\x01" * 12)
               + sub(b"NAME", name.encode()) + sub(b"ONAM", b"edwinna elbert\0"))


OLD = '그거 "드웨머 애니먼큘리의 비밀" 사본 아닙니까?!'
NEW = OLD.replace("애니먼큘리", "애니먼큘라이")


def esm(text=OLD):
    return (rec(b"TES3", sub(b"HEDR", b"\0" * 300)) + rec(b"DIAL", sub(b"NAME", b"Greeting 5\0"))
            + info("1", "그대로 둡니다.") + info("2", text))


def plan(text=OLD):
    return {"cases": [{"record_index": 3, "subrecord_index": 2, "info_id": "2",
                       "original": "애니먼큘리의", "replacement": "애니먼큘라이의",
                       "field_sha256": r.sha(text.encode()),
                       "expected_field_sha256": r.sha(NEW.encode())}]}


class RepairTests(unittest.TestCase):
    def test_only_planned_name_changes(self):
        out, report = r.patch_esm(esm(), plan())
        self.assertEqual(out, esm(NEW))
        self.assertEqual(report["changed_info_fields"], 1)

    def test_source_drift_fails_closed(self):
        drifted = OLD.replace("사본", "책")
        with self.assertRaises(ValueError):
            r.patch_esm(esm(drifted), plan())

    def test_wrong_target_fails_closed(self):
        bad = plan()
        bad["cases"][0]["info_id"] = "1"
        with self.assertRaises(ValueError):
            r.patch_esm(esm(), bad)

    def test_missing_target_fails_closed(self):
        bad = plan()
        bad["cases"][0]["record_index"] = 9
        with self.assertRaises(ValueError):
            r.patch_esm(esm(), bad)

    def test_published_plan_is_consistent(self):
        p = json.loads(r.PLAN.read_text(encoding="utf-8"))
        cases = p["cases"]
        self.assertEqual(len({c["info_id"] for c in cases}), len(cases))
        self.assertIn("112031566131150043856", {c["info_id"] for c in cases})
        for key in ("source_zip_sha256", "source_esm_sha256", "expected_esm_sha256"):
            self.assertRegex(p[key], r"^[0-9a-f]{64}$")
        for c in cases:
            self.assertNotEqual(c["original"], c["replacement"])
            # Markup stays balanced so the explicit topic parser never sees a stray tag.
            self.assertEqual(c["replacement"].count("@"), c["replacement"].count("#"))
            self.assertTrue(re.fullmatch(r"[0-9a-f]{64}", c["expected_field_sha256"]))


if __name__ == "__main__":
    unittest.main()
