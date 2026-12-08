"""Probe 1 (patch-906): do the LIVE pack's memreader Plus site entries hold on the installed Warhammer3.exe?

Reads the two site tables shipped in the published pack (extracted copy), scans the exe's executable sections
the way memreader Plus does (pattern must occur exactly once; `expect` must hold at match+at; `reads` call
targets resolved from the original bytes), re-runs the `distances` checks lib/dive.lua and lib/takeoff.lua do
at install, and disassembles every cave body with its placeholders filled in with the 9.0.6 values, listing
every branch / address that leaves the cave.  Read-only.

usage: python -P site_check.py <exe> <site_dir> <out.json>
"""
import json
import re
import struct
import sys

import capstone
import pefile

exe_path, site_dir, out_path = sys.argv[1:4]

pe = pefile.PE(exe_path, fast_load=True)
BASE = pe.OPTIONAL_HEADER.ImageBase
code = [(BASE + s.VirtualAddress, s.get_data(), s.Name.rstrip(b"\0").decode()) for s in pe.sections
        if s.Characteristics & 0x20000000]
allsec = [(BASE + s.VirtualAddress, s.get_data(), s.Name.rstrip(b"\0").decode()) for s in pe.sections]


def read(va, n):
    for base, data, _ in allsec:
        if base <= va < base + len(data):
            return data[va - base: va - base + n]
    return None


def rx_of(pattern):
    return re.compile(b"".join(b"." if t == "??" else re.escape(bytes([int(t, 16)])) for t in pattern.split()), re.S)


def hits(pattern, secs=code):
    rx = rx_of(pattern)
    return [va + m.start() for va, data, _ in secs for m in rx.finditer(data)]


def parse_site(path):
    text = open(path, encoding="utf-8").read()
    entries = []
    starts = list(re.finditer(r"\{\s*name = '(\w+)', feature = '(\w+)', kind = '(\w+)',", text))
    for i, m in enumerate(starts):
        name, feature, kind = m.groups()
        end = starts[i + 1].start() if i + 1 < len(starts) else text.index("caves = {")
        body = text[m.end():end]
        e = {"name": name, "feature": feature, "kind": kind}
        for key in ("pattern", "expect", "bytes"):
            mm = re.search(key + r" = '([^']*)'", body)
            if mm:
                e[key] = mm.group(1)
        mm = re.search(r"\bat = (\d+)", body)
        e["at"] = int(mm.group(1)) if mm else 0
        mm = re.search(r"reads = \{ orig = \{ type = 'call', at = (\d+) \} \}", body)
        if mm:
            e["call_at"] = int(mm.group(1))
        entries.append(e)
    resume = dict((k, int(v)) for k, v in re.findall(r"(\w+) = (\d+)", re.search(r"resume_at = \{([^}]*)\}", text).group(1)))
    dist = re.findall(r"from = '(\w+)', to = '(\w+)', bytes = (\d+)", text)
    magic = re.search(r"magic = '(\w+)'", text).group(1)
    return entries, resume, [(a, b, int(c)) for a, b, c in dist], magic


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
BUF = 0x0000_7FF0_0000_0000          # stand-in for the game_alloc buffer
CAVE = 0x0000_7FF1_0000_0000         # stand-in for where memreader puts the cave


def fill(body, values):
    out = []
    toks = body.split()
    i = 0
    while i < len(toks):
        t = toks[i]
        m = re.fullmatch(r"\{(\w+):8\}", t)
        if m:
            out += list(struct.pack("<Q", values[m.group(1)]))
        else:
            out.append(int(t, 16))
        i += 1
    return bytes(out)


def disasm_external(blob, values):
    """Everything in the cave that points outside it: branch targets, rip-relative operands, 64-bit immediates
    that look like image addresses, and r10/r11-based lea displacements (distance arithmetic from resume)."""
    ext = []
    lo, hi = CAVE, CAVE + len(blob)
    known = {v: k for k, v in values.items() if v}
    for ins in md.disasm(blob, CAVE):
        g = set(ins.groups)
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_IMM:
                v = op.imm & 0xFFFFFFFFFFFFFFFF
                if (capstone.x86.X86_GRP_JUMP in g or capstone.x86.X86_GRP_CALL in g):
                    if not lo <= v < hi:
                        ext.append({"off": ins.address - CAVE, "ins": f"{ins.mnemonic} {ins.op_str}", "what": "rel branch out of cave"})
                elif BASE <= v < BASE + 0x10000000:
                    ext.append({"off": ins.address - CAVE, "ins": f"{ins.mnemonic} {ins.op_str}", "what": "image-address immediate"})
                elif v in known:
                    ext.append({"off": ins.address - CAVE, "ins": f"{ins.mnemonic} {hex(v)}", "what": f"placeholder {known[v]}"})
            elif op.type == capstone.x86.X86_OP_MEM:
                if op.mem.base == capstone.x86.X86_REG_RIP:
                    ext.append({"off": ins.address - CAVE, "ins": f"{ins.mnemonic} {ins.op_str}", "what": "rip-relative"})
                if ins.mnemonic == "lea" and op.mem.base in (capstone.x86.X86_REG_R10, capstone.x86.X86_REG_R11) \
                        and abs(op.mem.disp) > 0x10000:
                    ext.append({"off": ins.address - CAVE, "ins": f"{ins.mnemonic} {ins.op_str}", "what": "large displacement",
                                "disp": op.mem.disp})
        if ins.mnemonic in ("jmp", "call") and ins.op_str.startswith(("r", "q")) and ins.op_str not in ():
            ext.append({"off": ins.address - CAVE, "ins": f"{ins.mnemonic} {ins.op_str}", "what": "indirect branch"})
    return ext


