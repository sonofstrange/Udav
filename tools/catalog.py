"""Build an API-name inventory from local CPython and typeshed stubs.
No third-party packages are imported by the translator itself.
Run with CPython 3.12 and 3.13; pass the path to typeshed/stdlib.
"""
import ast
import builtins
import json
import keyword
import pathlib
import subprocess
import sys
import sysconfig
from collections import defaultdict

def usable(name):
    return name.isascii() and name.isidentifier() and name != "_"

def public(name):
    return usable(name) and (not name.startswith("_") or name.startswith("__") and name.endswith("__"))

def bindings(node):
    if isinstance(node, ast.Name):
        yield node.id
    elif isinstance(node, (ast.Tuple, ast.List)):
        for elt in node.elts:
            yield from bindings(elt)

def scan_statements(body, names, args, *, in_class=False):
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if public(node.name):
                names.add(node.name)
                params = node.args
                args.update(a.arg for a in params.posonlyargs + params.args + params.kwonlyargs if usable(a.arg))
                for a in (params.vararg, params.kwarg):
                    if a and usable(a.arg):
                        args.add(a.arg)
        elif isinstance(node, ast.ClassDef):
            if public(node.name):
                names.add(node.name)
                scan_statements(node.body, names, args, in_class=True)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                names.update(x for x in bindings(target) if public(x))
            if any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
                if isinstance(node.value, (ast.List, ast.Tuple)):
                    names.update(x.value for x in node.value.elts if isinstance(x, ast.Constant) and isinstance(x.value,str) and usable(x.value))
        elif isinstance(node, ast.AnnAssign):
            names.update(x for x in bindings(node.target) if public(x))
        elif isinstance(node, ast.TypeAlias):
            names.update(x for x in bindings(node.name) if public(x))
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            if not in_class:
                for a in node.names:
                    name = a.asname or a.name.split(".")[0]
                    if public(name): names.add(name)
        elif isinstance(node, (ast.If, ast.Try, ast.TryStar)):
            scan_statements(node.body, names, args, in_class=in_class)
            scan_statements(node.orelse, names, args, in_class=in_class)
            for handler in getattr(node, "handlers", []):
                scan_statements(handler.body, names, args, in_class=in_class)
            scan_statements(getattr(node, "finalbody", []), names, args, in_class=in_class)

def scan_file(path, root, catalog, parameters):
    rel = path.relative_to(root)
    parts = rel.with_suffix("").parts
    if parts[-1] == "__init__": parts = parts[:-1]
    if not parts or not all(usable(x) for x in parts) or any(x in ("test","tests","__pycache__") for x in parts):
        return
    if parts[0] not in allowed: return
    name = ".".join(parts)
    catalog[name].update(parts)
    if path.suffix not in (".py", ".pyi"): return
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    except (SyntaxError, UnicodeError, OSError):
        return
    scan_statements(tree.body, catalog[name], parameters)

INSPECT = r"""
import importlib, json, sys, warnings, inspect
warnings.simplefilter('ignore')
def public(s): return s.isascii() and s.isidentifier() and s != '_' and (not s.startswith('_') or s.startswith('__') and s.endswith('__'))
try:
 m=importlib.import_module(sys.argv[1])
except BaseException:
 sys.exit(1)
names=set(n for n in vars(m) if public(n))
names.update(n for n in getattr(m,'__all__',()) if isinstance(n,str) and n.isascii() and n.isidentifier())
params=set()
for k,v in tuple(vars(m).items()):
 if not public(k): continue
 if isinstance(v,type):
  names.update(n for n in dir(v) if public(n))
  members=tuple(vars(v).values())
 else:
  members=(v,)
 for f in members:
  if not (inspect.isroutine(f) or isinstance(f,type)): continue
  try: params.update(inspect.signature(f).parameters)
  except (TypeError,ValueError,AttributeError): pass
# Prefix output so modules accidentally printing text cannot alter the catalog.
print('UDAV_JSON:'+json.dumps([sorted(names),sorted(params)]))
"""
if __name__ == "__main__":
    typeshed = pathlib.Path(sys.argv[1])
    output = pathlib.Path(sys.argv[2])
    allowed=set(sys.stdlib_module_names)
    catalog=defaultdict(set)
    parameters=set()
    for name in allowed:
        catalog[name].add(name)
    root=pathlib.Path(sysconfig.get_paths()["stdlib"])
    for base,suffix in ((root,"*.py"),(typeshed,"*.pyi")):
        for path in base.rglob(suffix):
            scan_file(path,base,catalog,parameters)
    # All actual builtin names, including private special names, and type methods.
    for name, value in vars(builtins).items():
        if usable(name): catalog["builtins"].add(name)
        if isinstance(value,type):
            catalog["builtins"].update(n for n in dir(value) if public(n))
    # Top-level public modules: isolated local imports only, never the joke
    # modules or executable entry points. Stubs cover missing platform modules.
    skipped={"antigravity","this","__main__","turtledemo","idlelib","tkinter","turtle"}
    failed=[]
    for name in sorted(allowed-skipped):
        if name.startswith("_"): continue
        try:
            p=subprocess.run([sys.executable,"-I","-S","-c",INSPECT,name],capture_output=True,encoding="utf-8",timeout=3)
            line=next(x for x in p.stdout.splitlines() if x.startswith("UDAV_JSON:"))
            names,args=json.loads(line[len("UDAV_JSON:"):])
            catalog[name].update(n for n in names if usable(n))
            parameters.update(n for n in args if usable(n))
        except (subprocess.TimeoutExpired,StopIteration,ValueError,UnicodeError):
            failed.append(name)
    result={"version":sys.version.split()[0],"top_modules":sorted(allowed),
            "modules":{n:sorted(v) for n,v in sorted(catalog.items())},
            "parameters":sorted(parameters),"builtins":sorted(n for n in vars(builtins) if usable(n)),
            "unavailable_runtime":failed,"skipped":sorted(skipped)}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding="utf-8")
    print(sys.version.split()[0],len(allowed),len(catalog),len(set().union(*catalog.values(),parameters)),len(failed))
