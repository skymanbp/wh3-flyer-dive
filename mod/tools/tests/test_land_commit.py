"""[PATCH-906 2026-12-08, D75 split proposal] The bobbing fix as its own memreader Plus feature (``land``).

* the generated site table is current (land_commit_asm.check_site_file), carries its own owner / feature / magic /
  build, one cave ``ln_commit`` that reads its callee from the call at +7 and resumes at +12, and the cave bytes are
  exactly the dive table's ``dv_commit`` bytes (the cave moved unchanged; its buffer keeps the same offsets);
* the installed exe (9.0.6.0) holds the site once, at the order update 0x1430fd85b;
* lib/land.lua under a stub memreader Plus (LuaJIT): installs into a fresh 64-byte buffer with the magic, gives the
  cave its buffer and resume (site + 12), arms (counter cleared, mode 1), reads the counter, goes back to mode 0,
  and refuses when the site is not found;
* the battle entry writes BATTLE, NOW and END lines; the control pack ships the four scripts only with_land.
The emulator check and the mutants (keystone + unicorn) run in land_commit_asm.py (.local/emu_venv).
"""
import re
import shutil
import subprocess
import sys
import tempfile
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
import land_commit_asm as land  # noqa: E402 -- same reason

SITE = MOD_DIR / land.SITE_LUA
DIVE_SITE = MOD_DIR / "script/campaign/flyer_dive/data/dive_site.lua"
EXE = mini.GAME_DIR.parent / "Warhammer3.exe"


def cave_bytes(text, name):
    m = re.search(r"name = '%s',.*?bytes = '([^']*)'" % name, text, re.S)
    if not m:
        raise AssertionError(f"no cave {name}")
    return m.group(1)


class SiteTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SITE.read_text(encoding="utf-8")

    def test_current(self):
        self.assertTrue(land.check_site_file(MOD_DIR))

    def test_own_feature(self):
        for line in ("    owner = 'flyer_land',", "    feature = 'land',", "    caves = { 'ln_commit' },",
                     "    resume_at = { ln_commit = 12 },", f"    build = '{air_dive_rules.TAKEOFF_BUILD}',",
                     "            reads = { orig = { type = 'call', at = 7 } },"):
            with self.subTest(line=line):
                self.assertEqual(self.text.splitlines().count(line), 1)
        self.assertIn("magic = 'FLYLND01'", self.text)
        self.assertIn("bytes = 64, mode_at = 0, allowed_at = 4, magic_at = 8", self.text)
        self.assertIn("committed_at = 52", self.text)

    def test_the_cave_moved_unchanged(self):
        self.assertEqual(cave_bytes(self.text, "ln_commit"), cave_bytes(DIVE_SITE.read_text(encoding="utf-8"),
                                                                       "dv_commit"))


class InstalledExe(unittest.TestCase):
    def test_site_once_at_the_order_update(self):
        if not EXE.is_file():
            self.fail(f"the installed exe is a required input: {EXE}")
        self.assertEqual(land.check_exe(EXE), 0x1430FD85B)


LUA_HARNESS = r"""
local MOD, CASE = arg[1], arg[2]
package.path = MOD .. "/?.lua;" .. package.path
local mem, allocs = {}, 0
local mr = {}
function mr.game_alloc(n) allocs = allocs + 1; return 0x7000 + allocs * 0x1000 end
function mr.write(p, off, s) for i = 1, #s do mem[p + off + i - 1] = s:byte(i) end end
function mr.read(p, off, n)
    local t = {}
    for i = 0, n - 1 do t[#t + 1] = string.char(mem[p + off + i] or 0) end
    return table.concat(t)
end
function mr.uint32(v) return string.char(v % 256, math.floor(v / 256) % 256, math.floor(v / 65536) % 256,
    math.floor(v / 16777216) % 256) end
function mr.add(p, n) return p + n end
function mr.tostring(p) return string.format("%016X", p) end
function mr.is_null(p) return p == nil or p == 0 end
local installed_buf, given_seen = nil, nil
-- [PATCH-906 2026-12-08, D77] the full mod's dive site table: the repository holds it, the control pack does not.
-- Every case but "full" hides it (as in a game with only the control pack); "full" loads the real file.
if CASE ~= "full" then
    package.preload["script/campaign/flyer_dive/data/dive_site"] = function() error("not in this pack set") end
end
local patched = 0
function mr.patcher(owner)
    patched = patched + 1
    local h = {}
    function h:sites(entries)
        local api = {}
        function api.found(name) return CASE ~= "missing" end
        function api.why(name) return "pattern found 0 times" end
        function api.address(name) return 0x1430fd85b end
        function api.cave_value(name, key) return key == "buf" and installed_buf or nil end
        function api.install_feature(feature, given)
            given_seen = given
            installed_buf = given.ln_commit.buf
            return true
        end
        return api
    end
    return h
end
_G.memreader_plus = mr
local land = require("script/campaign/flyer_dive/lib/land")
local buf, why = land.install(print)
if not buf then
    print("REFUSED " .. tostring(why))
    print(("PATCHED %d ALLOCS %d PREPARED %s"):format(patched, allocs, tostring(land.prepare(print))))
    return
end
print(("BUF %X MAGIC %s RESUME %X"):format(buf, mr.read(buf, 8, 8), given_seen.ln_commit.resume))
mr.write(buf, 52, mr.uint32(7))
land.arm(buf)
local c = land.counters(buf)
print(("ARMED mode %d committed %d"):format(c.mode, c.committed))
mr.write(buf, 52, mr.uint32(3))
print(("COUNT %d"):format(land.counters(buf).committed))
land.pass_through(buf)
print(("OFF mode %d"):format(land.counters(buf).mode))
"""


