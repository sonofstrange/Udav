"""Generate a stable, lossless API-name lexicon from catalog JSON files.

Handwritten words have first priority after older canonical names. Compound
names use a Russian component glossary, and unknown abbreviations are written
in Cyrillic. A generated prefix avoids reserving commonplace Russian variables.
"""
import csv
import json
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path
from collections import defaultdict, Counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from udav.lexicon import CORE_PYTHON_TO_UDAV as OLD, CORE_UDAV_TO_PYTHON as OLD_REVERSE

def pairs(path):
    return dict(line.split(maxsplit=1) for line in path.read_text().splitlines() if line and not line.startswith("#"))

MANUAL=pairs(ROOT/"tools/words.txt")
GLOSS=pairs(ROOT/"tools/glossary.txt")
# Prefer the semantic word glossary, then single lowercase manual entries.
for old,new in MANUAL.items():
    if old.islower() and old.isalpha() and not any(c.isdigit() for c in new):
        GLOSS.setdefault(old,new.lower())
for old,new in OLD.items():
    if old.islower() and old.isalpha():
        GLOSS.setdefault(old,new.lower())
TRANSLIT=dict(zip("abcdefghijklmnopqrstuvwxyz",["а","б","к","д","е","ф","г","х","и","дж","к","л","м","н","о","п","к","р","с","т","у","в","в","кс","й","з"]))
SPLIT=re.compile(r"[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z]?[a-z]+|[A-Z]+|\d+")
@lru_cache(None)
def parts(word):
    if word in GLOSS:
        return (GLOSS[word],)
    if len(word)<5:
        return None
    options=[]
    for i in range(2,len(word)-1):
        a,b=word[:i], word[i:]
        if a not in GLOSS: continue
        right=parts(b)
        if right:
            options.append((GLOSS[a],*right))
    return min(options,key=lambda p:(len(p),p)) if options else None

def convert_word(word):
    if word.isdigit(): return word,True
    if word in GLOSS: return GLOSS[word],True
    ps=parts(word)
    if ps: return "_".join(ps),True
    return "".join(TRANSLIT.get(c,c) for c in word),False

def generate_alias(name):
    leading=len(name)-len(name.lstrip("_"))
    trailing=len(name)-len(name.rstrip("_"))
    core=name.strip("_")
    result=[]
    exact=True
    for part in core.split("_"):
        if not part: continue
        # Exact lowercase components first, even if they contain acronym digits.
        if part.lower() in GLOSS:
            result.append(GLOSS[part.lower()])
            continue
        for word in SPLIT.findall(part):
            converted,known=convert_word(word.lower())
            result.append(converted)
            exact &= known
    body="_".join(result) or "знак"
    # Preserve the shape conventions for constants and type names, keeping
    # generated aliases outside the old unprefixed vocabulary by default.
    if core.isupper(): body="У_"+body.upper()
    elif core and core[0].isupper(): body="У_"+body[:1].upper()+body[1:]
    else: body="у_"+body
    return "_"*leading+body+"_"*trailing,("составное" if exact else "кириллическое/составное")

def main(inputs):
    inventory=defaultdict(set); top=set(); builtins=set(); params=set(); versions=[]; unavailable={}
    for path in inputs:
        d=json.loads(Path(path).read_text())
        versions.append(d["version"]); top.update(d["top_modules"]); builtins.update(d["builtins"])
        unavailable[d["version"]]=d["unavailable_runtime"]
        params.update(d["parameters"])
        for mod,words in d["modules"].items():
            inventory[mod].update(words)
    names=set().union(*inventory.values(),top,builtins,params,MANUAL)
    # Old canonical spellings and old alternates are never changed.
    occupied=dict(OLD_REVERSE)
    new={}; alternates={}; kinds={name:"прежнее" for name in OLD}
    # Keep manual words readable. Add a new synonym for a pre-existing
    # homonym if no other spelling already uses it.
    for name,alias in MANUAL.items():
        if name in OLD:
            if OLD[name]!=alias and alias not in occupied:
                alternates[alias]=name; occupied[alias]=name
            continue
        if alias in occupied and occupied[alias]!=name:
            # Add the prefix and a deterministic numeric suffix if needed.
            alias="у_"+alias
        bare=alias; i=2
        while alias in occupied and occupied[alias]!=name:
            alias=f"{bare}_{i}"; i+=1
        new[name]=alias; kinds[name]="ручное"; occupied[alias]=name
    for name in sorted(names):
        if name in OLD or name in new: continue
        alias,kind=generate_alias(name)
        bare=alias; i=2
        while alias in occupied and occupied[alias]!=name:
            # Preserve trailing dunders when disambiguating magic names.
            n=len(bare)-len(bare.rstrip("_"))
            alias=(bare[:-n] if n else bare)+f"_{i}"+"_"*n
            i+=1
        new[name]=alias; kinds[name]=kind; occupied[alias]=name
    merged=dict(OLD)|new
    assert names <= merged.keys()
    assert len(merged)==len(set(merged.values()))
    assert all(v.isidentifier() and not re.search("[A-Za-z]",v) and unicodedata.normalize("NFKC",v)==v for v in merged.values())
    out=ROOT/"udav/stdlib_lexicon.py"
    out.write_text('"""Generated CPython 3.12/3.13 source names; do not edit by hand."""\n\nSTDLIB_TO_UDAV = {\n'+
                   "".join(f"    {a!r}: {b!r},\n" for a,b in sorted(new.items()))+"}\n\nSTDLIB_ALIASES = {\n"+
                   "".join(f"    {a!r}: {b!r},\n" for a,b in sorted(alternates.items()))+"}\n",encoding="utf-8")
    # Compact, module path inventory, including platform-specific modules.
    modules=sorted(inventory)
    coverage={"versions":versions,"top_modules":sorted(top),"module_paths":modules,
              "builtin_names":sorted(builtins),"names":len(merged),"new_names":len(new),
              "old_names":len(OLD),"new_aliases":len(alternates),"kinds":dict(Counter(kinds.values())),
              "runtime_unavailable":unavailable,"module_symbol_counts":{m:len(inventory[m]) for m in modules}}
    (ROOT/"tools/coverage.json").write_text(json.dumps(coverage,ensure_ascii=False,indent=2),encoding="utf-8")
    owners=defaultdict(set)
    for module,words in inventory.items():
        for word in words: owners[word].add(module)
    path=ROOT/"tools/Словарь-УдавЪ-0.6.0.tsv"
    with path.open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream,delimiter="\t")
        writer.writerow(["Python","УдавЪ","Вид перевода","Модули (обнаруженные имена)"])
        for name,alias in sorted(merged.items()):
            writer.writerow([name,alias,kinds[name],", ".join(sorted(owners[name]))])
        for alias,name in sorted(alternates.items()):
            writer.writerow([name,alias,"дополнительное",""])
    print(json.dumps({k:v for k,v in coverage.items() if k not in ("top_modules","module_paths","builtin_names","module_symbol_counts")},ensure_ascii=False))
    print("module paths",len(modules),"top modules",len(top),"builtin names",len(builtins))
if __name__=="__main__":
    main(sys.argv[1:])
