#!/usr/bin/env python3
"""KR13.2.6: full source review fixes on top of KR13.2.5.

1. Twelve vanilla scripts were missing from the translation ESP, so their
   spoken subtitles (Dagoth Ur's taunts and welcome, Synette Jeline, the
   falling Argonian, Tribunal's Barenziah assassins) stayed English. Each
   script is copied from the last master that defines it, its compiled SCDT
   is dropped like every other translated script, and only the pinned Say
   strings in SCTX are replaced with Korean.
2. INFO edits: topic links that the KR13.2.4 review left broken, explicit
   links for horse and silver mentions, and one English dialogue choice.
3. Sidecars: the one-syllable topics 말 (horses) and 은 (silver) no longer
   match every "말"/"은" in Korean text. Their keywords in the .mrk become a
   form that never occurs in text, the new .dsp keeps their display names,
   and the real mentions are linked explicitly. .top gets three phrase forms.

The masters are the user's own files, pinned by SHA-256 and never shipped.
No English text is stored: every replaced string is pinned by its SHA-256.
Input is Morrowind-Korean-OpenMW-0.51.0-KR13.2.5-Full.zip, pinned by SHA-256.
"""
import argparse
import copy
import json
import re
import struct
import zipfile
from pathlib import Path

from publish_pfp_kr12 import fields, records, sha

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "translations/openmw-kr/core/kr13.2.6.json"
MODNAME = "Morrowind_Korean_ReTranslation"
MOD = f"payload/mods/{MODNAME}/"
ESP, MRK, TOP, DSP = (MOD + MODNAME + ext for ext in (".esp", ".mrk", ".top", ".dsp"))
OLD, NEW = "KR13.2.5", "KR13.2.6"
OUTNAME = f"Morrowind-Korean-OpenMW-0.51.0-{NEW}-Full.zip"
CHANGES = f"{NEW}-CHANGES-KO.txt"
STAMP = (2026, 12, 13, 0, 0, 0)
NOTES = (
    f"{NEW}: 원본 ESM 전체 대조 검수 결과를 반영했습니다.\r\n"
    "- 영어로 나오던 음성 자막 16줄(다고스 우르의 도발과 환영, 시네트 젤린, 떨어지는 아르고니안, 트리뷰널 암살자)을 번역했습니다.\r\n"
    "- KR13.2.4에서 남은 끊긴 토픽 링크를 다시 이었습니다.\r\n"
    "- '말'과 '은' 토픽이 모든 '말'·'은'에 링크되던 문제를 고쳤습니다. 말(동물)과 은(금속)을 가리키는 문장에만 링크됩니다.\r\n"
    "- 영어로 남은 대화 선택지 1개를 번역했습니다.\r\n"
    "KR13.2.5 수정과 PFP 5.0.7-kr1.5 호환을 유지합니다. 게임 내 확인 전입니다.\r\n"
)
QUOTED = re.compile(rb'"[^"\r\n]*"')


def subrecord_value(body, tag):
    for t, v in fields(body):
        if t == tag:
            return v
    return None


def record_key(kind, body):
    if kind == b"INFO":
        return subrecord_value(body, b"INAM").rstrip(b"\0").decode("latin-1").lower()
    if kind == b"SCPT":
        return subrecord_value(body, b"SCHD")[:32].rstrip(b"\0").decode("latin-1").lower()
    value = subrecord_value(body, b"NAME")
    return value.rstrip(b"\0").decode("latin-1").lower() if value is not None else None


def pack(kind, header, subs):
    body = b"".join(struct.pack("<4sI", t, len(v)) + v for t, v in subs)
    return kind + struct.pack("<I", len(body)) + header[8:] + body


def make_script(master, case):
    hits = [(k, h, b) for k, h, b in records(master, 16)
            if k == b"SCPT" and record_key(k, b) == case["record_id"]]
    if len(hits) != 1:
        raise ValueError(f"Expected one source script: {case['record_id']}")
    kind, header, body = hits[0]
    if sha(header + body) != case["source_record_sha256"]:
        raise ValueError(f"Source script drifted: {case['record_id']}")
    old = fields(body)
    tags = [t for t, _ in old]
    if tags[0] != b"SCHD" or tags.count(b"SCTX") != 1 or not set(tags) <= {b"SCHD", b"SCVR", b"SCDT", b"SCTX"}:
        raise ValueError(f"Unexpected script layout: {case['record_id']}")
    text = dict(old)[b"SCTX"]
    if any(c >= 0x80 for c in text):
        raise ValueError(f"Non-ASCII source script: {case['record_id']}")
    quoted = list(QUOTED.finditer(text))
    out, pos = bytearray(), 0
    for say in sorted(case["says"], key=lambda s: s["index"]):
        m = quoted[say["index"]]
        if sha(m.group()[1:-1]) != say["source_sha256"]:
            raise ValueError(f"Say string drifted: {case['record_id']} #{say['index']}")
        out += text[pos:m.start()] + b'"' + say["korean"].encode("utf-8") + b'"'
        pos = m.end()
    out += text[pos:]
    subs = [(t, v) for t, v in old if t in (b"SCHD", b"SCVR")] + [(b"SCTX", bytes(out))]
    return pack(kind, header, subs)


