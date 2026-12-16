import json
import re
import struct
import unittest

import repair_core_text_kr1326 as r
from publish_pfp_kr12 import sha


def sub(tag, value):
    return struct.pack("<4sI", tag, len(value)) + value


def rec(kind, body):
    return kind + struct.pack("<I", len(body)) + b"\0" * 8 + body


def tes3(count):
    hedr = bytearray(300)
    struct.pack_into("<I", hedr, 296, count)
    return rec(b"TES3", sub(b"HEDR", bytes(hedr)))


SCHD = b"taunt".ljust(32, b"\0") + b"\0" * 20
SCTX = b'begin taunt\r\nSay "vo\\a.mp3" "Hello there."\r\nend'
SCRIPT = rec(b"SCPT", sub(b"SCHD", SCHD) + sub(b"SCVR", b"x\0") + sub(b"SCDT", b"\1\2") + sub(b"SCTX", SCTX))
KOREAN_SCTX = 'begin taunt\r\nSay "vo\\a.mp3" "안녕."\r\nend'.encode("utf-8")
KOREAN_SCRIPT = rec(b"SCPT", sub(b"SCHD", SCHD) + sub(b"SCVR", b"x\0") + sub(b"SCTX", KOREAN_SCTX))
INFO = rec(b"INFO", sub(b"INAM", b"123\0") + sub(b"NAME", "이 말은 사실이다.".encode()))


def script_case(**changes):
    case = {"record_id": "taunt", "master": "Morrowind.esm", "source_record_sha256": sha(SCRIPT),
            "says": [{"index": 1, "source_sha256": sha(b"Hello there."), "korean": "안녕."}],
            "expected_record_sha256": sha(KOREAN_SCRIPT)}
    case.update(changes)
    return case


def info_plan(replacement="이 @말\x7f#은 사실이다."):
    return {"scripts": [script_case()], "cases": [{
        "record_type": "INFO", "record_id": "123", "field": "NAME",
        "field_sha256": sha("이 말은 사실이다.".encode()),
        "replacement": replacement, "expected_field_sha256": sha(replacement.encode())}]}


class CoreTextTests(unittest.TestCase):
    def test_only_the_say_string_changes_and_scdt_is_dropped(self):
        self.assertEqual(r.build_script(tes3(1) + SCRIPT, script_case()), KOREAN_SCRIPT)

    def test_say_string_drift_is_refused(self):
        bad = script_case(says=[{"index": 1, "source_sha256": "0" * 64, "korean": "안녕."}])
        with self.assertRaises(ValueError):
            r.build_script(tes3(1) + SCRIPT, bad)

    def test_info_is_edited_and_script_appended(self):
        out = r.patch_esp(tes3(1) + INFO, [KOREAN_SCRIPT], info_plan())
        self.assertIn("이 @말\x7f#은 사실이다.".encode(), out)
        self.assertTrue(out.endswith(KOREAN_SCRIPT))
        self.assertEqual(struct.unpack_from("<I", out, 24 + 296)[0], 2)

    def test_existing_script_is_refused(self):
        with self.assertRaises(ValueError):
            r.patch_esp(tes3(2) + INFO + KOREAN_SCRIPT, [KOREAN_SCRIPT], info_plan())

    def test_sidecar_keys_are_not_overwritten(self):
        data = "﻿말\t대화\r\n".encode()
        self.assertEqual(r.patch_sidecar(data, [["말*", "말"]]), data + "말*\t말\r\n".encode())
        with self.assertRaises(ValueError):
            r.patch_sidecar(data, [["말", "말"]])

    def test_installer_requires_the_dsp(self):
        text = b'    "Morrowind_Korean_ReTranslation.top",\r\n    "Morrowind_Korean_ReTranslation.jrn"\r\n)\r\nKR13.2.5\r\n'
        out = r.bump("install-korean.ps1", text)
        self.assertIn(b'"Morrowind_Korean_ReTranslation.jrn",\r\n    "Morrowind_Korean_ReTranslation.dsp"\r\n', out)
        self.assertIn(b"KR13.2.6", out)

    def test_plan_keeps_english_out(self):
        data = json.loads(r.PLAN.read_text(encoding="utf-8"))
        self.assertEqual(len(data["scripts"]), 12)
        for case in data["scripts"]:
            for say in case["says"]:
                self.assertRegex(say["korean"], "[가-힣]")
        for case in data["cases"]:
            text = case["replacement"]
            if case["field"] == "BNAM":
                text = " ".join(re.findall(r'"([^"]*)"', text))
            self.assertNotRegex(re.sub(r"%[A-Za-z]+", "", text), r"\b[A-Za-z]{4,} [A-Za-z]{4,}\b")
        mrk = dict(map(tuple, data["sidecars"]["mrk"]["append"]))
        self.assertEqual(mrk, {"말": "말\x7f", "은": "은\x7f"})
        self.assertEqual(dict(map(tuple, data["sidecars"]["dsp"]["lines"])), {"말": "말", "은": "은"})


if __name__ == "__main__":
    unittest.main()
