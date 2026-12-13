#!/usr/bin/env python3
"""KR13.2.4: restore cut-off dialogue, topic links and leftover names in the core ESP.

Input is the published Morrowind-Korean-OpenMW-0.51.0-KR13.2.3-Full.zip, pinned by
SHA-256. Only the planned subrecords of Morrowind_Korean_ReTranslation.esp change
(each checked against its SHA-256 before and after); every other subrecord and
record header is read back byte for byte. New explicit-link phrase forms are
appended to the .top sidecar; no existing sidecar line changes.
"""
import argparse
import copy
import json
import struct
import zipfile
from pathlib import Path

from publish_pfp_kr12 import fields, records, sha

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "translations/openmw-kr/core/kr13.2.4.json"
MOD = "payload/mods/Morrowind_Korean_ReTranslation/"
ESP = MOD + "Morrowind_Korean_ReTranslation.esp"
TOP = MOD + "Morrowind_Korean_ReTranslation.top"
OLD, NEW = "KR13.2.3", "KR13.2.4"
OUTNAME = f"Morrowind-Korean-OpenMW-0.51.0-{NEW}-Full.zip"
CHANGES = f"{NEW}-CHANGES-KO.txt"
NOTES = (
    f"{NEW}: 영어 원문과 줄 단위로 대조해 고친 내용입니다.\r\n"
    "- 줄바꿈 뒤가 잘려 있던 대사 41개를 복구했습니다 (수수께끼, 일곱 저주 예언, 블레이드 퇴출 안내 등).\r\n"
    "- 철자 차이로 끊긴 토픽 링크를 본편 토픽 이름에 맞추거나 명시적 링크로 다시 이었습니다.\r\n"
    "- 영어로 남아 있던 간판·용기·지역 이름 등을 한국어로 옮겼습니다.\r\n"
    "PFP 5.0.7-kr1.5 호환을 유지합니다. 게임 내 확인 전입니다.\r\n"
)


def patch_esp(source, plan):
    cases = {(c["record_index"], c["subrecord_index"]): c for c in plan["cases"]}
    out, done = [], set()
    for index, (kind, header, body) in enumerate(records(source, 16)):
        old_fields = fields(body)
        hits = [sub for sub in range(len(old_fields)) if (index, sub) in cases]
        if not hits:
            out.append(header + body)
            continue
        new_fields = list(old_fields)
        for sub in hits:
            case = cases[(index, sub)]
            tag, data = old_fields[sub]
            if kind.decode() != case["record_type"] or tag.decode() != case["field"]:
                raise ValueError(f"Plan points at the wrong subrecord: {index}/{sub}")
            if sha(data) != case["field_sha256"]:
                raise ValueError(f"Source text drifted: {case['record_id']}")
            new = case["replacement"].encode("utf-8") + data[len(data.rstrip(b"\0")):]
            if sha(new) != case["expected_field_sha256"]:
                raise ValueError(f"Result drifted: {case['record_id']}")
            new_fields[sub] = (tag, new)
            done.add((index, sub))
        new_body = b"".join(struct.pack("<4sI", t, len(v)) + v for t, v in new_fields)
        out.append(kind + struct.pack("<I", len(new_body)) + header[8:] + new_body)
    if done != set(cases):
        raise ValueError(f"Missing planned edits: {sorted(set(cases) - done)[:5]}")
    result = b"".join(out)
    changed = unchanged = 0
    for idx, (before, after) in enumerate(zip(records(source, 16), records(result, 16), strict=True)):
        if before[0] != after[0] or before[1][8:] != after[1][8:]:
            raise ValueError(f"Record header changed: {idx}")
        for sub, (old, new) in enumerate(zip(fields(before[2]), fields(after[2]), strict=True)):
            if (idx, sub) in cases:
                changed += old[1] != new[1]
            elif old != new:
                raise ValueError(f"Unplanned change: {idx}/{sub}")
            else:
                unchanged += 1
    if changed != len(cases):
        raise ValueError("Not every planned field changed")
    return result, {"changed_fields": changed, "unchanged_subrecords": unchanged}


def patch_top(source, additions):
    text = source.decode("utf-8-sig")
    keys = {line.split("\t", 1)[0].lower() for line in text.splitlines() if "\t" in line}
    for phrase, topic in additions:
        if "\t" in phrase + topic or "\n" in phrase + topic or phrase.lower() in keys:
            raise ValueError(f"Unsafe .top addition: {phrase}")
    if not source.endswith(b"\n"):
        source += b"\r\n"
    return source + "".join(f"{p}\t{t}\r\n" for p, t in additions).encode("utf-8")


def bump(name, data):
    if OLD.encode() not in data:
        raise ValueError(f"Version marker missing: {name}")
    data = data.replace(OLD.encode(), NEW.encode()).replace(OLD.lower().encode(), NEW.lower().encode())
    if name == "README-KOREAN.txt":
        head, sep, rest = data.partition(b"\n")
        section = (f"\r\n{NEW} 변경 사항\r\n"
                   "- 줄바꿈 뒤가 잘린 대사 41개 복구, 끊긴 토픽 링크 재연결, 영어로 남은 이름 번역.\r\n"
                   "- PFP 5.0.7-kr1.5와 함께 사용할 수 있습니다.\r\n").encode("utf-8")
        data = head + sep + section + rest
    return data


def build(input_zip, outdir, plan=None):
    plan = plan or json.loads(PLAN.read_text(encoding="utf-8"))
    if sha(input_zip.read_bytes()) != plan["source_zip_sha256"]:
        raise ValueError(f"Unexpected {OLD} archive")
    outdir.mkdir(parents=True, exist_ok=True)
    target = outdir / OUTNAME
    notes = NOTES.encode("utf-8-sig")
    with zipfile.ZipFile(input_zip) as src:
        if src.testzip() is not None:
            raise ValueError("Source ZIP CRC failure")
        original = src.read(ESP)
        if sha(original) != plan["source_esp_sha256"]:
            raise ValueError(f"Unexpected {OLD} ESP")
        updated, report = patch_esp(original, plan)
        if sha(updated) != plan["expected_esp_sha256"]:
            raise ValueError("Output ESP differs from the pinned result")
        top = patch_top(src.read(TOP), plan["top_additions"])
        if sha(top) != plan["expected_top_sha256"]:
            raise ValueError("Output .top differs from the pinned result")
        changes = {ESP: updated, TOP: top}
        for name in ("install-korean.ps1", "README-KOREAN.txt"):
            changes[name] = bump(name, src.read(name))
        with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as dst:
            for member in src.infolist():
                data = changes.get(member.filename)
                dst.writestr(copy.copy(member), src.read(member) if data is None else data)
            info = zipfile.ZipInfo(CHANGES, date_time=(2026, 12, 13, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, notes)
        with zipfile.ZipFile(target) as z:
            if z.testzip() is not None or z.namelist() != src.namelist() + [CHANGES]:
                raise ValueError("Output ZIP verification failed")
            for name in src.namelist():
                if z.read(name) != changes.get(name, src.read(name)):
                    raise ValueError(f"ZIP entry differs: {name}")
    digest = sha(target.read_bytes())
    (outdir / (OUTNAME + ".sha256")).write_text(f"{digest}  {OUTNAME}\n", encoding="ascii")
    report.update({"output_esp_sha256": sha(updated), "output_top_sha256": sha(top),
                   "output_zip_sha256": digest})
    print(json.dumps(report, ensure_ascii=False))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kr1323_full_zip", type=Path)
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    build(args.kr1323_full_zip, args.output_dir)


if __name__ == "__main__":
    main()
