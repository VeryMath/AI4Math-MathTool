import argparse
import json

from latex2mathml.converter import convert
from sympy import Expr, latex, simplify, srepr
from sympy.parsing.latex import parse_latex


def scalar(tex):
    # ANTLR 跳过括号的大小指令，严格模式按首尾位置检查输入。
    tex = tex.replace(r"\left(", "(").replace(r"\right)", ")")
    return parse_latex(tex, strict=True)


def translate(source):
    expr = scalar(source)
    if not isinstance(expr, Expr) or expr.is_commutative is not True:
        raise ValueError("Expected a commutative scalar expression")
    tex = latex(expr)
    back = scalar(tex)
    if expr.free_symbols != back.free_symbols or simplify(expr-back) != 0:
        raise ValueError("Symbolic round trip not established")
    return {"original": source, "tree": srepr(expr), "latex": tex,
            "presentation_mathml": convert(source),
            "domain_check": "Review original domain and branch assumptions separately"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("latex")
    print(json.dumps(translate(parser.parse_args().latex), ensure_ascii=False, indent=2))
