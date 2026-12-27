from __future__ import annotations

import argparse
import datetime
from decimal import Decimal
from fractions import Fraction
from functools import reduce
import json
from operator import getitem
import os
from pathlib import Path
import platform
import re
import shlex
import subprocess
import sys
import tempfile
import time

from packaging.version import Version

import check_skill_version as checker
from skill_store import (
    LOCK, SCHEMA, cache_dir, canonical_url, digest, materialize, package_at, publish,
    read, read_lock, require_clean, snapshot_source, stamp, subdir, transaction, verify_stamp, verify_store, write,
)


def roots(directories):
    repos = {}
    for directory in directories:
        path = directory.resolve(strict=True)
        name = checker.read_config(path)["repository"]
        if name in repos:
            raise ValueError(f"Duplicate source for {name}")
        repos[name] = path
    return repos


def resolve_sources(args, repositories):
    candidates = {}
    for repo, path in repositories.items():
        require_clean(path)
        origin = checker.read_config(path)
        if args.upstream:
            commit = checker.fetch_head(path, origin, canonical_url(repo))
        else:
            commit = checker.resolve_commit(path, args.ref)
        manifest = checker.read_config(path, commit)
        if manifest["repository"] != repo:
            raise ValueError("Selected commit has different repository identity")
        for scope, data in checker.public_packages(manifest).items():
            for key in [data["id"], *data.get("aliases", [])]:
                if key in candidates:
                    raise ValueError(f"Multiple packages match {key}. Select the correct source.")
                candidates[key] = (path, commit, scope, manifest)
    return candidates


def compare(before, after):
    if before is None:
        return ["added"]
    if before["repository"] != after["repository"]:
        raise ValueError(f"Conflicting sources for {after['id']}")
    flags = checker.changes_between(before, after)[0]
    if before["scope"] != after["scope"]:
        flags.append("moved")
    return flags


def consistent(packages):
    # 同一个项目中显式选中的共享依赖不能与引用方的版本相互矛盾。
    for entry in packages.values():
        for dependency in packages.values():
            if entry["repository"] != dependency["repository"] or entry is dependency:
                continue
            scope = dependency["scope"]
            if scope in entry["dependencies"] and (
                entry["objects"][scope] != dependency["tree_sha"]
                or entry["effective"]["runtime"][scope] != dependency["effective"]["runtime"][scope]
            ):
                raise ValueError(f"{entry['id']} requires a different {dependency['id']} revision")


def plan(args, project):
    old = read_lock(project, optional=True)
    packages = old["packages"].copy()
    catalog_only = {}
    if args.history:
        if args.repo or args.skill or args.upstream:
            raise ValueError("Restore a complete historical revision without other selections")
        packages = read_lock(project, revision=args.history)["packages"]
    else:
        sources = roots(args.repo)
        candidates = resolve_sources(args, sources)
        names = args.skill or [n for n,p in packages.items() if p["repository"] in sources]
        if not names:
            raise ValueError("Specify --repo and select at least one --skill for a new project")
        for requested in names:
            if requested not in candidates:
                raise ValueError(f"Unavailable or renamed Skill {requested}. Check migrations.")
            chosen = package_at(*candidates[requested])
            key = chosen["id"]
            if chosen["channel"] != "stable" and not args.allow_preview:
                raise ValueError(f"{key} has no selected stable release. Review it before --allow-preview.")
            if args.version and (len(names) != 1 or chosen["version"] != args.version):
                raise ValueError("Select a single Skill and a --ref with the requested exact version")
            before = packages.get(key)
            if requested != key and requested in packages:
                before = packages.pop(requested)
                if key in packages:
                    raise ValueError(f"Conflicting current and former IDs: {requested}, {key}")
                if not chosen["release"].get("migration"):
                    raise ValueError("A renamed installed Skill requires a migration note")
            flags = compare(before, chosen)
            if before and before["id"] == key and not set(flags) - {"catalog"} and not args.repin:
                if "catalog" in flags:
                    catalog_only[key] = {"kept": before["commit"], "available": chosen["commit"]}
                continue
            packages[key] = chosen
    consistent(packages)
    changes = {}
    for name in sorted(packages.keys() | old["packages"].keys()):
        before, after = old["packages"].get(name), packages.get(name)
        if before == after:
            continue
        types = compare(before, after) if after else ["removed"]
        release = after["release"] if after else {}
        affected = checker.impact(before["release"] if before else {}, release, types)
        if after and after.get("local_base"):
            affected = "unknown"
        if before and after and before["version"] and after["version"]:
            if Version(before["version"]).major != Version(after["version"]).major:
                types.append("breaking")
        changes[name] = {"changes": types or ["repin"], "result_impact": affected,
                         "before": before["commit"] if before else None,
                         "after": after["commit"] if after else None,
                         "notes": release.get("change", ""), "checks": release.get("checks", []),
                         "affected_tasks": affected_tasks(project, name, before),
                         "paths": checker.changes_between(before, after)[1] if before and after else [],
                         "dependencies": after["dependencies"] if after else []}
    candidate = stamp({"schema_version": SCHEMA, "base": old["revision"], "packages": packages,
                       "changes":changes, "from_history":args.history})
    destination = subdir(project, ".verymath", "plans")/(candidate["revision"]+".json")
    write(destination, candidate)
    return {"plan": str(destination), "base":old["revision"], "changes":changes,
            "local_only":not args.upstream, "selected":list(packages), "catalog_only": catalog_only}


