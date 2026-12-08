"""Probe 3 (patch-906): where is the 9.0.5 charge-goal chooser (dv_through's site, 0x143096e20 in 9.0.5) in 9.0.6?

9.0.5 bytes at the site (dive_site.lua dv_through pattern, docs/HISTORY.md probe step 6):
    41 8B 81 04 01 00 00   mov eax,[r9+0x104]       ; entity layer: 1 / 2 = in the air
    FF C8 83 F8 01 76 0C   dec eax; cmp eax,1; jbe front
    F6 87 C4 00 00 00 02   test byte [rdi+0xc4],2   ; charge order flag bit 2 (single-model monsters)
    44 8A C3 74 03 41 B0 01  mov r8b,bl; je ...; mov r8b,1   ; r8b = "front contact point"
then the front branch reads the contact point (+0x910), the through branch target + dir * [order+0xc0].

Searches the executable sections for every piece of that and prints the functions (bounds from .pdata) that
hold the order-flag test, with a disassembly window.  Read-only.
usage: python -P find_chooser.py <exe> <out.txt>
"""
import bisect
import re
import struct
import sys

import capstone
import pefile

exe, out_path = sys.argv[1:3]
pe = pefile.PE(exe, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXCEPTION"]])
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(BASE + s.VirtualAddress, s.get_data()) for s in pe.sections]
code = [(BASE + s.VirtualAddress, s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]
funcs = sorted((BASE + e.struct.BeginAddress, BASE + e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts = [f[0] for f in funcs]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
out = open(out_path, "w")


def say(*a):
    print(*a)
    print(*a, file=out)


def read(va, n):
    for b, d in secs:
        if b <= va < b + len(d):
            return d[va - b: va - b + n]


def func_of(va):
    i = bisect.bisect_right(starts, va) - 1
    return funcs[i] if i >= 0 and funcs[i][0] <= va < funcs[i][1] else None


def find(pat):
    rx = re.compile(b"".join(b"." if t == "??" else re.escape(bytes([int(t, 16)])) for t in pat.split()), re.S)
    return [b + m.start() for b, d in code for m in rx.finditer(d)]


def dis(lo, hi, mark=()):
    for ins in md.disasm(read(lo, hi - lo), lo):
        tag = " <==" if ins.address in mark else ""
        say(f"  {ins.address:#x}: {ins.bytes.hex(' '):<32} {ins.mnemonic} {ins.op_str}{tag}")


pieces = {
    "layer_read_r9": "41 8B 81 04 01 00 00 FF C8 83 F8 01",
    "flag_test_rdi": "F6 87 C4 00 00 00 02",
    "flag_test_any_reg_disp32": "F6 ?? C4 00 00 00 02",
    "old_tail": "44 8A C3 74 03 41 B0 01",
    "old_head_short": "41 8B 81 04 01 00 00 FF C8 83 F8 01 76",
}
hits = {k: find(v) for k, v in pieces.items()}
for k, v in hits.items():
    say(f"{k}: {len(v)} hits {[hex(x) for x in v[:12]]}")

# candidate functions: those holding a +0xc4 bit-2 test AND a +0x104 read AND a +0x910 read
cands = {}
for va in hits["flag_test_any_reg_disp32"]:
    f = func_of(va)
    if not f:
        continue
    body = read(f[0], f[1] - f[0])
    has104 = b"\x04\x01\x00\x00" in body
    has910 = b"\x10\x09\x00\x00" in body
    hasc0 = b"\xc0\x00\x00\x00" in body
    cands.setdefault(f, []).append(va)
    cands[f] = cands[f]
    say(f"flag test {va:#x} in func {f[0]:#x}-{f[1]:#x} ({f[1]-f[0]} B): +0x104 {has104}, +0x910 {has910}, +0xc0 {hasc0}")

for f, vas in cands.items():
    body = read(f[0], f[1] - f[0])
    if b"\x04\x01\x00\x00" in body and b"\x10\x09\x00\x00" in body:
        say(f"\n=== candidate chooser {f[0]:#x}-{f[1]:#x} ({f[1]-f[0]} bytes), flag tests at {[hex(v) for v in vas]}")
        dis(f[0], f[1], mark=set(vas))
out.close()
