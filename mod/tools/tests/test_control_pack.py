"""[PATCH-906 2026-12-08] The D75 control pack (docs/research/2026-12-08-patch-906.md section L): everything but the
charge-through vanilla 9.0.6 now does itself.

These checks read the entry list the control build writes (``build_air_dive_minimod.control_pack_entries``):

* it ships the take-off scripts and site table (FLYPIN13), lib/cave_common.lua, the breath switch with its generated
  module and the installed game's usage-flag table, the flyer entity rows and the two locomotion rows;
* it ships no dive script, no dive site table, no animation table and no land_units / mounts / culture / animation
  registry row (so it cannot revert CA's land-unit rows);
* every shipped entity row is the installed row with only air_dive_rules.CONTROL_ENTITY_COLUMNS changed, and changes
  at least one of them;
* the take-off battle entry writes a NOW line with the END counts (D44 / D67 included), and the engage scenario
  orders breath and move-away per lane when the lane is in melee (the next slot's verdicts need both).
The installed game is a required input: without it the checks refuse rather than pass.
"""
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
MOD_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import rolepath  # noqa: E402,F401 -- because it puts the role dirs on sys.path
import air_dive_rules  # noqa: E402 -- because rolepath above puts lib/ on sys.path
import build_air_dive_minimod as mini  # noqa: E402 -- same reason (pipelines/)
import flyer_db  # noqa: E402 -- same reason

DB_PACK = mini.GAME_DIR / "db.pack"
# [PATCH-906 2026-12-08, D77] the control pack's own fragment name (it loses to the full mod's, D57)
ENT_PATH = f"db\\{mini.ENTITY_TABLE}\\{mini.CONTROL_FRAGMENT}"
USAGE_PATH = f"db\\{air_dive_rules.USAGE_FLAGS_TABLE}\\{air_dive_rules.USAGE_FLAGS_FRAGMENT}"


class ControlPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DB_PACK.is_file():
            raise RuntimeError(f"required installed db.pack missing: {DB_PACK}")
        cls.entries, cls.info = mini.control_pack_entries(DB_PACK)
        cls.paths = [p for p, _d in cls.entries]
        cls.data = dict(cls.entries)
        rows, _h, _r = mini._installed_entities(DB_PACK)
        cls.installed = {r["key"]: r for r in rows}

    def test_ships_the_kept_features(self):
        for p in list(mini.TAKEOFF_SCRIPTS) + list(mini.BREATH_SWITCH_SCRIPTS) + [
                air_dive_rules.BREATH_SWITCH_LUA_PATH, USAGE_PATH, ENT_PATH,
                f"db\\{mini.LOCOMOTION_TABLE}\\{mini.CONTROL_FRAGMENT}"]:
            with self.subTest(path=p):
                self.assertEqual(self.paths.count(p), 1)
        site = self.data[air_dive_rules.TAKEOFF_SITE_LUA_PATH].decode("utf-8")
        self.assertIn("magic = 'FLYPIN13'", site)

    def test_ships_nothing_of_the_charge(self):
        for p in mini.DIVE_SCRIPTS:
            with self.subTest(path=p):
                self.assertNotIn(p, self.paths)
        banned = ("animations\\", "animations/", "db\\land_units_tables\\", "db\\mounts_tables\\",
                  "db\\culture_to_battle_animation_tables_tables\\", "db\\battle_animations_table_tables\\")
        self.assertEqual([p for p in self.paths if p.startswith(banned)], [])

    def test_entity_rows_change_only_control_columns(self):
        rows = flyer_db._decode_db_table_bytes(self.data[ENT_PATH], mini.ENTITY_TABLE, ENT_PATH)
        self.assertTrue(rows)
        self.assertEqual(len(rows), self.info["n_ent"])
        for row in rows:
            inst = self.installed[row["key"]]
            changed = {k for k in row if row[k] != inst[k]}
            with self.subTest(key=row["key"]):
                self.assertTrue(changed)
                self.assertLessEqual(changed, set(air_dive_rules.CONTROL_ENTITY_COLUMNS))

    def test_usage_table_is_the_installed_games(self):
        writer_usage, _removed, _b = mini.usage_entries(DB_PACK.parent)
        self.assertEqual(self.data[USAGE_PATH], dict(writer_usage)[USAGE_PATH])


