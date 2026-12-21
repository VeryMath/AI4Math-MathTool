from pathlib import Path
import runpy
import tempfile
import unittest
import xml.etree.ElementTree as ET

from sympy import Symbol
from sympy.parsing.latex.errors import LaTeXParsingError


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class ToolTests(unittest.TestCase):
    def test_scalar(self):
        module = runpy.run_path(str(SKILLS / "math-formula-converter/scripts/convert.py"))
        x = Symbol("x")
        result = module["translate"]("(x+1)^2")
        self.assertEqual(module["scalar"](result["latex"]).expand().coeff(x), 2)
        math = ET.fromstring(result["presentation_mathml"])
        self.assertEqual(math.tag, "{http://www.w3.org/1998/Math/MathML}math")
        self.assertIsNotNone(math.find(".//{*}msup"))
        rational = module["translate"](r"\frac{x^2-1}{x-1}")
        self.assertEqual(module["scalar"](rational["latex"]).subs(x, 2), 3)
        with self.assertRaises(LaTeXParsingError):
            module["translate"]("x+")

    def test_real_reference(self):
        package = SKILLS / "math-reference-manager"
        check = runpy.run_path(str(package / "scripts/audit.py"))["audit"]
        bib = package / "examples/boyd.bib"
        self.assertEqual(check([bib], ["boyd2011admm"])["unresolved"], [])
        data = check([bib, bib], ["boyd2011admm"])
        self.assertIn("10.1561/2200000016", data["duplicate_dois"])
        self.assertEqual(len(data["duplicate_keys"]["boyd2011admm"]), 2)
        merge = runpy.run_path(str(package / "scripts/audit.py"))["merge_identical"]
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "merged.bib"
            self.assertEqual(merge([bib,bib], output, ["boyd2011admm"]), 1)
            self.assertEqual(check([output], ["boyd2011admm"])["unresolved"], [])
            with self.assertRaises(FileExistsError):
                merge([bib], output, [])
