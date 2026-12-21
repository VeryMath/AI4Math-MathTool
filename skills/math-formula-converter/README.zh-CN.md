# math-formula-converter

[English](README.md) · [执行说明](SKILL.md)

> 将 (x+1)² 转为 LaTeX、SymPy 和展示用 MathML，核对一次项系数。

一次项系数应为 2，根元素为 math。另检查 (x²−1)/(x−1) 时必须保留 x≠1。依赖见 [requirements.txt](requirements.txt)。

在完整仓库的当前技能目录运行以下命令。

```bash
python3 scripts/convert.py '(x+1)^2'
```
