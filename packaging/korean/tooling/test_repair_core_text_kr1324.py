import json
import re
import struct
import unittest

import repair_core_text_kr1324 as r


def sub(tag, value):
    return struct.pack("<4sI", tag, len(value)) + value


def rec(kind, body):
    return kind + struct.pack("<I", len(body)) + b"\0" * 8 + body


def info(inam, name):
    return rec(b"INFO", sub(b"INAM", inam.encode() + b"\0") + sub(b"NAME", name.encode()))


OLD = "꼬리와 옆면과 머리가 있다."
NEW = OLD + "\r\n몸통은 없고, 죽어 있다..."


def esp(text=OLD):
    return rec(b"TES3", sub(b"HEDR", b"\0" * 300)) + info("1", "그대로 둡니다.") + info("2", text)


def plan(text=OLD):
    return {"cases": [{"record_index": 2, "subrecord_index": 1, "record_type": "INFO",
                       "record_id": "2", "field": "NAME", "replacement": NEW,
                       "field_sha256": r.sha(text.encode()),
                       "expected_field_sha256": r.sha(NEW.encode())}]}


class RepairTests(unittest.TestCase):
    def test_only_planned_field_changes(self):
        out, report = r.patch_esp(esp(), plan())
        self.assertEqual(out, esp(NEW))
        self.assertEqual(report["changed_fields"], 1)

    def test_source_drift_fails_closed(self):
        with self.assertRaises(ValueError):
            r.patch_esp(esp("꼬리와 머리가 있다."), plan())

    def test_wrong_field_fails_closed(self):
        bad = plan()
        bad["cases"][0]["field"] = "FNAM"
        with self.assertRaises(ValueError):
            r.patch_esp(esp(), bad)

    def test_missing_target_fails_closed(self):
        bad = plan()
        bad["cases"][0]["record_index"] = 9
        with self.assertRaises(ValueError):
            r.patch_esp(esp(), bad)

    def test_top_additions_never_override(self):
        base = "﻿치유사\t치료사\r\n".encode("utf-8")
        self.assertTrue(r.patch_top(base, [["개인 숙소에", "개인 처소"]]).endswith("개인 숙소에\t개인 처소\r\n".encode()))
        with self.assertRaises(ValueError):
            r.patch_top(base, [["치유사", "다른 토픽"]])

    def test_published_plan_is_consistent(self):
        p = json.loads(r.PLAN.read_text(encoding="utf-8"))
        cases = p["cases"]
        for key in ("source_zip_sha256", "source_esp_sha256", "expected_esp_sha256", "expected_top_sha256"):
            self.assertRegex(p[key], r"^[0-9a-f]{64}$")
        self.assertEqual(len({(c["record_index"], c["subrecord_index"]) for c in cases}), len(cases))
        self.assertEqual(sum("truncation" in c["reasons"] for c in cases), 41)
        for c in cases:
            # Markup stays balanced so the explicit topic parser never sees a stray tag.
            self.assertEqual(c["replacement"].count("@"), c["replacement"].count("#"))
            # Only Korean text, placeholders and the book's own HTML tags: no source-language prose.
            plain = re.sub(r"<[^>]*>|%[A-Za-z]+", "", c["replacement"])
            self.assertNotRegex(plain, r"[A-Za-z]{3,}")
        phrases = [p for p, _ in p["top_additions"]]
        self.assertEqual(len(phrases), len(set(phrases)))


if __name__ == "__main__":
    unittest.main()
