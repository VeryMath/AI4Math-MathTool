# math-formula-converter

[中文](README.zh-CN.md) · [Agent instructions](SKILL.md)

> Convert (x+1)² into LaTeX, SymPy and Presentation MathML. Verify the coefficient of x.

Expect 2 and a math root element. Preserve the exclusion x=1 when checking (x²−1)/(x−1). Install [dependencies](requirements.txt) in an isolated Python environment.

Run from this package in a full checkout.

```bash
python3 scripts/convert.py '(x+1)^2'
```
