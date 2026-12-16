#!/usr/bin/env python3
"""KR13.2.5: add Korean overrides for vanilla records the core ESP never covered.

Seventeen records with display names (four regions, two creatures, two clothing
items, two spells, one weapon and six Dwemer activators) were absent from
Morrowind_Korean_ReTranslation.esp, so the game showed their English names.
Each record is copied byte for byte from the user's own master file (the last
master that defines it: Tribunal.esm for the six activators, Morrowind.esm for
the rest), only its FNAM is replaced with the Korean name, and the record is
appended to the ESP. The masters are pinned by SHA-256 and never shipped; each
source record and its FNAM are pinned too, so nothing else can change.

Input is Morrowind-Korean-OpenMW-0.51.0-KR13.2.4-Full.zip, pinned by SHA-256.
"""
import argparse
import copy
import json
import struct
import zipfile
from pathlib import Path

from publish_pfp_kr12 import fields, records, sha

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "translations/openmw-kr/core/kr13.2.5.json"
MOD = "payload/mods/Morrowind_Korean_ReTranslation/"
ESP = MOD + "Morrowind_Korean_ReTranslation.esp"
OLD, NEW = "KR13.2.4", "KR13.2.5"
OUTNAME = f"Morrowind-Korean-OpenMW-0.51.0-{NEW}-Full.zip"
CHANGES = f"{NEW}-CHANGES-KO.txt"
NOTES = (
    f"{NEW}: 번역 ESP에 빠져 있어 영어로 보이던 원본 레코드 17개에 한국어 이름을 넣었습니다.\r\n"
    "- 지역: 아스카디안 제도 지역, 애쉬랜드 지역, 비터 코스트 지역, 웨스트 개시 지역\r\n"
    "- 생물: 진흙게, 크와마 채집꾼\r\n"
    "- 물건: 평범한 바지, 평범한 셔츠, 철제 전격 검\r\n"
    "- 주문: 화염 물기, 화롯가 치유\r\n"
    "- 드웨머 장치 6종\r\n"
    "레코드 내용은 원본과 같고 이름만 바뀝니다. KR13.2.4 수정과 PFP 5.0.7-kr1.5 호환을 유지합니다. 게임 내 확인 전입니다.\r\n"
)


def record_id(body):
    for tag, value in fields(body):
        if tag == b"NAME":
            return value.rstrip(b"\0").decode("latin-1").lower()
    return None


def pick(masters, plan):
    """Return {(type, id): record bytes} with FNAM replaced, from the pinned masters."""
    wanted = {(c["record_type"], c["record_id"]): c for c in plan["records"]}
    found = {}
    for case in plan["records"]:
        master = masters[case["master"]]
        hits = [(kind, header, body) for kind, header, body in records(master, 16)
                if kind.decode() == case["record_type"] and record_id(body) == case["record_id"]]
        if len(hits) != 1:
            raise ValueError(f"Expected one source record: {case['record_id']}")
        kind, header, body = hits[0]
        if sha(header + body) != case["source_record_sha256"]:
            raise ValueError(f"Source record drifted: {case['record_id']}")
        old = fields(body)
        names = [i for i, (tag, _) in enumerate(old) if tag == b"FNAM"]
        if len(names) != 1 or sha(old[names[0]][1]) != case["source_fnam_sha256"]:
            raise ValueError(f"Unexpected source name: {case['record_id']}")
        value = old[names[0]][1]
        new = list(old)
        new[names[0]] = (b"FNAM", case["korean"].encode("utf-8") + value[len(value.rstrip(b"\0")):])
        new_body = b"".join(struct.pack("<4sI", t, len(v)) + v for t, v in new)
        out = kind + struct.pack("<I", len(new_body)) + header[8:] + new_body
        if sha(out) != case["expected_record_sha256"]:
            raise ValueError(f"Result drifted: {case['record_id']}")
        found[(case["record_type"], case["record_id"])] = out
    if found.keys() != wanted.keys():
        raise ValueError("Planned record missing")
    return [found[(c["record_type"], c["record_id"])] for c in plan["records"]]


