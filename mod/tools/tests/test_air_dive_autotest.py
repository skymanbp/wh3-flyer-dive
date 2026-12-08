"""air_dive_autotest: the battle xml and the verdict, offline. [AIR-DIVE-AUTOTEST 2026-11-10]

The live run needs the game; what can be checked without it is that the
battle definition names every lane, and that the judge never turns an empty
or partial record into a PASS (CLAUDE.md 判决不得退化).
/ 离线部分：战斗定义每条跑道齐全；空记录、缺一条跑道一律判失败。
"""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import rolepath  # noqa: F401 -- because it puts the role directories on sys.path

import air_dive_autotest as adt


def _sample(t_ms, uid, x, z, y, spd, flying, melee, near, near_d, nx, nz):
    return (f"S {t_ms} {uid} {x:.2f} {y:.2f} {z:.2f} {spd:.2f} 0.0 "
            f"{flying} 1 1 {melee} 1 {near} {near_d:.2f} {nx:.2f} {nz:.2f} 0.0")


def _probe(lanes):
    """A recorder log: each flyer descends, touches down 10 m short, stops."""
    out = ["BATTLE 2026-11-10 00:00:00 variant=test tick_ms=100 gate_m=80"]
    for f_uid, t_uid, key in lanes:
        out.append(f"UNIT {f_uid} 1 {key} fly=1 men=1 class=x")
        out.append(f"UNIT {t_uid} 2 {adt.TARGET} fly=0 men=120 class=x")
    for f_uid, t_uid, _ in lanes:
        z = -60.0
        for k in range(40):
            flying = 1 if k < 25 else 0
            spd = 20.0 if k < 25 else 0.0
            if k < 25:
                z += 2.0
            out.append(_sample(1000 + k * 100, f_uid, 0.0, z, 5.0 if flying else 0.0,
                               spd, flying, 0 if k < 26 else 1, t_uid, abs(z), 0.0, 0.0))
    return "\n".join(out) + "\n"


def _hp(lanes, loss_at_touchdown=0.05, flyer_loss=0.02, flyer=True):
    """[AIR-DIVE-W14] the driver's hp file: each target loses
    loss_at_touchdown right after the touchdown at 3.5 s (_probe: k=25).
    [PATCH-906 §R] with ``flyer`` the FH lines too: the flyer loses ``flyer_loss`` from 4.0 s."""
    out = []
    for i in range(1, len(lanes) + 1):
        for k in range(0, 120):
            t_ms = 1000 + k * 100
            hp = 1.0 if t_ms <= 3500 else 1.0 - loss_at_touchdown
            out.append(f"H {t_ms} {i} {hp:.5f} {120 if hp == 1.0 else 114}")
            if flyer:
                fhp = 1.0 if t_ms < 4000 else 1.0 - flyer_loss
                out.append(f"FH {t_ms} {i} {fhp:.5f} 1 {300.0 * i:.2f} {-60.0 + k:.2f} "     # lanes 300 m apart
                           f"{'true' if k < 25 else 'false'} false")
    return "\n".join(out) + "\n"


def _status(lanes, done=True):
    st = ["real1 harness_loaded dist=250", "10 phase Deployed"]
    for i, (f_uid, t_uid, key) in enumerate(lanes, 1):
        st.append(f"20 lane {i} flyer={key} uid={f_uid} at=0,0 "
                  f"target={adt.TARGET} uid={t_uid} at=0,0")
        st.append(f"30 charge {i} ordered uid={f_uid} dist=250.0")
    if done:
        st.append("90 DONE")
    return st


LANES = [("101", "201", adt.FLYERS[0]), ("102", "202", adt.FLYERS[1]),
         ("103", "203", adt.FLYERS[2])]
N = len(LANES)


class BattleXml(unittest.TestCase):
    def test_every_lane_has_a_flyer_and_a_target(self):
        text = adt.battle_xml().decode("utf-16")
        for i, key in enumerate(adt.FLYERS, 1):
            self.assertIn(f'script_name="flyer_{i}"', text)
            self.assertIn(f'script_name="target_{i}"', text)
            self.assertIn(f'type="{key}"', text)
        self.assertIn(adt.MAP_NAME, text)
        # [test standard] no catchment area: the element is left out
        self.assertNotIn("catchment_area", text)

    def test_helper_pack_paths(self):
        paths = [p for p, _ in adt.helper_entries()]
        self.assertEqual(paths, [adt.XML_PACK_PATH, adt.DRIVER_PACK_PATH])
        self.assertNotIn("\\", adt.DRIVER_PACK_PATH)   # Lua paths: forward slashes


