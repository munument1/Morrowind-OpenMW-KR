import json
import re
import unittest

import repair_core_text_kr1328 as r
from publish_pfp_kr12 import sha


class FullReviewTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(r.PLAN.read_text(encoding="utf-8"))

    def test_plan_keeps_english_out(self):
        for case in self.plan["cases"]:
            text = re.sub(r"%[A-Za-z]+", "", case["replacement"])
            if case["field"] == "BNAM":  # script code: only the quoted choices are text
                text = " ".join(re.findall(r'Choice(.*)', text))
            text = text.replace("Da aqqa dween", "")  # Ta'agra, kept as in the game
            self.assertNotRegex(text, r"\b[A-Za-z]{4,} [A-Za-z]{4,}\b")
            self.assertRegex(case["replacement"], "[가-힣]")
        for fix in self.plan["sidecars"]["cel"]["replace"]:
            self.assertEqual(set(fix), {"key_sha256", "old_value", "new_value"})
            self.assertRegex(fix["new_value"], "[가-힣]")

    def test_replacements_are_pinned(self):
        for case in self.plan["cases"]:
            self.assertEqual(sha(case["replacement"].encode()), case["expected_field_sha256"])
            self.assertEqual(case["replacement"].count("@"), case["replacement"].count("#"))

    def test_cel_replaces_value_only(self):
        data = "﻿A\t가\nBalmora\t옛 이름\r\nC\t다\n".encode()
        fix = [{"key_sha256": sha(b"Balmora"), "old_value": "옛 이름", "new_value": "새 이름"}]
        self.assertEqual(r.patch_cel(data, fix), "﻿A\t가\nBalmora\t새 이름\r\nC\t다\n".encode())
        with self.assertRaises(ValueError):
            r.patch_cel(data, [dict(fix[0], old_value="다른 값")])

    def test_record_cases_are_pinned(self):
        for case in self.plan["record_cases"]:
            self.assertEqual(sha(case["replacement"].encode()), case["expected_field_sha256"])
            self.assertRegex(case["replacement"], "[가-힣]")

    def test_patch_records_fixed_field(self):
        import struct
        def rec(kind, subs):
            body = b"".join(struct.pack("<4sI", t, len(v)) + v for t, v in subs)
            return kind + struct.pack("<I", len(body)) + b"\0" * 8 + body
        head = rec(b"TES3", [(b"HEDR", b"\0" * 4)])
        fact = rec(b"FACT", [(b"NAME", b"guild\0"), (b"RNAM", "옛".encode().ljust(32, b"\0")),
                             (b"RNAM", "둘".encode().ljust(32, b"\0"))])
        case = {"record_type": "FACT", "record_id": "guild", "field": "RNAM", "index": 1,
                "field_sha256": sha("둘".encode()), "replacement": "새 계급",
                "expected_field_sha256": sha("새 계급".encode()), "fixed_size": 32}
        out = r.patch_records(head + fact, [case])
        self.assertIn("새 계급".encode().ljust(32, b"\0"), out)
        self.assertIn("옛".encode().ljust(32, b"\0"), out)
        with self.assertRaises(ValueError):
            r.patch_records(head + fact, [dict(case, field_sha256=sha(b"x"))])

    def test_version_bump(self):
        self.assertEqual(r.bump("install-korean.ps1", b"x KR13.2.7 y"), b"x KR13.2.8 y")
        with self.assertRaises(ValueError):
            r.bump("install-korean.ps1", b"no marker")


if __name__ == "__main__":
    unittest.main()
