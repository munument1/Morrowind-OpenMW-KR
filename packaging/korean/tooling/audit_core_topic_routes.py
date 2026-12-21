"""Compare actual OpenMW topic discovery for local TES3 masters and two KR builds.

No game assets are written to the report. The native runner is built from
verify-journal-links.cpp. Use discovery mode without display/journal seeding.
Static actor tests are an upper bound. Journal state, live scripts, disposition,
placement, dialogue order and other dynamic conditions need in-game checks.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import struct
import tempfile
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from build_kr5_data import fields, records
from verify_kr5_links import inspect

STEM = "Morrowind_Korean_ReTranslation"
PFP = "Patch for Purists"
MASTERS = ("Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm")
ADD = re.compile(r'''(?im)^\s*(?:[\w"]+\s*->\s*)?addtopic\b[ ,\t]*(?:"([^"\r\n]+)"|([^\s;,]+))''')


@dataclass(frozen=True)
class Actor:
    race: str
    job: str
    faction: str
    rank: int
    gender: int
    creature: bool


@dataclass(frozen=True)
class Info:
    kind: int
    actor: str
    race: str
    job: str
    faction: str
    cell: str
    rank: int
    gender: int
    choice: bool
    text: str
    script: str
    source: str
    journal: tuple


@dataclass
class Data:
    topics: dict = field(default_factory=dict)
    infos: dict = field(default_factory=dict)
    actors: dict = field(default_factory=dict)
    scripts: dict = field(default_factory=dict)
    tables: dict = field(default_factory=lambda: {ext: {} for ext in ("mrk", "top", "jrn", "dsp")})
    provenance: dict = field(default_factory=dict)

    def layer(self, data, source, encoding="utf-8"):
        self.provenance[source] = sha256(data).hexdigest()
        deleted = set()
        parent, kind = "", None
        for tag, body, _, _ in records(data):
            if tag not in (b"NPC_", b"CREA", b"DIAL", b"INFO", b"SCPT"):
                continue
            subs = list(fields(body))
            f = dict(subs)

            def get(key):
                return f.get(key, b"").split(b"\0", 1)[0].decode(encoding, errors="replace")

            name = get(b"NAME")
            if tag == b"DIAL":
                parent = name.lower()
                kind = f.get(b"DATA", b"\xff")[0]
                if b"DELE" in f:
                    self.topics.pop(parent, None)
                    deleted.add(parent)
                elif kind == 0:
                    self.topics[parent] = name
            elif tag == b"INFO" and kind in (0, 2, 3):
                key = parent, get(b"INAM")
                if b"DELE" in f:
                    self.infos.pop(key, None)
                    continue
                rank, gender = struct.unpack_from("<bb", f[b"DATA"], 8)
                rules = [v.rstrip(b"\0") for k, v in subs if k == b"SCVR"]
                journal = tuple((v[5:].rstrip(b"\0").decode("ascii", "replace").lower(), chr(v[4]),
                                 struct.unpack("<i", subs[idx + 1][1])[0])
                                for idx, (k, v) in enumerate(subs)
                                if k == b"SCVR" and v[1:4] == b"4JX" and len(v) > 5
                                and idx + 1 < len(subs) and subs[idx + 1][0] == b"INTV")
                self.infos[key] = Info(kind, *(get(k).lower() for k in (b"ONAM", b"RNAM", b"CNAM", b"FNAM", b"ANAM")),
                                       rank, gender, any(v[1:4] == b"150" for v in rules),
                                       name, get(b"BNAM"), source, journal)
            elif tag == b"SCPT":
                script = get(b"SCHD")[:32].lower()
                if b"DELE" in f:
                    self.scripts.pop(script, None)
                else:
                    self.scripts[script] = get(b"SCTX")
            elif tag in (b"NPC_", b"CREA"):
                if b"DELE" in f:
                    self.actors.pop(name.lower(), None)
                    continue
                stats = f.get(b"NPDT", b"")
                rank = stats[46 if len(stats) == 52 else 4] if tag == b"NPC_" else -1
                self.actors[name.lower()] = Actor(get(b"RNAM").lower(), get(b"CNAM").lower(),
                                                  get(b"ANAM").lower(), rank, f[b"FLAG"][0] & 1, tag == b"CREA")
        if deleted:
            self.infos = {k: i for k, i in self.infos.items() if k[0] not in deleted}

    def package(self, archive, pfp=False):
        stem = PFP if pfp else STEM
        prefix = "" if pfp else f"payload/mods/{stem}/"
        with zipfile.ZipFile(archive) as src:
            if src.testzip() is not None or len(src.namelist()) != len(set(src.namelist())):
                raise ValueError("Invalid archive or duplicate members")
            plugin = stem + (".esm" if pfp else ".esp")
            self.layer(src.read(prefix + plugin), plugin)
            for ext, table in self.tables.items():
                member = prefix + stem + "." + ext
                if member not in src.namelist() and (ext == "dsp" or (pfp and ext == "jrn")):
                    continue
                data = src.read(member)
                self.provenance[stem + "." + ext] = sha256(data).hexdigest()
                for line in data.decode("utf-8-sig").split("\n"):
                    key, _, value = line.rstrip("\r").partition("\t")
                    if key and value:
                        table.setdefault(key, value)

    def discover(self, runner):
        with tempfile.TemporaryDirectory(prefix="kr-routes-") as tmp:
            folder = Path(tmp)
            for ext, table in self.tables.items():
                (folder / f"{STEM}.{ext}").write_bytes(
                    "".join(f"{k}\t{v}\n" for k, v in table.items()).encode("utf-8-sig"))
            results = inspect(runner, folder, [(k, i.text) for k, i in self.infos.items()],
                              [self.topics[t] for t in sorted(self.topics)], False, discovery=True)
        return {k: set(r["targets"]) for k, r in results.items()}

    def additions(self):
        out = defaultdict(set)
        texts = [(k, row.script) for k, row in self.infos.items()]
        texts.extend(self.scripts.items())
        for key, script in texts:
            for match in ADD.finditer(script):
                out[(match[1] or match[2]).lower()].add(key)
        return out


def actor_matches(name, actor, row):
    if row.actor and row.actor != name:
        return False
    if actor.creature:
        return bool(row.actor)
    if row.race and actor.race != row.race or row.job and actor.job != row.job:
        return False
    if row.faction and actor.faction != ("" if row.faction == "ffff" else row.faction):
        return False
    return actor.rank >= row.rank and (row.gender == -1 or row.gender == actor.gender)


class Scan:
    def __init__(self, data, runner):
        self.data = data
        self.hits = data.discover(runner)
        self.additions = data.additions()
        self.raw = defaultdict(set)
        self.possible = defaultdict(set)
        self.direct = defaultdict(set)
        self.answers = defaultdict(list)
        for (parent, _), info in data.infos.items():
            if info.kind == 0 and not info.choice:
                self.answers[parent].append(info)

        @lru_cache(None)
        def candidates(actor, race, job, faction, rank, gender):
            row = Info(0, actor, race, job, faction, "", rank, gender, False, "", "", "", ())
            pool = [(actor, data.actors[actor])] if actor in data.actors else data.actors.items()
            return frozenset(n for n, a in pool if actor_matches(n, a, row))

        def actors(row):
            return candidates(row.actor, row.race, row.job, row.faction, row.rank, row.gender)

        for key, targets in self.hits.items():
            source = data.infos[key]
            for t in targets - {key[0]}:
                self.raw[t].add(key)
                for answer in self.answers[t]:
                    if source.actor and answer.actor and source.actor != answer.actor:
                        continue
                    if not (source.cell.startswith(answer.cell) or answer.cell.startswith(source.cell)):
                        continue
                    if actors(source).isdisjoint(actors(answer)):
                        continue
                    self.possible[t].add(key)
                    if source.actor and source.actor == answer.actor:
                        self.direct[t].add(key)
                        break
                    if not source.actor:
                        break

    def summary(self):
        return {
            "active_topics": len(self.data.topics),
            "dialogue_responses": len(self.data.infos),
            "sources": dict(Counter(i.source for i in self.data.infos.values())),
            "discovery_pairs": sum(map(len, self.hits.values())),
            "addtopic_targets": len(self.additions),
            "missing_addtopic_targets": sorted(self.additions.keys() - self.data.topics.keys()),
            "unresolved_tags": sorted({tag for i in self.data.infos.values()
                                       for tag in re.findall(r"@([^@#]+)#", i.text)
                                       if self.data.tables["top"].get(tag.replace("\x7f", "*"), tag).lower()
                                       not in self.data.topics}),
            "sha256": self.data.provenance,
        }


def compare(before, after):
    """Count distinct INFO-to-topic pairs, keeping the full set for review."""
    lost, gained = [], []
    for key in sorted(before.hits.keys() | after.hits.keys()):
        a, b = before.hits.get(key, set()), after.hits.get(key, set())
        for topics, result in [(a - b, lost), (b - a, gained)]:
            for target in sorted(topics):
                result.append([*key, target])
    return {"lost": lost, "gained": gained,
            "lost_info_rows": len({(p, i) for p, i, t in lost}),
            "gained_info_rows": len({(p, i) for p, i, t in gained})}


def core_topics(data):
    return sorted(k for k in data.topics if not k.isascii())


def entry_gaps(before, after):
    report = []
    for topic in core_topics(before.data):
        if not before.possible[topic] or after.possible[topic]:
            continue
        entry = {"topic": topic, "remaining_raw": len(after.raw[topic]),
                 "addtopic_sites": len(after.additions[topic]), "routes": []}
        for key in sorted(before.possible[topic]):
            r = before.data.infos[key]
            entry["routes"].append({"parent": key[0], "info": key[1], "actor": r.actor,
                                    "source": r.source, "journal": r.journal})
        report.append(entry)
    return report


def source_review(original, korean, baseline):
    """The TOP crosswalk handles aliases; unpaired records stay unclassified.

    Only compare a response under the mapped parent and same actor. A bare
    INFO id is often reused under two different topics.
    """
    aliases = {x: korean.data.tables["top"][x] for x in original.data.topics
               if korean.data.tables["top"].get(x) in korean.data.topics}
    seen = defaultdict(list)
    for key in original.data.infos:
        seen[(aliases.get(key[0], key[0]), key[1])].append(key)
    mapped = {}
    for k, keys in seen.items():
        current = korean.data.infos.get(k)
        if current and len(keys) == 1:
            src = original.data.infos[keys[0]]
            if src.kind == current.kind and src.actor == current.actor:
                mapped[keys[0]] = k
    rows = []
    for source, target in sorted(aliases.items()):
        speakers = {korean.data.infos[k].actor for k in korean.direct[target]}
        for key in sorted(original.direct[source]):
            k = mapped.get(key)
            if not k or target == k[0] or target in korean.hits[k]:
                continue
            r = korean.data.infos[k]
            rows.append({"topic": target, "parent": k[0], "info": k[1], "actor": r.actor,
                         "source": r.source, "greeting": r.kind == 2, "journal": r.journal,
                         "previously_detected": target in baseline.hits.get(k, set()),
                         "other_direct_line": r.actor in speakers, "addtopic_sites": len(korean.additions[target]),
                         "other_possible_lines": len(korean.possible[target])})
    return {"mapped_english_topics": len(aliases), "paired_infos": len(mapped),
            "unpaired_english_topics": sorted(original.data.topics.keys() - aliases.keys()),
            "direct_pairs_for_review": len(rows),
            "no_other_direct_line": sum(not r["other_direct_line"] for r in rows),
            "no_other_direct_greeting_or_response": sum(
                r["greeting"] and not r["other_direct_line"] for r in rows),
            "rows": rows}


def report(runner, masters, previous, release, pfp=None, candidate=None, candidate_pfp=None):
    data = Data()
    for master in MASTERS:
        data.layer((masters / master).read_bytes(), master, "cp1252")
    en = Scan(data, runner)
    result = {
        "scope": "Native dialogue discovery, non-choice answers, actor/race/class/faction/rank/gender and cell prefix.",
        "limitations": "Possible speaker overlap only. No simulation of SCVR states, placement, disposition, script execution, load order beyond the specified plugins or quest completion.",
        "original": en.summary(), "builds": {},
    }
    regression = False
    base_core, test_core = None, None
    for label, mod in [("core", None), ("pfp", pfp)]:
        if label == "pfp" and not mod:
            continue

        def scan(archive, extra):
            d = copy.deepcopy(data)
            d.package(archive)
            if extra:
                d.package(extra, True)
            return Scan(d, runner)

        old, current = scan(previous, mod), scan(release, mod)
        row = {
            "previous": old.summary(), "release": current.summary(),
            "korean_topics": len(core_topics(current.data)),
            "last_raw_link_lost": sorted(t for t in core_topics(old.data) if old.raw[t] and not current.raw[t]),
            "last_possible_link_lost": entry_gaps(old, current),
            "english_vs_release": source_review(en, current, old),
        }
        if mod:
            row["overridden_core_routes"] = entry_gaps(base_core, current)
        else:
            base_core = current
        if candidate:
            test = scan(candidate, (candidate_pfp or mod) if mod else None)
            delta = compare(current, test)
            still_missing = entry_gaps(old, test)
            row.update({"candidate": test.summary(), "changes": delta, "remaining_gaps": still_missing,
                        "english_vs_candidate": source_review(en, test, old)})
            if mod:
                row["candidate_overridden_core_routes"] = entry_gaps(test_core, test)
            else:
                test_core = test
            regression |= bool(delta["lost"] or still_missing or any(
                set(row["candidate"][key]) - set(row["release"][key])
                for key in ("unresolved_tags", "missing_addtopic_targets")))
        result["builds"][label] = row
        print(label, "release", len(current.hits), "last paths lost", len(row["last_possible_link_lost"]),
              "remaining", len(row.get("remaining_gaps", [])) if candidate else "n/a",
              "newly dropped pairs", len(row.get("changes", {}).get("lost", [])) if candidate else "n/a",
              flush=True)
    return result, regression


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("runner", "masters", "previous", "release", "output"):
        parser.add_argument("--" + arg, required=True, type=Path)
    for arg in ("pfp", "candidate", "candidate-pfp"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args()
    if args.candidate_pfp and not (args.candidate and args.pfp):
        parser.error("--candidate-pfp requires --candidate and --pfp")
    result, failed = report(args.runner.resolve(), args.masters, args.previous, args.release, args.pfp,
                            args.candidate, args.candidate_pfp)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
