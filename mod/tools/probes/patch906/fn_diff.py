"""Normalized diff of two function listings from dis.py (addresses, call/jump targets and rip offsets masked)."""
import difflib, re, sys
def norm(path):
    out = []
    for line in open(path):
        m = re.match(r"\s+(0x[0-9a-f]+): [0-9a-f ]+\s{2,}(.*)", line)
        if not m:
            continue
        ins = m.group(2).strip()
        ins = re.sub(r"^(call|j\w+) 0x[0-9a-f]+", r"\1 <T>", ins)
        ins = re.sub(r"rip \+ 0x[0-9a-f]+", "rip + <R>", ins)
        out.append((m.group(1), ins))
    return out
a, b = norm(sys.argv[1]), norm(sys.argv[2])
sm = difflib.SequenceMatcher(None, [x[1] for x in a], [x[1] for x in b], autojunk=False)
print(f"instructions: old {len(a)}, new {len(b)}; equal ratio {sm.ratio():.4f}")
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    print(f"--- {tag} old {a[i1][0] if i1 < len(a) else '-'}..  new {b[j1][0] if j1 < len(b) else '-'}..")
    for x in a[i1:i2]: print(f"  - {x[0]}: {x[1]}")
    for x in b[j1:j2]: print(f"  + {x[0]}: {x[1]}")