def affected_tasks(project, name, before):
    if not before:
        return []
    tasks = subdir(project, ".verymath", "tasks")
    return [path.parent.name for path in sorted(tasks.glob("*/" + LOCK))
            if read_lock(project, task=path.parent.name)["packages"].get(name) == before]


def entries(cache, packages):
    return {n:str(verify_store(cache_dir(cache,p), p)) for n,p in packages.items()}


def staged(args, project):
    candidate = verify_stamp(read(args.plan))
    if candidate["base"] != read_lock(project,optional=True)["revision"]:
        raise ValueError("Stale plan: project revision has changed")
    if not candidate["packages"]:
        raise ValueError("Empty selection")
    consistent(candidate["packages"])
    for n,p in candidate["packages"].items():
        if n != p["id"]:
            raise ValueError("Mismatched package ID")
    return candidate


def validate_trial(args, project, cache, candidate, receipt):
    packages = candidate["packages"]
    resolved = entries(cache, packages)
    if args.run_declared and args.check:
        raise ValueError("Choose supplied checks or declared checks")
    requested = {}
    if args.run_declared:
        for name in candidate["changes"]:
            if name in packages:
                requested[name] = packages[name]["release"].get("checks", [])
    for name, command in args.check:
        if name not in packages:
            raise ValueError(f"Not in this plan: {name}")
        requested.setdefault(name, []).append(command)
    metrics = {}
    for name, address, reference, absolute, relative in args.expect:
        if len(requested.get(name, [])) != 1:
            raise ValueError("Select exactly one JSON-producing command per measured Skill")
        keys = json.loads(address)
        if not isinstance(keys, list) or not keys or not all(
                (type(k) is int and k >= 0) or (isinstance(k, str) and re.fullmatch(r"[\w.-]+", k))
                for k in keys):
            raise ValueError("Use a JSON array of field names and nonnegative indices")
        tolerances = (Fraction(absolute), Fraction(relative))
        if min(tolerances) < 0:
            raise ValueError("Negative tolerance")
        metrics.setdefault(name, []).append((keys, Fraction(reference), *tolerances))
    tests = {}
    prior = read_lock(project, optional=True)
    if candidate["base"] != prior["revision"]:
        raise ValueError("The project changed before the trial started")
    # 同一个候选重测失败后，禁止继续使用上一次成功的记录。
    write(receipt, stamp({"schema_version": SCHEMA, "state":"testing",
                          "plan":candidate["revision"]}), replace=True)
    for name, commands in requested.items():
        if not commands:
            continue
        hashes = []
        for command in commands:
            argv = shlex.split(command)
            if not argv:
                raise ValueError("Empty command")
            trial = {"command_digest": digest(argv)}
            if args.compare and name in prior["packages"]:
                trial["previous"] = run_case(cache, prior["packages"][name], argv, args.timeout, metrics.get(name))
            trial.update(run_case(cache, packages[name], argv, args.timeout, metrics.get(name)))
            if "previous" in trial and trial["stdout_bytes"] and trial["previous"]["stdout_bytes"]:
                trial["same_stdout"] = trial["stdout_digest"] == trial["previous"]["stdout_digest"]
            hashes.append(trial)
        tests[name] = hashes
    entries(cache, packages)
    evidence = {"schema_version":SCHEMA, "plan":candidate["revision"], "state":"checked",
                "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "python":platform.python_version(),"tests":tests}
    if args.runtime:
        runtime = read(args.runtime)
        allowed = {"interpreter","libraries","solver","toolchain","model","seeds","data_revision",
                   "evaluation","tolerance","evidence"}
        if not isinstance(runtime, dict) or set(runtime)-allowed:
            raise ValueError("Unexpected runtime record fields")
        encoded = json.dumps(runtime, ensure_ascii=False, allow_nan=False)
        if re.search(r'(?:^|[\s"=])(?:/|~/|[a-zA-Z]:\\\\)|(?:api[_-]?key|secret|password|token)"\s*:', encoded, re.I):
            raise ValueError("Keep local paths and credential fields out of the shared lock")
        evidence["runtime"] = runtime
    write(receipt, stamp(evidence), replace=True)
    return {"checked":list(resolved),"executed":list(tests),"evidence":tests,"record":str(receipt),
            "unexecuted":[n for n in candidate["changes"] if n in packages and n not in tests]}


def measurements(raw, metrics):
    if not metrics:
        return []
    data = json.loads(raw, object_pairs_hook=checker._pairs, parse_float=Decimal)
    rows = []
    for keys, target, absolute, relative in metrics:
        value = reduce(getitem, keys, data)
        if type(value) not in (int, Decimal):
            raise ValueError(f"Expected a finite numeric measurement at {keys}")
        if abs(Fraction(value) - target) > absolute + relative*abs(target):
            raise ValueError(f"Outside tolerance at {keys}: got {value}, expected {target}")
        rows.append({"path":keys, "observed":str(value), "expected":str(target),
                     "atol":str(absolute), "rtol":str(relative)})
    return rows


def run_case(cache, package, argv, timeout, metrics):
    root = cache_dir(cache, package)
    verify_store(root, package)
    # 单独签出同一提交，允许测试在自己的目录中生成文件，保留只读版本。
    with tempfile.TemporaryDirectory(dir=cache, prefix="trial-") as folder:
        directory = Path(folder)
        checker.git(directory, "init", "-q")
        checker.git(directory, "fetch", "-q", "--depth=1", "--no-tags", "--no-recurse-submodules",
                    str(root), package["commit"], timeout=180)
        checker.git(directory, "switch", "--detach", package["commit"])
        verify_store(directory, package)
        work = directory / ".verification"
        work.mkdir(exist_ok=True)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(work), TEMP=str(work), TMP=str(work))
        start = time.monotonic()
        result = subprocess.run(argv, cwd=directory, env=env, timeout=timeout, capture_output=True, check=False)
        seconds = time.monotonic() - start
        if checker.resolve_commit(directory, "HEAD") != package["commit"]:
            raise ValueError("Trial changed the selected revision")
        checker.git(directory, "diff", "--exit-code", "--quiet", "HEAD", "--")
    report = result.stdout + result.stderr
    if result.returncode or ("unittest" in argv and (
            b"Ran 0 tests" in report or b"OK (skipped=" in report)):
        sys.stderr.buffer.write(report)
        raise RuntimeError(f"Failed, empty or skipped checks for {package['id']}. Review the output.")
    verify_store(root, package)
    return {"commit": package["commit"], "seconds": round(seconds, 6), "stdout_bytes":len(result.stdout),
            "measurements":measurements(result.stdout, metrics),
            "stdout_digest": digest(result.stdout.hex()), "stderr_digest": digest(result.stderr.hex())}


