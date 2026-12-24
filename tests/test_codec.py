import codecs
import io
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import tokenize
import unittest

from udav import register_codec, to_udav
from udav.source_io import set_cookie

register_codec()
HEADER = "# coding: udav\n"


def src(code):
    return HEADER + to_udav(code)


class CodecTests(unittest.TestCase):
    def test_lookup_and_decode(self):
        self.assertEqual(codecs.lookup("udav").name, "udav")
        self.assertEqual(src("print(42)\n").encode().decode("udav"), HEADER + "print(42)\n")

    def test_incremental_utf8_and_fstrings(self):
        original = 'print(f"{{print}} {True and not False}")\n'
        decoder = codecs.getincrementaldecoder("udav")()
        parts = [decoder.decode(bytes([byte])) for byte in src(original).encode()]
        self.assertEqual("".join(parts) + decoder.decode(b"", final=True), HEADER + original)

    def test_stream_reader_and_multiline(self):
        original = 'def f():\n    return """print\ntrue\n"""\nprint(f())\n'
        reader = codecs.getreader("udav")(io.BytesIO(src(original).encode()))
        self.assertEqual(reader.readline(), HEADER)
        self.assertEqual(reader.read(), original)

    def test_compile_bytes(self):
        scope = {}
        exec(compile(src("result = [x for x in range(10) if x % 2 == 0]\n").encode(), "test.py", "exec"), scope)
        self.assertEqual(scope["result"], [0, 2, 4, 6, 8])

    def test_text_io(self):
        source = src("value = 10\n")
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "example.py"
            file.write_bytes(source.encode())
            with tokenize.open(str(file)) as handle:
                self.assertEqual(handle.read(), HEADER + "value = 10\n")

    def test_bidirectional_encoding(self):
        from udav.codec import encode
        original = HEADER + 'print("print if True") # print if True\nwith open("a", mode="w") as f:\n    f.write("abc")\n'
        expected = src(original[len(HEADER):])
        data, consumed = encode(original)
        self.assertEqual(consumed, len(original))
        self.assertEqual(data.decode("utf-8"), expected)
        self.assertEqual(original.encode("udav"), data)
        self.assertEqual(codecs.encode(original, "udav"), data)
        self.assertEqual(data.decode("udav"), original)

    def test_write_and_read_source(self):
        original = HEADER + 'for i in range(3):\n    print(i)\n'
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "код.py"
            with file.open("w", encoding="udav") as handle:
                self.assertEqual(handle.write(original), len(original))
            self.assertEqual(file.read_text(encoding="utf-8"), src(original[len(HEADER):]))
            self.assertEqual(file.read_text(encoding="udav"), original)
            result = subprocess.run([sys.executable, str(file)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "0\n1\n2\n")

    def test_write_full_lines(self):
        original = HEADER + 'for i in range(3):\n    print(i, "print")\n'
        for opener in (open, codecs.open):
            with self.subTest(opener=opener), tempfile.TemporaryDirectory() as tmp:
                file = Path(tmp) / "код.py"
                with opener(str(file), "w", encoding="udav") as handle:
                    handle.writelines(original.splitlines(keepends=True))
                self.assertEqual(file.read_text(encoding="utf-8"), src(original[len(HEADER):]))
                self.assertEqual(file.read_text(encoding="udav"), original)

    def test_chunked_literals_and_names(self):
        chunks = [HEADER, 'print("', 'print', '") # ', 'print', '\n',
                  'x = """', 'print\n', 'return', '"""\n',
                  'pri', 'nt(42)\n', 'print', 'able = 5\n']
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "код.py"
            with open(file, "w", encoding="udav") as handle:
                for chunk in chunks:
                    self.assertEqual(handle.write(chunk), len(chunk))
                    handle.flush()
            raw = file.read_text(encoding="utf-8")
            self.assertIn('молвить("print") # print', raw)
            self.assertIn('"""print\nreturn"""', raw)
            self.assertIn('printable = 5', raw)
            self.assertEqual(raw.encode().decode("udav"), "".join(chunks))

    def test_incremental_encoder_final_and_reset(self):
        encoder = codecs.getincrementalencoder("udav")()
        self.assertEqual(encoder.encode("print", final=True), to_udav("print").encode())
        for chunk in ['print("', 'print']:
            encoder.encode(chunk)
        encoder.reset()
        self.assertEqual(encoder.encode("print(1)", final=True), to_udav("print(1)").encode())

    def test_newlines(self):
        scope = {}
        exec(src('result = 42\n').replace('\n', '\r\n').encode(), scope)
        self.assertEqual(scope['result'], 42)
        self.assertEqual(src('result = 1').encode().decode('udav'), HEADER + 'result = 1')

    def test_cookie_and_shebang(self):
        self.assertEqual(set_cookie("#!/usr/bin/env python\nprint(0)\n", "udav", add=True),
                         "#!/usr/bin/env python\n# coding: udav\nprint(0)\n")
        self.assertEqual(set_cookie(HEADER + "print(0)\n", "utf-8"),
                         "# coding: utf-8\nprint(0)\n")

    def test_cli_cookie_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = [Path(tmp) / name for name in ("source.py", "slavic.py", "restored.py")]
            a.write_text("print(42)\n", encoding="utf-8")
            for flag, original, output in [("--to-udav", a, b), ("--to-python", b, c)]:
                subprocess.run([sys.executable, "-m", "udav", flag, "-o", str(output), str(original)], check=True)
            self.assertTrue(b.read_text(encoding="utf-8").startswith(HEADER))
            self.assertEqual(c.read_text(encoding="utf-8"), "# coding: utf-8\nprint(42)\n")

    def test_plain_python_unchanged(self):
        # The Cyrillic identifier is not transformed in ordinary .py files.
        scope = {}
        key = to_udav("print")
        exec(f"{key} = 42\n", scope)
        self.assertEqual(scope[key], 42)


class InstalledCodecTests(unittest.TestCase):
    # No PYTHONPATH tricks: verify a fresh interpreter auto-registers the
    # installed codec. Skip when running directly from an uninstalled checkout.
    def setUp(self):
        probe = subprocess.run([sys.executable, "-c", "import codecs; codecs.lookup('udav')"],
                               capture_output=True)
        if probe.returncode:
            self.skipTest("Install the wheel before testing interpreter startup")

    def run_python(self, args, folder):
        result = subprocess.run([sys.executable, *args], cwd=folder,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def test_direct_and_import_and_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "helper.py").write_text(src("def answer():\n    return sum([20, 22])\n"), encoding="utf-8")
            (root / "normal.py").write_text("value = 7\n", encoding="utf-8")
            body = ('from helper import answer\nfrom normal import value\nimport sys\n'
                    'print(f"{answer()}:{value}:{sys.argv[1]}")\n')
            script = root / "letopis.py"
            script.write_bytes(src(body).replace("\n", "\r\n").encode())
            self.assertEqual(self.run_python([str(script), "arg"], root), "42:7:arg")
            self.assertEqual(self.run_python(["-m", "letopis", "arg"], root), "42:7:arg")
            self.run_python(["-m", "py_compile", str(script)], root)

    def test_large_script_and_unicode_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / "летопись.py"
            code = 'x = """' + 'if print def\n' * 3000 + '"""\nprint(len(x))\n'
            file.write_text(src(code), encoding="utf-8")
            self.assertEqual(self.run_python([str(file)], root), str(len("if print def\n" * 3000)))


if __name__ == "__main__":
    unittest.main()
