"""Headers (guid, version, count) of the live fragments against the 9.0.6 rebuild; first differing byte."""
import sys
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
built.update(dict(b.db_entries(db)[0]))
for p, data in sorted(built.items()):
    h1 = flyer_db.DBTableReader.parse_binary_header(lf[p])
    h2 = flyer_db.DBTableReader.parse_binary_header(data)
    first = next((i for i, (x, y) in enumerate(zip(lf[p], data)) if x != y), None)
    print(p, "guid live", h1.get("guid"), "rebuilt", h2.get("guid"), "first diff byte", first, "data_start", h1["data_start"])
