"""Rows of the live SFO submod against its rebuild on 9.0.6.0 + the installed SFO (keyed by 'key')."""
import sys
tools_dir, live_path, new_path = sys.argv[1:4]
sys.path.insert(0, tools_dir)
import rolepath
import flyer_db
from packfile import PackFile
def files(p):
    pf = PackFile.open(p)
    return {e.path: pf.read_file(e) for e in pf.entries}
a, b = files(live_path), files(new_path)
print("paths equal", sorted(a) == sorted(b))
for p in sorted(set(a) | set(b)):
    t = p.split("\\")[1]
    if a.get(p) == b.get(p):
        print("same", p); continue
    ra = {r["key"]: r for r in flyer_db._decode_db_table_bytes(a[p], t, "live")} if p in a else {}
    rb = {r["key"]: r for r in flyer_db._decode_db_table_bytes(b[p], t, "new")} if p in b else {}
    print("==", p, len(ra), len(rb), "only live", sorted(set(ra) - set(rb))[:10], "only new", sorted(set(rb) - set(ra))[:10])
    for k in sorted(set(ra) & set(rb)):
        d = {f: (ra[k][f], rb[k][f]) for f in ra[k] if ra[k][f] != rb[k][f]}
        if d:
            print("  ", k, d)
