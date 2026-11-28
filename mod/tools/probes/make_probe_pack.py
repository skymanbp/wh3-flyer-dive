"""A pack that holds one battle probe and nothing else: <lua> -> script/battle/mod/<lua name> in <out pack>.

For runs where the pack under test must stay byte-identical (the published pack): the probe rides in its own pack,
listed after it (flyer_run.py --deploy <out>=<name> ... -- --pack-after <name>). add_probe.py instead copies a pack
and adds the probe to the copy.

usage: python -P tools/probes/make_probe_pack.py <probe.lua> <out.pack>     (from mod/)
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
from packfile import PACK_TYPE_MOD, write_pack_file  # noqa: E402 -- because the line above puts tools/ on sys.path

LUA, DST = (Path(a) for a in sys.argv[1:3])
if not LUA.is_file():
    raise SystemExit(f"[make_probe_pack] REFUSING: {LUA} does not exist")
DST.parent.mkdir(parents=True, exist_ok=True)
entries = [("script/battle/mod/" + LUA.name, LUA.read_bytes().replace(b"\r\n", b"\n"))]
print(DST, write_pack_file(str(DST), entries, PACK_TYPE_MOD), "bytes,", len(entries), "entry")
