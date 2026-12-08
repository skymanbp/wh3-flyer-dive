"""Probe 5 (patch-906): find 9.0.5 functions in 9.0.6 and diff them (read-only).

For each old address: the old function (.pdata), its first bytes as a pattern (call/jmp rel32 and rip-relative
disp32 masked using capstone), searched in the new exe; when the pattern is unique, both bodies are disassembled,
normalized (addresses, branch targets, rip offsets masked) and diffed.  A known new address can be given as
old=new to skip the search.
usage: python -P fn_match.py <old_exe> <new_exe> <outdir> <old_va>[=<new_va>] ...
"""
import bisect
import difflib
import os
import re
import sys

import capstone
import pefile

old_exe, new_exe, outdir, *items = sys.argv[1:]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True


class Exe:
    def __init__(self, path):
        pe = pefile.PE(path, fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXCEPTION"]])
        self.base = pe.OPTIONAL_HEADER.ImageBase
        self.secs = [(self.base + s.VirtualAddress, s.get_data()) for s in pe.sections]
        self.code = [(self.base + s.VirtualAddress, s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]
        self.funcs = sorted({(self.base + e.struct.BeginAddress, self.base + e.struct.EndAddress)
                             for e in pe.DIRECTORY_ENTRY_EXCEPTION})
        self.starts = [f[0] for f in self.funcs]

    def read(self, va, n):
        for b, d in self.secs:
            if b <= va < b + len(d):
                return d[va - b: va - b + n]

    def func_of(self, va):
        i = bisect.bisect_right(self.starts, va) - 1
        return self.funcs[i] if i >= 0 and self.funcs[i][0] <= va < self.funcs[i][1] else None

    def listing(self, f):
        out = []
        for ins in md.disasm(self.read(f[0], f[1] - f[0]), f[0]):
            s = f"{ins.mnemonic} {ins.op_str}".strip()
            s = re.sub(r"^(call|j\w+) 0x[0-9a-f]+", r"\1 <T>", s)
            s = re.sub(r"rip [+-] 0x[0-9a-f]+", "rip+<R>", s)
            out.append((ins.address, s, ins))
        return out


O, N = Exe(old_exe), Exe(new_exe)


def pattern(exe, f, n=48):
    toks = []
    for ins in md.disasm(exe.read(f[0], min(n, f[1] - f[0]) + 16), f[0]):
        b = list(ins.bytes)
        t = [f"{x:02X}" for x in b]
        if ins.mnemonic in ("call", "jmp") and b[0] in (0xE8, 0xE9) and len(b) == 5:
            t[1:] = ["??"] * 4
        elif capstone.x86.X86_GRP_JUMP in ins.groups and len(b) >= 5 and b[0] == 0x0F:
            t[2:] = ["??"] * 4
        else:
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
                    off = ins.disp_offset
                    t[off:off + 4] = ["??"] * 4
        toks += t
        if len(toks) >= n:
            break
    return " ".join(toks[:n])


def find(exe, pat):
    rx = re.compile(b"".join(b"." if t == "??" else re.escape(bytes([int(t, 16)])) for t in pat.split()), re.S)
    return [b + m.start() for b, d in exe.code for m in rx.finditer(d)]


os.makedirs(outdir, exist_ok=True)
for item in items:
    old_s, _, new_s = item.partition("=")
    fo = O.func_of(int(old_s, 16))
    if not fo:
        print(f"{old_s}: no old function"); continue
    if new_s:
        fn = N.func_of(int(new_s, 16))
        how = "given"
    else:
        hits = find(N, pattern(O, fo))
        fn = N.func_of(hits[0]) if len(hits) == 1 else None
        how = f"first-bytes pattern, {len(hits)} hits"
    if not fn:
        print(f"old {fo[0]:#x}-{fo[1]:#x} ({fo[1]-fo[0]} B): not located in new ({how})"); continue
    a, b = O.listing(fo), N.listing(fn)
    sm = difflib.SequenceMatcher(None, [x[1] for x in a], [x[1] for x in b], autojunk=False)
    lines = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        lines.append(f"--- {tag}")
        lines += [f"  - {x[0]:#x}: {x[1]}" for x in a[i1:i2]]
        lines += [f"  + {x[0]:#x}: {x[1]}" for x in b[j1:j2]]
    path = os.path.join(outdir, f"diff_{fo[0]:x}.txt")
    open(path, "w").write("\n".join(lines) + "\n")
    nd = sum(1 for t in sm.get_opcodes() if t[0] != "equal")
    print(f"old {fo[0]:#x}-{fo[1]:#x} ({len(a)} ins) -> new {fn[0]:#x}-{fn[1]:#x} ({len(b)} ins) [{how}]: "
          f"ratio {sm.ratio():.4f}, {nd} differing blocks -> {path}")
