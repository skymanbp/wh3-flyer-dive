"""AIR-DIVE-MP-DIVE-W1 (2026-11-12, CONTENT_LEDGER §C8-61): the flyer physics
dive's site table.

The rule -- a flyer that lands from a charge keeps its speed and only the
bodies it hits slow it -- is eleven code caves (three since AIR-DIVE-MP-DIVE-W1,
five call-site caves since AIR-DIVE-RELEASE-W1, the
contact-engage cave dv_contact, the blocked-stop call-site cave dv_settle
and the landing-commit call-site cave dv_commit since AIR-DIVE-BRACE-W1). Their source, emulator check
and sites live in ``pipelines/dive_cave_asm.py``; what ships is the generated
data module ``data/dive_site.lua``. These checks pin the join:

* the committed table was generated from the current cave source;
* it names every cave, every resume offset and call-site read, and no entry
  the tool does not know;
* every pattern is one memreader Plus accepts (its own length limit, read
  from the vendored loader);
* the installed game holds every cave site exactly once with the stolen bytes.
The installed exe is a required input (§A14.4): without it the last check
refuses rather than passing. The emulator check (keystone + unicorn) runs in
dive_cave_asm.py before it writes the table; it is not repeated here.
"""
import os
import re
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
TOOLS_DIR = TESTS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
import rolepath  # noqa: E402,F401 -- because it puts the role dirs on sys.path
import dive_cave_asm  # noqa: E402 -- because rolepath above puts pipelines/ on sys.path
import dive_cost_asm  # noqa: E402 -- same reason ([D15 stage 5] it writes the shipped table)
from cave_site_cases import loader_pattern_limit, read_site_text  # noqa: E402 -- because it follows the sys.path bootstrap above (TEST-REPAIR-1113: one home)

MOD_DIR = TOOLS_DIR.parent
SITE_FILE = MOD_DIR / dive_cave_asm.SITE_LUA
GAME_EXE = Path(os.environ.get("WH3_GAME_EXE", str(dive_cave_asm.EXE)))


def site_text():
    return read_site_text(SITE_FILE)


class DiveSiteTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = site_text()

    def test_generated_from_the_current_cave_source(self):
        self.assertTrue(dive_cave_asm.check_site_file(MOD_DIR))

    def test_names_every_cave_and_nothing_else(self):
        named = re.findall(r"name = '([a-z_]+)', feature = '([a-z_]+)', kind = '([a-z]+)'", self.text)
        # [D31] + dv_brace; [D51] + dv_reflect (D15's facing anchor and dv_cost removed)
        self.assertEqual(named, [(n, dive_cave_asm.FEATURE, "cave") for n in dive_cave_asm.CAVES]
                         + [("dv_brace", dive_cave_asm.FEATURE, "cave"), ("dv_reflect", dive_cave_asm.FEATURE, "cave")])
        self.assertIn(f"    owner = '{dive_cave_asm.OWNER}',", self.text.splitlines())
        # [PATCH-906 2026-12-08] dv_through replaces CA's 9.0.6 block, 37 bytes (29 on 9.0.5)
        self.assertIn("    resume_at = { dv_through = 37, dv_engage = 11, dv_reorder = 8, dv_reorder_move = 10, "
                      "dv_attack_move = 17, dv_tick_move = 11, dv_settle = 14, dv_commit = 12, dv_spent = 8, dv_brace = 26, "
                      "dv_reflect = 5 },", self.text.splitlines())
        # [D66 addendum] dv_spent calls dv_keep's site: the installer checks the distance; [PATCH-906 2026-12-08]
        # 9.0.6.0: 0x1430f9828 - 0x143023859 (9.0.5: 0x14308b420 - 0x143050269 = 242103)
        self.assertIn("    distances = { { from = 'dv_spent', to = 'dv_keep', bytes = 876495 } },", self.text.splitlines())
        self.assertNotIn("facing", self.text)
        self.assertIn("            at = 14, expect = 'F3 44 0F 59 C7',", self.text.splitlines())
        # [AIR-DIVE-RELEASE-W1] each call-site cave names the call it replaces
        for name, site in dive_cave_asm.CALL_SITES.items():
            with self.subTest(cave=name):
                self.assertIn(f"            reads = {{ orig = {{ type = 'call', at = {site['call_at']} }} }},",
                              self.text.splitlines())

    def test_patterns_fit_the_loader(self):
        limit = loader_pattern_limit()
        patterns = {name: spec[0] for name, spec in dive_cave_asm.CAVES.items()}
        patterns.update({"dv_brace": dive_cost_asm.brace.SITE, "dv_reflect": dive_cost_asm.reflect.SITE})
        for name, pattern in patterns.items():
            with self.subTest(cave=name):
                tokens = pattern.split()
                self.assertLessEqual(len(tokens), limit)
                self.assertNotEqual(tokens[0], "??")

    def test_installed_exe_holds_each_site_once(self):
        if not GAME_EXE.is_file():
            raise RuntimeError(f"required input missing: installed game exe {GAME_EXE}")
        found = dive_cost_asm.check_exe(GAME_EXE)
        self.assertEqual(sorted(found), sorted(list(dive_cave_asm.CAVES) + ["dv_brace", "dv_reflect"]))
        self.assertEqual({k: found[k] for k in ("dv_brace", "dv_reflect")}, dive_cost_asm.EXE_SITES)

    def test_through_replaces_cas_whole_block_and_nothing_jumps_in(self):
        """[PATCH-906 2026-12-08] dv_through on 9.0.6.0 replaces the 37 bytes CA rewrote (0x1431052f3): the block
        decodes to CA's rule, and no jump or call from outside the block lands inside it (byte scan over every code
        section; the block's own two inner jumps are seen, so the scan is not blind)."""
        if not GAME_EXE.is_file():
            raise RuntimeError(f"required input missing: installed game exe {GAME_EXE}")
        import capstone
        import numpy as np
        import pefile
        site = dive_cost_asm.check_exe(GAME_EXE)["dv_through"]
        pe = pefile.PE(str(GAME_EXE), fast_load=True)
        image = pe.OPTIONAL_HEADER.ImageBase
        n = dive_cave_asm.CAVES["dv_through"][3]
        md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
        got = [f"{i.mnemonic} {i.op_str}" for i in md.disasm(pe.get_data(site - image, n), site)]
        self.assertEqual(got, ["mov eax, dword ptr [r9 + 0x104]", "mov r10, r9", "dec eax", "cmp eax, 1",
                               "mov al, byte ptr [rdi + 0xc4]", f"ja {site + 0x1b:#x}", "test al, 8",
                               f"je {site + 0x22:#x}", "mov r8b, bl", "test al, 2", f"je {site + n:#x}",
                               "mov r8b, 1"])
        lo, hi, hits = site + 1, site + n - 1, []
        for s in pe.sections:
            if not s.Characteristics & 0x20000000:
                continue
            a = np.frombuffer(s.get_data(), dtype=np.uint8)
            va0, m = image + s.VirtualAddress, len(a) - 6
            b0, b1 = a[:m], a[1:m + 1]

            def rel32(p):
                v = (a[p].astype(np.int64) | (a[p + 1].astype(np.int64) << 8) | (a[p + 2].astype(np.int64) << 16)
                     | (a[p + 3].astype(np.int64) << 24))
                return np.where(v >= 1 << 31, v - (1 << 32), v)
            for p, size in ((np.nonzero((b0 == 0xE8) | (b0 == 0xE9))[0].astype(np.int64), 5),
                            (np.nonzero((b0 == 0x0F) & (b1 >= 0x80) & (b1 <= 0x8F))[0].astype(np.int64), 6),
                            (np.nonzero(((b0 >= 0x70) & (b0 <= 0x7F)) | (b0 == 0xEB))[0].astype(np.int64), 2)):
                if size == 2:
                    r = a[p + 1].astype(np.int64)
                    dest = va0 + p + 2 + np.where(r >= 128, r - 256, r)
                else:
                    dest = va0 + p + size + rel32(p + size - 4)
                sel = (dest >= lo) & (dest <= hi)
                hits += [(int(va0 + x), int(y)) for x, y in zip(p[sel], dest[sel])]
        self.assertEqual([h for h in hits if not site <= h[0] < site + n], [])
        self.assertEqual(sorted(hits), [(site + 0x15, site + 0x1b), (site + 0x19, site + 0x22)])


if __name__ == "__main__":
    unittest.main()
