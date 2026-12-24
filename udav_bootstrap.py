"""Register the Udav source codec lazily; no interpreter or builtins patches."""
import codecs
import sys


def _search(name):
    if name == "udav":
        from udav.codec import codec_info
        from udav.diagnostics import install_diagnostics
        install_diagnostics()
        return codec_info()
    return None


_registered = False


def register():
    global _registered
    if not _registered:
        codecs.register(_search)
        _registered = True
        argv = getattr(sys, "argv", ())
        if argv and isinstance(argv[0], str) and argv[0].lower().endswith((".py", ".rus")):
            try:
                with open(argv[0], "rb") as script:
                    header = script.readline(4096) + script.readline(4096)
                if b"udav" in header.lower() or argv[0].lower().endswith(".rus"):
                    from udav.diagnostics import is_udav_file, install_diagnostics
                    if is_udav_file(argv[0]):
                        install_diagnostics()
            except (OSError, ValueError):
                pass