def build_script(master, case):
    result = make_script(master, case)
    if sha(result) != case["expected_record_sha256"]:
        raise ValueError(f"Script result drifted: {case['record_id']}")
    return result


def patch_info(header, body, case):
    subs = fields(body)
    tag = case["field"].encode()
    idx = [i for i, (t, _) in enumerate(subs) if t == tag]
    if len(idx) != 1:
        raise ValueError(f"Expected one {case['field']}: {case['record_id']}")
    value = subs[idx[0]][1]
    text = value.rstrip(b"\0")
    if sha(text) != case["field_sha256"]:
        raise ValueError(f"Field drifted: {case['record_id']} {case['field']}")
    new = case["replacement"].encode("utf-8")
    if sha(new) != case["expected_field_sha256"]:
        raise ValueError(f"Replacement drifted: {case['record_id']}")
    subs[idx[0]] = (tag, new + value[len(text):])
    return header, b"".join(struct.pack("<4sI", t, len(v)) + v for t, v in subs)


def patch_esp(esp, scripts, plan):
    parts = list(records(esp, 16))
    if parts[0][0] != b"TES3":
        raise ValueError("Missing TES3 header")
    cases = {(c["record_id"], c["field"]): c for c in plan["cases"]}
    seen = set()
    present_scripts = set()
    out = []
    for kind, header, body in parts[1:]:
        if kind == b"SCPT":
            present_scripts.add(record_key(kind, body))
        if kind == b"INFO":
            key = record_key(kind, body)
            for field in ("NAME", "BNAM"):
                case = cases.get((key, field))
                if case:
                    header, body = patch_info(header, body, case)
                    seen.add((key, field))
            header = header[:4] + struct.pack("<I", len(body)) + header[8:]
        out.append(header + body)
    if seen != set(cases):
        raise ValueError(f"Planned INFO edits not found: {sorted(set(cases) - seen)}")
    if present_scripts & {c["record_id"] for c in plan["scripts"]}:
        raise ValueError("Script already present in the translation ESP")
    head = bytearray(parts[0][1] + parts[0][2])
    if head[16:20] != b"HEDR" or struct.unpack_from("<I", head, 20)[0] != 300:
        raise ValueError("Unexpected TES3 header")
    count = struct.unpack_from("<I", head, 24 + 296)[0]
    if count != len(parts) - 1:
        raise ValueError("Unexpected record count")
    struct.pack_into("<I", head, 24 + 296, count + len(scripts))
    return bytes(head) + b"".join(out) + b"".join(scripts)


def sidecar_lines(lines):
    return b"".join((a + "\t" + b).encode("utf-8") + b"\r\n" for a, b in lines)


def patch_sidecar(data, lines, existing_keys_must_be_absent=True):
    if not data.endswith(b"\r\n"):
        raise ValueError("Sidecar must end with CRLF")
    keys = {line.split(b"\t", 1)[0].lstrip(b"\xef\xbb\xbf") for line in data.split(b"\r\n") if b"\t" in line}
    for a, _ in lines:
        if existing_keys_must_be_absent and a.encode("utf-8") in keys:
            raise ValueError(f"Sidecar key already present: {a!r}")
    return data + sidecar_lines(lines)


README_TITLE_OLD = f"OpenMW 0.51.0 한국어판 {OLD} — Windows x64".encode("utf-8")
SECTION = (f"\r\n{NEW} 변경 사항\r\n"
           "- 영어로 나오던 음성 자막 16줄(다고스 우르 등)을 번역하고, 남은 끊긴 토픽 링크를 이었습니다.\r\n"
           "- '말'·'은' 토픽이 흔한 낱말마다 링크되던 문제를 고쳤습니다.\r\n").encode("utf-8")
JRN_LINE = f'    "{MODNAME}.jrn"\r\n'.encode()
DSP_LINE = f'    "{MODNAME}.jrn",\r\n    "{MODNAME}.dsp"\r\n'.encode()