def patch_esp(esp, new_records, keys):
    parts = list(records(esp, 16))
    if parts[0][0] != b"TES3":
        raise ValueError("Missing TES3 header")
    present = {(kind.decode(), record_id(body)) for kind, _, body in parts[1:]}
    if present & set(keys):
        raise ValueError("Record already overridden by the translation ESP")
    head = bytearray(parts[0][1] + parts[0][2])
    if head[16:20] != b"HEDR" or struct.unpack_from("<I", head, 20)[0] != 300:
        raise ValueError("Unexpected TES3 header")
    count = struct.unpack_from("<I", head, 24 + 296)[0]
    if count != len(parts) - 1:
        raise ValueError("Unexpected record count")
    struct.pack_into("<I", head, 24 + 296, count + len(new_records))
    body = b"".join(h + b for _, h, b in parts[1:])
    return bytes(head) + body + b"".join(new_records)


README_TITLE_OLD = f"OpenMW 0.51.0 한국어판 {OLD} — Windows x64".encode("utf-8")
# KR13.2.3 and KR13.2.4 bumped every version marker in README-KOREAN.txt, so the
# KR13.2.2 section header ended up labelled KR13.2.4. Put the history back.
MISLABELLED = ("\r\n\r\nKR13.2.4 변경 사항\r\n- 블러드문 우디르프릭테").encode("utf-8")
RELABELLED = ("\r\n\r\nKR13.2.3 변경 사항\r\n- 키틴 소검과 평범한 신발의 한국어 이름을 복구했습니다.\r\n"
              "\r\nKR13.2.2 변경 사항\r\n- 블러드문 우디르프릭테").encode("utf-8")
SECTION = (f"\r\n{NEW} 변경 사항\r\n"
           "- 영어로 보이던 지역 4곳, 진흙게, 크와마 채집꾼, 기본 바지·셔츠, 주문 2개, 철제 전격 검, 드웨머 장치 6종에 한국어 이름을 넣었습니다.\r\n").encode("utf-8")


def bump(name, data):
    if name == "README-KOREAN.txt":
        head, sep, rest = data.partition(b"\n")
        if head.rstrip(b"\r").lstrip("\ufeff".encode()) != README_TITLE_OLD or rest.count(MISLABELLED) != 1:
            raise ValueError("Unexpected README-KOREAN.txt layout")
        head = head.replace(OLD.encode(), NEW.encode())
        return head + sep + SECTION + rest.replace(MISLABELLED, RELABELLED)
    if OLD.encode() not in data:
        raise ValueError(f"Version marker missing: {name}")
    return data.replace(OLD.encode(), NEW.encode()).replace(OLD.lower().encode(), NEW.lower().encode())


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
    new_records = pick(masters, plan)
    keys = [(c["record_type"], c["record_id"]) for c in plan["records"]]
    outdir.mkdir(parents=True, exist_ok=True)
    target = outdir / OUTNAME
    with zipfile.ZipFile(input_zip) as src:
        if src.testzip() is not None:
            raise ValueError("Source ZIP CRC failure")
        original = src.read(ESP)
        if sha(original) != plan["source_esp_sha256"]:
            raise ValueError(f"Unexpected {OLD} ESP")
        updated = patch_esp(original, new_records, keys)
        if sha(updated) != plan["expected_esp_sha256"]:
            raise ValueError("Output ESP differs from the pinned result")
        changes = {ESP: updated}
        for name in ("install-korean.ps1", "README-KOREAN.txt"):
            changes[name] = bump(name, src.read(name))
        with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as dst:
            for member in src.infolist():
                data = changes.get(member.filename)
                dst.writestr(copy.copy(member), src.read(member) if data is None else data)
            info = zipfile.ZipInfo(CHANGES, date_time=(2026, 12, 13, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, NOTES.encode("utf-8-sig"))
        with zipfile.ZipFile(target) as z:
            if z.testzip() is not None or z.namelist() != src.namelist() + [CHANGES]:
                raise ValueError("Output ZIP verification failed")
            for name in src.namelist():
                if z.read(name) != changes.get(name, src.read(name)):
                    raise ValueError(f"ZIP entry differs: {name}")
    digest = sha(target.read_bytes())
    (outdir / (OUTNAME + ".sha256")).write_text(f"{digest}  {OUTNAME}\n", encoding="ascii")
    report = {"added_records": len(new_records), "output_esp_sha256": sha(updated),
              "output_zip_sha256": digest}
    print(json.dumps(report, ensure_ascii=False))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kr1324_full_zip", type=Path)
    ap.add_argument("masters_dir", type=Path, help="folder with your own Morrowind.esm and Tribunal.esm")
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    build(args.kr1324_full_zip, args.masters_dir, args.output_dir)


if __name__ == "__main__":
    main()
