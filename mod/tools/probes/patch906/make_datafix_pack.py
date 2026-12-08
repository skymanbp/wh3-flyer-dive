"""Data-only fix of the LIVE pack for 9.0.6.0 (patch-906; prepared, not uploaded).

The live pack (main 864e0eb) with exactly the data files that 9.0.6.0 changed under it replaced by the same
builders' output against the installed 9.0.6.0 game (build_air_dive_minimod.db_entries / rename_entries /
usage_entries and air_dive_rules.breath_switch_lua): every other file -- scripts, cave site tables, animation
tables -- is copied byte for byte, so the engine half stays exactly as live (it refuses to install on 9.0.6.0
by its own checks).  Why not the normal build: build_air_dive_minimod.py refuses on 9.0.6.0 because the cave
sites no longer hold (CLAUDE.md: refuse rather than guess), and fixing the caves is not this step.

Self-check first: re-writing the live entries unchanged must reproduce the live pack byte for byte (else the
writer is not faithful and nothing is written).

usage: python -P make_datafix_pack.py <tools_dir> <live_pack> <out_pack> <report.json>
"""
import hashlib
import json
import sys

tools_dir, live_path, out_path, rep_path = sys.argv[1:5]
sys.path.insert(0, tools_dir)
import rolepath
import build_air_dive_minimod as b
import air_dive_rules
from packfile import PackFile, PACK_TYPE_MOD, write_pack_file, StoredCompressed

live = PackFile.open(live_path)
entries = []
for e in live.entries:
    raw = live.read_file(e, decompress=False)
    if getattr(e, "is_compressed", False):
        raw = StoredCompressed(raw)
    entries.append((e.path, raw))

# 1. the writer reproduces the live pack
probe_out = out_path + ".selfcheck"
write_pack_file(probe_out, entries, PACK_TYPE_MOD, timestamp=live.timestamp)
live_sha = hashlib.sha256(open(live_path, "rb").read()).hexdigest()
self_sha = hashlib.sha256(open(probe_out, "rb").read()).hexdigest()
report = {"live_sha256": live_sha, "selfcheck_sha256": self_sha, "selfcheck_identical": live_sha == self_sha}
if live_sha != self_sha:
    json.dump(report, open(rep_path, "w"), indent=1)
    raise SystemExit(f"REFUSING: re-writing the live entries gives {self_sha}, not {live_sha}")

# 2. the data the 9.0.6.0 game changes under us, from the repo's own builders
db = b.GAME_DIR / "db.pack"
new = {}
new.update(dict(b.db_entries(db)[0]))
impact, repoint, _ = b.impact_entries(db)
new.update(dict(impact))
new.update(dict(b.rename_entries(db, repoint)[0]))
usage, removed, _breath = b.usage_entries(db.parent)
new.update(dict(usage))
new[air_dive_rules.BREATH_SWITCH_LUA_PATH] = air_dive_rules.breath_switch_lua(removed)

paths = [p for p, _ in entries]
changed = []
out = []
for p, raw in entries:
    if p in new:
        data = bytes(raw)
        if data != new[p]:
            changed.append({"path": p, "old_bytes": len(data), "new_bytes": len(new[p]),
                            "old_sha": hashlib.sha256(data).hexdigest()[:16],
                            "new_sha": hashlib.sha256(new[p]).hexdigest()[:16]})
            out.append((p, new[p]))
            continue
    out.append((p, raw))
missing = sorted(set(new) - set(paths))
if missing:
    raise SystemExit(f"REFUSING: rebuilt files the live pack does not have: {missing}")
size = write_pack_file(out_path, out, PACK_TYPE_MOD, timestamp=live.timestamp)
report.update({"out": out_path, "out_bytes": size, "out_sha256": hashlib.sha256(open(out_path, "rb").read()).hexdigest(),
               "files": len(out), "changed": changed,
               "unchanged": len(out) - len(changed)})
json.dump(report, open(rep_path, "w"), indent=1)
print(json.dumps(report, indent=1))
