import contextlib
import importlib
import io
import keyword
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from udav import (PYTHON_TO_UDAV, UDAV_TO_PYTHON, to_python, to_udav,
                  install_importer, uninstall_importer)


class TranslatorTests(unittest.TestCase):
    def test_keywords(self):
        self.assertTrue(set(keyword.kwlist) <= PYTHON_TO_UDAV.keys())
        self.assertTrue(set(keyword.softkwlist) - {'_'} <= PYTHON_TO_UDAV.keys())
        self.assertEqual(len(PYTHON_TO_UDAV), len(UDAV_TO_PYTHON))
        self.assertTrue(all(word.isidentifier() for word in UDAV_TO_PYTHON))

    def test_roundtrip(self):
        source = 'def f(x):\n    # if print True\n    return f"{{print}} {len(x) if True else 0}"\n'
        self.assertEqual(to_python(to_udav(source)), source)

    def test_preserve_text(self):
        source = '# print\nprint("print if True")\n'
        self.assertEqual(to_udav(source), '# print\n' + PYTHON_TO_UDAV['print'] + '("print if True")\n')

    def test_execution(self):
        source = 'def f(x):\n    return sum(i for i in range(x) if i % 2 == 0)\nresult = f(10)\n'
        scope = {}
        exec(to_python(to_udav(source)), scope)
        self.assertEqual(scope['result'], 20)

    def test_fstring(self):
        scope = {}
        source = 'value = f"{{True}} {True and not False} {sum([1, 2]):04d}"\n'
        exec(to_python(to_udav(source)), scope)
        self.assertEqual(scope['value'], '{True} True 0003')

    def test_class_and_exceptions(self):
        source = '''class A:
    def __init__(self, value):
        self.value = value
    def get(self):
        try:
            return 10 / self.value
        except ZeroDivisionError:
            return None
result = A(0).get()
'''
        scope = {}
        exec(to_python(to_udav(source)), scope)
        self.assertIsNone(scope['result'])

    def test_structural_match(self):
        source = 'match 3:\n    case 3:\n        result = True\n    case _:\n        result = False\n'
        scope = {}
        exec(to_python(to_udav(source)), scope)
        self.assertTrue(scope['result'])

    def test_async(self):
        source = 'import asyncio\nasync def f():\n    await asyncio.sleep(0)\n    return 17\nresult = asyncio.run(f())\n'
        scope = {}
        exec(to_python(to_udav(source)), scope)
        self.assertEqual(scope['result'], 17)

    def test_import_module_and_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / 'udav_test_mod.rus').write_text(to_udav('answer = sum([20, 22])\n'), encoding='utf-8')
            pkg = base / 'udav_test_pkg'
            pkg.mkdir()
            (pkg / '__init__.rus').write_text(to_udav('from .child import answer\n'), encoding='utf-8')
            (pkg / 'child.rus').write_text(to_udav('answer = 73\n'), encoding='utf-8')
            (base / 'udav_test_precedence.py').write_text('answer = 1\n', encoding='utf-8')
            (base / 'udav_test_precedence.rus').write_text('answer = 2\n', encoding='utf-8')
            sys.path.insert(0, tmp)
            install_importer()
            try:
                self.assertEqual(importlib.import_module('udav_test_mod').answer, 42)
                self.assertEqual(importlib.import_module('udav_test_pkg').answer, 73)
                self.assertEqual(importlib.import_module('udav_test_precedence').answer, 1)
            finally:
                uninstall_importer()
                sys.path.remove(tmp)
                for name in list(sys.modules):
                    if name.startswith('udav_test_'):
                        del sys.modules[name]

    def test_cli_examples(self):
        root = Path(__file__).resolve().parents[1]
        for name in ['bitva.rus', 'drujina.rus']:
            result = subprocess.run([sys.executable, '-m', 'udav', str(root / 'examples' / name)], cwd=root, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(result.stdout)

    def test_cli_translation(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'source.py'
            out = Path(tmp)/'source.rus'
            source = 'print(42)\n'
            path.write_text(source, encoding='utf-8')
            result = subprocess.run([sys.executable, '-m', 'udav', '--to-udav', '-o', str(out), str(path)], cwd=root, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(to_python(out.read_text(encoding='utf-8')), source)


if __name__ == '__main__':
    unittest.main()
