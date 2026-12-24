"""Read source as written, without invoking the translating decoder."""
from pathlib import Path
import re
import tokenize
from . import register_codec


_COOKIE = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*([-_.a-zA-Z0-9]+)")


def read_source(path):
    register_codec()
    with Path(path).open("rb") as file:
        encoding, _ = tokenize.detect_encoding(file.readline)
        file.seek(0)
        data = file.read()
    return data.decode("utf-8-sig" if encoding == "udav" else encoding).replace("\r\n", "\n").replace("\r", "\n")


def set_cookie(source, encoding, *, add=False):
    lines = source.splitlines(keepends=True)
    for i, line in enumerate(lines[:2]):
        if i and lines[0].strip() and not lines[0].lstrip().startswith("#"):
            break
        match = _COOKIE.match(line)
        if match:
            a, b = match.span(1)
            lines[i] = line[:a] + encoding + line[b:]
            return "".join(lines)
    if add:
        i = 1 if lines and lines[0].startswith("#!") else 0
        if i and not lines[0].endswith("\n"):
            lines[0] += "\n"
        lines.insert(i, f"# coding: {encoding}\n")
        return "".join(lines)
    return source
