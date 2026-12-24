"""Translate identifiers plus a few explicitly contextual protocol literals.

Ordinary string contents, comments, and formatting remain unchanged.
"""
import ast
from io import StringIO
import tokenize
from .lexicon import PYTHON_TO_UDAV, UDAV_TO_PYTHON, ALL_UDAV_TO_PYTHON, KEYWORD_SPELLINGS
from .argument_lexicon import MAGIC_TO_UDAV
from .file_modes import MODE_TO_UDAV, UDAV_TO_MODE


def _starts(source):
    return [0] + [i + 1 for i, char in enumerate(source) if char == "\n"]


def _apply(source, changes):
    parts = []
    cursor = 0
    for a, b, word in changes:
        parts.extend((source[cursor:a], word))
        cursor = b
    parts.append(source[cursor:])
    return "".join(parts)


def _token_edits(source, vocabulary):
    starts = _starts(source)
    changes = []
    try:
        for tok in tokenize.generate_tokens(StringIO(source).readline):
            if tok.type == tokenize.NAME and tok.string in vocabulary:
                a = starts[tok.start[0] - 1] + tok.start[1]
                b = starts[tok.end[0] - 1] + tok.end[1]
                changes.append((a, b, vocabulary[tok.string]))
    except (tokenize.TokenError, SyntaxError):
        # Let the normal compiler report syntax and indentation failures.
        pass
    return starts, changes


def _turn_edits(source):
    """Expand whole-statement idioms; never touch comments or literals."""
    starts = _starts(source)
    tokens = []
    try:
        for token in tokenize.generate_tokens(StringIO(source).readline):
            tokens.append(token)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    changes = []
    at_start = True
    ignored = {tokenize.INDENT, tokenize.DEDENT, tokenize.NL, tokenize.COMMENT}
    for i, tok in enumerate(tokens):
        if tok.type == tokenize.NEWLINE:
            at_start = True
            continue
        if tok.type in ignored:
            continue
        if tok.type == tokenize.ENDMARKER:
            break
        if at_start and tok.type == tokenize.NAME:
            def span(t):
                return (starts[t.start[0] - 1] + t.start[1],
                        starts[t.end[0] - 1] + t.end[1])
            following = tokens[i + 1:]
            if (tok.string == "царь" and len(following) >= 3
                and [t.string for t in following[:3]] == ["батюшка", "главный", ":"]
                and all(t.start[0] == tok.start[0] for t in following[:3])):
                a, _ = span(tok)
                _, b = span(following[1])
                changes.append((a, b, 'if __name__ == "__main__"'))
            elif (tok.string == "доколе" and len(following) >= 3
                and [t.string for t in following[:3]] == ["мир", "стоит", ":"]
                and all(t.start[0] == tok.start[0] for t in following[:3])):
                a, _ = span(tok)
                _, b = span(following[1])
                changes.append((a, b, "while True"))
            elif tok.string in ("главный_свиток", "доколе_мир_стоит"):
                if following and following[0].string == ":":
                    a, b = span(tok)
                    replacement = ('if __name__ == "__main__"' if tok.string == "главный_свиток"
                                   else "while True")
                    changes.append((a, b, replacement))
            elif tok.string == "повтори":
                depth = 0
                for j, t in enumerate(following):
                    if t.type in (tokenize.NEWLINE, tokenize.ENDMARKER):
                        break
                    if t.string in ("(", "[", "{"): depth += 1
                    elif t.string in (")", "]", "}"): depth -= 1
                    if (depth == 0 and t.type == tokenize.NAME and t.string == "раз"
                        and j > 0 and j + 1 < len(following)
                        and following[j + 1].string == ":"):
                        a, b = span(tok)
                        x, y = span(t)
                        changes.extend(((a, b, "for _уд_счёт in __import__('itertools').repeat(None,"),
                                        (x, y, ")")))
                        break
        at_start = False
    return changes


