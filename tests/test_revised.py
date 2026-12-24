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
