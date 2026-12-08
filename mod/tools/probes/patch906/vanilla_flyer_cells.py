"""9.0.6 vanilla values of the battle_entities columns the pack overwrites, for the flyer rows it ships
(spot-checked against the 9.0.5 values the repo's docs recorded)."""
import json, statistics, sys
tools_dir, out = sys.argv[1:3]
sys.path.insert(0, tools_dir)
import rolepath
import build_air_dive_minimod as b
import air_dive_rules as R
rows, header, _ = b._installed_entities(b.GAME_DIR / "db.pack")
fly = [r for r in rows if R.is_flyer(r)]
cols = ["flying_charge_speed", "deceleration", "charge_distance_commence_run", "charge_distance_adopt_charge_pose",
        "charge_distance_pick_target", "jump_attack_chance", "mass", "locomotion_constants", "fly_speed", "run_speed"]
res = {"n_flyers": len(fly), "rows": {r["key"]: {c: r[c] for c in cols if c in r} for r in fly}}
for c in ("flying_charge_speed", "deceleration"):
    v = [float(r[c]) for r in fly]
    res[c] = {"median": statistics.median(v), "min": min(v), "max": max(v)}
json.dump(res, open(out, "w"), indent=1, default=str)
print({k: v for k, v in res.items() if k != "rows"})
for k in sorted(res["rows"]):
    if "furies" in k or "star_dragon" in k or "griffon" in k and "knight" in k:
        print(k, res["rows"][k])
