"""Build KR13.2.9 and PFP 5.0.7-kr1.6 from the two published KR13.2.8 ZIPs."""
from __future__ import annotations

import argparse
import copy
import json
import re
import zipfile
from collections import Counter
from hashlib import sha256
from pathlib import Path

from audit_core_topic_routes import ADD, PFP, STEM
from build_kr5_data import fields, pack_fields, pack_record, records, visible

PLAN = Path(__file__).resolve().parents[3] / "translations/openmw-kr/core/kr13.2.9.json"
CORE_NAME = "Morrowind-Korean-OpenMW-0.51.0-KR13.2.9-Full.zip"
PFP_NAME = "PFP_5.0.7-kr1.6_OpenMW-KR13.2.9.zip"
CORE_INFO = """KR13.2.9 변경 사항
- 모운홀드 왕궁에서 에프페-테이에게 ‘바덴펠로 이동’을 배울 수 없던 문제를 고쳤습니다.
  이미 만났다면 업데이트 후 기존 저장을 불러와 다시 말을 거세요. 새 게임은 필요 없습니다.
- ‘거래하기’, ‘곤경에 처한 형제’, ‘물약 전달’, ‘신전의 교리’ 등 누락된 대화 연결을 복구했습니다.
- 대사에 표시되는 문구, 퀘스트 조건과 토픽 ID를 유지했습니다.
- Patch for Purists 5.0.7을 사용 중이라면 한국어판 5.0.7-kr1.6도 함께 적용하세요.
  본편 한글 ESP 다음에 Patch for Purists.esm을 로드하세요.
"""
PFP_INFO = """Patch for Purists 5.0.7 한국어판 kr1.6

본편 Windows KR13.2.9와 함께 사용하는 OpenMW 전용 파일입니다.
PFP가 덮어쓰는 인사말의 토픽 연결을 보완했습니다. 텔바니 평의원 등 영문 토픽을 부르던
AddTopic 18곳이 한국어 토픽을 추가하도록 고쳤습니다. 기존 kr1.5 수정도 포함합니다.

1. 원본 Patch for Purists 5.0.7을 먼저 설치하고 플러그인과 번역 파일을 백업하세요.
2. Patch for Purists.esm과 같은 이름의 .top, .mrk, .dsp 파일을 기존 ESM 위치에 덮어쓰세요.
3. Morrowind_Korean_ReTranslation.esp 다음에 Patch for Purists.esm을 한 번만 로드하세요.
   기존 한글판과 영문판을 중복으로 활성화하지 마세요.

OpenMW가 읽는 스크립트 소스를 수정했습니다. 기존 컴파일 바이트코드는 유지했습니다.
원판 Morrowind.exe에서는 사용할 수 없습니다.
"""


def digest(raw):
    return sha256(raw).hexdigest()


def sidecar(raw, edits):
    if not raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError("Expected UTF-8 BOM")
    lines = raw[3:].split(b"\n")
    changes = {c["key"]: c for c in edits}
    if len(changes) != len(edits):
        raise ValueError("Duplicate plan key")
    result = []
    seen = set()
    for line in lines:
        key, sep, value = line.rstrip(b"\r").decode("utf-8").partition("\t")
        if sep and key in changes:
            if key in seen or value != changes[key]["was"]:
                raise ValueError(f"Duplicate or stale keyword {key}")
            line = (key + "\t" + changes[key]["value"]).encode("utf-8") + line[len(line.rstrip(b"\r")):]
            seen.add(key)
        result.append(line)
    output = b"\xef\xbb\xbf" + b"\n".join(result)
    ending = b"\r\n" if b"\r\n" in raw else b"\n"
    for key, c in changes.items():
        if key in seen:
            continue
        if c["was"] is not None:
            raise ValueError(f"Missing keyword {key}")
        if not output.endswith(b"\n"):
            output += ending
        output += (key + "\t" + c["value"]).encode("utf-8") + ending
    return output


def retarget(raw, targets, counts):
    def update(m):
        topic = (m[1] or m[2]).lower()
        if topic not in targets:
            return m[0]
        if not m[1]:
            raise ValueError(f"Unquoted target {topic}")
        counts[topic] += 1
        return m[0][:m.start(1) - m.start()] + targets[topic] + '"'

    if b"addtopic" not in raw.lower():
        return raw
    return ADD.sub(update, raw.decode("utf-8")).encode("utf-8")