def dispatch(args):
    if args.action == "snapshot":
        return snapshot_source(args.repo, args.destination, args.include, args.approve_tree)
    project = args.project.resolve(strict=True)
    if not project.is_dir():
        raise ValueError("Expected an existing project directory")
    cache = args.cache.expanduser().resolve()
    if cache.is_relative_to(project):
        raise ValueError("Keep the local cache outside the shared project")
    if args.action == "plan":
        return plan(args, project)
    if args.action in ("status", "start", "restore"):
        if args.action == "start":
            with transaction(project):
                task_file = subdir(project, ".verymath", "tasks", args.task)/LOCK
                current = read_lock(project)
                entries(cache, current["packages"])
                write(task_file, current)
        lock = read_lock(project, task=args.task, revision=getattr(args, "revision", None))
        if args.action == "restore":
            sources = roots(args.repo)
            for pkg in lock["packages"].values():
                materialize(cache, pkg, sources, fetch=args.fetch)
        return {"revision": lock["revision"], "parent":lock["parent"], "task":args.task,
                "entries":entries(cache, lock["packages"]), "upstream":"not_checked",
                "verification":lock["verification"]}
    candidate = staged(args, project)
    packages = candidate["packages"]
    if args.action == "stage":
        sources = roots(args.repo)
        for pkg in packages.values():
            materialize(cache, pkg, sources, fetch=args.fetch)
        return {"plan":candidate["revision"],"candidates":entries(cache,packages)}
    receipt = subdir(project, ".verymath", "trials")/(candidate["revision"]+".json")
    if args.action == "test":
        with transaction(project):
            return validate_trial(args, project, cache, candidate, receipt)
    if not args.approve:
        raise ValueError("Review the plan and use --approve to select it")
    entries(cache, packages)
    evidence = verify_stamp(read(receipt))
    if evidence.get("state") != "checked" or evidence["plan"] != candidate["revision"]:
        raise ValueError("Missing completed candidate checks")
    untested = [n for n in candidate["changes"] if n in packages and n not in evidence["tests"]]
    if untested and not args.accept_unverified:
        raise ValueError(f"Unexecuted methods: {untested}. Run checks or explicitly accept unverified methods.")
    risks = [n for n, c in candidate["changes"].items()
             if c["before"] and (c["result_impact"] in ("mathematical","unknown")
                                 or set(c["changes"]) & {"breaking","removed","moved","protocol"})]
    if risks and not args.ack_impact:
        raise ValueError(f"Review affected results for {risks} and explicitly acknowledge with --ack-impact")
    evidence = {"trial":evidence, "affected":risks, "unexecuted":untested}
    lock = publish(project, candidate["base"], packages, evidence)
    return {"revision":lock["revision"], "parent":lock["parent"], "affected":risks,
            "unexecuted":untested,"entries":entries(cache,packages)}


