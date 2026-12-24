"""Localized uncaught-exception display for Udav sources.

Does not modify exception objects, builtins, or CPython. Source, file names,
and user-authored exception messages are kept intact.
"""
import linecache
import os
from pathlib import Path
import re
import sys
import threading
import traceback

from .lexicon import PYTHON_TO_UDAV
from .error_messages import translate_message, symbol
from .translator import original_column, to_python

_COOKIE = re.compile(rb"^[ \t\f]*#.*?coding[:=][ \t]*([-_.a-zA-Z0-9]+)")
_PACKAGE = Path(__file__).resolve().parent
_installed = False


def _raw_enabled():
    return os.environ.get("UDAV_RAW_ERRORS", "").lower() in {"1", "true", "yes", "on"}


def is_udav_file(filename):
    if not isinstance(filename, (str, bytes, os.PathLike)):
        return False
    try:
        path = Path(os.fsdecode(os.fspath(filename)))
        if path.suffix.lower() == ".rus":
            return True
        if not path.is_file():
            return False
        with path.open("rb") as handle:
            first = handle.readline(4096).removeprefix(b"\xef\xbb\xbf")
            second = handle.readline(4096)
        match = _COOKIE.match(first)
        if not match and (not first.strip() or first.lstrip().startswith(b"#")):
            match = _COOKIE.match(second)
        return bool(match and match.group(1).lower() == b"udav")
    except (OSError, ValueError, TypeError):
        return False


def _raw_source(filename):
    try:
        if is_udav_file(filename):
            return Path(filename).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError, TypeError, ValueError):
        pass
    return None


def _source_line(filename, number, fallback=None):
    if number is None or number < 1:
        return None, None
    original = _raw_source(filename)
    if original is not None:
        lines = original.split("\n")
        if number <= len(lines):
            return lines[number - 1], original
    try:
        return linecache.getline(filename, number).rstrip("\r\n") or fallback, None
    except (OSError, TypeError, ValueError, UnicodeError):
        return fallback, None


def _frame_name(name, dialect=False):
    if name == "<module>":
        return "сама летопись"
    if name == "<lambda>":
        return "безымянка"
    if name == "<listcomp>":
        return "построение списка"
    if name == "<dictcomp>":
        return "построение словаря"
    if name == "<setcomp>":
        return "построение множества"
    if name == "<genexpr>":
        return "дарующая череда"
    return symbol(name) if dialect else name


def _filename(filename):
    if filename == "<string>":
        return "строка в памяти"
    if filename == "<stdin>":
        return "ввод с клавиатуры"
    if filename.startswith("<frozen ") and filename.endswith(">"):
        return "встроенный свиток " + filename[8:-1]
    return filename


def _internal(filename):
    # Hide the library's implementation frames, not other Python modules.
    try:
        return Path(filename).resolve().parent == _PACKAGE
    except (OSError, ValueError):
        return False


def _matches(error, tb=None):
    pending = [(error, tb)]
    seen = set()
    while pending:
        exc, trace = pending.pop()
        if id(exc) in seen:
            continue
        seen.add(id(exc))
        if isinstance(exc, SyntaxError) and is_udav_file(exc.filename):
            return True
        if trace is None:
            trace = exc.__traceback__
        while trace:
            if is_udav_file(trace.tb_frame.f_code.co_filename):
                return True
            trace = trace.tb_next
        if isinstance(exc, BaseExceptionGroup):
            pending.extend((child, None) for child in exc.exceptions)
        if exc.__cause__ is not None:
            pending.append((exc.__cause__, None))
        elif exc.__context__ is not None and not exc.__suppress_context__:
            pending.append((exc.__context__, None))
    argv = getattr(sys, "argv", ())
    return bool(argv and is_udav_file(argv[0]))


def exception_name(error):
    name = type(error).__name__
    if name in PYTHON_TO_UDAV:
        return PYTHON_TO_UDAV[name]
    if not re.search(r"[A-Za-z]", name):
        return name
    module = type(error).__module__
    return f"НеведомаяБеда ({module}.{name})"


def _char_offset(line, byte_offset):
    return len(line.encode("utf-8")[:max(0, byte_offset)].decode("utf-8", "ignore"))


def _render_line(out, indent, line, start=None, end=None):
    if line is None:
        return
    out.append(indent + "    " + line.expandtabs(4))
    if start is None:
        return
    prefix = len(line[:min(start, len(line))].expandtabs(4))
    width = max(1, len(line[:min(max(end, start + 1), len(line) + 1)].expandtabs(4)) - prefix)
    out.append(indent + "    " + " " * prefix + "^" * width)


def _runtime_positions(summary, line, original, number):
    if summary is None or summary.colno is None or summary.end_colno is None:
        return None, None
    if summary.end_lineno != number:
        return None, None  # multiline range; show the source line without a misleading marker
    compiled_line = line
    if original is not None:
        lines = to_python(original).split("\n")
        if number <= len(lines):
            compiled_line = lines[number - 1]
    start = _char_offset(compiled_line, summary.colno)
    end = _char_offset(compiled_line, summary.end_colno)
    if original is not None:
        end = original_column(original, number, end, end=True)
        start = original_column(original, number, start)
    return start, end


