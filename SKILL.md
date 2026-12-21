---
name: ai4math-math-tool
description: Route formula conversion, BibTeX audits, glossary maintenance and MATLAB execution to standalone mathematical tools.
---


## Skill Version Check

Before using this Skill for a research task, resolve this SKILL.md to its actual source file (follow installation symlinks). The shared checker is `scripts/check_skill_version.py` relative to this file's directory. Run it with Python 3.10+ and Git; use one absolute task-record directory outside the installed repository for the entire research task:

    python "<absolute checker path>" --skill "<absolute SKILL.md path>" --task-dir "<absolute task record directory>"

If `pinned=true`, use that version and keep it unchanged; repeat this check when reloading the Skill. For `update_available`, `different_version`, `local_ahead`, `stale`, or `locally_modified`, briefly show the upstream status and available change summary, then ask whether to keep the current version or update. Never overwrite local modifications or automatically update. After the user chooses the version, rerun with `--pin` and the same task directory. An approved update must be checked again from the updated checkout before pinning. For `unknown`, report the reason; if a local Git snapshot is available and the user chooses to proceed, pin it without claiming it is current. If the checker or Git checkout is unavailable, report that version verification is unavailable. On `task_version_changed`, stop using the changed Skill for the current task. Never delete or replace an existing task record to bypass this check.

# AI4Math MathTool Router

Route each request to the narrowest matching package:

| Request | Package |
| --- | --- |
| Convert LaTeX, SymPy and MathML formulas | [math-formula-converter](skills/math-formula-converter/SKILL.md) |
| Check BibTeX keys and duplicate records | [math-reference-manager](skills/math-reference-manager/SKILL.md) |
| Build, update, query, back up, import, export, or review a bilingual mathematical glossary | `skills/math-glossary/SKILL.md` |
| Explicitly use MATLAB, operate on `.m` files, or obtain MATLAB-specific execution, test, toolbox, license, or numerical-validation evidence | `skills/matlab-runner/SKILL.md` |

Before running a package:

1. Read its `SKILL.md`.
2. Check its declared dependencies without installing them automatically.
3. Keep all user data and generated files in an explicit user-selected working
   directory.
4. Report missing dependencies, destructive operations, and publication
   constraints before acting.
