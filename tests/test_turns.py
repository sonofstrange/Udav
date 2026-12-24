import unittest, tempfile, subprocess, sys
from pathlib import Path
from udav import to_python

class TurnsTest(unittest.TestCase):
    def run_code(self,s):
        ns={'__name__':'__main__'}
        exec(to_python(s),ns)
        return ns
    def test_loops(self):
        s='итог = []\nповтори 2 + 1 раз:\n    итог.приобщить("да")\nдоколе_мир_стоит:\n    отступить\n'
        self.assertEqual(self.run_code(s)['итог'],['да']*3)
    def test_range_count_once_and_nested(self):
        s='''проверка = []
сотворить сколько():
    проверка.приобщить(1)
    воздать 2
итог = 0
повтори сколько() раз:
    повтори 3 раз:
        итог += 1
'''
        ns=self.run_code(s)
        self.assertEqual(ns['итог'],6)
        self.assertEqual(ns['проверка'],[1])
    def test_strings_comments(self):
        s='x = """\nглавный_свиток:\nповтори 2 раз:\nдоколе_мир_стоит:\n"""\n# главный_свиток:\n'
        self.assertEqual(to_python(s),s)
    def test_main_import_and_run(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'свиток.py'
            p.write_text('# coding: udav\nглавный_свиток:\n    молвить("да")\n',encoding='utf-8')
            r=subprocess.run([sys.executable,str(p)],capture_output=True,text=True)
            self.assertEqual((r.returncode,r.stdout),(0,'да\n'),r.stderr)
            r=subprocess.run([sys.executable,'-c','import свиток'],cwd=d,capture_output=True,text=True)
            self.assertEqual((r.returncode,r.stdout),(0,''),r.stderr)
    def test_names_not_statements(self):
        s='главный_свиток = 42\nповтори = 7\n'
        self.assertEqual(to_python(s),s)
    def test_negative_and_non_integer(self):
        self.assertEqual(self.run_code('итог = []\nповтори -1 раз:\n    итог.приобщить(1)\n')['итог'],[])
        with self.assertRaises(TypeError): self.run_code('повтори 2.5 раз:\n    бездействовать\n')
