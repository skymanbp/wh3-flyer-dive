"""Probe 2 (patch-906): did 9.0.6.0 change any vanilla data the LIVE pack copies, clones or overrides?

The pack's data half is derived from the installed game by fixed rules (air_dive_rules, air_dive.py,
anim_table_rename); the rules have not changed since the live build (commit 864e0eb, 9.0.5).  So re-deriving
every data file against the 9.0.6 game with the repo's own builders and diffing the result against the live
pack's bytes shows exactly where CA's 9.0.6 data reaches our copy.  Read-only (no pack written).

usage: python -P data_check.py <tools_dir> <live_pack> <out.json> [db|anim|all]
"""
import hashlib
import json
import sys
import traceback

tools_dir, live_path, out_path = sys.argv[1:4]
what = sys.argv[4] if len(sys.argv) > 4 else "all"
sys.path.insert(0, tools_dir)
import rolepath
import build_air_dive_minimod as b
import flyer_db
from packfile import PackFile

live = PackFile.open(live_path)
live_files = {e.path: live.read_file(e) for e in live.entries}
db_pack = b.GAME_DIR / "db.pack"
report = {"live": live_path, "db_pack": str(db_pack), "db": {}, "anim": {}, "rolepath": rolepath.__file__}


def table_of(path):
    return path.split("\\")[1]


def rows_of(data, table, src):
    return flyer_db._decode_db_table_bytes(data, table, src)


def keyed(rows):
    out = {}
    fields = list(rows[0].keys()) if rows else []
    k1 = [r[fields[0]] for r in rows]
    two = len(set(k1)) != len(k1)
    for r in rows:
        k = (r[fields[0]], r[fields[1]]) if two else r[fields[0]]
        out[repr(k)] = r
    return out


def diff_rows(a_rows, b_rows):
    a, bb = keyed(a_rows), keyed(b_rows)
    res = {"only_live": sorted(set(a) - set(bb))[:40], "only_rebuilt": sorted(set(bb) - set(a))[:40], "changed": []}
    for k in sorted(set(a) & set(bb)):
        cells = {f: (a[k][f], bb[k][f]) for f in a[k] if a[k][f] != bb[k].get(f)}
        if cells:
            res["changed"].append({"key": k, "cells": {f: [repr(x), repr(y)] for f, (x, y) in cells.items()}})
    res["n_live"], res["n_rebuilt"], res["n_changed"] = len(a), len(bb), len(res["changed"])
    return res


if what in ("db", "all"):
    for path in sorted(p for p in live_files if p.startswith("db\\")):
        t = table_of(path)
        rec = {"path": path}
        try:
            rec["live_version"] = flyer_db.DBTableReader.parse_binary_header(live_files[path])["version"]
            rec["schema_version"] = flyer_db.SCHEMAS[t]["version"]
            inst = flyer_db.installed_bytes(db_pack, t, "patch906")
            rec["installed_version"] = flyer_db.DBTableReader.parse_binary_header(inst)["version"]
            rec["installed_bytes"] = len(inst)
            rec["installed_sha"] = hashlib.sha256(inst).hexdigest()[:16]
        except BaseException as exc:  # the repo's readers refuse by SystemExit, so catch that too
            rec["error"] = f"{type(exc).__name__}: {exc}"
        report["db"][path] = rec

    builds = {}
    steps = [("db_entries", lambda: b.db_entries(db_pack)[0]),
             ("impact_entries", lambda: b.impact_entries(db_pack)[0]),
             ("rename_entries", lambda: b.rename_entries(db_pack, b.impact_entries(db_pack)[1])[0]),
             ("usage_entries", lambda: b.usage_entries(db_pack.parent)[0])]
    for name, fn in steps:
        try:
            for p, data in fn():
                builds[p] = (name, data)
        except BaseException as exc:
            report["db"].setdefault("_errors", {})[name] = f"{type(exc).__name__}: {exc}\n" + traceback.format_exc()[-1500:]
    for p, (name, data) in sorted(builds.items()):
        rec = report["db"].setdefault(p, {"path": p})
        rec["built_by"] = name
        old = live_files.get(p)
        rec["identical_to_live"] = old == data
        rec["live_bytes"], rec["rebuilt_bytes"] = (len(old) if old else None), len(data)
        if old is not None and old != data:
            try:
                t = table_of(p)
                rec["row_diff"] = diff_rows(rows_of(old, t, "live:" + p), rows_of(data, t, "rebuilt:" + p))
            except BaseException as exc:
                rec["row_diff_error"] = f"{type(exc).__name__}: {exc}"
    report["db"]["_not_rebuilt"] = sorted(p for p in live_files if p.startswith("db\\") and p not in builds)