report = {"exe": exe_path, "image_base": hex(BASE), "code_sections": [(n, hex(b), len(d)) for b, d, n in code], "tables": {}}
for fname in ("dive_site.lua", "takeoff_site.lua"):
    entries, resume_at, dists, magic = parse_site(f"{site_dir}/{fname}")
    tab = {"magic": magic, "entries": [], "distances": []}
    addr = {}
    for e in entries:
        h = hits(e["pattern"])
        r = {"name": e["name"], "kind": e["kind"], "count": len(h), "hits": [hex(x) for x in h[:6]]}
        if len(h) == 0:
            # how much of the pattern still exists: longest matching prefix (in tokens) found once or more
            toks = e["pattern"].split()
            best = 0
            for n in range(len(toks), 3, -1):
                if hits(" ".join(toks[:n])):
                    best = n
                    break
            r["longest_prefix_tokens_found"] = best
            r["pattern_tokens"] = len(toks)
        if len(h) == 1:
            m = h[0]
            site = m + e["at"]
            addr[e["name"]] = site
            r["site"] = hex(site)
            if "expect" in e:
                want = bytes(int(t, 16) for t in e["expect"].split())
                r["expect_holds"] = read(site, len(want)) == want
            if "call_at" in e:
                raw = read(m + e["call_at"], 5)
                tgt = m + e["call_at"] + 5 + struct.unpack("<i", raw[1:5])[0]
                r["orig_call_target"] = hex(tgt)
        tab["entries"].append(r)
    for a, b, n in dists:
        if a in addr and b in addr:
            tab["distances"].append({"from": a, "to": b, "want": n, "got": addr[b] - addr[a], "holds": addr[b] - addr[a] == n})
        else:
            tab["distances"].append({"from": a, "to": b, "want": n, "got": None, "holds": None})
    # cave bodies: placeholders filled with 9.0.6 values where the site was found
    for e in entries:
        if e["kind"] != "cave" or "bytes" not in e:
            continue
        vals = {"buf": BUF, "resume": 0, "orig": 0}
        if e["name"] in addr and e["name"] in resume_at:
            vals["resume"] = addr[e["name"]] + resume_at[e["name"]]
        if e["name"] in addr and "call_at" in e:
            # the site entry's `at` is 0 for every call-site cave
            raw = read(addr[e["name"]] + e["call_at"], 5)
            vals["orig"] = addr[e["name"]] + e["call_at"] + 5 + struct.unpack("<i", raw[1:5])[0]
        blob = fill(e["bytes"], {k: (v or 0x1111111111111111 * (i + 1)) for i, (k, v) in enumerate(vals.items())})
        ext = disasm_external(blob, vals)
        for x in ext:
            if "disp" in x and vals["resume"]:
                x["resolves_to"] = hex(vals["resume"] + x["disp"])
        for r in tab["entries"]:
            if r["name"] == e["name"]:
                r["cave_len"] = len(blob)
                r["cave_external"] = ext
    report["tables"][fname] = tab

json.dump(report, open(out_path, "w"), indent=1)
for fname, tab in report["tables"].items():
    print(f"== {fname} magic {tab['magic']}")
    for r in tab["entries"]:
        extra = ""
        if r["count"] == 0:
            extra = f" prefix {r['longest_prefix_tokens_found']}/{r['pattern_tokens']} tokens found"
        print(f"  {r['name']:20s} {r['kind']:6s} count={r['count']} site={r.get('site','-')} expect={r.get('expect_holds','-')}"
              f" orig={r.get('orig_call_target','-')}{extra}")
        for x in r.get("cave_external", []):
            if x["what"] not in ("placeholder buf",):
                print(f"      ext +{x['off']:#x} {x['ins']} [{x['what']}] {x.get('resolves_to','')}")
    for d in tab["distances"]:
        print(f"  distance {d['from']} -> {d['to']}: want {d['want']} got {d['got']} holds={d['holds']}")
