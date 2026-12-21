---
name: math-reference-manager
description: Audit BibTeX libraries for duplicate identifiers, metadata conflicts and unresolved citation keys, then prepare a reviewed merge.
---

## Skill Version Check

Resolve the package symlink. Use Python 3.10+ and Git from the full checkout.
Run `python3 ../../scripts/check_skill_version.py --skill "$PWD/SKILL.md" --task-dir "$TASK_DIR"`
from the physical package directory, with TASK_DIR set to an absolute directory outside the checkout for this task.
Keep pinned sources fixed. On task_version_changed stop and report the change.
If unpinned, show local edits and upstream status before asking which version to keep.
Rerun with --pin after selection. Never overwrite edits or update automatically.
If verification is unavailable, identify the missing evidence.

## Workflow

1. Preserve the original library and citation keys. Use [audit.py](scripts/audit.py) on UTF-8 BibTeX files. Pass the keys cited in the manuscript as repeated --cite arguments. Obtain them from the bibliography backend or a TeX-aware reader, including supplementary files.
2. Review each DOI cluster first. Same title and year is only a lead. Distinguish preprints, journal versions, translations and errata. Verify title, authors, year and page or theorem against the intended source. Verify the cited passage actually supports the claim.
3. Report confirmed aliases, unresolved keys, conflicting fields and evidence URLs. After approval select a canonical key, rewrite references using a format-aware tool and export a new library with Pybtex. Compare entry counts, crossrefs and the built bibliography before replacing any original.
4. After approval use `--merge-identical NEW.bib` for a new output file. This merges repeated identical records with the same key. Resolve different keys with the same DOI or conflicting records separately. Pybtex rewrites formatting and comments, so retain both originals.
5. Preserve uncertainty when the source cannot be accessed. Local key resolution alone establishes neither publication status nor claim support.

See [worked example](README.md) or [中文示例](README.zh-CN.md) for a reproducible check.
