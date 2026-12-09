"""[PATCH-906 2026-12-08, report S12] The campaign check's judge (pipelines/campaign_check.py): a new campaign passes only
with the watcher's first tick, no memreader Plus dialog at any observation, the watcher's end line, both "allowed for
this campaign's battles" lines, memreader Plus's single-player decisions, and no off / ERROR line; each failure stands
alone. Also: the test pack holds exactly the frontend driver and the watcher, at the paths the game loads."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import rolepath  # noqa: E402,F401 -- because it puts the role directories on sys.path
import campaign_check as cc  # noqa: E402 -- same reason

STATUS = ["18:01:02 first_tick turn=1 faction=wh_main_emp_empire", "18:01:07 mrp_dialogs none",
          "18:02:32 mrp_dialogs_final none", "18:02:32 bench_done"]
LOG = "\n".join([
    "[flyer_takeoff] installed 7 caves (built for 6b12164d), buffer 0000000123456780",
    "flyer_takeoff single player: on=takeoff off=",
    "[flyer_takeoff] allowed for this campaign's battles",
    "flyer_dive single player: on=dive off=",
    "[flyer_dive] allowed for this campaign's battles"])


class Judge(unittest.TestCase):
    def test_a_clean_campaign_passes(self):
        checks, result = cc.judge(STATUS, LOG)
        self.assertEqual(result, "PASS", {k: v for k, v in checks.items() if not v[0]})

    def test_each_failure_stands_alone(self):
        cases = {
            "no first tick": (STATUS[1:], LOG),
            "the off notice shown": (STATUS[:1] + ["18:01:07 mrp_dialogs mrp_flyer_takeoff_message"] + STATUS[2:], LOG),
            "the off notice at the end": (STATUS[:2] + ["18:02:32 mrp_dialogs_final mrp_flyer_dive_message"] + STATUS[3:], LOG),
            "watcher not finished": (STATUS[:3], LOG),
            "take-off not allowed": (STATUS, LOG.replace("[flyer_takeoff] allowed for this campaign's battles", "")),
            "dive not allowed": (STATUS, LOG.replace("[flyer_dive] allowed for this campaign's battles", "")),
            "a feature off": (STATUS, LOG + "\nflyer_takeoff takeoff off: sites not ready"),
            "a flyer ERROR": (STATUS, LOG + "\n[flyer_dive] ERROR: module failed to load"),
            "no decisions": (STATUS, "\n".join(ln for ln in LOG.splitlines() if "single player" not in ln)),
            "empty records": ([], ""),
        }
        for name, (st, log) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(cc.judge(st, log)[1], "FAIL")

    def test_bench_pack_holds_the_two_scripts(self):
        paths = [p for p, _b in cc.bench_entries()]
        self.assertEqual(paths, ["script/_lib/mod/flyer_bench_frontend.lua", "script/campaign/mod/flyer_bench.lua"])
        self.assertTrue(cc.steps()[0].startswith("wait_ms"))


if __name__ == "__main__":
    unittest.main()
