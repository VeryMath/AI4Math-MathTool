# Project Skill versions

[中文](project-versions.zh-CN.md) · [CLI](../scripts/verymath.py) · [Dependencies](../scripts/requirements-versions.txt)

Use Python 3.10+, Git, full source repositories and an existing research project in another
directory. Run these commands at the MathTool root in a dedicated environment. Trial commands use
the current PATH. This example reads local sources after dependency installation.

```bash
python3 -m pip install -r scripts/requirements-versions.txt
VM=scripts/verymath.py
PROJECT=../Cycles
READING=../AI4Math-Paper-Reading
python3 "$VM" plan --project "$PROJECT" --repo "$READING" --skill research-primer --allow-preview
```

Set `PLAN` to the returned plan path. Review package changes, affected tasks, input paths,
dependencies, declared checks and the expected impact on results. Repeat `--repo` and `--skill`
for a group. Omitting methods selects the project's existing entries in the supplied repositories.
The default source is local HEAD. Use `--upstream` to query each upstream once or `--ref` for a
specific Git revision. `--version` checks an exact package version for a single selection.
Preview and unversioned sources require explicit selection.

## Trials and adoption

```bash
python3 "$VM" stage --project "$PROJECT" --plan "$PLAN" --repo "$READING"
python3 "$VM" test --project "$PROJECT" --plan "$PLAN" --run-declared
python3 "$VM" apply --project "$PROJECT" --plan "$PLAN" --approve
python3 "$VM" start --project "$PROJECT" --task limits
python3 "$VM" status --project "$PROJECT" --task limits
```

Read the commands and code before choosing `--run-declared`. Each command receives a fresh writable
checkout of the verified commit. Temporary results are discarded after measuring the output and
checking that tracked files are unchanged. The shared cache stays read-only. Commands run with
your normal account privileges. Check network, private data,
model access and compute costs separately. The manager does not install method dependencies.
Missing trials stay visible and require `--accept-unverified`. Protocol changes, unknown or
mathematical impact, removals, moves and incompatible versions require review and `--ack-impact`.
Concurrent writers must start from the same current revision. Stale plans fail. For separate
Git clones revalidate against the latest shared revision before merging.

For a custom trial, `--check` takes a method and one command to run from its repository root.
`--compare` runs the same command on the previous selection. Select commands understood by both
versions. The following example needs a plan for `osqp-solver` and its runtime dependencies.

```bash
python3 "$VM" test --project "$PROJECT" --plan "$PLAN" --compare \
  --check osqp-solver 'python skills/osqp-solver/scripts/solve_qp.py skills/osqp-solver/references/feasible-example.json' \
  --expect osqp-solver '["statistics","objective"]' 1.88 1e-9 0 \
  --expect osqp-solver '["solution","x",0]' 0.3 1e-9 0
```

Each `--expect` takes a method, JSON list of field names and indices, target, absolute tolerance
and relative tolerance. Rational arithmetic checks |observed−target| ≤ atol + rtol × |target|.
Timing can change the full output digest even when the selected values match. Record the scope of
the check. `--runtime` accepts a shareable JSON object with optional fields `interpreter`,
`libraries`, `solver`, `toolchain`, `model`, `seeds`, `data_revision`, `evaluation`, `tolerance`
and `evidence`. Keep machine paths, credentials and private data out of the lock. Preserve the
runtime and original inputs separately.

## Task locks and recovery

`verymath.lock.json` records commits, package objects, transitive dependencies, checker identity,
effective configuration and trials. Keep it, `.verymath/history/` and
`.verymath/tasks/<id>/verymath.lock.json` in the team's private project if appropriate.
Plans, trial receipts and `.verymath/write.guard` are local. Existing single-task records still
work with `check_skill_version.py --task-dir`. They remain separate from the project lock.

Use the entry returned by `status` or `co-math skill-source locate --project "$PROJECT" --task limits --skill research-primer`.
The default store is `~/.cache/verymath/<repo>/<commit>/`. Set `VERYMATH_CACHE` to change it.
A task keeps its own version when the project moves. Restore with the recorded source.

```bash
python3 "$VM" restore --project "$PROJECT" --task limits --repo "$READING"
python3 "$VM" status --project "$PROJECT" --revision "$REVISION"
python3 "$VM" plan --project "$PROJECT" --history "$REVISION"
```

Use an exact history revision. Restoration leaves the active project unchanged. To select that
revision, repeat the trial and adoption steps. Offline checks verify local content. With
`--fetch` and no local source the manager can request the exact commit from the public repository.
Missing objects stop restoration. Use an empty cache location to recover from a corrupt local copy.

## Local changes

```bash
python3 "$VM" snapshot --repo "$READING" --destination ../reading-local
python3 "$VM" snapshot --repo "$READING" --destination ../reading-local --approve-tree "$TREE"
```

Inspect the changed files and set `TREE` to the tree ID from the first call. Repeat the same
`--include` options to include individual untracked files. The snapshot uses on-disk tracked
contents, preserves the original index and branch, and rejects ignored additions, symlinks
and unresolved conflicts. The approved call creates an independent checkout using your local
Git identity. Use that directory with `--repo` and preview selection. The lock records the original
commit and local channel. Retain this checkout and its Git objects for offline restoration.

## Maintainer checks

Maintain the shared checker here. Each of the nine method repositories and Co-Math stores a
fixed copy. Run `python3 scripts/check_skill_version.py --validate` in each, then
`python3 scripts/verify_release_set.py --repos-root ..` here. This requires sibling checkouts and
the history of the nine December 21 expansion commits. It compares checker digests and checks
public IDs, dependencies and the historical classification.

Keep IDs stable. Record old IDs in `aliases` with `migration` instructions. Use patch, minor
and major increments for documentation corrections, compatible additions and incompatible
changes. State compatibility explicitly during 0.x. Inputs, units, assumptions, default models,
stopping rules and evidence requirements define the public interface. Classify `result_impact`
independently. For mathematical corrections name the affected releases, old and corrected
judgments and work to rerun in `change`. Catalog edits alone preserve the selected commit unless
explicitly changed with `--repin`. Before release, compare `python3 scripts/check_skill_version.py --report --base main --summary`
with the actual example results.