def main():
    parser = argparse.ArgumentParser(description="Plan, try and adopt project-scoped VeryMath releases")
    commands = parser.add_subparsers(required=True, dest="action")
    snapshot = commands.add_parser("snapshot", help="Preserve selected local changes in a separate checkout")
    snapshot.add_argument("--repo", type=Path, required=True)
    snapshot.add_argument("--destination", type=Path, required=True)
    snapshot.add_argument("--include", action="append", default=[])
    snapshot.add_argument("--approve-tree", help="Save only the exact tree printed by an earlier inspection")
    for name in ("plan","stage","test","apply","start","status","restore"):
        command = commands.add_parser(name)
        command.add_argument("--project", required=True, type=Path)
        command.add_argument("--cache", type=Path, default=os.environ.get("VERYMATH_CACHE","~/.cache/verymath"))
        if name in ("plan","stage","restore"):
            command.add_argument("--repo", action="append", type=Path, default=[])
        if name == "plan":
            command.add_argument("--skill", action="append", default=[])
            refs = command.add_mutually_exclusive_group()
            refs.add_argument("--ref", default="HEAD")
            refs.add_argument("--upstream", action="store_true")
            refs.add_argument("--history")
            command.add_argument("--version")
            command.add_argument("--repin", action="store_true")
            command.add_argument("--allow-preview", action="store_true")
        if name in ("stage","restore"):
            command.add_argument("--fetch", action="store_true")
        if name in ("stage","test","apply"):
            command.add_argument("--plan", required=True, type=Path)
        if name == "test":
            command.add_argument("--check", nargs=2, action="append", default=[], metavar=("SKILL","COMMAND"))
            command.add_argument("--run-declared", action="store_true")
            command.add_argument("--timeout", type=int, default=120)
            command.add_argument("--runtime", type=Path)
            command.add_argument("--compare", action="store_true",
                                 help="Run each selected command on the previous copy as well")
            command.add_argument("--expect", nargs=5, action="append", default=[],
                                 metavar=("SKILL", "JSON_KEYS", "TARGET", "ATOL", "RTOL"))
        if name == "apply":
            command.add_argument("--approve", action="store_true")
            command.add_argument("--accept-unverified", action="store_true")
            command.add_argument("--ack-impact", action="store_true")
        if name in ("start","status","restore"):
            command.add_argument("--task", required=name=="start")
            if name != "start":
                command.add_argument("--revision")
    print(json.dumps(dispatch(parser.parse_args()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, IndexError, TypeError, ArithmeticError, OSError, RuntimeError,
            subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error)) from error
