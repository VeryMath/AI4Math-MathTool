# AI4Math-MathTool

[中文说明](README.zh-CN.md)

AI4Math-MathTool is the VeryMath repository for standalone mathematical tools
and lightweight coding-agent adapters. Each package provides an explicit
workflow, provenance, and independently testable behavior.

## Changelog
- **2026-12-27** — Run each trial in a disposable checkout of the verified revision and keep cached task sources read-only.
- **2026-12-27** — Add bilingual task discovery, individual preview versions, dependency-aware change reports and offline checks. See the [task catalog](scripts/skill-catalog.json) and [method versions](scripts/skill-version.json).

- **2026-12-21** — Add formula conversion and BibTeX auditing tools for review.

- **2026-12-10** — Add a host-independent Skill Version Check Protocol with Git Tree SHA update checks, local-change protection, research task version records, and CI validation.

## Included tools

[Project version management](docs/project-versions.md) covers selection, isolated trials, numerical tolerances, task locks, offline recovery and preservation of local changes.

| Tool | Purpose | Status |
| --- | --- | --- |
| [math-formula-converter](skills/math-formula-converter/README.md) | Convert LaTeX, SymPy and MathML expressions | In review |
| [math-reference-manager](skills/math-reference-manager/README.md) | Audit citation keys and duplicate records | In review |
| [`math-glossary`](skills/math-glossary/) | Build, review, back up, import, export, and maintain bilingual mathematical glossaries | Released in [`v0.1.0`](https://github.com/VeryMath/AI4Math-MathTool/releases/tag/v0.1.0) under the MIT License |
| [`matlab-runner`](skills/matlab-runner/) | Route explicit MATLAB tasks through an available MATLAB MCP server with execution, testing, and numerical-validation evidence | Review candidate; unreleased |

Each package keeps its own workflow, dependencies, provenance, normalization
record, and tests. Course origin is recorded as metadata; it does not determine
repository boundaries.

## Validation

Keep the checkout intact and link only the chosen package directory into your agent's skill directory. Install the dependencies from its requirements.txt in a dedicated environment. The examples run from their own package directories.

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s skills/math-glossary/tests -v
python3 -m unittest discover -s skills/matlab-runner/tests -v
```

## Publication status

This is the public canonical repository. The initial
[`v0.1.0`](https://github.com/VeryMath/AI4Math-MathTool/releases/tag/v0.1.0)
release is licensed under the [MIT License](LICENSE); the source-publication
instruction and third-party review are recorded in
[`skills/math-glossary/PROVENANCE.yaml`](skills/math-glossary/PROVENANCE.yaml).
The original submission remains in a teacher-controlled, Git-ignored archive.
Contributor names use the course-wide English romanization convention.

`matlab-runner` is a separate review candidate contributed by `njustar2002`.
Its publication authorization and source checksum are recorded in
[`skills/matlab-runner/PROVENANCE.yaml`](skills/matlab-runner/PROVENANCE.yaml).
It is not included in the historical `v0.1.0` release.

See [THIRD_PARTY.md](THIRD_PARTY.md) for dependency and material boundaries,
[SECURITY.md](SECURITY.md) for safe operation, and
[PUBLISHING.md](PUBLISHING.md) for the remote publication procedure.


## Skill Version Check Protocol

Run `python3 scripts/check_skill_version.py --batch --offline` for a local inventory. Omit
`--offline` to compare with the configured upstream once per repository. To compare two
commits locally, use `python3 scripts/check_skill_version.py --report --base HEAD^1`.
Catalog changes alone keep the selected method. Verify protocol, method and dependency
changes separately. The [project version tool](https://github.com/VeryMath/AI4Math-MathTool)
supports isolated trials, exact project selections and task-specific restoration. Preview
entries require explicit selection. Each check lists its command. The trial record stores execution evidence.

For Co-Math, run `co-math skill-source add --repo /path/to/this/checkout` in the research
project and then `co-math suggest-skills --query "your research question"`. Direct use of a
package remains independent of Co-Math.

Codex, OpenCode, and other coding agents follow the version-check instructions in `SKILL.md` and run the shared checker on first use of a Skill in each research task. No Skillshare installation, agent plugin, or native hook configuration is required. This instruction-based protocol does not guarantee host-enforced invocation; report a version check only when the checker returns a result.

Keep the full Git checkout and existing linked installation. Run `scripts/check_skill_version.py` with Python 3.10+ and Git, passing `--skill` with the absolute SKILL.md path and `--task-dir` with a task record directory outside the installed repository. Checks only fetch Git objects; updates require approval and the selected version remains fixed during a task. Copies without Git history cannot establish a source version. Add one dated changelog sentence to every root README when changing Skills; CI verifies coverage and changelog entries.
