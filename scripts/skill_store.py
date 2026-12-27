from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from filelock import FileLock

import check_skill_version as checker


LOCK = "verymath.lock.json"
SCHEMA = 1


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    return json.loads(path.read_bytes(), object_pairs_hook=checker._pairs)


def subdir(root, *parts):
    path = root
    for name in parts:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in (".", ".."):
            raise ValueError(f"Invalid directory component: {name}")
        path = path / name
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link: {path}")
    return path


def write(path, data, *, replace=False):
    if path.is_symlink():
        raise ValueError(f"Refusing symbolic link: {path}")
    if not replace:
        if path.exists():
            if read(path) != data:
                raise FileExistsError(path)
            return
        checker.create_record(path, data)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
        temp = Path(stream.name)
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def stamp(data):
    return dict(data, revision=digest(data))


def verify_stamp(value):
    if value.get("schema_version") != SCHEMA or value.get("revision") != digest(
            {k:v for k,v in value.items() if k != "revision"}):
        raise ValueError("Record changed or unsupported schema")
    return value


def check_id(value):
    if not re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", value):
        raise ValueError("Expected a full Git object ID")
    return value


def cache_dir(cache, package):
    if not re.fullmatch("VeryMath/[a-zA-Z0-9][a-zA-Z0-9._-]*", package["repository"]):
        raise ValueError("Invalid repository identity")
    return subdir(cache, package["repository"].split("/")[1], check_id(package["commit"]))


def canonical_url(repo):
    if not re.fullmatch("VeryMath/[a-zA-Z0-9][a-zA-Z0-9._-]*", repo):
        raise ValueError("Invalid repository identity")
    return "https://github.com/" + repo + ".git"


def package_at(root, commit, scope, config):
    metadata = checker.public_packages(config)[scope]
    snap = checker.snapshot_at(root, commit, scope, config)
    if not all(snap["objects"].values()) or scope + "/SKILL.md" not in config["skills"]:
        raise ValueError(f"Missing declared input for {scope}")
    if config["skills"][scope+"/SKILL.md"] != scope:
        raise ValueError("Public entrypoint and scope disagree")
    subject = checker.output(root, "show", "-s", "--format=%s", commit)
    if subject.startswith("VeryMath local snapshot of "):
        snap["local_base"] = check_id(subject.removeprefix("VeryMath local snapshot of "))
    return dict(snap, id=metadata["id"], repository=config["repository"],
                url=canonical_url(config["repository"]), scope=scope, path=scope+"/SKILL.md",
                version=metadata.get("version"),
                channel="local" if "local_base" in snap else metadata.get("channel", "unversioned"),
                dependencies=checker.dependency_paths(config, scope)[1:])


def require_clean(root):
    if Path(checker.output(root,"rev-parse","--show-toplevel")).resolve() != root.resolve():
        raise ValueError("Expected the root of a Git checkout")
    if checker.git(root,"status","--porcelain","-z","--untracked-files=all").stdout:
        raise ValueError(f"Changes in {root.name}. Preserve them before selecting a commit.")


def verify_store(root, package):
    if not root.is_dir():
        raise FileNotFoundError(f"Missing {package['id']} at {package['commit']}. Use restore.")
    require_clean(root)
    if checker.git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z").stdout:
        raise ValueError(f"Unrecorded files in the version store for {package['id']}")
    commit = checker.resolve_commit(root, "HEAD")
    if commit != package["commit"]:
        raise ValueError("Unexpected revision in the version store")
    config = checker.read_config(root, commit)
    if package_at(root, commit, package["scope"], config) != package:
        raise ValueError(f"Package inputs changed for {package['id']}")
    return root/package["path"]


