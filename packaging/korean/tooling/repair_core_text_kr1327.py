#!/usr/bin/env python3
"""KR13.2.7: main quest review, parts 1-3 (Blades orders through Red Mountain).

Every Korean main-quest dialogue and journal line was read against the
original text. This build applies the fixes on top of KR13.2.6:

1. INFO text: mistranslations and dropped meaning, bogus topic links (generic
   words linked to unrelated topics), wrong Blades rank names, one speech
   register per speaker, and main-quest-wide term normalization.
2. .top: phrase forms for the new explicit links. Existing keys are never
   overwritten.
3. .cel: two cell names now match the names used in dialogue.

No English text is stored: replaced strings are pinned by SHA-256 and cell
keys by their SHA-256. Input is Morrowind-Korean-OpenMW-0.51.0-KR13.2.6-Full.zip.
"""
import argparse
import copy
import json
import zipfile
from pathlib import Path

from publish_pfp_kr12 import sha
from repair_core_text_kr1326 import patch_esp, patch_sidecar

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "translations/openmw-kr/core/kr13.2.7.json"
MODNAME = "Morrowind_Korean_ReTranslation"
MOD = f"payload/mods/{MODNAME}/"
ESP, TOP, CEL = (MOD + MODNAME + ext for ext in (".esp", ".top", ".cel"))
OLD, NEW = "KR13.2.6", "KR13.2.7"
OUTNAME = f"Morrowind-Korean-OpenMW-0.51.0-{NEW}-Full.zip"
CHANGES = f"{NEW}-CHANGES-KO.txt"
STAMP = (2026, 12, 13, 0, 0, 0)
NOTES = (
    f"{NEW}: 메인 퀘스트 대사·일지 전체(1~3부)를 원문과 한 줄씩 대조해 고쳤습니다.\r\n"
    "- 뜻이 틀리거나 빠진 번역, 엉뚱한 토픽으로 이어지던 링크, 블레이드 계급명을 고쳤습니다.\r\n"
    "- 카이우스는 반말, 훌레·메라 밀로·핫사우르·하스팟·샤른·니바니 메사·길바스 바렐로는 존댓말, 술-마툴은 해라체로 말투를 맞췄습니다.\r\n"
    "- 3부: 비벡은 해라체(그대), 카우사드·한-암무·드라타·단소 인둘레스는 하오체, 아틴 사레티·아리온·고스렌·오르바스 드렌·야그룸 바가른은 하게체, 크라시우스 쿠리오는 반말로 맞췄습니다.\r\n"
    "- 호타토르·네레바린 '선포'를 '지명'으로, 텔바니 평의원 호칭(마스터 아리온, 드라타 여주인, 테라나 여사, 대마법사)과 노란 책·반체제 사제들 표기를 통일했습니다.\r\n"
    "- 엉뚱한 낱말에 걸려 있던 링크를 제자리로 옮기고, 퀘스트 토픽에 링크가 없던 대사에 링크를 달았습니다.\r\n"
    "- 메인 퀘스트 전체에서 첩보대장, 애쉬칸, 아헤무사, 홀라메이안, 일곱 환시 등 용어를 통일했습니다.\r\n"
    "- 셀 이름 2개(사우스 월 코너클럽, 지혜의 전당)를 대사 표기와 맞췄습니다.\r\n"
    "KR13.2.6 수정과 PFP 5.0.7-kr1.5 호환을 유지합니다. 게임 내 확인 전입니다.\r\n"
)
README_TITLE_OLD = f"OpenMW 0.51.0 한국어판 {OLD} — Windows x64".encode("utf-8")
SECTION = (f"\r\n{NEW} 변경 사항\r\n"
           "- 메인 퀘스트 대사·일지 전체(1~3부)를 원문과 대조해 오역·끊긴 링크·말투를 고쳤습니다.\r\n"
           "- 메인 퀘스트 용어(첩보대장, 애쉬칸, 아헤무사 등)를 통일했습니다.\r\n").encode("utf-8")


