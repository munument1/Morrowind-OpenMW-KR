"""Test critical topic discovery in ZIPs without starting the game or loading original ESMs.

Each fixture names the parent DIAL, INFO, target DIAL and speaker filter.
An empty speaker denotes a shared response. PFP must load after the Korean ESP.
"""
import argparse
import json
from pathlib import Path

from audit_core_topic_routes import ADD, Data
from build_kr1329_topic_release import PLAN

FIXTURES = Path(__file__).with_name("kr1328_required_routes.json")


def verify(runner, core, pfp=None):
    cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
    required = cases["both"] + cases["pfp" if pfp else "core"]
    if not required or len(required) != len(set(map(tuple, required))):
        raise ValueError("Empty or duplicate topic fixture")
    data = Data()
    data.package(core)
    if pfp:
        data.package(pfp, True)
    hits = data.discover(runner)
    errors = []
    for parent, info, target, actor in required:
        key = parent, info
        if (key not in data.infos or data.infos[key].actor != actor
                or target not in data.topics or target not in hits.get(key, set())):
            errors.append(f"{parent}/{info} ({actor or '*'}) -> {target}")
    if pfp:
        targets = json.loads(PLAN.read_text(encoding="utf-8"))["pfp"]["script_targets"]
        scripts = list(data.scripts.values()) + [i.script for i in data.infos.values()]
        calls = {(m[1] or m[2]).lower() for script in scripts for m in ADD.finditer(script)}
        for old, new in targets.items():
            if old in calls or new not in data.topics or new not in calls:
                errors.append(f"AddTopic {old} -> {new}")
    print("PFP" if pfp else "Core", "required routes", len(required), "failures", len(errors))
    for error in errors:
        print("  FAIL", error)
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runner", "core", "pfp"):
        parser.add_argument("--" + name, type=Path, required=name != "pfp")
    args = parser.parse_args()
    runner = args.runner.resolve()
    failed = verify(runner, args.core)
    if args.pfp:
        failed.extend(verify(runner, args.core, args.pfp))
    raise SystemExit(int(bool(failed)))
