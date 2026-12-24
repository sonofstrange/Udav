"""Exercise the real Python APIs through the new Slavic vocabulary."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from udav import PYTHON_TO_UDAV, UDAV_TO_PYTHON, to_python, to_udav
from udav.library_lexicon import LIBRARY_TO_UDAV


class LibrariesTests(unittest.TestCase):
    def execute(self, source, namespace=None):
        scope = {} if namespace is None else namespace
        exec(compile(to_python(source), "<свиток>", "exec"), scope)
        return scope

    def test_dictionary(self):
        self.assertEqual(len(PYTHON_TO_UDAV), len(UDAV_TO_PYTHON))
        for original, spelling in LIBRARY_TO_UDAV.items():
            self.assertTrue(spelling.isidentifier())
            self.assertEqual(to_python(spelling), original)
            self.assertEqual(to_udav(original), spelling)

    def test_real_random_and_math(self):
        scope = self.execute("""
от жребий внедрить бросить_жребий, избрать
внедрить числомудрие
число = бросить_жребий(42, 42)
воин = избрать(["Илья"])
корешок = числомудрие.корень(81)
""")
        self.assertEqual((scope["число"], scope["воин"], scope["корешок"]), (42, "Илья", 9.0))

    def test_module_aliases_and_methods(self):
        scope = self.execute("""
внедрить грамотопись наречь книга
данные = []
данные.приобщить("РУСЬ")
данные.приобщить("КВАС")
свиток = книга.сочинить_грамоту(данные)
итог = книга.толковать_грамоту(свиток)[0].смирить_буквы()
""")
        self.assertEqual(scope["итог"], "русь")

    def test_pathlib_and_statistics(self):
        original = '''from pathlib import Path
from statistics import mean
file = Path(folder) / "letter.txt"
file.write_text("Русский текст", encoding="utf-8")
result = (file.read_text(encoding="utf-8"), mean([1, 3, 5]))
'''
        with tempfile.TemporaryDirectory() as folder:
            scope = self.execute(to_udav(original), {"folder": folder})
        self.assertEqual(scope["result"], ("Русский текст", 3))

    def test_re_asyncio_collections(self):
        original = r'''import re
import asyncio
from collections import Counter
async def f():
    await asyncio.sleep(0)
    return Counter(re.findall(r"\w+", "a a b")).most_common(1)
result = asyncio.run(f())
'''
        scope = self.execute(to_udav(original))
        self.assertEqual(scope["result"], [("a", 2)])

    def test_text_and_comments(self):
        source = 'молвить("бросить_жребий randint") # жребий random\n'
        self.assertEqual(to_python(source), 'print("бросить_жребий randint") # жребий random\n')

    def test_real_installed_example(self):
        probe = subprocess.run([sys.executable, "-c", "import codecs; codecs.lookup('udav')"], capture_output=True)
        if probe.returncode:
            self.skipTest("Install the wheel before testing interpreter startup")
        root = Path(__file__).resolve().parents[1]
        example = subprocess.run([sys.executable, str(root / "examples/zrebiy.py")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(example.returncode, 0, example.stderr)
        self.assertIn("Корень из ста: 10.0", example.stdout)
        game = subprocess.run([sys.executable, str(root / "examples/bitva.py")], input="Коля\n" + "1\n" * 100,
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(game.returncode, 0, game.stderr)
        self.assertIn("ПОСЛЕДНИЙ БОГАТЫРЬ", game.stdout)


if __name__ == "__main__":
    unittest.main()