def _byte_to_char(text, starts, row, column):
    first = starts[row - 1]
    last = starts[row] if row < len(starts) else len(text)
    return first + len(text[first:last].encode("utf-8")[:column].decode("utf-8", "ignore"))


def _original_offset(position, changes):
    delta = 0
    for a, b, word in changes:
        translated_a = a + delta
        translated_b = translated_a + len(word)
        if position <= translated_a:
            return position - delta
        if position < translated_b:
            return a
        delta += len(word) - (b - a)
    return position - delta


def _literal_edit(raw, old, new):
    # Only replace an ordinary single (possibly raw/u-prefixed) string literal.
    # Preserve quote style, ignore concatenations/escape spellings/multiline text.
    for prefix in ("", "r", "R", "u", "U"):
        for quote in ('"', "'", '"""', "'''"):
            if raw == prefix + quote + old + quote:
                return prefix + quote + new + quote
    return None


def _protocol_edits(source, python_source, base, *, reverse):
    # Only parse when these relatively uncommon constructs might occur.
    if not any(marker in python_source for marker in (
        "open", "getattr", "setattr", "hasattr", "delattr", "__name__",
        "mode", "reverse", "shuffle", "dtype", "device", "format", "count", "file_mode",
        "__slots__", "__all__", "__annotations__", "__dict__", "**",
    )):
        return []
    try:
        tree = ast.parse(python_source)
    except (SyntaxError, ValueError, RecursionError):
        return []
    starts = _starts(python_source)
    mode_map = MODE_TO_UDAV if reverse else UDAV_TO_MODE
    identifier_map = PYTHON_TO_UDAV if reverse else ALL_UDAV_TO_PYTHON
    keyword_map = (PYTHON_TO_UDAV | KEYWORD_SPELLINGS) if reverse else ALL_UDAV_TO_PYTHON
    open_names = {"open"}
    module_open = {"io", "builtins"}
    os_names = {"os"}
    changes = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in ("io", "builtins"):
                    module_open.add(alias.asname or alias.name)
                elif alias.name == "os":
                    os_names.add(alias.asname or alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module in ("io", "builtins"):
            for alias in node.names:
                if alias.name == "open":
                    open_names.add(alias.asname or alias.name)

    def convert_span(node):
        a = _byte_to_char(python_source, starts, node.lineno, node.col_offset)
        b = _byte_to_char(python_source, starts, node.end_lineno, node.end_col_offset)
        if not reverse:
            a = _original_offset(a, base)
            b = _original_offset(b, base)
        return a, b

    def literal(node, mapping):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            return
        if node.value not in mapping:
            return
        a, b = convert_span(node)
        replacement = _literal_edit(source[a:b], node.value, mapping[node.value])
        if replacement is not None:
            changes.append((a, b, replacement))

    def mode_argument(call, position):
        for keyword in call.keywords:
            if keyword.arg == "mode":
                literal(keyword.value, mode_map)
                return
            if keyword.arg is None and isinstance(keyword.value, ast.Dict):
                for key, value in zip(keyword.value.keys, keyword.value.values):
                    if isinstance(key, ast.Constant) and key.value in ("mode", "режим", "чаще_прочих"):
                        literal(value, mode_map)
                        return
        if len(call.args) > position:
            literal(call.args[position], mode_map)

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                if func.id in open_names:
                    mode_argument(node, 1)
                elif func.id in ("getattr", "setattr", "hasattr", "delattr") and len(node.args) > 1:
                    literal(node.args[1], identifier_map)
                elif func.id == "file_mode" and node.args:
                    literal(node.args[0], mode_map)
            elif isinstance(func, ast.Attribute) and func.attr == "open":
                owner = func.value
                is_os = isinstance(owner, ast.Name) and owner.id in os_names
                # io.open(file, mode), builtins.open(file, mode),
                # Path.open(path, mode), or a bound path.open(mode).
                if is_os:
                    pass  # os.open() accepts integer flags and permissions instead
                elif isinstance(owner, ast.Name) and owner.id in module_open | {"Path", "PurePath"}:
                    mode_argument(node, 1)
                elif len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and (
                        isinstance(node.args[1].value, str) and node.args[1].value in mode_map):
                    mode_argument(node, 1)
                else:
                    mode_argument(node, 0)
            for kw in node.keywords:
                if reverse and kw.arg in KEYWORD_SPELLINGS:
                    a = _byte_to_char(source, starts, kw.lineno, kw.col_offset)
                    changes.append((a, a + len(kw.arg), KEYWORD_SPELLINGS[kw.arg]))
                elif kw.arg is None and isinstance(kw.value, ast.Dict):
                    # Only explicit **{...} argument keys, never arbitrary data dicts.
                    for key in kw.value.keys:
                        literal(key, keyword_map)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(target, ast.Name) and target.id in {"__slots__", "__all__", "__annotations__"} for target in targets):
                value = node.value
                if isinstance(value, (ast.List, ast.Tuple, ast.Set)):
                    for item in value.elts:
                        literal(item, identifier_map)
                elif isinstance(value, ast.Dict):
                    for key in value.keys:
                        literal(key, identifier_map)
                else:
                    literal(value, identifier_map)
        elif isinstance(node, ast.Subscript):
            if isinstance(node.value, ast.Attribute) and node.value.attr in {"__dict__", "__annotations__"}:
                literal(node.slice, identifier_map)
        elif isinstance(node, ast.Compare):
            # Only the conventional main-module guard gets this translation.
            main_names = {"__name__"}
            operands = [node.left, *node.comparators]
            for left, right in zip(operands, operands[1:]):
                if isinstance(left, ast.Name) and left.id in main_names:
                    literal(right, {"__main__": "__главный__"} if reverse else {"__главный__": "__main__"})
                elif isinstance(right, ast.Name) and right.id in main_names:
                    literal(left, {"__main__": "__главный__"} if reverse else {"__главный__": "__main__"})
    return changes


