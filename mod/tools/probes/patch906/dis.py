"""Probe helper (patch-906): read-only disassembly of Warhammer3.exe.

usage:
  python -P dis.py <exe> func <va> [<va> ...]        whole function(s) holding va (bounds from .pdata)
  python -P dis.py <exe> range <lo> <hi>            raw range
  python -P dis.py <exe> callers <target> [...]     every E8/E9 rel32 to target, with its function
  python -P dis.py <exe> find "<hex pattern with ??>"   hits in code sections, with their functions
"""
import bisect
import re
import struct
import sys

import capstone
import pefile

exe, mode, *args = sys.argv[1:]
pe = pefile.PE(exe, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXCEPTION"]])
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(BASE + s.VirtualAddress, s.get_data()) for s in pe.sections]
code = [(BASE + s.VirtualAddress, s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]
funcs = sorted({(BASE + e.struct.BeginAddress, BASE + e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION})
starts = [f[0] for f in funcs]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)


def read(va, n):
    for b, d in secs:
        if b <= va < b + len(d):
            return d[va - b: va - b + n]


def func_of(va):
    i = bisect.bisect_right(starts, va) - 1
    return funcs[i] if i >= 0 and funcs[i][0] <= va < funcs[i][1] else None


def dis(lo, hi, mark=()):
    for ins in md.disasm(read(lo, hi - lo), lo):
        print(f"  {ins.address:#x}: {ins.bytes.hex(' '):<30} {ins.mnemonic} {ins.op_str}{' <==' if ins.address in mark else ''}")


if mode == "func":
    for a in args:
        va = int(a, 16)
        f = func_of(va)
        if not f:
            print(f"{va:#x}: no .pdata function")
            continue
        # chained unwind fragments: show the whole primary range only
        print(f"=== {va:#x} in function {f[0]:#x}-{f[1]:#x} ({f[1]-f[0]} bytes)")
        dis(f[0], f[1], mark={va})
elif mode == "range":
    dis(int(args[0], 16), int(args[1], 16))
elif mode == "callers":
    for a in args:
        t = int(a, 16)
        res = []
        for b, d in code:
            for m in re.finditer(rb"[\xE8\xE9]", d):
                i = m.start()
                if i + 5 > len(d):
                    continue
                src = b + i
                if src + 5 + struct.unpack_from("<i", d, i + 1)[0] == t:
                    # cheap validity: the instruction must decode as call/jmp at that address
                    ins = next(md.disasm(d[i:i + 5], src), None)
                    if ins and ins.mnemonic in ("call", "jmp"):
                        f = func_of(src)
                        res.append((src, ins.mnemonic, f))
        print(f"=== {len(res)} branches to {t:#x}")
        for src, mn, f in res:
            print(f"  {src:#x} {mn} in {f[0]:#x}-{f[1]:#x}" if f else f"  {src:#x} {mn} (no .pdata)")
elif mode == "find":
    pat = args[0]
    rx = re.compile(b"".join(b"." if t == "??" else re.escape(bytes([int(t, 16)])) for t in pat.split()), re.S)
    hits = [b + m.start() for b, d in code for m in rx.finditer(d)]
    print(f"=== {len(hits)} hits")
    for h in hits[:60]:
        f = func_of(h)
        print(f"  {h:#x} in {f[0]:#x}-{f[1]:#x}" if f else f"  {h:#x}")