if what in ("anim", "all"):
    import air_dive
    import anim_table_bin
    from pathlib import Path
    asset_dir = Path(tools_dir).parent / "assets" / "air_dive"
    committed = json.loads((asset_dir / "air_dive_manifest.json").read_text("utf-8"))
    live_vs_assets = []
    for rec in committed["files"]:
        lp = live_files.get(rec["pack_path"])
        live_vs_assets.append((rec["pack_path"], lp is not None and hashlib.sha256(lp).hexdigest() == rec["sha256"]))
    report["anim"]["live_equals_committed_assets"] = all(ok for _, ok in live_vs_assets)
    report["anim"]["live_not_matching"] = [p for p, ok in live_vs_assets if not ok]
    try:
        files, manifest = air_dive.derive()
        mk = {}
        for k in sorted(set(committed) | set(manifest)):
            if committed.get(k) != manifest.get(k):
                mk[k] = {"committed": committed.get(k), "rebuilt": manifest.get(k)} if k != "files" else "differs"
        report["anim"]["manifest_keys_differing"] = sorted(mk)
        report["anim"]["manifest_diff"] = {k: v for k, v in mk.items() if k != "files"}
        old = {r["staged"]: r for r in committed["files"]}
        new = {r["staged"]: r for r in manifest["files"]}
        report["anim"]["files_only_committed"] = sorted(set(old) - set(new))
        report["anim"]["files_only_rebuilt"] = sorted(set(new) - set(old))
        changed = []
        for s in sorted(set(old) & set(new)):
            if old[s]["sha256"] != new[s]["sha256"]:
                item = {"staged": s}
                if s.endswith(".bin"):
                    try:
                        a = anim_table_bin.parse((asset_dir / s).read_bytes())
                        c = anim_table_bin.parse(files[s])
                        sa = {e["slot"]: e for e in a["entries"]}
                        sc = {e["slot"]: e for e in c["entries"]}
                        item["slots_only_committed"] = sorted(set(sa) - set(sc))
                        item["slots_only_rebuilt"] = sorted(set(sc) - set(sa))
                        item["slots_changed"] = sorted(k for k in set(sa) & set(sc) if sa[k] != sc[k])
                        item["header_changed"] = {k: [repr(a[k]), repr(c[k])] for k in a
                                                  if k != "entries" and a[k] != c.get(k)}
                    except BaseException as exc:
                        item["parse_error"] = str(exc)
                changed.append(item)
        report["anim"]["files_changed"] = changed
        report["anim"]["n_files_rebuilt"] = len(new)
    except BaseException as exc:
        report["anim"]["derive_error"] = f"{type(exc).__name__}: {exc}\n" + traceback.format_exc()[-2000:]

json.dump(report, open(out_path, "w"), indent=1, default=str)
summary = {"db": {k: ({kk: vv for kk, vv in v.items() if kk != "row_diff"} if isinstance(v, dict) else v)
                  for k, v in report["db"].items()},
           "anim": {k: v for k, v in report["anim"].items() if k not in ("files_changed", "manifest_diff")},
           "anim_changed_n": len(report["anim"].get("files_changed", []))}
print(json.dumps(summary, indent=1, default=str)[:12000])