def snapshot_source(source, destination, include, approve):
    source = source.expanduser().resolve(strict=True)
    destination = destination.expanduser().absolute()
    if destination.is_symlink() or destination.exists() or destination.resolve().is_relative_to(source):
        raise ValueError("Choose a new snapshot directory outside the original checkout")
    if Path(checker.output(source, "rev-parse", "--show-toplevel")).resolve() != source:
        raise ValueError("Expected a repository root")
    base = checker.resolve_commit(source, "HEAD")
    repo = checker.read_config(source, base)["repository"]
    if checker.read_config(source)["repository"] != repo:
        raise ValueError("Local edits changed the repository name")
    for name in include:
        path = source / checker.validate_path(name)
        if not path.is_file() or path.resolve() != path or checker.git(
                source, "check-ignore", "--quiet", "--", name, allowed=(0, 1)).returncode == 0:
            raise ValueError(f"Select an individual non-ignored local file: {name}")
    if checker.git(source, "ls-files", "--unmerged").stdout:
        raise ValueError("Resolve unmerged files before preserving the working tree")
    # 使用独立 Git 索引读取工作目录，不改变原分支、文件或暂存区。
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        scratch = Path(directory).resolve()
        checker.git(scratch, "init", "-q", "--bare")
        checker.git(scratch, "fetch", "-q", "--depth=1", "--no-tags", str(source), base)
        options = ["--git-dir=" + str(scratch), "--work-tree=" + str(source)]
        checker.git(source, *options, "read-tree", base)
        checker.git(source, *options, "add", "--update", "--", ".")
        if include:
            checker.git(source, *options, "add", "--", *include)
        tree = checker.output(scratch, "write-tree")
        changes = checker.git(scratch, "diff", "--name-only", "-z", base, tree).stdout
        files = [os.fsdecode(k) for k in changes.split(b"\0") if k]
        unknown = checker.git(source, "ls-files", "--others", "--exclude-standard", "-z").stdout
        excluded = [os.fsdecode(k) for k in unknown.split(b"\0") if k and os.fsdecode(k) not in include]
        result = {"base":base, "repository":repo, "tree":tree, "files":files, "excluded":excluded}
        if not files:
            raise ValueError("No selected changes")
        if not approve:
            return dict(result, saved=False)
        if approve != tree:
            raise ValueError("The selected files changed. Inspect the new tree before approving it.")
        if any(line.startswith((b"120000 ", b"160000 ")) for line in
               checker.git(scratch, "ls-tree", "-r", "-z", tree).stdout.split(b"\0")):
            raise ValueError("Snapshots require regular tracked files")
        commit = checker.output(scratch, "commit-tree", tree, "-m", "VeryMath local snapshot of " + base)
        checkout = scratch / "copy"
        checkout.mkdir()
        checker.git(checkout, "init", "-q")
        checker.git(checkout, "fetch", "-q", "--no-tags", str(scratch), commit)
        checker.git(checkout, "-c", "advice.detachedHead=false", "switch", "--detach", commit)
        require_clean(checkout)
        if checker.read_config(checkout)["repository"] != repo:
            raise ValueError("Incorrect snapshot source")
        checkout.rename(destination)
        return dict(result, saved=True, commit=commit, directory=str(destination))


def _seal(root):
    # 保持 Git 元数据可用，运行输入只读。消费前再次核对版本和工作目录。
    for base, dirs, files in os.walk(root, topdown=True):
        if Path(base) == root:
            dirs.remove(".git")
        for name in dirs+files:
            item = Path(base)/name
            if item.is_symlink():
                raise ValueError(f"Unexpected link in candidate: {name}")
            item.chmod(item.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def materialize(cache, package, sources, *, fetch):
    destination = cache_dir(cache, package)
    destination.parent.mkdir(parents=True, exist_ok=True)
    repo, commit = package["repository"], package["commit"]
    with FileLock(str(destination)+".guard", timeout=15):
        if not destination.exists():
            if package.get("local_base") and repo not in sources:
                raise ValueError("Restore a local selection from its saved snapshot using --repo")
            if repo not in sources and not fetch:
                raise ValueError(f"Supply --repo for {repo} or request --fetch to restore {commit}")
            source = str(sources[repo]) if repo in sources else canonical_url(repo)
            # 在全新的目录中签出，原有项目和活跃任务都不切换分支。
            with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
                tree = Path(folder)/"checkout"
                tree.mkdir()
                checker.git(tree, "init", "-q")
                checker.git(tree, "fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
                            "--depth=1", source, commit, timeout=180)
                checker.git(tree, "-c", "advice.detachedHead=false", "switch", "--detach", commit)
                verify_store(tree, package)
                _seal(tree)
                tree.rename(destination)
                destination.chmod(0o555)
        return verify_store(destination, package)


def read_lock(project, *, task=None, revision=None, optional=False):
    if task and revision:
        raise ValueError("Select a task or a revision")
    path = project/LOCK
    if task:
        path = subdir(project, ".verymath", "tasks", task)/LOCK
    if revision:
        path = subdir(project, ".verymath", "history")/(check_id(revision)+".json")
    if optional and not path.exists() and not path.is_symlink():
        return {"revision": None, "packages": {}}
    lock = verify_stamp(read(path))
    if revision and lock["revision"] != revision:
        raise ValueError("History version mismatch")
    for name, p in lock["packages"].items():
        if name != p["id"] or p["url"] != canonical_url(p["repository"]):
            raise ValueError("Invalid package in project record")
        check_id(p["commit"])
        checker.validate_path(p["path"])
    return lock


def transaction(project):
    directory = subdir(project, ".verymath")
    directory.mkdir(exist_ok=True)
    return FileLock(str(directory/"write.guard"), timeout=10)


def publish(project, expected, packages, evidence):
    with transaction(project):
        current = read_lock(project, optional=True)
        if current["revision"] != expected:
            raise ValueError("Project was updated by another operation. Review a fresh plan.")
        if current["packages"] == packages:
            return current
        history = subdir(project, ".verymath", "history")
        if expected:
            write(history/(expected+".json"), current)
        lock = stamp({"schema_version":SCHEMA, "parent":expected, "packages":packages,
                      "verification":evidence})
        write(history/(lock["revision"]+".json"), lock)
        write(project/LOCK, lock, replace=True)
        return lock
