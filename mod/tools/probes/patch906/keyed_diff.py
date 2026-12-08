"""Re-diff the differing db fragments of data_check by their real key field (land_units / mounts: 'key')."""
import json, sys
tools_dir, live_path = sys.argv[1:3]
sys.path.insert(0, tools_dir)
import rolepath
import build_air_dive_minimod as b
import flyer_db
from packfile import PackFile
live = PackFile.open(live_path)
lf = {e.path: live.read_file(e) for e in live.entries}
db = b.GAME_DIR / "db.pack"
built = dict(b.rename_entries(db, b.impact_entries(db)[1])[0])
for t in ("land_units_tables", "mounts_tables"):
    p = "\\".join(("db", t, "flyer_dive_takeoff"))
    print("fields:", list(flyer_db.SCHEMAS[t]["fields"])[:6])
    a = {r["key"]: r for r in flyer_db._decode_db_table_bytes(lf[p], t, "live")}
    c = {r["key"]: r for r in flyer_db._decode_db_table_bytes(built[p], t, "rebuilt")}
    print("==", t, len(a), len(c), "keys equal", set(a) == set(c))
    for k in sorted(a):
        d = {f: (a[k][f], c[k][f]) for f in a[k] if a[k][f] != c[k][f]}
        if d:
            print("  ", k, d)