def bump(name, data):
    if name == "README-KOREAN.txt":
        head, sep, rest = data.partition(b"\n")
        if head.rstrip(b"\r").lstrip("﻿".encode()) != README_TITLE_OLD:
            raise ValueError("Unexpected README-KOREAN.txt layout")
        return head.replace(OLD.encode(), NEW.encode()) + sep + SECTION + rest
    if OLD.encode() not in data:
        raise ValueError(f"Version marker missing: {name}")
    return data.replace(OLD.encode(), NEW.encode())


def patch_cel(data, fixes):
    """Replace the value of existing cell keys; keys are matched by SHA-256."""
    bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
    lines = data[len(bom):].split(b"\n")
    todo = {f["key_sha256"]: f for f in fixes}
    done = set()
    for i, line in enumerate(lines):
        if b"\t" not in line:
            continue
        key, value = line.split(b"\t", 1)
        cr = value.endswith(b"\r")
        fix = todo.get(sha(key))
        if fix and fix["key_sha256"] not in done:
            if value.rstrip(b"\r").decode("utf-8") != fix["old_value"]:
                raise ValueError("Cell value drifted")
            lines[i] = key + b"\t" + fix["new_value"].encode("utf-8") + (b"\r" if cr else b"")
            done.add(fix["key_sha256"])
    if done != set(todo):
        raise ValueError("Planned cell keys not found")
    return bom + b"\n".join(lines)


def build(input_zip, outdir, plan=None):
    plan = plan or json.loads(PLAN.read_text(encoding="utf-8"))
    if sha(input_zip.read_bytes()) != plan["source_zip_sha256"]:
        raise ValueError(f"Unexpected {OLD} archive")
    outdir.mkdir(parents=True, exist_ok=True)
    target = outdir / OUTNAME
    side = plan["sidecars"]
    with zipfile.ZipFile(input_zip) as src:
        if src.testzip() is not None:
            raise ValueError("Source ZIP CRC failure")
        names = src.namelist()
        if CHANGES in names:
            raise ValueError("Output members already present in the source")
        original = src.read(ESP)
        if sha(original) != plan["source_esp_sha256"]:
            raise ValueError(f"Unexpected {OLD} ESP")
        updated = patch_esp(original, [], {"cases": plan["cases"], "scripts": []})
        if "expected_esp_sha256" in plan and sha(updated) != plan["expected_esp_sha256"]:
            raise ValueError("Output ESP differs from the pinned result")
        changes = {ESP: updated}
        top = src.read(TOP)
        if sha(top) != side["top"]["source_sha256"]:
            raise ValueError(f"Unexpected {OLD} .top")
        changes[TOP] = patch_sidecar(top, side["top"]["append"])
        cel = src.read(CEL)
        if sha(cel) != side["cel"]["source_sha256"]:
            raise ValueError(f"Unexpected {OLD} .cel")
        changes[CEL] = patch_cel(cel, side["cel"]["replace"])
        for name in ("install-korean.ps1", "README-KOREAN.txt"):
            changes[name] = bump(name, src.read(name))
        notes = NOTES.encode("utf-8-sig")
        with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as dst:
            for member in src.infolist():
                data = changes.get(member.filename)
                dst.writestr(copy.copy(member), src.read(member) if data is None else data)
            info = zipfile.ZipInfo(CHANGES, date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, notes)
        with zipfile.ZipFile(target) as z:
            if z.testzip() is not None or z.namelist() != names + [CHANGES]:
                raise ValueError("Output ZIP verification failed")
            for name in names:
                if z.read(name) != changes.get(name, src.read(name)):
                    raise ValueError(f"ZIP entry differs: {name}")
    digest = sha(target.read_bytes())
    (outdir / (OUTNAME + ".sha256")).write_text(f"{digest}  {OUTNAME}\n", encoding="ascii")
    report = {"info_fields": len(plan["cases"]), "top_keys": len(side["top"]["append"]),
              "cells": len(side["cel"]["replace"]), "output_esp_sha256": sha(updated),
              "output_zip_sha256": digest}
    print(json.dumps(report, ensure_ascii=False))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kr1326_full_zip", type=Path)
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    build(args.kr1326_full_zip, args.output_dir)


if __name__ == "__main__":
    main()