class Judge(unittest.TestCase):
    def test_complete_record_passes(self):
        res = adt.judge(_status(LANES), _probe(LANES), _hp(LANES), N)
        self.assertEqual(res["verdict"], "PASS", res["reasons"])
        self.assertEqual([ln["status"] for ln in res["lanes"]], ["OK"] * 3)
        for ln in res["lanes"]:
            self.assertGreater(ln["touchdown_speed_mps"], 0)
            self.assertTrue(ln["plough"])
            self.assertAlmostEqual(ln["target_hp_loss_1_5s"], 0.05)

    def test_no_hp_loss_is_not_a_plough(self):
        res = adt.judge(_status(LANES), _probe(LANES), _hp(LANES, 0.0), N)
        self.assertEqual(res["verdict"], "PASS", res["reasons"])
        self.assertEqual([ln["plough"] for ln in res["lanes"]], [False] * 3)

    def test_missing_hp_record_fails(self):
        res = adt.judge(_status(LANES), _probe(LANES), "", N)
        self.assertEqual(res["verdict"], "FAIL")

    def test_multi_model_flyer_drops_centre_numbers(self):
        probe = _probe(LANES).replace(
            f"UNIT 102 1 {adt.FLYERS[1]} fly=1 men=1",
            f"UNIT 102 1 {adt.FLYERS[1]} fly=1 men=8")
        res = adt.judge(_status(LANES), probe, _hp(LANES), N)
        lane = res["lanes"][1]
        self.assertEqual(lane["flyer_men"], 8)
        for k in adt.CENTRE_ONLY_FIELDS:
            self.assertIsNone(lane[k], k)
        self.assertTrue(lane["plough"])
        self.assertIsNotNone(res["lanes"][0]["depth_into_target_m"])

    def test_empty_record_fails(self):
        res = adt.judge(_status(LANES), "", _hp(LANES), N)
        self.assertEqual(res["verdict"], "FAIL")

    def test_missing_lane_in_record_fails(self):
        res = adt.judge(_status(LANES), _probe(LANES[:2]), _hp(LANES), N)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertEqual(res["lanes"][2]["status"], "FAIL")

    def test_no_done_fails(self):
        res = adt.judge(_status(LANES, done=False), _probe(LANES), _hp(LANES), N)
        self.assertEqual(res["verdict"], "FAIL")

    def test_driver_fail_line_fails(self):
        st = _status(LANES) + ["40 FAIL charge 2 order: boom"]
        res = adt.judge(st, _probe(LANES), _hp(LANES), N)
        self.assertEqual(res["verdict"], "FAIL")

    # [PATCH-906 2026-12-08, report §R] the flyer's own hit points after touchdown (what a braced line does to it)
    def test_flyer_loss_is_measured(self):
        res = adt.judge(_status(LANES), _probe(LANES), _hp(LANES, flyer_loss=0.03), N)
        self.assertEqual(res["verdict"], "PASS", res["reasons"])
        for ln in res["lanes"]:
            self.assertAlmostEqual(ln["flyer_hp_loss_1_5s"], 0.03)
            self.assertAlmostEqual(ln["flyer_hp_loss_5s"], 0.03)
            self.assertEqual(ln["flyer_hp_at_touchdown"], 1.0)

    def test_missing_flyer_record_fails(self):
        res = adt.judge(_status(LANES), _probe(LANES), _hp(LANES, flyer=False), N)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(any("no flyer hit-point record" in r for r in res["reasons"]), res["reasons"])

    def test_driver_lua_writes_the_flyer_line(self):
        text = (TOOLS / "pipelines" / "air_dive_autotest.lua").read_text("utf-8")
        self.assertIn('return fmt("FH %d %d %.5f %d %.2f %.2f %s %s", now, i, u:unary_hitpoints(), '
                      'u:number_of_men_alive(),', text)
        self.assertIn('fmt("FHFAIL %d %d %s", now, i, tostring(line))', text)


