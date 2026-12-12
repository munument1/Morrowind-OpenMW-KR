#!/usr/bin/env python3
"""PFP 5.0.7-kr1.5: restore core topic links in ten surviving greeting INFOs (issue #74).

Input is the published PFP_5.0.7-kr1.4_OpenMW-KR13.2.2.zip, pinned by SHA-256.
Only the planned INFO.NAME fields change; every other subrecord is read back
byte-for-byte. The output is a full-ESM overwrite ZIP with the same sidecars.
"""
import argparse
import copy
import json
import struct
import zipfile
from pathlib import Path

from publish_pfp_kr12 import fields, records, sha, text

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "translations/openmw-kr/pfp/kr1.5.json"
MEMBER = "Patch for Purists.esm"
VERSION = "5.0.7-kr1.5"
CORE = "KR13.2.3"
OUTNAME = f"PFP_{VERSION}_OpenMW-{CORE}.zip"
CHANGES = "KR1.5-CHANGES.txt"


def patch_esm(source, plan):
    cases = {(c["record_index"], c["subrecord_index"]): c for c in plan["cases"]}
    out, done = [], set()
    for index, (kind, header, body) in enumerate(records(source, 16)):
        old_fields = fields(body)
        hits = [sub for sub in range(len(old_fields)) if (index, sub) in cases]
        if not hits:
            out.append(header + body)
            continue
        info_id = text(dict(old_fields)[b"INAM"])
        new_fields = list(old_fields)
        for sub in hits:
            case = cases[(index, sub)]
            tag, data = old_fields[sub]
            if kind != b"INFO" or tag != b"NAME" or info_id != case["info_id"]:
                raise ValueError(f"Plan points at the wrong subrecord: {index}/{sub}")
            if sha(data) != case["field_sha256"]:
                raise ValueError(f"Source text drifted: {info_id}")
            old = text(data)
            if old.count(case["original"]) != 1:
                raise ValueError(f"Anchor not unique: {info_id}")
            new = old.replace(case["original"], case["replacement"]).encode("utf-8")
            new += data[len(data.rstrip(b"\0")):]
            if sha(new) != case["expected_field_sha256"]:
                raise ValueError(f"Result drifted: {info_id}")
            new_fields[sub] = (tag, new)
            done.add((index, sub))
        new_body = b"".join(struct.pack("<4sI", t, len(v)) + v for t, v in new_fields)
        out.append(kind + struct.pack("<I", len(new_body)) + header[8:] + new_body)
    if done != set(cases):
        raise ValueError(f"Missing planned edits: {set(cases) - done}")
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
    return result, {"changed_info_fields": changed, "unchanged_subrecords": unchanged}


def build(input_zip, outdir, plan=None):
    plan = plan or json.loads(PLAN.read_text(encoding="utf-8"))
    if sha(input_zip.read_bytes()) != plan["source_zip_sha256"]:
        raise ValueError("Unexpected PFP kr1.4 archive")
    outdir.mkdir(parents=True, exist_ok=True)
    target = outdir / OUTNAME
    with zipfile.ZipFile(input_zip) as src:
        if src.testzip() is not None:
            raise ValueError("Source ZIP CRC failure")
        original = src.read(MEMBER)
        if sha(original) != plan["source_esm_sha256"]:
            raise ValueError("Unexpected PFP kr1.4 ESM")
        updated, report = patch_esm(original, plan)
        if sha(updated) != plan["expected_esm_sha256"]:
            raise ValueError("Output ESM differs from the pinned result")
        notes = (
            f"PFP {VERSION} for OpenMW-KR {CORE}.\r\n"
            "이슈 #74: 에드윈나 엘버트의 인사말 표기를 '드웨머 애니먼큘라이의 비밀'로 맞춰 "
            "'드웨머 애니먼큘라이' 토픽을 다시 배우게 했습니다.\r\n"
            "같은 방식으로 본편 토픽 링크가 빠진 인사말 9건을 본편 용어·링크로 복구했습니다.\r\n"
            "다른 필드, 사이드카, 스크립트와 퀘스트 조건은 바꾸지 않았습니다. 게임 내 확인 전입니다.\r\n"
        ).encode("utf-8-sig")
        manifest = json.loads(src.read("INSTALL-MANIFEST.json"))
        manifest["source_archive"] = plan["reference_archive"]
        manifest["version"] = VERSION
        manifest["files"][MEMBER] = sha(updated)
        manifest["files"][CHANGES] = sha(notes)
        readme = src.read("README_KO.md").decode("utf-8")
        head, sep, rest = readme.partition("\n\n")
        if "5.0.7-kr1.4" not in head or not sep:
            raise ValueError("Unexpected README_KO.md")
        _, sep2, rest = rest.partition("\n\n")
        readme = (head.replace("5.0.7-kr1.4", VERSION) + "\n\n"
                  "이슈 #74의 '드웨머 애니먼큘라이' 토픽 누락과 인사말 토픽 링크 9건을 고쳤습니다. "
                  f"Windows 본편 {CORE}과 함께 사용하세요.\n\n" + rest)
        changes = {
            MEMBER: updated,
            "INSTALL-MANIFEST.json": (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode(),
            "README_KO.md": readme.encode("utf-8"),
        }
        with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as dst:
            for member in src.infolist():
                data = changes.get(member.filename)
                dst.writestr(copy.copy(member), src.read(member) if data is None else data)
            info = zipfile.ZipInfo(CHANGES, date_time=(2026, 12, 12, 0, 0, 0))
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
    report.update({"output_esm_sha256": sha(updated), "output_zip_sha256": digest})
    print(json.dumps(report, ensure_ascii=False))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pfp_kr14_zip", type=Path)
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    build(args.pfp_kr14_zip, args.output_dir)


if __name__ == "__main__":
    main()
