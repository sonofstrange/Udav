"""Real interpreter failures, not only unit tests of translation templates."""
import builtins
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from udav import format_exception, print_exception, PYTHON_TO_UDAV
from udav.error_messages import translate_message
from udav.translator import to_python


class MessageTests(unittest.TestCase):
    def test_all_builtin_exception_names(self):
        for name, value in vars(builtins).items():
            if isinstance(value, type) and issubclass(value, BaseException):
                self.assertIn(name, PYTHON_TO_UDAV)

    def test_common_messages(self):
        self.assertIn("На ноль", translate_message(ZeroDivisionError("division by zero")))
        self.assertIn("42", translate_message(ValueError("invalid literal for int() with base 10: '42x'")))
        self.assertIn("доводов", translate_message(TypeError("функция() takes 2 positional arguments but 3 were given")))

    def test_user_message_and_unknown_message(self):
        self.assertEqual(translate_message(ValueError("Квас иссяк.")), "Квас иссяк.")
        self.assertIn("genuine vendor-specific message", translate_message(ValueError("genuine vendor-specific message")))

    def test_manual_exception_format(self):
        file = io.StringIO()
        try:
            1 / 0
        except ZeroDivisionError as exc:
            print_exception(exc, file=file)
        self.assertIn("ДелениеНаНоль", file.getvalue())
        self.assertNotIn("Traceback (most recent call last)", file.getvalue())

    def test_partial_translation_for_syntax(self):
        self.assertEqual(to_python('молвить(1 + 2\n'), 'print(1 + 2\n')
        with self.assertRaises(SyntaxError):
            compile(to_python('молвить(1 + 2\n'), "bad.py", "exec")


class InterpreterTests(unittest.TestCase):
    def setUp(self):
        probe = subprocess.run([sys.executable, "-c", "import codecs; codecs.lookup('udav')"], capture_output=True)
        if probe.returncode:
            self.skipTest("Install the wheel before testing interpreter startup")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_source(self, source, *, name="letopis.py", udav=True, args=(), environment=None, bom=False):
        file = self.root / name
        file.write_text(("# coding: udav\n" if udav else "") + source + "\n",
                        encoding="utf-8-sig" if bom else "utf-8")
        env = os.environ.copy()
        env.pop("UDAV_RAW_ERRORS", None)
        if environment:
            env.update(environment)
        return subprocess.run([sys.executable, *args, str(file)], cwd=self.root, env=env,
                              capture_output=True, text=True, encoding="utf-8")

    def check_error(self, result, *parts):
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback (most recent call last)", result.stderr)
        self.assertNotIn("Неведомая весть (подлинник)", result.stderr)
        for part in parts:
            self.assertIn(part, result.stderr)

    def test_division_original_source_and_frames(self):
        result = self.run_source("сотворить битва():\n    молвить(1 / 0)\nбитва()")
        self.check_error(result, "ДелениеНаНоль", "молвить(1 / 0)", "деяние «битва»", "строка 3", "строка 4")
        self.assertNotIn("print(1 / 0)", result.stderr)

    def test_syntax_missing_colon(self):
        result = self.run_source('коли истина\n    молвить("Ура")')
        self.check_error(result, "БедаСинтаксиса", "двоеточие", "коли истина", "^")

    def test_syntax_unclosed_bracket_and_marker(self):
        result = self.run_source("молвить(1 + 2")
        self.check_error(result, "БедаСинтаксиса", "Скобка «(»", "молвить(1 + 2", "           ^")

    def test_syntax_indentation(self):
        result = self.run_source('коли истина:\nмолвить("Ура")')
        self.check_error(result, "НеверныйОтступ", "После «коли»", "молвить")

    def test_syntax_missing_quote(self):
        result = self.run_source('молвить("Привет)')
        self.check_error(result, "БедаСинтаксиса", "не затворена")

    def test_mixed_indentation(self):
        result = self.run_source("коли истина:\n\tмолвить(1)\n        молвить(2)")
        self.check_error(result, "СмешаныОтступы", "табуляции")

    def test_other_common_errors(self):
        for source, expected in [
            ("молвить(богатырь)", "НеВедомоИмя"),
            ('целое("беда")', "НеверноеЗначение"),
            ('целое([])', "НеверныйТип"),
            ('молвить(1 + "беда")', "НеверныйТип"),
            ('молвить([1][10])', "ЗаПределами"),
            ('молвить({}["печать"])', "КлючНеНайден"),
            ('отворить("несуществующий.txt")', "СвитокНеНайден"),
            ('внедрить невиданный_свиток', "СвитокНеВедом"),
            ('а = 3\nа.свиток', "НеВедомоСвойство"),
            ('поклясться ложь', "КлятваНарушена"),
            ('коли первое = 1:\n    молвить(1)', "БедаСинтаксиса"),
            ('сотворить битва:\n    молвить(1)', "БедаСинтаксиса"),
            ('от жребий внедрить бросить_жребий\nбросить_жребий(5,2)', "НеверноеЗначение"),
        ]:
            with self.subTest(source=source):
                self.check_error(self.run_source(source), expected)

    def test_chain_and_exception_group(self):
        result = self.run_source('дерзнуть:\n    1 / 0\nколь_беда Беда наречь причина:\n    возопить НеверноеЗначение("Кваса нет") от причина')
        self.check_error(result, "ДелениеНаНоль", "НеверноеЗначение", "Кваса нет", "породила следующую")
        result = self.run_source('возопить СонмБед("Две беды", [НеверноеЗначение("Кваса нет"), Беда("Свиток пропал")])')
        self.check_error(result, "СонмБед", "Беда 1 из 2", "Беда 2 из 2", "Свиток пропал")

    def test_unknown_diagnostic_preserved(self):
        result = self.run_source('возопить Беда("Vendor-specific: code 938")')
        self.assertIn("Неведомая весть (подлинник): Vendor-specific: code 938", result.stderr)

    def test_normal_python_and_raw_mode(self):
        result = self.run_source("import codecs\ncodecs.lookup('udav')\nprint(1/0)", udav=False)
        self.assertIn("ZeroDivisionError: division by zero", result.stderr)
        result = self.run_source("молвить(1/0)", environment={"UDAV_RAW_ERRORS": "1"})
        self.assertIn("ZeroDivisionError: division by zero", result.stderr)

    def test_rus_cli(self):
        result = self.run_source("молвить(1/0)", name="bad.rus", udav=False, args=("-m", "udav"))
        self.check_error(result, "ДелениеНаНоль", "молвить(1/0)")

    def test_thread(self):
        result = self.run_source("внедрить threading\nсотворить беда():\n    молвить(1/0)\nthreading.Thread(target=беда).start()")
        self.assertIn("Беда в нити", result.stderr)
        self.assertIn("ДелениеНаНоль", result.stderr)
        self.assertNotIn("Exception in thread", result.stderr)

    def test_unraisable(self):
        result = self.run_source("сословие Существо:\n    сотворить __del__(азъ):\n        молвить(1/0)\nсущество = Существо()\nистребить существо")
        self.assertIn("нельзя возопить наружу", result.stderr)
        self.assertIn("ДелениеНаНоль", result.stderr)

    def test_bom_conflict(self):
        result = self.run_source("молвить(1)", bom=True)
        self.check_error(result, "БедаСинтаксиса", "без начальной метки BOM")


if __name__ == "__main__":
    unittest.main()