class LandModule(unittest.TestCase):
    def run_lua(self, case):
        luajit = shutil.which("luajit")
        if not luajit:
            self.fail("luajit is a required input for this check")
        with tempfile.TemporaryDirectory() as td:
            harness = Path(td) / "h.lua"
            harness.write_text(LUA_HARNESS, encoding="utf-8")
            res = subprocess.run([luajit, str(harness), str(MOD_DIR), case], capture_output=True, text=True,
                                 timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout

    def test_install_arm_count_off(self):
        out = self.run_lua("ok")
        self.assertIn("MAGIC FLYLND01 RESUME 1430FD867", out)
        self.assertIn("ARMED mode 1 committed 0", out)
        self.assertIn("COUNT 3", out)
        self.assertIn("OFF mode 0", out)

    def test_refused_when_the_site_is_not_found(self):
        out = self.run_lua("missing")
        self.assertIn("REFUSED", out)
        self.assertIn("ln_commit not usable: pattern found 0 times", out)

    def test_stands_down_when_the_full_mod_is_loaded(self):
        """[PATCH-906 2026-12-08, D77] with the full mod's dive site table loadable, the bobbing fix installs nothing,
        asks memreader for nothing, allocates nothing, and says why without an ERROR line."""
        out = self.run_lua("full")
        self.assertIn("REFUSED standing down: Flying Charge Overhaul is loaded and already contains this fix", out)
        self.assertIn("PATCHED 0 ALLOCS 0 PREPARED nil", out)
        self.assertNotIn("ERROR", out)


class Entries(unittest.TestCase):
    def test_battle_entry_lines(self):
        text = (MOD_DIR / "script/battle/mod/flyer_land.lua").read_text(encoding="utf-8")
        for needle in ('local LOG_FILE = "flyer_land.txt"', 'record(("BATTLE mp=%s campaign=%s %s")',
                       'record("NOW " .. line)', 'record("END " .. counts(c))',
                       '"script/campaign/flyer_dive/lib/land"'):
            with self.subTest(needle=needle):
                self.assertIn(needle, text)
        self.assertNotIn("takeoff", text.split("\n", 8)[-1])

    def test_campaign_entry_agrees_on_its_own_feature(self):
        text = (MOD_DIR / "script/campaign/mod/flyer_land.lua").read_text(encoding="utf-8")
        self.assertIn('local FEATURE = land.feature() or "land"', text)
        self.assertIn('"flyer_land_first_turn"', text)

    def test_control_pack_ships_land_only_when_asked(self):
        without, _i = mini.control_pack_entries(mini.GAME_DIR / "db.pack")
        with_land, info = mini.control_pack_entries(mini.GAME_DIR / "db.pack", with_land=True)
        p0, p1 = [p for p, _d in without], [p for p, _d in with_land]
        for rel in mini.LAND_SCRIPTS:
            with self.subTest(rel=rel):
                self.assertNotIn(rel, p0)
                self.assertEqual(p1.count(rel), 1)
        self.assertEqual(info["n_land"], 4)


if __name__ == "__main__":
    unittest.main()
