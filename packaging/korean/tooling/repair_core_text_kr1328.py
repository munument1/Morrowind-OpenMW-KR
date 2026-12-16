#!/usr/bin/env python3
"""KR13.2.8: meaning review of the dialogue beyond the main quest.

Faction, side-quest and general dialogue is read line by line against the
original text, in batches. This build applies the fixes on top of KR13.2.7:

1. INFO text and choices: mistranslations, misplaced topic links, one speech
   register per speaker, terms kept consistent with the main quest, and
   journal entries without clickable link markup.
2. Other records: a few faction rank, NPC, region and book names, matched by
   record id and pinned by SHA-256.
3. .top: phrase forms for the new explicit links; .cel: cell names that now
   match the names used in dialogue.

No English text is stored: replaced strings are pinned by SHA-256 and cell
keys by their SHA-256. Input is Morrowind-Korean-OpenMW-0.51.0-KR13.2.7-Full.zip.
"""
import argparse
import copy
import json
import zipfile
from pathlib import Path

import struct

from publish_pfp_kr12 import fields, records, sha
from repair_core_text_kr1326 import patch_info, patch_sidecar, record_key

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "translations/openmw-kr/core/kr13.2.8.json"
MODNAME = "Morrowind_Korean_ReTranslation"
MOD = f"payload/mods/{MODNAME}/"
ESP, TOP, CEL = (MOD + MODNAME + ext for ext in (".esp", ".top", ".cel"))
OLD, NEW = "KR13.2.7", "KR13.2.8"
OUTNAME = f"Morrowind-Korean-OpenMW-0.51.0-{NEW}-Full.zip"
CHANGES = f"{NEW}-CHANGES-KO.txt"
STAMP = (2026, 12, 14, 0, 0, 0)
NOTES = (
    f"{NEW}: 메인 퀘스트 밖의 대사·일지를 원문과 한 줄씩 대조해 고치고 있습니다(1차분).\r\n"
    "- 모락 통, 신전, 에본하트·비벡 일대 퀘스트를 읽고 오역·빠진 뜻·엉뚱한 링크를 고쳤습니다.\r\n"
    "- 모락 통 영장 담당자는 하게체, 신전 사제들은 합쇼체로 말투를 맞췄습니다.\r\n"
    "- 셰오고라스, 붉은 산, 핫사우르, 라임웨어, 약제사, 코너클럽 이름 등 용어를 메인 퀘스트와 맞췄습니다.\r\n"
    "- 일지에 남아 있던 링크 표시를 정리했습니다.\r\n"
    "- 세력 계급명 일부, NPC·지역·책 이름 몇 개와 셀 이름 8개를 대사 표기와 맞췄습니다.\r\n"
    "KR13.2.7 수정과 PFP 5.0.7-kr1.5 호환을 유지합니다. 게임 내 확인 전입니다.\r\n"
)
README_TITLE_OLD = f"OpenMW 0.51.0 한국어판 {OLD} — Windows x64".encode("utf-8")
SECTION = (f"\r\n{NEW} 변경 사항\r\n"
           "- 메인 퀘스트 밖의 대사(모락 통, 신전, 에본하트·비벡 퀘스트)를 원문과 대조해 오역·링크·말투를 고쳤습니다.\r\n"
           "- 셰오고라스, 붉은 산 등 용어를 메인 퀘스트와 통일했습니다.\r\n").encode("utf-8")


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


def patch_infos(esp, cases):
    """Patch INFO NAME/BNAM fields. An INFO id that occurs more than once in the
    ESP is matched by the pinned SHA-256 of its current text; "matches" says how
    many records must carry that text."""
    todo = {}
    for c in cases:
        todo.setdefault((c["record_id"], c["field"]), []).append(c)
    parts = list(records(esp, 16))
    out, hits = [parts[0][1] + parts[0][2]], {}
    for kind, header, body in parts[1:]:
        if kind == b"INFO":
            key = record_key(kind, body)
            for field in ("NAME", "BNAM"):
                for case in todo.get((key, field), []):
                    value = dict(fields(body)).get(field.encode(), b"").rstrip(b"\0")
                    if sha(value) == case["field_sha256"]:
                        header, body = patch_info(header, body, case)
                        hits[id(case)] = hits.get(id(case), 0) + 1
                        break
            header = header[:4] + struct.pack("<I", len(body)) + header[8:]
        out.append(header + body)
    for c in cases:
        if hits.get(id(c), 0) != c.get("matches", 1):
            raise ValueError(f"Planned INFO edit not applied as pinned: {c['record_id']} {c['field']}")
    return b"".join(out)


def patch_records(esp, cases):
    """Replace one string field of a non-INFO record, matched by id and index."""
    todo = {(c["record_type"], c["record_id"], c["field"], c["index"]): c for c in cases}
    if not todo:
        return esp
    parts = list(records(esp, 16))
    out, done = [parts[0][1] + parts[0][2]], set()
    for kind, header, body in parts[1:]:
        subs = fields(body)
        name = dict(subs).get(b"NAME")
        rid = name.rstrip(b"\0").decode("latin-1").lower() if name is not None else None
        hits = {k: c for k, c in todo.items() if k[0] == kind.decode("latin-1") and k[1] == rid}
        if hits:
            for (_, _, field, index), case in hits.items():
                where = [i for i, (t, _) in enumerate(subs) if t == field.encode()]
                value = subs[where[index]][1]
                text = value.rstrip(b"\0")
                if sha(text) != case["field_sha256"]:
                    raise ValueError(f"Field drifted: {rid} {field}")
                new = case["replacement"].encode("utf-8")
                if sha(new) != case["expected_field_sha256"]:
                    raise ValueError(f"Replacement drifted: {rid}")
                if case.get("fixed_size"):
                    if len(value) != case["fixed_size"] or len(new) >= len(value):
                        raise ValueError(f"Fixed field does not fit: {rid}")
                    new = new.ljust(len(value), b"\0")
                else:
                    new += value[len(text):]
                subs[where[index]] = (field.encode(), new)
                done.add((kind.decode("latin-1"), rid, field, index))
            body = b"".join(struct.pack("<4sI", t, len(v)) + v for t, v in subs)
            header = header[:4] + struct.pack("<I", len(body)) + header[8:]
        out.append(header + body)
    if done != set(todo):
        raise ValueError(f"Planned records not found: {sorted(set(todo) - done)}")
    return b"".join(out)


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
        updated = patch_infos(original, plan["cases"])
        updated = patch_records(updated, plan.get("record_cases", []))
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
    report = {"info_fields": len(plan["cases"]), "record_fields": len(plan.get("record_cases", [])), "top_keys": len(side["top"]["append"]),
              "cells": len(side["cel"]["replace"]), "output_esp_sha256": sha(updated),
              "output_zip_sha256": digest}
    print(json.dumps(report, ensure_ascii=False))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kr1327_full_zip", type=Path)
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    build(args.kr1327_full_zip, args.output_dir)


if __name__ == "__main__":
    main()
