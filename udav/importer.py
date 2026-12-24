"""Opt-in importer for .rus modules and packages."""
import importlib.abc
import importlib.machinery
import importlib.util
from pathlib import Path
import sys
from .translator import to_python


class UdavLoader(importlib.abc.Loader):
    def __init__(self, path):
        self.path = str(path)

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        from .source_io import read_source
        source = read_source(self.path)
        code = compile(to_python(source), self.path, "exec", dont_inherit=True)
        exec(code, module.__dict__)


class UdavFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        ordinary = importlib.machinery.PathFinder.find_spec(fullname, path)
        if ordinary is not None and ordinary.loader is not None:
            return None
        name = fullname.rsplit(".", 1)[-1]
        for entry in sys.path if path is None else path:
            if not isinstance(entry, str):
                continue
            base = Path(entry or ".")
            package = base / name / "__init__.rus"
            if package.is_file():
                return importlib.util.spec_from_file_location(
                    fullname, package, loader=UdavLoader(package),
                    submodule_search_locations=[str(package.parent)])
            module = base / (name + ".rus")
            if module.is_file():
                return importlib.util.spec_from_file_location(
                    fullname, module, loader=UdavLoader(module))
        return None


_finder = UdavFinder()


def install_importer():
    """Enable .rus imports. Ordinary Python imports retain priority."""
    if _finder not in sys.meta_path:
        index = sys.meta_path.index(importlib.machinery.PathFinder) if importlib.machinery.PathFinder in sys.meta_path else len(sys.meta_path)
        sys.meta_path.insert(index, _finder)


def uninstall_importer():
    """Disable .rus import discovery (already loaded modules are retained)."""
    if _finder in sys.meta_path:
        sys.meta_path.remove(_finder)
