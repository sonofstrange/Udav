import argparse
import sys
import types
from pathlib import Path
from . import __version__, install_importer, to_python, to_udav, PYTHON_TO_UDAV
from .source_io import read_source, set_cookie
from .diagnostics import print_exception, install_diagnostics
from .lexicon import ALL_UDAV_TO_PYTHON


def run_file(path, arguments):
    install_diagnostics()
    path = Path(path).resolve()
    source = read_source(path)
    code = compile(to_python(source), str(path), "exec", dont_inherit=True)
    install_importer()
    main_module = types.ModuleType("__main__")
    main_module.__file__ = str(path)
    main_module.__package__ = None
    main_module.__spec__ = None
    old_main = sys.modules.get("__main__")
    old_argv = sys.argv
    old_path = sys.path[:]
    try:
        sys.modules["__main__"] = main_module
        sys.argv = [str(path), *arguments]
        sys.path.insert(0, str(path.parent))
        exec(code, main_module.__dict__)
    finally:
        if old_main is not None:
            sys.modules["__main__"] = old_main
        else:
            sys.modules.pop("__main__", None)
        sys.argv = old_argv
        sys.path[:] = old_path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="udav", description="УдавЪ: выскажись по-русски, исполни по-питоньему.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--to-python", "--в-ящера", action="store_true", help="перевести свиток в Python")
    mode.add_argument("--to-udav", "--в-удава", action="store_true", help="перевести Python в УдавЪ")
    mode.add_argument("--word", "--слово", metavar="ИМЯ", help="сыскать имя в славянском словаре; можно указать путь через точку")
    parser.add_argument("-o", "--output", type=Path, help="файл для записи перевода")
    parser.add_argument("--version", action="version", version="УдавЪ " + __version__)
    parser.add_argument("file", type=Path, nargs="?", help="свиток с кодом")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="аргументы запуска свитка")
    args = parser.parse_args(argv)
    if args.word is not None:
        if args.file is not None or args.output is not None:
            parser.error("Для поиска слова свиток не нужен")
        words = args.word.split(".")
        if all(word in PYTHON_TO_UDAV for word in words):
            print(args.word + " → " + ".".join(PYTHON_TO_UDAV[word] for word in words))
            if len(words) == 1:
                aliases = [alias for alias, original in ALL_UDAV_TO_PYTHON.items()
                           if original == words[0] and alias != PYTHON_TO_UDAV[words[0]]]
                if aliases:
                    print("Другие написания: " + ", ".join(sorted(aliases)))
            return 0
        if all(word in ALL_UDAV_TO_PYTHON for word in words):
            print(args.word + " → " + ".".join(ALL_UDAV_TO_PYTHON[word] for word in words))
            return 0
        print("Не сыскано такого имени: " + args.word, file=sys.stderr)
        return 1
    if args.file is None:
        parser.error("Укажи свиток либо --слово ИМЯ")
    if args.output and not (args.to_python or args.to_udav):
        parser.error("Для -o надобно избрать --to-python либо --to-udav")
    try:
        if args.to_python or args.to_udav:
            if args.args:
                parser.error("Повеления переводчика надобно поставить до имени свитка")
            source = read_source(args.file)
            result = to_python(source) if args.to_python else to_udav(source)
            # .py output in the Udav direction opts into the codec.
            # All other outputs are ordinary UTF-8, even for legacy input.
            use_codec = args.to_udav and args.output and args.output.suffix.lower() == ".py"
            result = set_cookie(result, "udav" if use_codec else "utf-8", add=bool(use_codec))
            if args.output:
                args.output.write_text(result, encoding="utf-8")
            else:
                sys.stdout.write(result)
        else:
            run_file(args.file, args.args)
    except KeyboardInterrupt:
        print("Поход прерван.", file=sys.stderr)
        return 130
    except Exception as exc:
        print_exception(exc)
        return 1
    return 0