def bump(name, data):
    if name == "README-KOREAN.txt":
        head, sep, rest = data.partition(b"\n")
        if head.rstrip(b"\r").lstrip("﻿".encode()) != README_TITLE_OLD:
            raise ValueError("Unexpected README-KOREAN.txt layout")
        return head.replace(OLD.encode(), NEW.encode()) + sep + SECTION + rest
    if OLD.encode() not in data:
        raise ValueError(f"Version marker missing: {name}")
    data = data.replace(OLD.encode(), NEW.encode())
    if name == "install-korean.ps1":
        if data.count(JRN_LINE) != 1:
            raise ValueError("Unexpected installer file list")
        data = data.replace(JRN_LINE, DSP_LINE)
    return data


def build(input_zip, masters_dir, outdir, plan=None):
    plan = plan or json.loads(PLAN.read_text(encoding="utf-8"))
    if sha(input_zip.read_bytes()) != plan["source_zip_sha256"]:
        raise ValueError(f"Unexpected {OLD} archive")
    masters = {}
    for name, digest in plan["masters"].items():
        blob = (masters_dir / name).read_bytes()
        if sha(blob) != digest:
            raise ValueError(f"Unexpected master file: {name}")
        masters[name] = blob
    scripts = [build_script(masters[c["master"]], c) for c in plan["scripts"]]
    outdir.mkdir(parents=True, exist_ok=True)
    target = outdir / OUTNAME
    with zipfile.ZipFile(input_zip) as src:
        if src.testzip() is not None:
            raise ValueError("Source ZIP CRC failure")
        names = src.namelist()
        if DSP in names or CHANGES in names:
            raise ValueError("Output members already present in the source")
        original = src.read(ESP)
        if sha(original) != plan["source_esp_sha256"]:
            raise ValueError(f"Unexpected {OLD} ESP")
        updated = patch_esp(original, scripts, plan)
        if sha(updated) != plan["expected_esp_sha256"]:
            raise ValueError("Output ESP differs from the pinned result")
        side = plan["sidecars"]
        changes = {ESP: updated}
        for member, key in ((MRK, "mrk"), (TOP, "top")):
            data = src.read(member)
            if sha(data) != side[key]["source_sha256"]:
                raise ValueError(f"Unexpected {OLD} sidecar: {member}")
            changes[member] = patch_sidecar(data, side[key]["append"])
            if sha(changes[member]) != side[key]["expected_sha256"]:
                raise ValueError(f"Sidecar result drifted: {member}")
        dsp = b"\xef\xbb\xbf" + sidecar_lines(side["dsp"]["lines"])
        if sha(dsp) != side["dsp"]["expected_sha256"]:
            raise ValueError("DSP result drifted")
        for name in ("install-korean.ps1", "README-KOREAN.txt"):
            changes[name] = bump(name, src.read(name))
        added = {DSP: dsp, CHANGES: NOTES.encode("utf-8-sig")}
        dsp_info = copy.copy(src.getinfo(TOP))
        dsp_info.filename = DSP
        with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as dst:
            for member in src.infolist():
                data = changes.get(member.filename)
                dst.writestr(copy.copy(member), src.read(member) if data is None else data)
                if member.filename == TOP:
                    dst.writestr(dsp_info, dsp)
            info = zipfile.ZipInfo(CHANGES, date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, added[CHANGES])
        expected_names = []
        for n in names:
            expected_names.append(n)
            if n == TOP:
                expected_names.append(DSP)
        expected_names.append(CHANGES)
        with zipfile.ZipFile(target) as z:
            if z.testzip() is not None or z.namelist() != expected_names:
                raise ValueError("Output ZIP verification failed")
            for name in expected_names:
                want = added.get(name) or changes.get(name) or src.read(name)
                if z.read(name) != want:
                    raise ValueError(f"ZIP entry differs: {name}")
    digest = sha(target.read_bytes())
    (outdir / (OUTNAME + ".sha256")).write_text(f"{digest}  {OUTNAME}\n", encoding="ascii")
    report = {"added_scripts": len(scripts), "info_fields": len(plan["cases"]),
              "output_esp_sha256": sha(updated), "output_zip_sha256": digest}
    print(json.dumps(report, ensure_ascii=False))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kr1325_full_zip", type=Path)
    ap.add_argument("masters_dir", type=Path, help="folder with your own Morrowind.esm, Tribunal.esm and Bloodmoon.esm")
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    build(args.kr1325_full_zip, args.masters_dir, args.output_dir)


if __name__ == "__main__":
    main()
