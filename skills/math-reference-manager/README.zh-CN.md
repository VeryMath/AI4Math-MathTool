# math-reference-manager

[English](README.md) · [执行说明](SKILL.md)

> 对照[作者页面](https://web.stanford.edu/~boyd/papers/admm_distr_stats.html)检查 [Boyd 文献](examples/boyd.bib)的引用键和重复项。

本地有一条匹配记录。将同一文件传入两次应报告冲突并以非零状态退出。仅凭引用键存在，不能证明文献支持正文论断。需要 [Pybtex](requirements.txt)。

在完整仓库的当前技能目录运行以下命令。

确认后追加 `--merge-identical new.bib` 可导出新文件，只合并键和记录都相同的条目。保留原文件中的注释和格式。

```bash
python3 scripts/audit.py examples/boyd.bib --cite boyd2011admm
```
