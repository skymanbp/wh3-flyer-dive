"""patch-906: one summary per run folder (read-only): verdict, mod log BATTLE/NOW/END lines, depth per lane
(model_depth.py), state at +0.5 s, order flags while charging, the targets' braced share at contact, engage lanes.
usage: python -P slot_report.py <runs dir> <tools probes dir> <run> ...
"""
import json
import re
import subprocess
import sys
from pathlib import Path

runs, probes, names = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
here = Path(__file__).resolve().parent
for name in names:
    r = runs / name
    print(f"==================== {name}")
    if not (r / "run.json").is_file():
        print("  no run.json (not run / refused)")
        continue
    v = json.loads((r / "verdict.json").read_text("utf-8")) if (r / "verdict.json").is_file() else {}
    print("  verdict", v.get("verdict"), v.get("reasons", [])[:4])
    for log in ("flyer_takeoff.txt", "flyer_dive.txt", "flyer_land.txt", "flyer_breath.txt"):
        f = r / log
        if f.is_file():
            lines = [l for l in f.read_text("utf-8", "replace").splitlines() if l.strip()]
            for l in lines[:1] + lines[-1:]:
                print(f"  {log}: {l[:300]}")
    if (r / "smallflyer_pos3.txt").is_file():
        for tool in (probes / "model_depth.py", here / "state_after_contact.py"):
            args = [sys.executable, str(tool)] + ([str(r / "smallflyer_pos3.txt"), str(r)]
                                                  if tool.name == "model_depth.py" else [str(r)])
            out = subprocess.run(args, capture_output=True, text=True).stdout
            print("  " + out.strip().replace("\n", "\n  "))
    if (r / "flyer_flags906.txt").is_file():
        seen = {}
        for l in (r / "flyer_flags906.txt").read_text("utf-8").splitlines():
            p = l.split()
            if p and p[0] == "F":
                fl, layer, st = (int(x) for x in p[4].split(":"))
                if layer >= 1 and st == 30:
                    seen.setdefault(p[2], set()).add(fl)
        print("  order flags while charging in the air:", {k: sorted(v) for k, v in sorted(seen.items())})
    if (r / "flyer_brace906.txt").is_file():
        last = {}
        rows = []
        for l in (r / "flyer_brace906.txt").read_text("utf-8").splitlines():
            p = l.split()
            if p and p[0] == "UNIT":
                last[p[1]] = p[3]
            if p and p[0] == "B":
                rows.append((int(p[1]), p[2], int(p[3]), int(p[4]), int(p[5]), float(p[6])))
        for uid, key in sorted(last.items()):
            mine = [x for x in rows if x[1] == uid]
            near = [x for x in mine if 25000 <= x[0] <= 40000]
            print(f"  braced {uid} {key}: max braced {max((x[4] for x in mine), default=0)}/"
                  f"{max((x[3] for x in mine), default=0)} listed; 25-40 s: "
                  + " ".join(f"{x[0] / 1000:.1f}s:{x[4]}/{x[3]} f={x[5]:.2f}" for x in near[:12]))
    for lane in v.get("lanes", []):
        if "breath_key" in lane or "takeoff_s" in lane:
            print("  lane", lane.get("lane"), lane.get("flyer", "")[:32], "melee@breath", lane.get("melee_at_breath"),
                  "can", lane.get("can_breath_at_order"), "melee@away", lane.get("melee_at_away"),
                  "takeoff_s", lane.get("takeoff_s"), "out_of_melee_s", lane.get("out_of_melee_s"))
