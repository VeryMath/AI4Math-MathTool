import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import check_skill_version as checker


# 上次扩充的九个合并提交。使用固定对象，避免分支移动改变回归样本。
RELEASE = {
    "AI4Math-Auto-Research": "5cb0a4a4cbf3b6746fea6a50bb7eb76b3869e543",
    "AI4Math-Computational-Mathematics": "d7142d5c8b47c6305430f04023c503169c0db54c",
    "AI4Math-Evolving": "c0712dfe1197084c2ae3629a7cea0232308755f3",
    "AI4Math-Lean-Agents": "2e63ce9355a804d6f4f2f7bdf35ccfc9ae5929ef",
    "AI4Math-MathTool": "1aad2bdb076c81229f8dff124e1eb6b3b5c6680b",
    "AI4Math-Optimization": "be096f4235f3fdaba008d64e16b62dd92018cb1c",
    "AI4Math-Paper-Reading": "54aa032b4ce78f827e35153428a49b3bb54d3f2d",
    "AI4Math-Sagemath-skill": "e9c71b9be073b62fe5dacf0a5a929934c83ca1b8",
    "AI4Math-Writing": "8d18c48bd96fd00b5730f7664bda72cb0343b286",
}


def replay(root):
    counts = Counter()
    for name, commit in RELEASE.items():
        repo = root / name
        event = checker.release_report(repo, commit + "^1", commit)
        if event["repository"] != "VeryMath/" + name:
            raise ValueError(f"Incorrect identity in {name}")
        for package in event["packages"]:
            key = ",".join(package["changes"]) or "unchanged"
            counts[key] += 1
            if key in ("catalog", "unchanged") and package["result_impact"] != "none":
                raise ValueError(f"Unrelated change affected {package['id']}")
    if counts != {"added": 15, "package": 4, "catalog": 25, "unchanged": 1}:
        raise ValueError(f"Review the historical classification: {dict(counts)}")
    return dict(counts)


def verify(root):
    digest = sha256(Path(checker.__file__).read_bytes()).hexdigest()
    entries = {}
    sources = {}
    for name in [*RELEASE, "co-mathematician"]:
        source = root / name
        if sha256((source / checker.CHECKER).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checker differs in {name}")
        config = checker.read_config(source)
        checker.validate(source, config)
        if config["repository"] != "VeryMath/" + name:
            raise ValueError(f"Unexpected repository in {name}")
        dirty = bool(checker.output(source, "status", "--porcelain"))
        sources[name] = {"head": checker.resolve_commit(source, "HEAD"), "changed": dirty}
        if name in RELEASE:
            for package in checker.public_packages(config).values():
                key = package["id"]
                if key in entries:
                    raise ValueError(f"Duplicate public method {key}")
                entries[key] = name
    return {"method_count": len(entries), "checker_sha256":digest, "sources":sources}


def replay_tasks(root, records):
    counts = Counter()
    for path in sorted(records.glob("*.json")):
        original = json.loads(path.read_bytes(), object_pairs_hook=checker._pairs)
        repo = original["repository"].split("/")[1]
        if repo not in RELEASE:
            raise ValueError(f"Unexpected historical source {repo}")
        current = root / repo
        if checker.resolve_commit(current, "HEAD") != RELEASE[repo]:
            raise ValueError("Use the original released checkout to evaluate a historical task")
        config = checker.read_config(current)
        if path != checker.lock_path(records, config, original["scope"]):
            raise ValueError("Task ID does not match the package")
        result = checker.check_version(current, config, original["skill"], task_dir=records, offline=True)
        counts[result["status"]] += 1
    if counts != {"pinned": 26, "task_version_changed": 4}:
        raise ValueError(f"Review historical task decisions: {dict(counts)}")
    return dict(counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Verify the local VeryMath release set and replay historical updates")
    cli.add_argument("--repos-root", type=Path, required=True)
    cli.add_argument("--historical-only", action="store_true")
    cli.add_argument("--task-records", type=Path, help="Original records for the 30 pre-expansion tasks")
    args = cli.parse_args()
    base = args.repos_root.resolve(strict=True)
    report = {"historical": replay(base)}
    if args.task_records:
        report["historical_tasks"] = replay_tasks(base, args.task_records.resolve(strict=True))
    if not args.historical_only:
        report.update(verify(base))
    print(json.dumps(report, indent=2))
