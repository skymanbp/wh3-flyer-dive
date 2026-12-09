"""[PATCH-906 2026-12-08, report S12] The campaign check's judge (pipelines/campaign_check.py): one launch passes only
with the campaign half's first tick, no memreader Plus dialog at any observation, watch_done, both "allowed for this
campaign's battles" lines, memreader Plus's single-player decisions, no off / ERROR line, AND the battle from the
campaign: the fight click, battle_loaded from_campaign=true, the phase Deployed, no memreader dialog in the battle,
battle_done, the "BATTLE mp=false campaign=true on" line in flyer_takeoff.txt and flyer_dive.txt and no off / FAIL /
ERROR line in any flyer record; each failure stands alone. Also: the test pack holds exactly the frontend driver and the
two halves at the paths the game loads, both halves compile, and the scene's keys are in the game's data."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import rolepath  # noqa: E402,F401 -- because it puts the role directories on sys.path
import campaign_check as cc  # noqa: E402 -- same reason

STATUS = ["18:01:02 first_tick turn=1 faction=wh_main_emp_empire", "18:01:02 advice_off ok=true",
          "18:01:07 mrp_dialogs none", "18:02:32 mrp_dialogs_final none", "18:02:32 watch_done",
          "18:02:33 scene ours cqi=40 units=3 x=1 y=2", "18:02:33 scene enemy cqi=41 x=2 y=2",
          "18:02:38 scene attack_order 1", "18:02:39 scene pending_battle", "18:02:40 scene click button_attack",
          "18:03:30 battle_loaded from_campaign=true mp=false", "18:03:30 battle phase Deployment",
          "18:03:30 battle_mrp_dialogs none", "18:03:40 battle click start", "18:03:42 battle phase Deployed",
          "18:04:42 battle_mrp_dialogs_final none", "18:04:42 battle_done"]
LOG = "\n".join([
    "[flyer_dive] off: waiting for this campaign's agreement",       # the real starting lines (campaign906_all 5/8)
    "[flyer_takeoff] off: waiting for this campaign's agreement",
    "[flyer_takeoff] installed 7 caves (built for 6b12164d), buffer 0000000123456780",
    "flyer_takeoff single player: on=takeoff off=",
    "[flyer_takeoff] allowed for this campaign's battles",
    "flyer_dive single player: on=dive off=",
    "[flyer_dive] allowed for this campaign's battles"])
FLYER = {"flyer_takeoff.txt": "2026-12-08 18:03:30 BATTLE mp=false campaign=true on (single player), windows 1/2/3/4/5 ticks",
         "flyer_dive.txt": "2026-12-08 18:03:30 BATTLE mp=false campaign=true on (single player), caves format 3 built for x",
         "flyer_land.txt": "2026-12-08 18:03:30 BATTLE mp=false campaign=true on (single player)",
         "flyer_breath.txt": ""}


def drop(lines, needle):
    return [ln for ln in lines if needle not in ln]


class Judge(unittest.TestCase):
    def test_a_clean_run_passes(self):
        checks, result = cc.judge(STATUS, LOG, FLYER)
        self.assertEqual(result, "PASS", {k: v for k, v in checks.items() if not v[0]})

    def test_each_failure_stands_alone(self):
        cases = {
            "no first tick": (drop(STATUS, "first_tick"), LOG, FLYER),
            "the off notice shown": (STATUS[:3] + ["18:01:12 mrp_dialogs mrp_flyer_takeoff_message"] + STATUS[3:], LOG, FLYER),
            "the off notice at the end": ([ln.replace("mrp_dialogs_final none", "mrp_dialogs_final mrp_flyer_dive_message")
                                           for ln in STATUS], LOG, FLYER),
            "watch not finished": (drop(STATUS, "watch_done"), LOG, FLYER),
            "no fight click": (drop(STATUS, "click button_attack"), LOG, FLYER),
            "battle not from the campaign": ([ln.replace("from_campaign=true", "from_campaign=false") for ln in STATUS], LOG, FLYER),
            "battle never deployed": (drop(STATUS, "phase Deployed"), LOG, FLYER),
            "dialog in the battle": (STATUS[:13] + ["18:03:35 battle_mrp_dialogs mrp_flyer_dive_message"] + STATUS[13:], LOG, FLYER),
            "dialog in the battle at the end": ([ln.replace("battle_mrp_dialogs_final none", "battle_mrp_dialogs_final mrp_x")
                                                 for ln in STATUS], LOG, FLYER),
            "battle not done (crash)": (drop(STATUS, "battle_done"), LOG, FLYER),
            "take-off not allowed": (STATUS, LOG.replace("[flyer_takeoff] allowed for this campaign's battles", ""), FLYER),
            "dive not allowed": (STATUS, LOG.replace("[flyer_dive] allowed for this campaign's battles", ""), FLYER),
            "a feature off": (STATUS, LOG + "\nflyer_takeoff takeoff off: sites not ready", FLYER),
            "waiting, never allowed": (STATUS, LOG.replace("[flyer_takeoff] allowed for this campaign's battles",
                                                           "[flyer_dive] allowed for this campaign's battles"), FLYER),
            "waiting after allowed": (STATUS, LOG + "\n[flyer_dive] off: waiting for this campaign's agreement", FLYER),
            "another off wording": (STATUS, LOG + "\n[flyer_dive] off: the campaign's agreement did not allow it", FLYER),
            "a flyer ERROR": (STATUS, LOG + "\n[flyer_dive] ERROR: module failed to load", FLYER),
            "no decisions": (STATUS, "\n".join(ln for ln in LOG.splitlines() if "single player" not in ln), FLYER),
            "take-off off in battle": (STATUS, LOG, dict(FLYER, **{"flyer_takeoff.txt": FLYER["flyer_takeoff.txt"].replace(
                "on (single player)", "off (no sites)")})),
            "dive record missing": (STATUS, LOG, dict(FLYER, **{"flyer_dive.txt": ""})),
            "a FAIL in a record": (STATUS, LOG, dict(FLYER, **{"flyer_breath.txt": "2026-12-08 18:03:30 FAIL module did not load"})),
            "empty records": ([], "", {}),
        }
        for name, (st, log, flyer) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(cc.judge(st, log, flyer)[1], "FAIL")

    def test_the_campaign_log_copy_is_required(self):
        """[campaign906_ctl] the game rewrites lua_mod_log.txt when the battle loads; the driver copies it at
        watch_done and judges campaign part + final part. With the copy the run passes; with only the battle's
        rewritten log (the copy missing) the allowed and decision checks fail."""
        battle_only = "Loading mod file [script\\battle\\mod\\flyer_takeoff.lua]"
        self.assertEqual(cc.judge(STATUS, LOG + "\n" + battle_only, FLYER)[1], "PASS")
        checks, result = cc.judge(STATUS, "" + "\n" + battle_only, FLYER)
        self.assertEqual(result, "FAIL")
        self.assertFalse(checks["log: [flyer_takeoff] allowed for this campaign's battles"][0])
        self.assertFalse(checks["memreader Plus decisions (single player) present"][0])
        self.assertEqual(cc.CAMPAIGN_LOG, "lua_mod_log_campaign.txt")
        src = (TOOLS / "pipelines" / "campaign_check.py").read_text(encoding="utf-8")
        self.assertIn('text(CAMPAIGN_LOG) + "\\n" + text("lua_mod_log.txt")', src)   # the judge reads both parts
        self.assertIn('endswith(" watch_done")', src)                                 # the copy is taken at watch_done

    def test_the_control_pack_is_judged_without_the_dive(self):
        """The control pack has no dive but has the bobbing fix: it passes only with dive=False, and only with
        take-off's and land's allowed and BATTLE lines."""
        log = "\n".join([ln for ln in LOG.splitlines() if "dive" not in ln]
                        + ["[flyer_land] off: waiting for this campaign's agreement",
                           "[flyer_land] allowed for this campaign's battles"])
        flyer = dict(FLYER, **{"flyer_dive.txt": ""})
        self.assertEqual(cc.judge(STATUS, log, flyer)[1], "FAIL")
        checks, result = cc.judge(STATUS, log, flyer, dive=False)
        self.assertEqual(result, "PASS", {k: v for k, v in checks.items() if not v[0]})
        for name, (lg, fl) in {
                "no take-off BATTLE line": (log, dict(flyer, **{"flyer_takeoff.txt": ""})),
                "no land BATTLE line": (log, dict(flyer, **{"flyer_land.txt": ""})),
                "land not allowed": (log.replace("[flyer_land] allowed for this campaign's battles", ""), flyer)}.items():
            with self.subTest(case=name):
                self.assertEqual(cc.judge(STATUS, lg, fl, dive=False)[1], "FAIL")


class BenchPack(unittest.TestCase):
    def test_bench_pack_holds_the_three_scripts(self):
        paths = [p for p, _b in cc.bench_entries()]
        self.assertEqual(paths, ["script/_lib/mod/flyer_bench_frontend.lua", "script/campaign/mod/flyer_bench.lua",
                                 "script/battle/mod/flyer_bench_battle.lua"])
        self.assertTrue(cc.steps()[0].startswith("wait_ms"))

    def test_both_halves_compile(self):
        luac = next((p for p in ("luajit", "luac5.1", "luac") if subprocess.run(
            ["where", p], capture_output=True).returncode == 0), None)
        if luac is None:
            self.fail("no Lua compiler (luajit / luac5.1 / luac) on PATH: the halves cannot be compiled")
        for src, _inside in cc.BENCH_FILES:
            args = [luac, "-bl", str(TOOLS / src)] if luac == "luajit" else [luac, "-p", str(TOOLS / src)]
            done = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, f"{src}: {done.stderr}")

    def test_the_scene_uses_keys_the_game_has(self):
        text = (TOOLS / "pipelines" / "campaign_check_bench.lua").read_text(encoding="utf-8")
        scene = dict(re.findall(r'^\s+(\w+) = "([^"]+)",$', text, re.M))
        db = cc.GAME_ROOT / "assembly_kit" / "raw_data" / "db"
        factions = set(re.findall(r"<key>([^<]+)</key>", (db / "factions.xml").read_text("utf-8", errors="replace")))
        units = set(re.findall(r"<unit>([^<]+)</unit>", (db / "main_units.xml").read_text("utf-8", errors="replace")))
        self.assertIn(scene["player"], factions)
        self.assertIn(scene["enemy"], factions)
        for unit in scene["ours"].split(",") + scene["enemy_units"].split(","):
            self.assertIn(unit, units)


if __name__ == "__main__":
    unittest.main()