class PackOrder(unittest.TestCase):
    """[d3-1118] The pack-order experiment: used_mods.txt lists --pack-before packs ahead of the test
    pack and --pack-after packs after the helper pack, in the order given."""

    def test_used_mods_order(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            saved = adt.USED_MODS
            adt.USED_MODS = Path(tmp) / "used_mods.txt"
            try:
                adt.write_startup("argv", "flyer_dive_takeoff.pack", adt.Restore(), ("probe_size.pack",),
                                  False, before_packs=("before_probe.pack",))
                lines = adt.USED_MODS.read_text("utf-8").splitlines()
            finally:
                adt.USED_MODS = saved
        self.assertEqual(lines[:4], ['mod "before_probe.pack";', 'mod "flyer_dive_takeoff.pack";',
                                     f'mod "{adt.HELPER_PACK}";', 'mod "probe_size.pack";'])
        self.assertTrue(lines[-1].startswith("game_startup_mode battle "))

class StandardSetup(unittest.TestCase):
    """[test standard, owner 2026-11-14] The one setup is the default, and every departure from it is named."""

    def args(self, **kw):
        import types
        base = dict(spacing=adt.STANDARD["lane_spacing_m"], offset=0.0, stagger=0.0, scenario="charge",
                    dist=250.0, window="normal", cmd=None)
        base.update(kw)
        return types.SimpleNamespace(**base)

    def test_the_numbers(self):
        self.assertEqual(adt.MAP_NAME, "terrain/battles/mp_crossroads_flat/")
        self.assertEqual(adt.CATCHMENT, "")
        self.assertEqual(adt.ENVIRONMENT, "weather\\battle\\wh_day_desert_02.environment_group")
        self.assertEqual(adt.standard_offsets(9), (-700.0, -525.0, -350.0, -175.0, 0.0, 175.0, 350.0, 525.0, 700.0))
        self.assertEqual(adt.standard_offsets(3), (-175.0, 0.0, 175.0))
        self.assertEqual(adt.standard_offsets(4), (-262.5, -87.5, 87.5, 262.5))
        with self.assertRaises(SystemExit):
            adt.standard_offsets(10)
        self.assertEqual(adt.resolve_lane_offsets(None, 3), (-175.0, 0.0, 175.0))
        self.assertEqual(len(set(adt.FLYERS)), len(adt.FLYERS))      # no duplicated (uphill) lane

    def test_deviations_are_named(self):
        self.assertEqual(adt.nonstandard(self.args(), adt.standard_offsets(4)), [])
        self.assertEqual(adt.nonstandard(self.args(stagger=20.0), adt.standard_offsets(4)), ["stagger 20 s"])
        self.assertEqual(adt.nonstandard(self.args(dist=300.0), adt.standard_offsets(4)), ["dist 300 m"])
        self.assertEqual(adt.nonstandard(self.args(window="behind"), adt.standard_offsets(4)), ["window behind"])
        # [ingame-1119] extra control lines are a deviation, named with the lines themselves
        self.assertEqual(adt.nonstandard(self.args(cmd="target_turn_2=90"), adt.standard_offsets(4)),
                         ["extra control lines target_turn_2=90"])
        self.assertEqual(adt.nonstandard(self.args(cmd="  "), adt.standard_offsets(4)), [])
        self.assertEqual(adt.nonstandard(self.args(), (-250.0, -160.0, 160.0, 80.0)),
                         ["lane offsets -250,-160,160,80"])
        self.assertEqual(adt.nonstandard(self.args(), ()), ["lanes by --spacing 175.0 / --offset 0.0"])
        self.assertEqual(adt.nonstandard(self.args(scenario="engage", dist=40.0), adt.standard_offsets(4)), [])
        saved = adt.MAP_NAME, adt.CATCHMENT
        adt.MAP_NAME, adt.CATCHMENT = "terrain/battles/ult_plains_infield_a/", "catchment_01"
        try:
            self.assertEqual(adt.nonstandard(self.args(), adt.standard_offsets(4)),
                             ["map terrain/battles/ult_plains_infield_a/", "catchment catchment_01"])
        finally:
            adt.MAP_NAME, adt.CATCHMENT = saved

    def test_targets_per_lane(self):
        text = adt.battle_xml(("a", "b"), ("t1", "t2")).decode("utf-16").replace("\r\n", "\n")
        self.assertIn('<unit script_name="target_1">\n\t\t\t\t<unit_type type="t1"/>', text)
        self.assertIn('<unit script_name="target_2">\n\t\t\t\t<unit_type type="t2"/>', text)
        with self.assertRaises(SystemExit):
            adt.battle_xml(("a", "b"), ("t1",))

    def test_driver_lua_sets_up_targets_and_says_which_setup(self):
        lua = adt.DRIVER_SOURCE.read_text("utf-8")
        for needle in ('status(fmt("lane %d target_setup skirmish_off=%s fire_at_will_off=%s melee_on=%s %s"',
                       'local r1, e1 = pcall(function() uc:change_behaviour_active("skirmish", false, false) end)',
                       'local r2, e2 = pcall(function() uc:change_behaviour_active("fire_at_will", false, false) end)',
                       'status(fmt("TT %d %d %.2f %.2f %.2f %s"',
                       'status(cfg.nonstandard and ("NONSTANDARD setup: " .. cfg.nonstandard) or "SETUP standard")'):
            self.assertIn(needle, lua)
        # the target setup runs on the targets (lane.target.uc), after the flyers' own
        at = lua.index("target_setup skirmish_off")
        self.assertIn("local uc = lane.target.uc", lua[at - 600:at])



class GuardModeRecord(unittest.TestCase):
    """[regroup-1119, D23; owner 2026-11-19 22:12] Guard mode ("defend") is set off explicitly and its state is
    written at the start and at every re-attack; a run without that record, or whose read-back contradicts what
    was set, fails. Each rule below has a deliberately broken variant that must be caught."""

    LANES = ("1", "2")

    @staticmethod
    def _lines(on=False, read_flyer="false", read_target=None, drop=()):
        read_target = read_target if read_target is not None else ("true" if on else "false")
        out = []
        for i in GuardModeRecord.LANES:
            out.append(f"3000 lane {i} guard_setup flyer_defend=off ok=true target_defend={'on' if on else 'off'} ok=true ")
            for tag in ("start", "attack#1", "attack#2", "tick"):
                out.append(f"3100 behaviours {tag} lane {i} flyer_defend={read_flyer} flyer_skirmish=false "
                           f"flyer_fire_at_will=false target_defend={read_target} target_skirmish=false "
                           f"target_fire_at_will=false")
        return [ln for ln in out if not any(d in ln for d in drop)]

    def test_complete_record_is_clean_and_summarised(self):
        summary, reasons = adt.guard_report(self._lines(), "scenario=cycle,away_m=40")
        self.assertEqual(reasons, [])
        self.assertEqual(summary["start lane 1"]["target_defend"], "false")
        self.assertIn("attack#2 lane 2", summary)
        self.assertIn("tick lane 1", summary)

    def test_control_run_expects_the_target_on(self):
        _, ok = adt.guard_report(self._lines(on=True), "scenario=cycle,guard_on=1")
        self.assertEqual(ok, [])
        _, bad = adt.guard_report(self._lines(on=True, read_target="false"), "scenario=cycle,guard_on=1")
        self.assertTrue(any("target reads defend=false but it was set on" in r for r in bad), bad)

    def test_broken_variants_are_caught(self):
        # no setup line / no start line / a state that contradicts the set call / a failed set call
        _, r = adt.guard_report(self._lines(drop=("guard_setup",)), "")
        self.assertTrue(any("never wrote 'guard_setup'" in x for x in r), r)
        _, r = adt.guard_report(self._lines(drop=("behaviours start",)), "")
        self.assertTrue(any("never wrote 'behaviours start'" in x for x in r), r)
        _, r = adt.guard_report(self._lines(read_target="true"), "")
        self.assertTrue(any("target reads defend=true but it was set off" in x for x in r), r)
        _, r = adt.guard_report(self._lines(read_flyer="true"), "")
        self.assertTrue(any("flyer reads defend=true but it was set off" in x for x in r), r)
        bad = self._lines()
        bad[0] = bad[0].replace("target_defend=off ok=true", "target_defend=off ok=false")
        _, r = adt.guard_report(bad, "")
        self.assertTrue(any("the set call failed" in x for x in r), r)
        _, r = adt.guard_report([], "")
        self.assertEqual(len(r), 2, r)

    def test_an_unreadable_state_is_recorded_not_failed(self):
        lines = self._lines(read_flyer="ERR(attempt_to_call_method)", read_target="ERR(attempt_to_call_method)")
        summary, reasons = adt.guard_report(lines, "")
        self.assertEqual(reasons, [])
        self.assertTrue(summary["start lane 1"]["flyer_defend"].startswith("ERR("))

    def test_driver_lua_sets_off_by_default_and_records(self):
        text = (TOOLS / "pipelines" / "air_dive_autotest.lua").read_text("utf-8")
        self.assertIn("cfg.guard_on = 0", text)
        self.assertEqual(text.count('lane.flyer.uc:change_behaviour_active("defend", false, false)'), 1)
        self.assertEqual(text.count('lane.target.uc:change_behaviour_active("defend", want, false)'), 1)
        self.assertIn("local want = cfg.guard_on == 1", text)
        self.assertEqual(text.count('behaviour_lines("start", lanes)'), 1)
        # the re-attack moment in both scenarios that re-attack, and the 5 s tick of the cycle, removed at DONE
        self.assertEqual(text.count('behaviour_lines("attack#" .. n, lanes)'), 2)
        self.assertEqual(text.count('behaviour_lines("tick", lanes)'), 1)
        self.assertIn('bm:remove_callback("flyer_dive_autotest_behaviours")', text)
        # every behaviour call is protected: an error becomes a written ERR(..), never a silent skip
        at = text.index("local function behaviour_state")
        self.assertIn("pcall(function() return unit:is_behaviour_active(name) end)", text[at:at + 400])


class MctPageKeys(unittest.TestCase):
    """[ingame-1119] the driver's keys that open the real MCT's settings page: off by default, inert when off,
    and every MCT call sits inside a protected call (a missing MCT gives a status line, not an error)."""

    def setUp(self):
        text = (TOOLS / "pipelines" / "air_dive_autotest.lua").read_text("utf-8")
        self.text = text
        start = text.index("if cfg.mct_open_ms >= 0 then")
        self.block = text[start:text.index('if cfg.scenario == "cycle" then', start)]

    def test_off_by_default(self):
        self.assertIn("cfg.mct_open_ms, cfg.mct_close_ms, cfg.mct_set = -1, 15000, -1", self.text)
        self.assertEqual(self.text.count("if cfg.mct_open_ms >= 0 then"), 1)
        self.assertEqual(self.block.count("if cfg.mct_set >= 0 then"), 1)
        self.assertIn("cfg.mct_settings_ms = 6000", self.text)

    def test_calls_are_guarded(self):
        self.assertIn('if type(get_mct) ~= "function" then', self.block)
        self.assertIn('status("mct page: no MCT")', self.block)
        # MCT's own calls: each once, each after the opening of a protected call that reports its failure
        for call, fail in (("ui:open_frame()", "FAIL mct page: "), ("ui:set_selected_mod(", "FAIL mct page: "),
                           ("option:set_selected_setting(want)", "FAIL mct set: "),
                           ("mct:finalize()", "FAIL mct set: "), ("get_ui():close_frame()", "mct page closed ok="),
                           ("mod:get_default_settings_page())", "FAIL mct settings page: ")):
            self.assertEqual(self.block.count(call), 1, call)
            at = self.block.index(call)
            self.assertIn("pcall(function()", self.block[:at], call)
            self.assertIn(fail, self.block[at:], call)

    def test_keys_come_from_the_mod(self):
        self.assertIn('require("script/campaign/flyer_dive/data/breath_rows")', self.block)
        self.assertIn("rows.mct_mod", self.block)
        self.assertIn("rows.mct_option", self.block)


DRIVER_LUA = TOOLS / "pipelines" / "air_dive_autotest.lua"


class EngageContact(unittest.TestCase):
    """[PATCH-906 2026-12-08, report §O1] an engage order waits for measured melee contact, bounded; a lane that
    never gets there has the order withheld (NOCONTACT) and the judge fails it. The gate is the driver's own
    source, cut between its markers and run under LuaJIT."""

    def gate(self, hist, now, at=25000, wait=20000, need=3, window=5):
        import shutil
        import subprocess
        import tempfile
        luajit = shutil.which("luajit")
        if not luajit:
            self.fail("luajit is a required input for this check")
        text = DRIVER_LUA.read_text("utf-8")
        a, b = text.index("-- [contact-gate begin]"), text.index("-- [contact-gate end]")
        h = "{" + ",".join("true" if x else "false" for x in hist) + "}"
        script = text[a:b] + (f"\nlocal g, k = contact_gate({h}, {now}, {at}, {wait}, {need}, {window})\n"
                              "io.write(g .. ' ' .. k)\n")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "gate.lua"
            p.write_text(script, encoding="utf-8")
            res = subprocess.run([luajit, str(p)], capture_output=True, text=True, timeout=30)
        self.assertEqual(res.returncode, 0, res.stderr)
        g, k = res.stdout.split()
        return g, int(k)

    def test_contact_gate(self):
        self.assertEqual(self.gate([True, True, True], 25000), ("order", 3))
        # 9.0.6 flicker: in, out, in, out, in = 3 of 5 with the current one in -> contact
        self.assertEqual(self.gate([True, False, True, False, True], 26000), ("order", 3))
        # the current sample out: not yet, whatever the window says
        self.assertEqual(self.gate([True, True, True, True, False], 26000), ("wait", 4))
        # one sample in is not contact
        self.assertEqual(self.gate([False, False, False, False, True], 26000), ("wait", 1))
        self.assertEqual(self.gate([], 25000), ("wait", 0))
        # bounded: at the deadline without contact the order is not given
        self.assertEqual(self.gate([False, False, True, False, False], 45000), ("timeout", 1))
        self.assertEqual(self.gate([False] * 5, 44900), ("wait", 0))
        # contact at the deadline still orders (contact wins)
        self.assertEqual(self.gate([True] * 5, 45000), ("order", 5))

    def test_driver_uses_the_gate_and_withholds_loudly(self):
        text = DRIVER_LUA.read_text("utf-8")
        at = text.index("local function run_engage")
        body = text[at:text.index("-- [FLYER-FIX-1117] PUSH scenarios", at)]
        self.assertIn("contact_gate(h, now, at, cfg.order_wait_ms, cfg.contact_need, cfg.contact_window)", body)
        self.assertIn('if what == "away" and pending["breath" .. i] then return end', body)
        self.assertIn('status(fmt("NOCONTACT %d %s waited=%d in_melee=%d/%d"', body)
        # a withheld order is not a FAIL line (that would end the battle for every lane)
        self.assertNotIn('status(fmt("FAIL no contact', body)
        self.assertIn("reengaged[what .. i] = true", body)
        self.assertIn("cfg.order_wait_ms = 20000", text)
        self.assertIn("cfg.contact_need, cfg.contact_window = 3, 5", text)

    def test_judge_fails_a_withheld_order(self):
        st = ["real1 harness_loaded", "10 phase Deployed",
              "1300 lane 1 flyer=wh2_main_hef_mon_star_dragon uid=1002 at=0,0 target=x uid=1007 at=0,0",
              "1300 abilities 1 owned= breath=nil",
              "45000 NOCONTACT 1 away waited=20000 in_melee=1/5", "85000 DONE"]
        hp = "\n".join(f"E {t} 1 true false false 5.00 -" for t in range(1000, 85000, 100)) + "\n"
        res = adt.judge_engage(st, hp, 1)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(any("no melee contact for the away order within 20.0 s" in r for r in res["reasons"]),
                        res["reasons"])


def _cycle_status(lanes=2, ok=True, aways=True, done=True, extra=()):
    st = ["real1 harness_loaded dist=40", "100 NONSTANDARD setup: extra control lines scenario=cycle", "1300 phase Deployed"]
    for i in range(1, lanes + 1):
        st.append(f"1300 lane {i} flyer=wh2_main_def_inf_harpies uid={1001 + i} at=0,0 target=x uid={1100 + i} at=0,0")
    for n, (t, kind) in enumerate(((4300, "attack"), (12300, "away"), (18300, "attack")), 1):
        if kind == "away" and not aways:
            continue
        for i in range(1, lanes + 1):
            st.append(f"{t} cycle {kind} {i} #{1 if n < 3 else 2} ok={'true' if ok else 'false'} ")
    st += list(extra)
    if done:
        st.append("94300 DONE")
    return st


def _cycle_hp(lanes=2):
    out = []
    for t in range(1400, 94300, 100):
        for i in range(1, lanes + 1):
            melee = "true" if 6000 <= t < 14000 else "false"
            flying = "true" if t >= 14500 else "false"
            out.append(f"F {t} {i} 1.00000 60 1.00000 120 {flying} {melee} false false")
    return "\n".join(out) + "\n"


TAKEOFF_OK = ("2026-12-08 13:57:00 BATTLE mp=false campaign=false on (single player), windows by size "
              "small/medium/large/very large/unknown 55/50/45/40/55 ticks\n"
              "2026-12-08 13:58:30 NOW melee hits on flyers 246 (0 not recorded), answers hold 22958 / free 22403, "
              "unknown size 0, unmatched 0, regroup (D23) skipped 0 of 730 (would 0, queued 357, no held model 0), "
              "unit rule (D39) held 16211, unit hits 246 (0 not recorded), 30 ticks, order re-issued on a new main "
              "controller (D44) 0, charge tasks kept past the previous move's end (D46) 22, orders kept when a "
              "melee interrupt ended (D67) 1\n")
WIN = (55, 50, 45, 40, 55)


class CycleJudge(unittest.TestCase):
    """[PATCH-906 2026-12-08, report §O2] a cycle run is judged by judge_cycle: the record complete and the
    take-off rule's own record sane; counters reported, not judged. Any missing piece fails."""

    def judge(self, st=None, hp=None, takeoff=TAKEOFF_OK, lanes=2):
        return adt.judge_cycle(st if st is not None else _cycle_status(lanes), hp if hp is not None
                               else _cycle_hp(lanes), lanes, takeoff, windows=WIN)

    def test_complete_record_passes_and_reports(self):
        res = self.judge()
        self.assertEqual(res["verdict"], "PASS", res["reasons"])
        self.assertEqual(res["scenario"], "cycle")
        c = res["takeoff_counts"]
        self.assertEqual((c["d23_skipped"], c["d23_calls"], c["d23_queued"], c["d46"], c["d67"], c["d44"]),
                         (0, 730, 357, 22, 1, 0))
        a = res["lanes"][0]["away_orders"][0]
        self.assertEqual((a["in_melee_at_order"], a["left_melee_s"], a["flying_s"]), (True, 1.7, 2.2))

    def test_each_missing_piece_fails(self):
        cases = {
            "no DONE": dict(st=_cycle_status(done=False)),
            "order refused": dict(st=_cycle_status(ok=False)),
            "no away": dict(st=_cycle_status(aways=False)),
            "driver FAIL": dict(st=_cycle_status(extra=("50000 FAIL lane 2 boom",))),
            "no samples": dict(hp=""),
            "no take-off record": dict(takeoff=""),
            "rule off": dict(takeoff=TAKEOFF_OK.replace(" on (single player)", " off (not installed)")),
            "other windows": dict(takeoff=TAKEOFF_OK.replace("55/50/45/40/55", "45/40/35/30/45")),
            "no counts": dict(takeoff=TAKEOFF_OK.splitlines()[0] + "\n"),
            "unmatched": dict(takeoff=TAKEOFF_OK.replace("unmatched 0", "unmatched 3")),
            "unknown size": dict(takeoff=TAKEOFF_OK.replace("unknown size 0", "unknown size 1")),
            "never held": dict(takeoff=TAKEOFF_OK.replace("answers hold 22958", "answers hold 0")),
            "never free": dict(takeoff=TAKEOFF_OK.replace("/ free 22403", "/ free 0")),
            "no hits": dict(takeoff=TAKEOFF_OK.replace("melee hits on flyers 246", "melee hits on flyers 0")),
        }
        for name, kw in cases.items():
            with self.subTest(name):
                self.assertEqual(self.judge(**kw)["verdict"], "FAIL", name)

    def test_flyer_movement_after_an_away_order(self):
        """[PATCH-906 §R] with FH lines: lane 1 moves 2 m per sample after the away order (12.3 s), lane 2 stays."""
        fh = [f"FH {t} {i} 1.00000 60 0.00 {((t - 12300) / 50.0 if (i == 1 and t >= 12300) else 0.0):.2f} false false"
              for t in range(1400, 94300, 100) for i in (1, 2)]
        res = self.judge(hp=_cycle_hp() + "\n".join(fh) + "\n")
        self.assertEqual(res["verdict"], "PASS", res["reasons"])
        a1, a2 = res["lanes"][0]["away_orders"][0], res["lanes"][1]["away_orders"][0]
        self.assertEqual((a1["moved_m"], a2["moved_m"]), (120.0, 0.0))
        self.assertEqual((res["lanes"][0]["away_not_moved"], res["lanes"][1]["away_not_moved"]), (0, 1))
        # without FH lines the movement is not known (None), never 0
        self.assertIsNone(self.judge()["lanes"][0]["away_not_moved"])
        # a unit that stays because it routs is a rout (D67 addendum 2), not a lost order
        routs = _cycle_hp().replace(" 2 1.00000 60 1.00000 120 false false false false",
                                    " 2 1.00000 60 1.00000 120 false false true false")
        self.assertEqual(self.judge(hp=routs + "\n".join(fh) + "\n")["lanes"][1]["away_not_moved"], 0)

    def test_last_battle_of_the_record_counts(self):
        older = TAKEOFF_OK.replace("unmatched 0", "unmatched 9")
        self.assertEqual(self.judge(takeoff=older + TAKEOFF_OK)["verdict"], "PASS")
        self.assertEqual(self.judge(takeoff=TAKEOFF_OK + older)["verdict"], "FAIL")
        # the BATTLE line too is the last one: an earlier battle that was on does not cover a later one that is off
        off = TAKEOFF_OK.replace(" on (single player)", " off (not installed)")
        self.assertEqual(self.judge(takeoff=TAKEOFF_OK + off)["verdict"], "FAIL")

    def test_scenario_and_windows_come_from_their_sources(self):
        self.assertEqual(adt.effective_scenario("engage", "scenario=cycle,fight_ms=90000"), "cycle")
        self.assertEqual(adt.effective_scenario("engage", "retreat_3=30000"), "engage")
        self.assertEqual(adt.effective_scenario("charge", ""), "charge")
        self.assertEqual(adt.shipped_windows(), WIN)    # the shipped site table (D37 + D39), read from the file
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "site.lua"
            p.write_text("windows = { 1, 2, 3, 4, 5 },\nwindows = { 1, 2, 3, 4, 5 },\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                adt.shipped_windows(p)

    def test_live_run_and_judge_only_pick_the_cycle_judge(self):
        src = (TOOLS / "pipelines" / "air_dive_autotest.py").read_text("utf-8")
        self.assertIn('scenario = effective_scenario(args.scenario, args.cmd)\n    if scenario == "cycle":', src)
        self.assertIn('if effective_scenario(args.scenario, args.cmd) == "cycle":', src)
        self.assertIn("takeoff_offset = TAKEOFF_LOG.stat().st_size", src)


class OneLaunch(unittest.TestCase):
    """[PATCH-906 2026-12-08, report §S] fewest launches (the owner): one charge battle carries many lanes and a later
    cycle phase on some of them (phase2_<i>=1); lanes stay separate in the judge (a failing lane voids no other), and a
    lane whose neighbour's target came within NEIGHBOUR_M of its flyer is set aside as interference."""

    class A:      # the CLI fields check_phase2 reads
        def __init__(self, cmd, scenario="charge", stagger=0.0, tail=40.0):
            self.cmd, self.scenario, self.stagger, self.tail = cmd, scenario, stagger, tail

    def test_phase2_setup_is_checked_before_launch(self):
        ok = "phase2_2=1,phase2_3=1,engage_ms=45000,fight_ms=90000,cycle_away_ms=8000,away_m=40"
        self.assertEqual(adt.check_phase2(self.A(ok), 3), {2, 3})
        self.assertEqual(adt.check_phase2(self.A("retreat_3=30000"), 3), set())
        for bad in (self.A(ok, scenario="engage"),                                  # charge battles only
                    self.A(ok.replace("phase2_3", "phase2_9")),                     # a lane that does not exist
                    self.A(ok.replace("fight_ms=90000,", "")),                      # needs fight_ms
                    self.A(ok.replace("engage_ms=45000", "engage_ms=30000"))):      # before the charge part ends
            with self.subTest(cmd=bad.cmd, scenario=bad.scenario):
                with self.assertRaises(SystemExit):
                    adt.check_phase2(bad, 3)

    @staticmethod
    def _phase2_lines(lane, ok=True):
        st = [f"{t} cycle {kind} {lane} #{n} ok={'true' if ok else 'false'} "
              for t, kind, n in ((45000, "attack", 1), (53000, "away", 1), (59000, "attack", 2))]
        hp = [f"F {t} {lane} 1.00000 1 0.90000 110 false {'true' if t < 54000 else 'false'} false false"
              for t in range(45000, 60000, 100)]
        return st, hp

    def test_charge_lanes_and_a_cycle_phase_judged_together(self):
        st2, hp2 = self._phase2_lines(2)
        st = _status(LANES)[:-1] + st2 + ["90 DONE"]
        res = adt.judge_battle(st, _probe(LANES), _hp(LANES) + "\n".join(hp2) + "\n", N, TAKEOFF_OK, {2}, True)
        self.assertEqual(res["verdict"], "PASS", res["reasons"])
        self.assertEqual([ln["lane"] for ln in res["phase2"]["lanes"]], [2])
        self.assertEqual([ln["status"] for ln in res["lanes"]], ["OK"] * 3)

    def test_a_failing_phase_lane_voids_no_charge_lane(self):
        st2, hp2 = self._phase2_lines(2, ok=False)
        st = _status(LANES)[:-1] + st2 + ["90 DONE"]
        res = adt.judge_battle(st, _probe(LANES), _hp(LANES) + "\n".join(hp2) + "\n", N, TAKEOFF_OK, {2}, True)
        self.assertEqual(res["verdict"], "FAIL")
        self.assertTrue(any(r.startswith("phase2: lane 2") for r in res["reasons"]), res["reasons"])
        self.assertEqual([ln["status"] for ln in res["lanes"]], ["OK"] * 3)
        self.assertTrue(all("target_hp_loss_1_5s" in ln for ln in res["lanes"]))

    def test_vanilla_mirror_judges_no_takeoff_record(self):
        st2, hp2 = self._phase2_lines(2)
        st = _status(LANES)[:-1] + st2 + ["90 DONE"]
        hp = _hp(LANES) + "\n".join(hp2) + "\n"
        self.assertEqual(adt.judge_battle(st, _probe(LANES), hp, N, "", {2}, False)["verdict"], "PASS")
        self.assertEqual(adt.judge_battle(st, _probe(LANES), hp, N, "", {2}, True)["verdict"], "FAIL")

    def test_neighbour_interference_sets_one_lane_aside(self):
        # every target in its lane (300 m apart), except lane 2's, which stands where lane 1's flyer is after its
        # touchdown (3.5 s: x 300, z about -35)
        tt = [f"{t} TT {t} {i} {(300.0 if i == 2 else 300.0 * i):.2f} {(-35.0 if i == 2 else 0.0):.2f} 577.31 false"
              for t in range(1000, 13000, 500) for i in (1, 2, 3)]
        res = adt.judge(_status(LANES) + tt, _probe(LANES), _hp(LANES), N)
        st = {ln["lane"]: ln for ln in res["lanes"]}
        self.assertEqual(st[1]["status"], "FAIL")
        self.assertIn("interference: lane 2's target came within", st[1]["why"])
        self.assertTrue(all(st[i]["status"] == "OK" for i in (2, 3)), [st[i].get("why") for i in (2, 3)])
        self.assertIn("target_hp_loss_1_5s", st[1])                        # its numbers are kept

    def test_driver_lua_runs_the_phase_on_its_lanes_only(self):
        text = (TOOLS / "pipelines" / "air_dive_autotest.lua").read_text("utf-8")
        self.assertIn("local function run_cycle(lanes, ux, uz, only)", text)
        self.assertIn("if not only or only[i] then fn(i, lane) end", text)
        self.assertIn('local pi = k and k:match("^phase2_(%d+)$")', text)
        at = text.index("if next(cfg.phase2) then")
        self.assertIn("run_cycle(lanes, ux, uz, cfg.phase2)\n        return", text[at:at + 600])
        # the charge part writes no DONE of its own when a phase follows (the phase's end writes it)
        self.assertLess(at, text.index('status("DONE")', at))

    def test_army_size_is_checked_before_launch(self):
        self.assertEqual(adt.check_army(19), 20)
        for n, ally in ((20, None), (10, "wh_main_emp_inf_swordsmen")):
            with self.subTest(n=n, ally=ally):
                with self.assertRaises(SystemExit):
                    adt.check_army(n, ally)

    def test_slot_list_is_one_launch_per_pack_configuration(self):
        """The standing shape (D78): no two jobs of a list share a pack configuration, and every job is one the driver
        accepts before the game is touched (lane count, targets per lane, army size, phase-2 setup)."""
        import argparse
        import flyer_run
        ap = argparse.ArgumentParser()
        for opt in ("--test-pack", "--flyers", "--targets", "--lane-offsets", "--cmd", "--scenario"):
            ap.add_argument(opt)
        ap.add_argument("--pack-after", action="append", default=[])
        ap.add_argument("--memreader", action="store_true")
        ap.add_argument("--vanilla", action="store_true")
        jobs = TOOLS / "probes" / "patch906" / "jobs_906e.txt"
        configs, labels = [], []
        for raw in jobs.read_text("utf-8").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            label, deploys, _pin, words = flyer_run.parse_job(line)
            a = ap.parse_args(words)
            flyers, targets = a.flyers.split(","), a.targets.split(",")
            with self.subTest(job=label):
                self.assertEqual(len(targets), len(flyers))
                self.assertEqual(len(a.lane_offsets.split(",")), len(flyers))
                adt.check_army(len(flyers))
                adt.check_phase2(self.A(a.cmd, scenario=a.scenario or "charge"), len(flyers))
                self.assertEqual(a.vanilla, "probe_only" in a.test_pack)     # the vanilla mirror says so
            configs.append(frozenset(d.split("=", 1)[1] for d in deploys))
            labels.append(label)
        self.assertEqual(len(configs), len(set(configs)), labels)
        self.assertEqual(len(configs), 3, labels)          # full, vanilla, both: three launches

    def test_held_case_orders_are_reported_apart(self):
        """[§S2, the owner's question] only an away order given while the unit fights on the ground is D23's case."""
        st2, hp2 = self._phase2_lines(2)
        st = _status(LANES)[:-1] + st2 + ["90 DONE"]
        res = adt.judge_battle(st, _probe(LANES), _hp(LANES) + "\n".join(hp2) + "\n", N, TAKEOFF_OK, {2}, True)
        self.assertEqual(res["phase2"]["lanes"][0]["away_held_case"], 1)
        flying = [ln.replace(" 1 0.90000 110 false ", " 1 0.90000 110 true ") for ln in hp2]   # airborne at the order
        res = adt.judge_battle(st, _probe(LANES), _hp(LANES) + "\n".join(flying) + "\n", N, TAKEOFF_OK, {2}, True)
        self.assertEqual(res["phase2"]["lanes"][0]["away_held_case"], 0)

    def test_takeoff_counters_are_split_at_the_phase_start(self):
        """[§S2] the take-off counters are battle-wide totals; the phase's share is the difference from the last NOW
        line before the phase began (a missing NOW line means nothing changed)."""
        head, last = TAKEOFF_OK.splitlines()
        mid = last.replace("2026-12-08 13:58:30", "2026-12-08 13:57:40").replace("flyers 246", "flyers 10")
        text = "\n".join([head, mid, last]) + "\n"
        st2, hp2 = self._phase2_lines(2)
        st = _status(LANES)[:-1] + st2 + ["90 DONE"]
        hp = _hp(LANES) + "\n".join(hp2) + "\n"
        cyc = adt.judge_battle(st, _probe(LANES), hp, N, text, {2}, True, phase_start_s=45.0)["phase2"]
        self.assertEqual(cyc["takeoff_counts_at_phase_start"]["hits"], 10)
        self.assertEqual(cyc["takeoff_counts_in_phase"]["hits"], 236)
        cyc = adt.judge_battle(st, _probe(LANES), hp, N, text, {2}, True, phase_start_s=30.0)["phase2"]
        self.assertEqual(cyc["takeoff_counts_in_phase"]["hits"], 246)         # no NOW line before 30 s: all zero
        self.assertEqual(adt.phase_start_s("phase2_2=1,engage_ms=45000,fight_ms=90000"), 45.0)
        self.assertIsNone(adt.phase_start_s("engage_ms=45000"))


if __name__ == "__main__":
    unittest.main()
