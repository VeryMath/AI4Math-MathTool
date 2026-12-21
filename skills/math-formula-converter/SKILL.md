---
name: math-formula-converter
description: Convert LaTeX math to Presentation MathML and SymPy, export symbolic expressions to LaTeX, and check semantic round trips.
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

1. Identify source and target, scalar or matrix semantics, assumptions and excluded values. Request definitions for nonstandard macros. Preserve the original text next to each conversion.
2. For scalar LaTeX use [convert.py](scripts/convert.py). Inspect its expression tree for implicit multiplication, function names, subscripts, powers and fractions. The Presentation MathML is for display. Compare symbolic expressions using the original domain before simplifying.
3. For an existing trusted SymPy object use `sympy.latex(expr)` and `sympy.printing.mathml(expr, printer="content")`. Never execute pasted Python. For MathML input, use a MathML-capable reader such as Pandoc's HTML reader with a math element and check the resulting TeX separately.
4. Return the converted artifact and a per-expression verdict. Report unsupported notation or a changed branch explicitly. A successful round trip cannot detect a shared misinterpretation of the input.

See [worked example](README.md) or [中文示例](README.zh-CN.md) for a reproducible check.
