"""Probe 4 (patch-906): every 9.0.5 byte pattern the repository recorded, counted in the 9.0.6 exe.

The repo's cave generators, probes, tests and evidence quote byte patterns read from the 9.0.5 exe (sites,
anchors, decode checks).  Each one still found once in 9.0.6 is code CA did not change at that point; one
found 0 times marks code that changed (or moved operands).  Read-only.

usage: python -P pattern_census.py <exe> <repo_root> <out.json>
"""
import json
import pathlib
import re
import sys

import pefile

exe, root, out = sys.argv[1:4]
pe = pefile.PE(exe, fast_load=True)
BASE = pe.OPTIONAL_HEADER.ImageBase
code = [(BASE + s.VirtualAddress, s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]

TOK = r"(?:[0-9A-Fa-f]{2}|\?\?)"
PAT = re.compile(r"""["']((?:%s )+%s)["']""" % (TOK, TOK))
found = {}
for p in pathlib.Path(root).rglob("*"):
    if p.suffix not in (".py", ".lua") or "__pycache__" in p.parts or ".git" in p.parts:
        continue
    text = p.read_text(encoding="utf-8", errors="replace")
    # adjacent string literals inside parentheses are joined by Python: join "..." "..." pairs first
    text = re.sub(r"""(["'])\s*\n?\s*(["'])(?=(?:[0-9A-Fa-f]{2}|\?\?) )""", " ", text)
    for m in PAT.finditer(text):
        toks = m.group(1).split()
        if len(toks) < 10 or sum(t != "??" for t in toks) < 8:
            continue
        key = " ".join(t.upper() for t in toks)
        found.setdefault(key, set()).add(str(p.relative_to(root)).replace("\\", "/"))

res = []
for key, files in sorted(found.items()):
    rx = re.compile(b"".join(b"." if t == "??" else re.escape(bytes([int(t, 16)])) for t in key.split()), re.S)
    hits = [b + m.start() for b, d in code for m in rx.finditer(d)]
    res.append({"pattern": key, "count": len(hits), "hits": [hex(h) for h in hits[:4]], "files": sorted(files)})
json.dump(res, open(out, "w"), indent=1)
print(f"{len(res)} distinct patterns; found once {sum(r['count'] == 1 for r in res)}, "
      f"0 times {sum(r['count'] == 0 for r in res)}, more {sum(r['count'] > 1 for r in res)}")
for r in res:
    if r["count"] != 1:
        print(r["count"], r["pattern"][:90], r["files"][:3])