def _format_frames(tb, out, indent):
    frames = []
    # FrameSummary positions use byte offsets into compiled Python source.
    # Capture them, but render the *original* Udav source rather than its
    # transpiled version.
    try:
        summaries = iter(traceback.extract_tb(tb))
    except Exception:
        summaries = iter(())
    while tb:
        code = tb.tb_frame.f_code
        summary = next(summaries, None)
        if not _internal(code.co_filename):
            frames.append((code.co_filename, tb.tb_lineno, code.co_name, summary))
        tb = tb.tb_next
    if not frames:
        return
    out.append(indent + "След деяний (от первого к последнему):")
    cursor = 0
    while cursor < len(frames):
        filename, number, name, summary = frames[cursor]
        end = cursor + 1
        while end < len(frames) and frames[end][:3] == frames[cursor][:3]:
            end += 1
        count = end - cursor
        label = _frame_name(name, is_udav_file(filename))
        line, original = _source_line(filename, number)
        out.append(indent + f'  Свиток «{_filename(filename)}», строка {number}, деяние «{label}»')
        if line is not None and line.strip():
            start, finish = _runtime_positions(summary, line, original, number)
            _render_line(out, indent, line, start, finish)
        if count > 1:
            out.append(indent + f"    (то же деяние повторилось ещё {count - 1} раз)")
        cursor = end


def _format_syntax(error, out, indent):
    filename = error.filename or "<string>"
    number = error.lineno
    place = f"строка {number}" if number is not None else "строка неведома"
    out.append(indent + f'  Свиток «{_filename(filename)}», {place}')
    fallback = error.text.rstrip("\r\n") if error.text else None
    line, original = _source_line(filename, number, fallback)
    if line is None:
        return
    # Offsets reported by CPython are character positions. The decoder's
    # translation changes token widths; map them back to the original source.
    start = max(0, (error.offset or 1) - 1)
    end = max(start + 1, (error.end_offset or start + 2) - 1)
    if error.end_lineno is not None and error.end_lineno != number:
        end = start + 1
    if original is not None and number is not None:
        translated_lines = to_python(original).split("\n")
        translated_line = translated_lines[number - 1] if number <= len(translated_lines) else line
        # The parser normally reports the generated line; if it instead gave
        # the original source line, its position is already in source units.
        if fallback != line or translated_line == line:
            end = original_column(original, number, end, end=True)
            start = original_column(original, number, start)
    if error.offset is not None and error.offset > 0:
        _render_line(out, indent, line, start, end)
    else:
        _render_line(out, indent, line)


def _format(error, tb, out, indent, seen):
    if id(error) in seen:
        out.append(indent + "(Сия беда уже обреталась выше.)")
        return
    seen.add(id(error))
    if error.__cause__ is not None:
        _format(error.__cause__, error.__cause__.__traceback__, out, indent, seen)
        out.extend(["", indent + "Сия беда прямо породила следующую:", ""])
    elif error.__context__ is not None and not error.__suppress_context__:
        _format(error.__context__, error.__context__.__traceback__, out, indent, seen)
        out.extend(["", indent + "При исправлении сей беды приключилась другая:", ""])
    _format_frames(tb, out, indent)
    if isinstance(error, SyntaxError):
        _format_syntax(error, out, indent)
    description = translate_message(error)
    name = exception_name(error)
    out.append(indent + name + (": " + description if description else ""))
    for note in getattr(error, "__notes__", ()) or ():
        out.append(indent + "Примечание: " + str(note))
    if isinstance(error, BaseExceptionGroup):
        for number, child in enumerate(error.exceptions, 1):
            out.append(indent + f"  ├─ Беда {number} из {len(error.exceptions)}:")
            _format(child, child.__traceback__, out, indent + "  │  ", seen)


def format_exception(error, tb=None):
    """Format an exception and its chain as a Slavic traceback string."""
    if tb is None:
        tb = error.__traceback__
    out = ["Беда приключилась!"]
    _format(error, tb, out, "", set())
    return "\n".join(out) + "\n"


def print_exception(error, tb=None, file=None):
    """Print a translated exception, retaining a recovery route on failures."""
    if file is None:
        file = sys.stderr
    if _raw_enabled():
        traceback.print_exception(type(error), error, tb or error.__traceback__, file=file)
        return
    try:
        file.write(format_exception(error, tb))
    except Exception:
        # Even if the localizer itself cannot render a custom exception,
        # never swallow the actual development failure.
        file.write("Не удалось истолковать беду. Вот её подлинник:\n")
        traceback.print_exception(type(error), error, tb or error.__traceback__, file=file)


def print_last_exception(file=None):
    """Print the active exception inside an except block."""
    error = sys.exception()
    if error is None:
        (file or sys.stderr).write("Ныне беды нет.\n")
    else:
        print_exception(error, file=file)


def install_diagnostics():
    """Install selective hooks; ordinary Python errors keep their old display."""
    global _installed
    if _installed:
        return
    _installed = True
    previous_main = sys.excepthook
    previous_thread = threading.excepthook
    previous_unraisable = sys.unraisablehook

    def excepthook(kind, error, tb):
        if not _raw_enabled() and _matches(error, tb):
            print_exception(error, tb)
        else:
            previous_main(kind, error, tb)

    def threadhook(args):
        if args.exc_type is not SystemExit and not _raw_enabled() and _matches(args.exc_value, args.exc_traceback):
            name = args.thread.name if args.thread is not None else "неведома"
            sys.stderr.write(f"Беда в нити «{name}»:\n")
            print_exception(args.exc_value, args.exc_traceback)
        else:
            previous_thread(args)

    def unraisablehook(args):
        if not _raw_enabled() and _matches(args.exc_value, args.exc_traceback):
            sys.stderr.write("Беда в деянии, из которого нельзя возопить наружу:\n")
            if args.object is not None:
                sys.stderr.write(f"Существо: {args.object!r}\n")
            print_exception(args.exc_value, args.exc_traceback)
        else:
            previous_unraisable(args)

    sys.excepthook = excepthook
    threading.excepthook = threadhook
    sys.unraisablehook = unraisablehook
