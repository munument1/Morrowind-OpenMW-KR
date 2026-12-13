import json
import struct
import unittest
from pathlib import Path

import repair_missing_records_kr1325 as r
from publish_pfp_kr12 import sha


def sub(tag, value):
    return struct.pack("<4sI", tag, len(value)) + value


def rec(kind, body):
    return kind + struct.pack("<I", len(body)) + b"\0" * 8 + body


def tes3(count):
    hedr = bytearray(300)
    struct.pack_into("<I", hedr, 296, count)
    return rec(b"TES3", sub(b"HEDR", bytes(hedr)))


CRAB = rec(b"CREA", sub(b"NAME", b"mudcrab\0") + sub(b"FNAM", b"Crab\0") + sub(b"NPDT", b"\1\2\3"))
OTHER = rec(b"WEAP", sub(b"NAME", b"other\0") + sub(b"FNAM", b"Other\0"))
MASTER = tes3(2) + OTHER + CRAB
ESP = tes3(1) + rec(b"BOOK", sub(b"NAME", b"b\0") + sub(b"FNAM", "책".encode() + b"\0"))
KOREAN = rec(b"CREA", sub(b"NAME", b"mudcrab\0") + sub(b"FNAM", "진흙게".encode() + b"\0") + sub(b"NPDT", b"\1\2\3"))


def plan(**changes):
    case = {"record_type": "CREA", "record_id": "mudcrab", "master": "Morrowind.esm",
            "korean": "진흙게", "source_record_sha256": sha(CRAB),
            "source_fnam_sha256": sha(b"Crab\0"), "expected_record_sha256": sha(KOREAN)}
    case.update(changes)
    return {"records": [case]}


class MissingRecordTests(unittest.TestCase):
    def test_only_the_name_changes(self):
        self.assertEqual(r.pick({"Morrowind.esm": MASTER}, plan()), [KOREAN])

    def test_record_is_appended_and_count_raised(self):
        out = r.patch_esp(ESP, [KOREAN], [("CREA", "mudcrab")])
        self.assertEqual(out[16 + 8 + 300:], ESP[16 + 8 + 300:] + KOREAN)
        self.assertEqual(struct.unpack_from("<I", out, 24 + 296)[0], 2)

    def test_source_drift_is_refused(self):
        with self.assertRaises(ValueError):
            r.pick({"Morrowind.esm": MASTER}, plan(source_record_sha256="0" * 64))

    def test_existing_override_is_refused(self):
        with self.assertRaises(ValueError):
            r.patch_esp(tes3(1) + CRAB, [KOREAN], [("CREA", "mudcrab")])

    def test_readme_history_is_relabelled(self):
        text = ("﻿OpenMW 0.51.0 한국어판 KR13.2.4 — Windows x64\n\r\nKR13.2.4 변경 사항\r\n- 잘린 대사\r\n"
                "\r\nKR13.2.4 변경 사항\r\n- 블러드문 우디르프릭테 수정\r\n").encode("utf-8")
        out = r.bump("README-KOREAN.txt", text).decode("utf-8")
        self.assertTrue(out.startswith("﻿OpenMW 0.51.0 한국어판 KR13.2.5"))
        self.assertEqual(out.count("KR13.2.4 변경 사항"), 1)
        self.assertIn("KR13.2.2 변경 사항\r\n- 블러드문", out)
        self.assertIn("KR13.2.3 변경 사항", out)

    def test_plan_has_no_english_names(self):
        data = json.loads((r.PLAN).read_text(encoding="utf-8"))
        self.assertEqual(len(data["records"]), 17)
        for case in data["records"]:
            self.assertRegex(case["korean"], "[가-힣]")
            self.assertEqual(set(case), {"record_type", "record_id", "master", "korean",
                                         "source_record_sha256", "source_fnam_sha256",
                                         "expected_record_sha256"})


if __name__ == "__main__":
    unittest.main()