class BesideTheFullMod(unittest.TestCase):
    """[PATCH-906 2026-12-08, D77] The full mod contains the control mod. With both enabled the full mod acts and the
    control mod does nothing, without errors: its pack and fragment names sort after the full mod's (D57: the name
    that sorts first wins a row and a path); every path it shares with the full pack is the same bytes (the scripts,
    the site table, the breath switch, the usage-flag data__); its db fragments are its own; its one extra feature
    (the bobbing fix) stands down when the full mod's dive site table loads (test_land_commit)."""

    @classmethod
    def setUpClass(cls):
        if not DB_PACK.is_file():
            raise RuntimeError(f"required installed db.pack missing: {DB_PACK}")
        cls.control = dict(mini.control_pack_entries(DB_PACK, with_land=True)[0])
        usage, removed, _b = mini.usage_entries(DB_PACK.parent)
        cls.full_shared = dict(mini.takeoff_entries() + mini.breath_switch_entries(removed) + usage
                               + mini.dive_rule_entries())

    def test_names_sort_after_the_full_mod(self):
        for ours, full in ((mini.CONTROL_PACK_NAME, mini.MAIN_PACK_NAME), (mini.CONTROL_FRAGMENT, mini.FRAGMENT)):
            with self.subTest(name=ours):
                self.assertGreater(ours, full)
                self.assertGreater(ours.lower(), full.lower())

    def test_shared_paths_are_the_same_bytes(self):
        shared = sorted(set(self.control) & set(self.full_shared))
        self.assertIn(air_dive_rules.TAKEOFF_SITE_LUA_PATH, shared)
        self.assertIn(USAGE_PATH, shared)
        for p in shared:
            with self.subTest(path=p):
                self.assertEqual(self.control[p], self.full_shared[p])

    def test_own_db_fragments_and_no_dive_file(self):
        db = [p for p in self.control if p.startswith("db\\")]
        self.assertTrue(db)
        for p in db:
            with self.subTest(path=p):
                self.assertTrue(p.endswith("\\" + mini.CONTROL_FRAGMENT) or p == USAGE_PATH, p)
                self.assertFalse(p.endswith("\\" + mini.FRAGMENT), p)
        self.assertNotIn("script/campaign/flyer_dive/data/dive_site.lua", self.control)

    def test_rows_are_safe_beside_the_full_mod(self):
        """[report §S3] control columns equal in both packs, locomotion rows byte-identical; the build refuses
        otherwise (reverse: a full pack that leaves deceleration as CA's, and a changed locomotion byte)."""
        ctl = [(p, b) for p, b in self.control.items()
               if p.endswith("\\" + mini.CONTROL_FRAGMENT) and p.split("\\")[1] in (mini.ENTITY_TABLE,
                                                                                    mini.LOCOMOTION_TABLE)]
        full = mini.db_entries(DB_PACK)[0]
        self.assertEqual(mini.check_beside_full(ctl, full), 137)
        with self.assertRaises(SystemExit):
            mini.check_beside_full(ctl, mini.db_entries(DB_PACK, keep=("deceleration",))[0])
        loco = [(p, (b[:-1] + bytes([b[-1] ^ 1])) if mini.LOCOMOTION_TABLE in p else b) for p, b in full]
        with self.assertRaises(SystemExit):
            mini.check_beside_full(ctl, loco)

    def test_the_build_refuses_a_name_that_would_win(self):
        src = (TOOLS_DIR / "pipelines" / "build_air_dive_minimod.py").read_text("utf-8")
        self.assertIn("must sort after {_full} (the full mod wins, D57)", src)
        self.assertIn('CONTROL_PACK_NAME = "flyer_unit_control.pack"', src)


class NextSlotRecords(unittest.TestCase):
    """[PATCH-906 2026-12-08] what the next in-game slot needs to give verdicts (research section L)."""

    def test_takeoff_now_line_carries_the_end_counts(self):
        text = (MOD_DIR / "script/battle/mod/flyer_takeoff.lua").read_text(encoding="utf-8")
        self.assertIn('record("NOW " .. line)', text)
        self.assertIn('record("END " .. counts(c))', text)
        self.assertIn("bm:repeat_callback", text)
        for field in ("answers hold %d / free %d", "(D44) %d", "(D67) %d"):
            self.assertEqual(text.count(field), 1, field)

    def test_engage_orders_wait_for_melee(self):
        text = (TOOLS_DIR / "pipelines/air_dive_autotest.lua").read_text(encoding="utf-8")
        start = text.index("local function run_engage")
        body = text[start:text.index("\nend\n", start)]
        # [PATCH-906 2026-12-08, report §O1] the wait is for measured contact (contact_gate), bounded at 20 s, and
        # a lane without contact has its order withheld instead of given anyway (gate cases: test_air_dive_autotest)
        self.assertIn("cfg.order_wait_ms = 20000", text)
        self.assertIn('due(now, i, lane, "breath", cfg.breath_ms, order_breath)', body)
        self.assertIn('due(now, i, lane, "away", cfg.away_ms, order_away)', body)
        self.assertIn("contact_gate(h, now, at, cfg.order_wait_ms, cfg.contact_need, cfg.contact_window)", body)
        self.assertNotIn("if in_melee or now >= at + cfg.order_wait_ms then", body)   # the old order-anyway rule
        self.assertNotIn("end, cfg.breath_ms)", body)       # no fixed-time breath order left
        self.assertNotIn("end, cfg.away_ms)", body)         # no fixed-time away order left


if __name__ == "__main__":
    unittest.main()