def plugin(source, plan):
    changes = {(c["parent"], c["info"]): c for c in plan["edits"]}
    if len(changes) != len(plan["edits"]):
        raise ValueError("Duplicate INFO edit")
    targets = plan.get("script_targets", {})
    seen, calls, changed, out = set(), Counter(), {}, []
    parent = None
    for idx, (kind, body, unknown, flags) in enumerate(records(source)):
        if kind in (b"DIAL", b"INFO", b"SCPT"):
            subs = list(fields(body))
            f = dict(subs)
            if kind == b"DIAL":
                parent = f[b"NAME"].rstrip(b"\0").decode("utf-8").lower()
            key = parent, f.get(b"INAM", b"").rstrip(b"\0").decode("ascii")
            dirty = False
            for pos, (field, raw) in enumerate(subs):
                value = raw
                if kind == b"INFO" and field == b"NAME" and key in changes:
                    c = changes[key]
                    text = raw.rstrip(b"\0")
                    actor = f.get(b"ONAM", b"").rstrip(b"\0").decode("utf-8").lower()
                    if key in seen or c["source"] != digest(text) or c["actor"] != actor:
                        raise ValueError(f"Wrong record, actor or source {key}")
                    replacement = c["text"]
                    if visible(text.decode("utf-8")) != visible(replacement) or re.search(r"[@#]", visible(replacement)):
                        raise ValueError(f"Changed visible text or broken markup {key}")
                    if digest(replacement.encode()) != c["result_sha256"]:
                        raise ValueError(f"Unpinned replacement {key}")
                    value = replacement.encode() + raw[len(text):]
                    seen.add(key)
                elif targets and (kind, field) in ((b"INFO", b"BNAM"), (b"SCPT", b"SCTX")):
                    value = retarget(raw, targets, calls)
                if value != raw:
                    changed[idx, pos] = (field, value)
                    subs[pos] = field, value
                    dirty = True
            if dirty:
                body = pack_fields(subs)
        out.append(pack_record(kind, body, unknown, flags))
    if seen != changes.keys() or calls != Counter(plan.get("expected_calls", {})):
        raise ValueError(f"Missing records or changed script calls {changes.keys()-seen}, {calls}")
    result = b"".join(out)
    # Read back every record. Only preselected fields may differ.
    for idx, (a, b) in enumerate(zip(records(source), records(result), strict=True)):
        if a[0] != b[0] or a[2:] != b[2:]:
            raise ValueError(f"Header drift at record {idx}")
        if a[1] == b[1]:
            continue
        for pos, (x, y) in enumerate(zip(fields(a[1]), fields(b[1]), strict=True)):
            if y != changed.get((idx, pos), x):
                raise ValueError(f"Unexpected change at {idx}/{pos}")
    return result, {"responses": len(seen), "addtopic_calls": sum(calls.values()),
                    "changed_fields": dict(Counter(k.decode() for k, v in changed.values()))}


def build(path, outdir, pfp=False):
    plan = json.loads(PLAN.read_text(encoding="utf-8"))["pfp" if pfp else "core"]
    if digest(path.read_bytes()) != plan["archive_sha256"]:
        raise ValueError(f"Not the pinned release archive: {path.name}")
    outdir.mkdir(exist_ok=True, parents=True)
    dest = outdir / (PFP_NAME if pfp else CORE_NAME)
    stem = PFP if pfp else f"payload/mods/{STEM}/{STEM}"
    asset = stem + (".esm" if pfp else ".esp")
    notes = "KR1.6-CHANGES.txt" if pfp else "KR13.2.9-CHANGES-KO.txt"
    info = (PFP_INFO if pfp else CORE_INFO).replace("\n", "\r\n")
    with zipfile.ZipFile(path) as src:
        if src.testzip() is not None or len(src.namelist()) != len(set(src.namelist())):
            raise ValueError("Corrupt or duplicate source member")
        payload, stats = plugin(src.read(asset), plan)
        changes = {asset: payload, notes: info.encode("utf-8-sig")}
        for ext, items in plan["sidecars"].items():
            name = stem + "." + ext
            changes[name] = sidecar(src.read(name), items)
        if pfp:
            name = "README_KO.md"
            text = src.read(name).decode("utf-8-sig")
            text = text[text.index("이슈 #71:"):].replace("Windows 본편 KR13.1 이상이 필요합니다. ", "")
            changes[name] = ("# " + info + "\r\n" + text).encode("utf-8-sig")
            manifest = json.loads(src.read("INSTALL-MANIFEST.json"))
            manifest.update(version="5.0.7-kr1.6", openmw_kr="KR13.2.9",
                            source_archive="PFP_5.0.7-kr1.5_OpenMW-KR13.2.3.zip")
            manifest["files"].update({k: digest(v) for k, v in changes.items()})
            changes["INSTALL-MANIFEST.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2)+"\n").encode()
        else:
            changes["install-korean.ps1"] = src.read("install-korean.ps1").replace(
                b"KR13.2.8", b"KR13.2.9").replace(
                b"korean-kr13.2.5-backup-", b"korean-kr13.2.9-backup-")
            lines = src.read("README-KOREAN.txt").decode("utf-8-sig").splitlines()
            header = lines[0].replace("KR13.2.8", "KR13.2.9")
            history, installation = "\r\n".join(lines[1:]).strip().split("설치 순서", 1)
            changes["README-KOREAN.txt"] = (
                header + "\r\n\r\n" + info + "\r\n설치 순서" + installation
                + "\r\n\r\n이전 버전 변경 기록\r\n" + history.rstrip() + "\r\n"
            ).encode("utf-8-sig")
        with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_DEFLATED) as z:
            for m in src.infolist():
                z.writestr(copy.copy(m), changes[m.filename] if m.filename in changes else src.read(m))
            note = zipfile.ZipInfo(notes, (2026, 12, 21, 0, 0, 0))
            note.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(note, changes[notes])
        with zipfile.ZipFile(dest) as z:
            if z.testzip() is not None or z.namelist() != src.namelist() + [notes]:
                raise ValueError("Output CRC/member failure")
            for key in z.namelist():
                if z.read(key) != (changes[key] if key in changes else src.read(key)):
                    raise ValueError(f"Unexpected archive change: {key}")
    fingerprint = digest(dest.read_bytes())
    dest.with_suffix(".zip.sha256").write_bytes(f"{fingerprint}  {dest.name}\n".encode("ascii"))
    return {**stats, "file": dest.name, "sha256": fingerprint, "plugin_sha256": digest(payload)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("core", type=Path)
    ap.add_argument("output_dir", type=Path)
    ap.add_argument("--pfp", type=Path)
    args = ap.parse_args()
    print(json.dumps(build(args.core, args.output_dir)))
    if args.pfp:
        print(json.dumps(build(args.pfp, args.output_dir, True)))
