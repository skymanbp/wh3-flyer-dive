"""Criterion 3 of research section G: per lane, the share of models in move state 30 (+0x26c) 0.5 s after the
first model comes within 8 m of the target centre (pos3 record; lanes from the driver's stdout). Read-only."""
import math, re, sys
from pathlib import Path
run = Path(sys.argv[1])
lane = {}
for m in re.finditer(r"lane (\d+) flyer=(\S+) uid=(\d+) at=([-\d.]+),([-\d.]+) target=(\S+) uid=\d+ at=([-\d.]+),([-\d.]+)",
                     (run / "stdout.txt").read_text("utf-8")):
    n, fk, uid, sx, sz, tk, tx, tz = m.groups()
    lane[uid] = (int(n), fk, float(sx), float(sz), float(tx), float(tz))
ticks = {}
for line in (run / "smallflyer_pos3.txt").read_text("utf-8").splitlines():
    p = line.split()
    if p and p[0] == "P" and p[2] in lane:
        ticks.setdefault(p[2], []).append((int(p[1]), [c.split(":") for c in p[3:]]))
for uid, (n, fk, sx, sz, tx, tz) in sorted(lane.items(), key=lambda kv: kv[1][0]):
    d = math.hypot(tx - sx, tz - sz); ax, az = (tx - sx) / d, (tz - sz) / d
    rows = ticks.get(uid, [])
    t0 = next((ms for ms, cs in rows if any((float(c[0]) - tx) * ax + (float(c[1]) - tz) * az > -8.0 for c in cs)), None)
    if t0 is None:
        print(n, fk, "no contact"); continue
    for dt in (500, 1000):
        cs = next((cs for ms, cs in rows if ms >= t0 + dt), [])
        st = [int(c[3]) for c in cs]
        print(f"lane {n} {fk[:40]:40s} +{dt} ms: {sum(s == 30 for s in st)}/{len(st)} in state 30, states {sorted(set(st))}")
