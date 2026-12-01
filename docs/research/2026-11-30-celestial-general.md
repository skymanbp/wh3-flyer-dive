# The Celestial General's flying mounts (D73, 2026-11-30)

Report under the owner's ruling D73: reproduce a player's report in the game before changing anything.

## The report

VEZNAN Ganlanodel on the Workshop page, 2026-11-30: 「昊天将军的第三还是第四个坐骑会失去地上冲锋的能力 然后一直在天上飞和试图落地
几乎无法追逃 … 大概一周前出现此情况」 (since about the 2026-11-23 update). The comments were read with
`mod/tools/workshop/dump.py` (90 comments; with `PYTHONIOENCODING=utf-8`, the Windows console's GBK encoding cannot
print some of them).

His mounts, from the installed `land_units` / `mounts` / `battle_entities` tables: on foot, Cathayan horse, jade longma
(`wh3_main_cth_mnt_jade_longma_hero` -> entity `wh_main_flying_pegasus_hero_blood`, fly speed 10.5, medium), celestial
lion (`wh3_dlc24_cth_mnt_celestial_lion` -> entity `wh3_dlc24_cth_mon_celestial_lion`, fly speed 8.5, very large).
Both flying mounts are under the dive rules (`air_dive_rules.FLYER_CHARGE_SPEEDS`).

## Battles

All on the test standard with the `recharge` scenario (attack at 4.3 s; 60 m back at 46.3 s and 78.3 s; attack again
at 54.3 s and 86.3 s), the recharge recorder (`mod/tools/probes/recharge_probe.lua`) in its own pack. "Mod" is the
published pack rebuilt from `main` 88904d5 with the movement recorder: its 172 entries are byte-identical to the
installed Workshop copy, plus the recorder. Runs in `D:/Projects/.worktrees/wh3-flyer-dive/runs/` (deleted with the lane).

| battle | pack | lanes | target |
|---|---|---|---|
| `cmt_live` | mod | 3 general on longma, 3 general on lion, celestial lion, jade longma riders | swordsmen |
| `cmt_vanilla` | movement recorder only | same | swordsmen |
| `cmt_xb_rule` | mod + take-off recorder, take-off rule answering (`pin_probe.cfg` mode 1) | 5 general on lion, celestial lion, 2 general on longma | crossbowmen |
| `cmt_xb_norule` | same pack, the game's own engaged check answering (mode 2) | same | crossbowmen |

Two earlier tries of the last pair with a Bretonnian peasant mob as the target (`cmt_rout_rule`, `cmt_rout_norule`)
crashed while loading, both at `Warhammer3.exe+0x2E40ADD` (0xC0000005), before any battle script wrote a line. The only
other change from the clean runs was the take-off recorder, a battle script that had not started; the crash cause was
not proven further. With an Empire target the same packs ran clean.

## Results

- **Every lane reached its target on every order in all four battles** (`recharge_report.py`: within 12 m or in melee;
  24 of 24 orders per battle).
- Seconds a flyer spent on the ground in flight movement faster than 3 m/s (the state of a flyer that is trying to
  take off; first entity of each unit, from the recorder's P lines):

| unit | `cmt_live` | `cmt_vanilla` |
|---|---|---|
| general on longma (3 lanes) | 17.9, 12.9, 13.9 | 8.3, 14.5, 11.9 |
| general on lion (3 lanes) | 42.8, 22.3, 12.5 | 17.2, 18.0, 14.3 |
| celestial lion | 13.3 | 4.6 |

| unit | `cmt_xb_rule` | `cmt_xb_norule` |
|---|---|---|
| general on lion (5 lanes) | 33.1, 32.8, 10.4, 34.6, 26.4 | 35.0, 34.5, 22.4, 31.3, 23.8 |
| celestial lion | 20.0 | 21.3 |
| general on longma (2 lanes) | 10.0, 35.1 | 5.2, 6.9 |

- One episode in `cmt_live` lane 5 (general on lion, first charge): after its slide through the swordsmen (21 m from
  its first hold), the general ran on the ground at 9.5 m/s in flight movement for about 10 s, 20-38 m from the target
  unit's centre, flagged in melee while the target was not fighting it; the vanilla lane at that time stood about 8 m
  from the target, both in melee. The same state appears in the vanilla game and with the take-off rule off, at
  comparable lengths.

## Reading

- Not reproduced: no lane lost its ability to reach its target, with or without the mod.
- The take-off rule (D3 / D37) is not the cause of the time spent trying to take off: with the rule off, the same
  units spend the same time in that state (second table). The switch took effect: the take-off recorder's last S line
  reads `held=2972 free=3808` in `cmt_xb_rule` (mode 1) and `held=0 free=0` in `cmt_xb_norule` (mode 2).
- Not tested: a campaign battle, the AI controlling the general, a chase over a long distance, terrain; one battle per
  arm, so differences of a few seconds are within the spread between lanes of the same unit.
