import codecs
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from udav import to_python, to_udav, file_mode, keyword_args
from udav.argument_lexicon import ARGUMENT_TO_UDAV, MAGIC_TO_UDAV, KEYWORD_SPELLINGS
from udav.file_modes import MODE_TO_UDAV


class ArgumentTests(unittest.TestCase):
    def execute(self, source, namespace=None):
        scope = {} if namespace is None else namespace
        exec(compile(to_python(source), "<свиток>", "exec"), scope)
        return scope

    def test_print_and_sorted(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.execute('молвить("Русь", "вперёд", разделитель=" / ", конец="!")')
        self.assertEqual(buffer.getvalue(), "Русь / вперёд!")
        scope = self.execute('итог = упорядочить([1, 3, 2], ключ=безымянка х: х, в_обратном_порядке=истина)')
        self.assertEqual(scope["итог"], [3, 2, 1])

    def test_custom_function_kwargs(self):
        scope = self.execute('сотворить битва(имя, конец="!"):\n    воздать имя + конец\nитог = битва(имя="Илья", конец="?")')
        self.assertEqual(scope["итог"], "Илья?")

    def test_legacy_and_new_keyword_spellings(self):
        original = 'import statistics\nvalue = statistics.mode([1, 2, 2])\nsorted([1,2], reverse=True)\nopen("a", mode="w")\n'
        slavic = to_udav(original)
        self.assertIn("чаще_прочих", slavic)
        self.assertIn("в_обратном_порядке=истина", slavic)
        self.assertIn('режим="запись"', slavic)
        self.assertEqual(to_python(slavic), original)

    def test_open_positional_and_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "летопись.txt"
            scope = self.execute('вместе_с отворить(стезя, "запись", кодировка="utf-8") наречь свиток:\n    молвить("Русь", свиток=свиток)\nвместе_с отворить(стезя, режим="добавление", кодировка="utf-8") наречь свиток:\n    свиток.писать("Вече")\nвместе_с отворить(стезя, режим="чтение", кодировка="utf-8") наречь свиток:\n    итог = свиток.читать()\n', {"стезя": file})
            self.assertEqual(scope["итог"], "Русь\nВече")
            self.execute('вместе_с отворить(стезя, "двоичная_запись") наречь свиток:\n    свиток.писать(байты([65, 66]))', {"стезя": file})
            self.assertEqual(file.read_bytes(), b"AB")

    def test_udav_encoding_file_behavior(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "код.py"
            scope = self.execute(
                'вместе_с отворить(стезя, режим="запись", кодировка="udav") наречь свиток:\n'
                '    свиток.писать("print(42)\\n")\n'
                'вместе_с отворить(стезя, режим="чтение", кодировка="udav") наречь свиток:\n'
                '    итог = свиток.читать()\n', {"стезя": file})
            self.assertEqual(file.read_text(encoding="utf-8"), "молвить(42)\n")
            self.assertEqual(scope["итог"], "print(42)\n")

    def test_all_modes(self):
        for native, alias in MODE_TO_UDAV.items():
            with self.subTest(alias=alias):
                source = f'open("name", mode="{native}")'
                converted = to_udav(source)
                self.assertIn(f'"{alias}"', converted)
                self.assertEqual(to_python(converted), source)

    def test_path_open_and_io_alias(self):
        original = 'from pathlib import Path\nimport io as book\nfrom io import open as reader\nPath("a").open("r", encoding="utf-8")\nbook.open("a", "w")\nreader("a", "a")\n'
        self.assertEqual(to_python(to_udav(original)), original)
        scope = self.execute('от стезепись внедрить Стезя\nвместе_с Стезя(адрес).отворить(режим="запись", кодировка="utf-8") наречь свиток:\n    свиток.писать("Квас")\n', {"адрес": os.devnull})

    def test_do_not_change_plain_text_or_filename(self):
        text = 'молвить("запись", "__главный__", "имя") # режим="чтение"\nотворить("запись")\nданные = {"разделитель": "запись"}\n'
        self.assertEqual(to_python(text), 'print("запись", "__главный__", "имя") # режим="чтение"\nopen("запись")\nданные = {"разделитель": "запись"}\n')
        self.assertEqual(to_python('внедрить землепись\nземлепись.отворить("запись", 0)'), 'import os\nos.open("запись", 0)')

    def test_magic_methods_and_slots_and_reflection(self):
        scope = self.execute("""
сословие Богатырь:
    __ячейки__ = ("имя", "сила")

    сотворить __зачин__(азъ, имя, сила):
        азъ.имя = имя
        азъ.сила = сила

    сотворить __строкой__(азъ):
        воздать азъ.имя

    сотворить __длина__(азъ):
        воздать азъ.сила

    сотворить __сложить__(азъ, другой):
        воздать азъ.сила + другой.сила

    сотворить __взять__(азъ, ключ):
        воздать азъ.имя[ключ]

воин = Богатырь(имя="Илья", сила=10)
название = строка(воин)
итог = (длина(воин), воин + Богатырь("Алёша", 12), воин[0],
        взять_свойство(воин, "имя"), взять_свойство(воин, "__строкой__")())
""")
        self.assertEqual(scope["название"], "Илья")
        self.assertEqual(scope["итог"], (10, 22, "И", "Илья", "Илья"))

    def test_main_guard(self):
        scope = self.execute('коли __имя__ == "__главный__":\n    итог = истина', {"__name__": "__main__"})
        self.assertTrue(scope["итог"])
        self.assertEqual(to_python('молвить("__главный__")'), 'print("__главный__")')

    def test_dynamic_data_helpers(self):
        self.assertEqual(file_mode("запись"), "w")
        self.assertEqual(keyword_args({"режим": "чтение", "кодировка": "utf-8"}), {"mode": "чтение", "encoding": "utf-8"})
        with self.assertRaises(TypeError):
            keyword_args({"sep": " ", "разделитель": ","})
        buf = io.StringIO()
        scope = self.execute('молвить("А", "Б", **{"разделитель": ":", "конец": "", "свиток": буферок})', {"буферок": buf})
        self.assertEqual(buf.getvalue(), "А:Б")

    def test_direct_wheel_example(self):
        probe = subprocess.run([sys.executable, "-c", "import codecs; codecs.lookup('udav')"], capture_output=True)
        if probe.returncode:
            self.skipTest("Install wheel first")
        example = Path(__file__).resolve().parents[1] / "examples/svitok.py"
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(example)], cwd=tmp, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Сила дружины: 50!", result.stdout)
            self.assertEqual(Path(tmp,"летопись.txt").read_text(encoding="utf-8"), result.stdout)

    def test_magic_roundtrip(self):
        for original, spelling in MAGIC_TO_UDAV.items():
            self.assertEqual(to_python(spelling), original)
            self.assertEqual(to_udav(original), spelling)


if __name__ == "__main__":
    unittest.main()
