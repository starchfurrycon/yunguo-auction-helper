"""Check the shipped modules independently of the optional archive tools."""
import ast
from pathlib import Path
import unittest


class OfflineTests(unittest.TestCase):
    def test_runtime_imports(self):
        allowed = {"argparse", "pathlib", "sys", "tkinter", "yunguo", "traceback",
                   "random", "re", "unicodedata", "dataclasses", "typing", "ctypes", "os"}
        root = Path(__file__).resolve().parents[1] / "yunguo"
        for path in root.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for n in ast.walk(tree):
                if isinstance(n, ast.Import):
                    for name in n.names:
                        self.assertIn(name.name.split(".")[0], allowed, path)
                if isinstance(n, ast.ImportFrom) and not n.level:
                    self.assertIn(n.module.split(".")[0], allowed, path)
                if isinstance(n, ast.Attribute):
                    self.assertNotIn(n.attr, ("environ", "getenv", "system", "popen"), path)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                    self.assertNotIn(n.func.id, ("exec", "eval", "__import__"), path)
                if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "WinDLL":
                    self.assertIn(ast.literal_eval(n.args[0]), {"user32", "kernel32"}, path)
