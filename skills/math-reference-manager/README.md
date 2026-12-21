# math-reference-manager

[中文](README.zh-CN.md) · [Agent instructions](SKILL.md)

> Audit the supplied [Boyd entry](examples/boyd.bib) against the [author record](https://web.stanford.edu/~boyd/papers/admm_distr_stats.html). Check the citation key and list identifier collisions.

The single key resolves locally. Passing the same library twice should flag a duplicate and return a nonzero status. Install [Pybtex](requirements.txt) separately.

Run from this package in a full checkout.

For a reviewed merge, append `--merge-identical new.bib` with an unused filename. Only identical records under the same key are combined. Retain the originals to preserve comments.

```bash
python3 scripts/audit.py examples/boyd.bib --cite boyd2011admm
```
