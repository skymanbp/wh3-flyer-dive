"""patch-906: move 9.0.5 code addresses to 9.0.6 (read-only).
For each old code address: its function (.pdata) in the old exe, located in the new exe by its first bytes
(call/jmp rel32 and rip disp32 masked, fn_match's pattern), the same offset inside the new function; verified by
comparing the normalized instruction at both addresses and the masked bytes of the next 24 bytes.
usage: python -P reloc.py <old_exe> <new_exe> <old_va> ...
"""
import os
import re
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))  # appended: probes/dis.py would shadow the stdlib dis
sys.argv, args = sys.argv[:1] + sys.argv[1:3] + ["-"], sys.argv[3:]
import fn_match as fm  # noqa: E402 -- because argv must be set before it parses it

for a in args:
    old = int(a, 16)
    f = fm.O.func_of(old)
    if f is None:
        print(f"{old:#x}: no function in the old exe"); continue
    hits = fm.find(fm.N, fm.pattern(fm.O, f))
    if len(hits) != 1:
        print(f"{old:#x}: function {f[0]:#x} found {len(hits)} times"); continue
    nf = fm.N.func_of(hits[0])
    new = old - f[0] + hits[0]
    same_len = nf is not None and (nf[1] - nf[0]) == (f[1] - f[0])
    po, pn = fm.pattern(fm.O, (old, f[1]), 24), fm.pattern(fm.N, (new, nf[1] if nf else new + 64), 24)
    io = next(fm.md.disasm(fm.O.read(old, 16), old)); in_ = next(fm.md.disasm(fm.N.read(new, 16), new))
    norm = lambda i: re.sub(r"rip [+-] 0x[0-9a-f]+", "rip+R", re.sub(r"^(call|j\w+) 0x[0-9a-f]+", r"\1 T",
                            f"{i.mnemonic} {i.op_str}"))
    print(f"{old:#x} -> {new:#x}  fn {f[0]:#x}->{hits[0]:#x} same_len={same_len} insn_same={norm(io) == norm(in_)} "
          f"bytes24_same={po == pn}  [{norm(in_)}]")
