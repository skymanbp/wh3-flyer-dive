"""Lane packs for patch-906 (never uploaded): copy a pack entry by entry, optionally replace files with files from
the lane's worktree, optionally add the test driver's movement recorder (build_air_dive_minimod.probe_entry).

usage: python -P make_lane_pack.py <tools_dir> <src_pack> <out_pack> [--recorder] [--replace <pack path>=<file>]...
"""
import hashlib
import sys

tools_dir, src, out, *rest = sys.argv[1:]
sys.path.insert(0, tools_dir)
import rolepath
import build_air_dive_minimod as b
from packfile import PackFile, PACK_TYPE_MOD, write_pack_file, StoredCompressed

recorder = "--recorder" in rest
repl = {}
for i, a in enumerate(rest):
    if a == "--replace":
        p, _, f = rest[i + 1].partition("=")
        repl[p] = open(f, "rb").read().replace(b"\r\n", b"\n")   # the builder ships scripts with LF
pf = PackFile.open(src)
entries, done = [], set()
for e in pf.entries:
    raw = pf.read_file(e, decompress=False)
    if e.is_compressed:
        raw = StoredCompressed(raw)
    if e.path in repl:
        raw = repl[e.path]
        done.add(e.path)
    entries.append((e.path, raw))
missing = set(repl) - done
if missing:
    raise SystemExit(f"REFUSING: {sorted(missing)} not in {src}")
if recorder:
    entries.append(b.probe_entry("with_dive"))
size = write_pack_file(out, entries, PACK_TYPE_MOD, timestamp=pf.timestamp)
print(out, size, hashlib.sha256(open(out, "rb").read()).hexdigest(), f"{len(entries)} files",
      "replaced:", sorted(done), "recorder:", recorder)
