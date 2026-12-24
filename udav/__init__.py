"""Udav: the long-lost Slavic Python dialect."""
from .translator import to_python, to_udav
from .importer import install_importer, uninstall_importer
from .lexicon import PYTHON_TO_UDAV, UDAV_TO_PYTHON
from udav_bootstrap import register as register_codec
from .file_modes import file_mode, keyword_args
from .diagnostics import format_exception, print_exception, print_last_exception, install_diagnostics
__version__ = "0.8.2.dev2"
__all__ = ["to_python", "to_udav", "install_importer", "uninstall_importer",
           "PYTHON_TO_UDAV", "UDAV_TO_PYTHON", "register_codec", "format_exception", "print_exception", "print_last_exception", "install_diagnostics", "file_mode", "keyword_args"]
