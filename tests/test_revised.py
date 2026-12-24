import unittest
from udav import to_udav,to_python,PYTHON_TO_UDAV
from udav.lexicon import LEGACY_REVISED, ALL_UDAV_TO_PYTHON
from udav.revised_lexicon import REVISED_NAMES

class RevisedNames(unittest.TestCase):
 def test_new_and_old(self):
  self.assertGreater(len(REVISED_NAMES),100)
  for english,new in REVISED_NAMES.items():
   self.assertEqual(to_python(new),english)
   self.assertEqual(to_udav(english),new)
  for legacy,english in LEGACY_REVISED.items():
   self.assertEqual(to_python(legacy),english)
 def test_comments_and_strings(self):
  s='print("abort acquire") # abort acquire\n'
  self.assertEqual(to_python(to_udav(s)),s)
 def test_ordinary_application(self):
  source='import threading\nlock=threading.Lock()\nlock.acquire()\nlock.release()\nresult=lock.locked()\n'
  namespace={};exec(to_python(to_udav(source)),namespace)
  self.assertFalse(namespace['result'])

class TerminalNames(unittest.TestCase):
 def test_documented_terminal_names(self):
  examples={
    'ACS_DARROW':'ЗНАК_СТРЕЛА_ВНИЗ',
    'ACS_ULCORNER':'ЗНАК_УГОЛ_ВЕРХНИЙ_ЛЕВЫЙ',
    'KEY_NPAGE':'КЛАВИША_СЛЕДУЮЩАЯ_СТРАНИЦА',
    'KEY_F1':'КЛАВИША_ФУНКЦИИ_1',
    'KEY_F63':'КЛАВИША_ФУНКЦИИ_63',
    'ABDAY_1':'КРАТКОЕ_ИМЯ_ДНЯ_НЕДЕЛИ_1',
  }
  for english,new in examples.items():
   with self.subTest(english=english):
    self.assertEqual(to_python(new),english)
    self.assertEqual(to_udav(english),new)
 def test_legacy_aliases(self):
  from udav.stdlib_lexicon import STDLIB_TO_UDAV
  for english in ('ACS_DARROW','KEY_F1','ABDAY_1'):
   self.assertEqual(to_python(STDLIB_TO_UDAV[english]),english)
 def test_real_curses_if_available(self):
  try:
   import curses
  except ImportError:
   self.skipTest("curses is unavailable")
  if not hasattr(curses,'KEY_F1'):
   self.skipTest("KEY_F1 unavailable")
  source='import curses\nresult = curses.KEY_F1\n'
  ns={};exec(to_python(to_udav(source)),ns)
  self.assertEqual(ns['result'],curses.KEY_F1)

class SqliteNames(unittest.TestCase):
 def test_names_and_legacy(self):
  from udav.stdlib_lexicon import STDLIB_TO_UDAV
  examples={
   'SQLITE_CANTOPEN_ISDIR':'КЛАДОВАЯ_НЕ_ОТВОРИТЬ_ЭТО_КАТАЛОГ',
   'SQLITE_CONSTRAINT_FOREIGNKEY':'КЛАДОВАЯ_ОГРАНИЧЕНИЕ_ВНЕШНЕГО_КЛЮЧА',
   'SQLITE_MISUSE':'КЛАДОВАЯ_НЕВЕРНОЕ_ИСПОЛЬЗОВАНИЕ',
   'SQLITE_SCHEMA':'КЛАДОВАЯ_СХЕМА_ИЗМЕНЕНА',
  }
  for english,new in examples.items():
   with self.subTest(english=english):
    self.assertEqual(to_python(new),english)
    self.assertEqual(to_udav(english),new)
    self.assertEqual(to_python(STDLIB_TO_UDAV[english]),english)
 def test_real_sqlite_if_available(self):
  try:
   import sqlite3
  except ImportError:
   self.skipTest("sqlite3 unavailable")
  if not hasattr(sqlite3,'SQLITE_SCHEMA'):
   self.skipTest("constant unavailable")
  source='import sqlite3\nresult = sqlite3.SQLITE_SCHEMA\n'
  ns={};exec(to_python(to_udav(source)),ns)
  self.assertEqual(ns['result'],sqlite3.SQLITE_SCHEMA)
