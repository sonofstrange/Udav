"""Audit the complete builtin and standard-library name catalog."""
import builtins
import keyword
import re
import sys
import subprocess
import unittest
from pathlib import Path
from udav import PYTHON_TO_UDAV, UDAV_TO_PYTHON, to_python, to_udav
from udav.lexicon import ALL_UDAV_TO_PYTHON, CORE_PYTHON_TO_UDAV, CORE_UDAV_TO_PYTHON

class StdlibTests(unittest.TestCase):
    def execute(self, source):
        namespace = {}
        code = to_udav(source)
        self.assertEqual(to_python(code), source)
        exec(compile(code.encode("utf-8").decode("udav"), "<свиток>", "exec"), namespace)
        return namespace

    def test_every_builtin_name(self):
        missing = set(dir(builtins)) - PYTHON_TO_UDAV.keys()
        self.assertEqual(missing, set())
        self.assertTrue(set(keyword.kwlist) <= PYTHON_TO_UDAV.keys())
        self.assertTrue(set(keyword.softkwlist) - {"_"} <= PYTHON_TO_UDAV.keys())

    def test_every_standard_top_module(self):
        self.assertEqual(sys.stdlib_module_names - PYTHON_TO_UDAV.keys(), set())

    def test_previous_spellings_unchanged(self):
        self.assertTrue(all(PYTHON_TO_UDAV[k] == v for k,v in CORE_PYTHON_TO_UDAV.items()))
        self.assertTrue(all(ALL_UDAV_TO_PYTHON[k] == v for k,v in CORE_UDAV_TO_PYTHON.items()))

    def test_dictionary_complete_and_reversible(self):
        self.assertGreater(len(PYTHON_TO_UDAV), 18000)
        self.assertEqual(len(PYTHON_TO_UDAV), len(UDAV_TO_PYTHON))
        for original, alias in PYTHON_TO_UDAV.items():
            self.assertTrue(alias.isidentifier(), alias)
            self.assertIsNone(re.search(r"[A-Za-z]",alias),alias)
            self.assertEqual(UDAV_TO_PYTHON[alias], original)
        # One token stream exercises every spelling, even reserved words,
        # without requiring the synthetic stream to be valid Python grammar.
        words = " ".join(PYTHON_TO_UDAV) + "\n"
        self.assertEqual(to_python(to_udav(words)), words)

    def test_more_builtins(self):
        original = '''result = (divmod(17, 5), next(iter([42])), ord(chr(65)), hex(255),
                   oct(8), bin(4), list(range(5))[slice(1, 3)], repr(42),
                   memoryview(b"hi").tobytes(), NotImplemented, Ellipsis, __debug__)
'''
        scope = self.execute(original)
        self.assertEqual(scope["result"], ((3,2),42,65,"0xff","0o10","0b100",
                                           [1,2],"42",b"hi",NotImplemented,Ellipsis,__debug__))

    def test_async_iterator(self):
        scope = self.execute('''import asyncio
async def gen():
    yield 42
async def work():
    return await anext(aiter(gen()))
result = asyncio.run(work())
''')
        self.assertEqual(scope["result"],42)

    def test_standard_modules(self):
        scope = self.execute('''from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from base64 import b64encode, b64decode
from calendar import isleap
from urllib.parse import urlparse
from xml.etree.ElementTree import fromstring
from collections import Counter
import csv
import io
data = list(csv.reader(io.StringIO("a,b\\n1,2\\n")))
result = (Decimal("0.1") + Decimal("0.2"), Fraction(1,3) + Fraction(1,6),
          sha256(b"abc").hexdigest(), b64decode(b64encode(b"hello")),
          isleap(2028), urlparse("https://example.org/a").hostname,
          fromstring("<root><x/></root>").tag, Counter("abbb").most_common(1), data)
''')
        from decimal import Decimal
        from fractions import Fraction
        from hashlib import sha256
        self.assertEqual(scope["result"],(Decimal("0.3"),Fraction(1,2),sha256(b"abc").hexdigest(),
                                         b"hello",True,"example.org","root",[("b",3)],[["a","b"],["1","2"]]))

    def test_sqlite3(self):
        try:
            import sqlite3
        except ImportError:
            self.skipTest("sqlite3 is optional on this build")
        scope = self.execute('''import sqlite3
con = sqlite3.connect(":memory:")
try:
    con.execute("CREATE TABLE t(v INTEGER)")
    con.execute("INSERT INTO t VALUES (?)", (42,))
    result = con.execute("SELECT v FROM t").fetchall()
finally:
    con.close()
''')
        self.assertEqual(scope["result"],[(42,)])

    def test_word_lookup_and_installed_example(self):
        word = subprocess.run([sys.executable,"-m","udav","--слово","math.sqrt"],
                              capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(word.returncode,0,word.stderr)
        self.assertIn("числомудрие.корень",word.stdout)
        word = subprocess.run([sys.executable,"-m","udav","--слово","Многоточие"],
                              capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(word.returncode,0,word.stderr)
        self.assertIn("Ellipsis",word.stdout)

    def test_literal_not_translated_as_code(self):
        source='print("import sqlite3; next(iter(x))") # standard names\n'
        slavic=to_udav(source)
        self.assertIn('"import sqlite3; next(iter(x))") # standard names',slavic)
        self.assertEqual(to_python(slavic),source)