def _edits(source, vocabulary, *, reverse=False):
    starts, changes = _token_edits(source, vocabulary)
    if not reverse:
        turns = _turn_edits(source)
        changes = [edit for edit in changes if not any(
            edit[0] < b and a < edit[1] for a, b, _ in turns)]
        changes = sorted(changes + turns)
    python_source = source if reverse else _apply(source, changes)
    contextual = _protocol_edits(source, python_source, changes, reverse=reverse)
    # A specialized keyword spelling can replace a normal identifier edit
    # at exactly the same span. Literal edits are otherwise disjoint.
    merged = {(a, b): word for a, b, word in changes}
    merged.update({(a, b): word for a, b, word in contextual})
    return starts, sorted((a, b, word) for (a, b), word in merged.items())


def to_python(source: str) -> str:
    """Convert Udav into runnable Python, keeping layout and line numbers."""
    return _apply(source, _edits(source, ALL_UDAV_TO_PYTHON)[1])


def to_udav(source: str) -> str:
    """Convert Python into canonical Udav spelling."""
    return _apply(source, _edits(source, PYTHON_TO_UDAV, reverse=True)[1])


def original_column(source: str, line: int, column: int, *, end=False) -> int:
    """Map a zero-based generated character column back to the Udav source."""
    starts, edits = _edits(source, ALL_UDAV_TO_PYTHON)
    if not 1 <= line <= len(starts):
        return max(0, column)
    first = starts[line - 1]
    last = starts[line] if line < len(starts) else len(source)
    delta = 0
    for a, b, word in edits:
        if a < first:
            continue
        if a >= last:
            break
        a -= first
        b -= first
        new_a = a + delta
        new_b = new_a + len(word)
        if column < new_a:
            return max(0, column - delta)
        if column < new_b:
            return b if end else a
        delta += len(word) - (b - a)
    return max(0, column - delta)
