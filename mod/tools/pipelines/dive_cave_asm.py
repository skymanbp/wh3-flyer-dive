"""Flyer physics dive: the three shipping code caves, their emulator check and
the generated site table. [AIR-DIVE-MP-DIVE-W1 2026-11-12, user rulings
CONTENT_LEDGER §C8-60 / §C8-61]

The rule (§C8-61): a flyer that charges from the air lands moving, keeps its
speed, and only the bodies it hits slow it -- no zeroing at touchdown, no
decelerating clip, no per-type depth. Measured and A/B-tested as test caves in
AIR-DIVE-CONTINUOUS-W1 (tools/pipelines/touchdown_probe_asm.py, §C11 steps
6-8); this file is the shipping subset of those caves without any logger.
Warhammer3.exe 9.0.5 (6ae2a00b); the game's own build check is the site
search (every pattern must match exactly once, with the expected bytes).
[PATCH-906 2026-12-08, D77] Ported to 9.0.6.0 (6b12164d): every site was found again by its pattern except
dv_through, whose block CA rewrote (docs/research/2026-12-08-patch-906.md §C change 1, §P); the call-site
callees, dv_spent's fixed distance and dv_through below are 9.0.6's. The 9.0.5 addresses in the notes below are
kept as the record of where each site was read.

* ``dv_through`` (charge-goal chooser 0x143096e20, 29 bytes replaced): the
  engine gives a charge either the front-rank contact point (an entity in the
  air, +0x104 1 or 2, or a charge order with flag bit 2 -- single-model
  monsters carry it) or the through goal of a ground cavalry charge (target
  position + direction x the engine's own distance). For a flyer (own or
  ridden flight controller +0x128 / +0x2e0) it answers as for a ground
  charge with no flag. No distance is set here.
* ``dv_skip`` (melee attack dispatcher entry 0x143259794): while a flyer is
  in state 30 or 33 (+0x26c; 33 is the one tick every landing passes
  through) and its planar velocity (+0xe0 / +0xe8) is above SKIP_SPEED, no
  contact attack is started (the scalar speeds +0x23c / +0x1c8 read 0 on the
  landing tick, so they are not used).
  [AIR-DIVE-RELEASE-W1 2026-11-13] One exception: a MOVING attack (slot
  484-488, the attack object's word +8) asked for while the flyer is
  genuinely moving -- state 30 or 33 and the scalar speed +0x1c8 at or
  above SKIP_SPEED, which is never so on the landing tick -- goes ahead.
  Measured (test forks S / Q, runs S1_* / Q1_*, then the shipped pack): such
  an attack plays layered on the movement (state 30, slot 484, the flyer
  keeps 10-13 m/s), while a standing attack let through the same way (slot
  457, the manticore at touchdown) turned the flyer into a state-55 action
  and stopped it within 0.4 s. So the dive keeps CA's own charge strike (every renamed table has a
  484 since this lane, air_dive.dive_entries) and still never stands still to
  attack while fast.
* ``dv_keep`` (stop-flight wrapper entry 0x14308b420): under the same test,
  nothing ends a charging flyer's flight movement (the landing state's two
  methods and other movement states call it; after it the flyer is a ground
  mover in state 33 and its speed is gone within 0.1-0.3 s).

* [AIR-DIVE-RELEASE-W1 2026-11-13] five re-path call sites. With the three
  caves above some landings still lost their speed: 0x14307b4b0 (stop flight
  0x14307e438, then a ground re-path 0x143125b54) was called on a fast landed
  flyer. A logger cave at its entry (runs P1 / P2, CONTENT_LEDGER §C11
  AIR-DIVE-RELEASE-W1) named its callers on a fast landed flyer: the melee
  engage approach (a method of the attack behaviour, 0x14326390c; the call at
  0x143263cf5 re-paths the flyer onto its engage point once it is within
  reach of its target) and the charge order's (re)start method (vtable
  0x143ade800 slot 1, 0x143088b84; it re-paths through 0x14307b4b0 itself at
  0x143088d69 or through the ground path-to 0x14307b5b8 at 0x143088db5, which
  ends in 0x14307b4b0), and -- once, on the chimera (run M1_chim) -- the
  attack behaviour's own update (0x143092e88, the call at 0x143093e3c), and
  -- twice, on the griffon knights (run Z2_grif) -- the order's per-tick step
  to a point ahead of its entity (0x14309764c, the ground path-to at
  0x1430977f1). ``dv_engage``, ``dv_reorder``, ``dv_reorder_move``,
  ``dv_attack_move`` and ``dv_tick_move`` replace those five calls: while the mover (the entity or the flyer it
  rides) is ON THE GROUND (+0x104 0) yet still in flight movement (+0x710 not
  0) -- the landed dive and nothing else -- and passes the ``dv_keep`` test
  (state 30 / 33, planar velocity above SKIP_SPEED), the call is not made
  (the method goes on as when its own conditions skip it); otherwise the
  original callee is called with the original arguments. The two extra
  conditions are measured, not cautious: the griffon knights' P2 run showed
  hundreds of these re-paths on flyers walking on the ground (+0x710 0) or
  re-ordered in the air (+0x104 2), and none of those may be held. Once the
  collisions have slowed the flyer, every re-path is vanilla again.

* [AIR-DIVE-BRACE-W1 2026-11-14] ``dv_contact`` (melee-engage 0x143075dd8
  entry, the default vtable slot +0x4b0 -- 33 vtables; batch C showed the
  one override 0x143123338 is not the flyers'). A landed flyer that touched upright
  enemies (braced infantry are not knocked over, so they stay valid) was
  given the melee order (vtable 0x143ade470, +0x324 = 1) and stopped 1-14 m
  in (batch A, CONTENT_LEDGER §C11 AIR-DIVE-BRACE-W1). Two contact paths
  issue it, both through this vfunc: the pairwise collision's contact-engage
  0x14305dcac (stack: pair solver 0x143176c6c -> 0x1430731c8 -> 0x14305dcac)
  and the per-model update's own copy of the same test 0x143090e3c (seen
  once the first was held, batch B). Under the ``dv_engage`` test (landed,
  still in flight movement, fast) the cave returns at once; the collision
  itself (push, knock, collision attack) is untouched, and once the bodies
  hit have slowed the flyer below SKIP_SPEED it engages as vanilla. Counted
  on its own counter (+40; +32 before round 2).
* [AIR-DIVE-BRACE-W1 round 2] ``dv_settle`` (call site 0x143098cd1 in the
  entity vfunc +0x490 0x143098b04, its +0xb28 == 2 branch). With the melee
  order held, a second stop showed up on its own (batch E: wyverns x3, a
  terrorgheist): the movement goal +0x1e0 jumped to the flyer's own position
  with the charge order unchanged, then the 3.0 m/s-per-tick brake. Probe
  batch F logged the writer: stop-at-point 0x1431341b0 (+0x17c = 1, goal =
  the snapped +0x88 position, speed cap +0x180 = 0, +0x188 = 0), called from
  0x143098cd1, the vfunc being called by the entity update at 0x14308e934
  once +0xb20 is set (+0xb28 = 2; after a random delay since +0xb44 it
  settles the entity where it is). Under the ``dv_engage`` test the call is
  not made; the vfunc goes on as when its own timer has not run out, and once
  the flyer is below SKIP_SPEED the stop is vanilla again. Counted (+44).
* [AIR-DIVE-BRACE-W1] a moving state is 30, 33, or 0 on the ground (+0x104
  0): the storm dragon passes through state 0 on its touchdown tick.
* [AIR-DIVE-BRACE-W1 round 3, bounded slide] every hold (dv_skip, dv_keep,
  dv_contact and the call-site caves) holds a landed flyer only within
  SLIDE_RELEASE_M (20 m) of where it was first held (``_window_test``). With
  the holds unbounded the charge never ended: the flyer ran on to the
  through-goal about 48 m past the target, was re-ordered and charged back,
  and was never seen to stop in 8 s (packed A/B on mp_crossroads_flat:
  0/18 stopped, median travel 52.7 m; turn clips and deceleration put back
  changed neither). Past 20 m the hold ends for good (sticky, counted) and
  the engine's own engage / stop / brake take over; dv_through clears the
  entry when the flyer charges again in the air.
* [AIR-DIVE-BRACE-W1 round 4, bobbing] ``dv_commit`` (call site 0x14308f453
  in the order update 0x14308f2xx: the flight controller's re-plan test
  0x14303969c). Follower models of a multi-model flyer climbed back up about
  2 s after the unit's first model landed, in vanilla as much as with our
  caves: the order is re-pathed, the test says re-plan, and the order aborts
  the controller's landing (0x14304cea0: phase 4 / 5 -> 6, climb and go
  round). Probe batch BX1_g1: 28 of 28 approach aborts came from this call,
  0-2.7 m above the landing height. A controller on its landing approach
  within COMMIT_M (5 m) of the landing height is answered "no": the model
  lands, then takes the new path on the ground. Its landing point is moved
  LAND_AHEAD_M past the model's edge when it lies outside the band where the
  controller asks for the landing (0-10 m past the edge): left at the
  charge's through-goal, or put under the model, the request is never sent
  and the model hovers at the landing height (a 0.45 m flicker, probe
  FLB1_g1). Counted (+52).

* [D66 addendum 2026-11-22, spent dive] ``dv_spent`` (call site 0x143050269 in the per-tick executor
  0x143050114: mov rcx,rdi / call 0x143053bd4, the per-model flight update, rdi = the flight controller FC,
  [FC] = its model). Against swordsmen the dragon knocks over, the engine asks nothing for seconds (no
  engage, no stop, no hold call: battles crawl4 / crawl5), so the slide's tests never ran and the model
  stayed in flight movement under the engine's drive, 30 m on. The cave makes the original call, then, for a
  model on the ground (+0x104 0) still in flight movement (+0x710 not 0) that has an entry in the slide table
  (held or ended), calls the stop-flight wrapper 0x14308b420 (dv_keep's site, found as WRAPPER_FROM_RESUME
  past the resume; the site table's distance is checked at install) with rcx = the model. dv_keep answers
  it as it answers the engine's touchdown call: held while fast, still slowing and inside the window,
  otherwise the stop runs and the model is a ground mover; counted (+5188) when it has stopped. The update
  runs every tick for every flyer (crawl5: 494 of 494 ticks).
  [D66 addendum 2] Before that call, a HELD entry's model faster than the slot's lowest speed is set back to it
  (+0xe0 / +0xe8 scaled by lowest / speed, the four scalar speed copies SPEED_COPIES capped at it; counted at
  +5192): the engine's drive may not add speed
  during the slide, so only the bodies hit slow it (battle spent1: the speed-rise end had stopped dragons at
  7-8 m/s, 1-5 m in).
* [D72 2026-11-28, the dive is over] "On the ground, in flight movement, with a slide entry" is not only a landed
  dive: a flyer on the ground that is ordered away or onto a far target is in flight movement (+0x710 4) for
  seconds before it lifts off (HISTORY, the take-off read of 2026-11-12), and its entry stays in the table until its
  next charge IN THE AIR. With the per-tick steps above, a flyer that had dived once had every later take-off ended
  on every tick (an ended entry: the stop-flight call) or its velocity set to the old slide's lowest speed (a held
  entry), so it could not leave the ground again (players' reports, Workshop 2026-11-25 / 2026-11-28). An entry
  now carries a second mark, OVER_BIT (bit 1 of the key): dv_spent sets it when it finds the entry's model on the
  ground OUT of flight movement -- right after the stop it asked for has run, or on a later tick when the engine
  ended the flight some other way. dv_spent (before and after the update) and dv_glide leave an entry that is
  over alone. The hold caves and dv_brace do not look at the mark (an entry that is over is held or released
  as before), and dv_through clears the entry at the next charge in the air.

All twelve only act on entities with a flight controller, so ground units are
untouched; both sides and the AI alike. The caves stay in the game for the
session (memreader Plus never removes a cave); mode 0 makes them pass every
call through, exactly the vanilla behaviour.

Buffer (game_alloc, LAYOUT): +0 u32 mode (1 on), +4 u32 allowed (Lua only:
the campaign's agreement said yes), +8 8 bytes MAGIC, +16 F32 skip speed,
+20 u32 skipped, +24 u32 throughs, +28 u32 kept, +32 u32 engage re-paths held
off, +36 u32 charge-order re-paths held off, +40 u32 melee engages held off,
+44 u32 blocked stops held off, +48 u32 slides ended, +52 u32 landings kept (counters for the battle
log), +64 the slide table (256 x 16 bytes: mover pointer, its | 1 once
released, 0 empty, 2 tombstone; F32 x, F32 z of the first hold; claimed with
lock cmpxchg16b, so the buffer must be 16-byte aligned), 64 + 4096 bytes.

usage (needs keystone-engine + unicorn; a scratch venv is enough):
  python dive_cave_asm.py                 assemble + emulator checks + mutants
  python dive_cave_asm.py --write-site    + write the site table
  python dive_cave_asm.py --check-exe     every site matches once in the exe
/ 物理俯冲的三个发货代码洞（不含记录器）、模拟器检查与位点表生成。
"""
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rolepath  # noqa: F401,E402 -- because importing it puts the role dirs (lib/) on sys.path
import cave_site_text  # noqa: E402 -- because the sys.path line above must run first (TEST-REPAIR-1113: one home)

HERE = Path(__file__).resolve().parent
MOD_DIR = HERE.parent.parent
SITE_LUA = Path("script/campaign/flyer_dive/data/dive_site.lua")
EXE = Path(r"D:/SteamLibrary/steamapps/common/Total War WARHAMMER III/Warhammer3.exe")

BUILD = "6b12164d"      # [PATCH-906 2026-12-08] 9.0.6.0 (was 6ae2a00b, 9.0.5.0)
OWNER, FEATURE = "flyer_dive", "dive"
MODE_AT, ALLOWED_AT, MAGIC_AT, SKIP_SPEED_AT = 0, 4, 8, 16
SKIPPED_AT, THROUGHS_AT, KEPT_AT = 20, 24, 28
ENGAGED_AT, REORDERED_AT = 32, 36            # [AIR-DIVE-RELEASE-W1] re-paths held off
CONTACT_AT, SETTLED_AT = 40, 44              # [AIR-DIVE-BRACE-W1] melee engages / blocked stops held off
# [AIR-DIVE-BRACE-W1 round 3, bounded slide] the hold window (_window_test): slides ended at RELEASED_AT, the
# table at SLIDE_AT (16-byte aligned: lock cmpxchg16b), SLIDE_SLOTS entries of 16 bytes
RELEASED_AT, SLIDE_AT, SLIDE_SLOTS = 48, 64, 256
# [D72] a slide entry's key is the mover's pointer (16-byte aligned: the table hashes on key >> 4) plus two marks in
# its low bits: RELEASED_BIT, the slide has ended (the hold caves pass), and OVER_BIT, the landed dive's flight
# movement has ended (the per-tick steps dv_spent / dv_glide leave the entry alone). 0 is an empty slot and
# exactly 2 a tombstone, so a key is tested for the tombstone before its marks are masked off.
RELEASED_BIT, OVER_BIT = 1, 2
KEY_MASK = -4                                   # a key without its marks
NOT_OVER = -3                                   # a key without the over mark (what the hold caves compare)
# [AIR-DIVE-BRACE-W1 round 4, bobbing] landings kept (dv_commit) counted at COMMITTED_AT; a flight controller
# (entity +0x128): +0 its entity, +0x14 the landing point's height, +0x90 its phase (1 landed, 4 descending,
# 5 final approach, 6 go-around, read from the bob probe, 2026-11-15)
COMMITTED_AT = 52
# [FLYER-FIX-1117] a landed flyer's slide window ends for good at its first melee engage the engine takes
# (CLOSED_AT counts them), and a body the flyer hits that is already in melee with another unit is not
# carried (ENGAGED_BODY_AT counts those contacts): player report "dive or trash" 2026-11-17, a Jade Longma
# unit charged again into a melee it was already in dragged the enemy 20 m back into its own missile line.
CLOSED_AT, ENGAGED_BODY_AT = 56, 60
MELEE_OFF = 0x324                               # an entity's engage state (1 = engaged, 0x143075dd8 sets it)
ORDER_TARGET_OFF = 0x368                        # the entity's order (+0x330) target (+0x38: vfunc +0xc0)
UNIT_OFF = 0x2E8                                # the entity's unit
BODY_OFF = 0x18                                 # melee-engage parameters: the body touched (0x14305ad94)
FC_PHASE_OFF, FC_LAND_Y_OFF, POS_Y_OFF = 0x90, 0x14, 0x8C
FC_LAND_X_OFF, FC_LAND_Z_OFF = 0x10, 0x18          # the landing point's x, z (dv_commit moves it, see LAND_AHEAD_M)
RADIUS_OFF = 0xA0                                  # the entity's radius
# The controller's final approach (0x14301b60c) asks for the landing only while 0 < distance to the landing
# point minus the radius < LAND_EVENT_M (10 m, the constant at 0x14392df18; flag fc +0xa8). dv_commit puts the
# point LAND_AHEAD_M past the model's edge on the line to the old point when it is outside that band, so the
# request is sent and the model sets down a few metres on (probe FLB1_g1, 2026-11-15).
LAND_EVENT_M, LAND_AHEAD_M = 10.0, 5.0
# A model on its landing approach no lower than this above the landing height finishes landing when its
# order is re-pathed: the 28 approach aborts behind the bobbing were 0-2.7 m above it (BX1_g1), and a model
# still high on its descent keeps vanilla's re-plan (a new order mid-descent turns it in the air as before).
COMMIT_M = 5.0
POS_OFF = 0x88                                 # entity position x (+0x88), z (+0x90)
# A landed flyer keeps its speed only within this distance of where it was first held: the target's depth
# (6.5-8.1 m) plus its touchdown distance from the target's centre (5.6-7.8 m) is about 10-12 m (packed
# A/B batch, mp_crossroads_flat, 2026-11-14), so 20 m carries every flyer through the line and a body length
# out the far side; past it the engine's engage / stop / re-path take over and its own deceleration brakes.
SLIDE_RELEASE_M = 20.0
# [D66 2026-11-22] after the slide table: the lowest planar speed (F32) of each slot's flyer since its first hold, and
# the slides ended because the flyer sped up again by more than SLIDE_GAIN above it (u32). 0.5 m/s: in battle crawl1
# a landed dragon's speed jittered +-0.5 m/s while the bodies held it and rose 0.4 m/s per 100 ms tick under the
# engine's drive (HISTORY CRAWL-1122)
SLIDE_V_AT = 64 + 256 * 16
SPED_AT = SLIDE_V_AT + 256 * 4
SLIDE_GAIN = 0.5
# [D66 addendum] flights the per-tick ask ended (dv_spent), after SPED_AT inside the 64 bytes; the wrapper it calls
# is dv_keep's site, WRAPPER_FROM_RESUME bytes past dv_spent's resume (checked by check_exe and at install)
ENDED_AT = SPED_AT + 4
CAPPED_AT = SPED_AT + 8          # [D66 addendum 2] ticks a held slide's speed was set back to its lowest
GLIDED_AT = SPED_AT + 12         # [D71] ticks dv_glide set a held slide's velocity back after the integrator
# [D66 addendum 2] the engine keeps a moving entity's scalar speed in four floats: +0x1c8 and +0x23c this tick's, +0x1a0
# and +0x238 the tick before (battle spent3, 165 samples of five landed dragons: +0x1c8 / +0x23c equal to the speed,
# +0x1a0 / +0x238 one tick behind). Capping +0x1c8 alone (battle spent2) was undone on the next tick: all four are
# capped at the slot's lowest speed.
SPEED_COPIES = (0x1C8, 0x23C, 0x1A0, 0x238)
# [PATCH-906 2026-12-08] 9.0.6.0: dv_spent 0x143023859, the stop-flight wrapper (dv_keep) 0x1430f9828 (9.0.5:
# 0x143050269 / 0x14308b420; distance 242,103 -> 876,495)
SPENT_SITE, SPENT_RESUME_LEN, STOP_WRAPPER = 0x143023859, 8, 0x1430F9828
WRAPPER_FROM_RESUME = STOP_WRAPPER - (SPENT_SITE + SPENT_RESUME_LEN)
SPENT_DISTANCE = STOP_WRAPPER - SPENT_SITE
RIG_BUF = 0x4000                              # the emulator rigs' buffer map: the marked layout (dive_mark_asm) must fit [D66]
BUFFER_BYTES = SPED_AT + 64                   # [AIR-DIVE-BRACE-W1 round 3] + the slide table; [D66] + speeds, counter
MAGIC = b"FLYDIVE3"                           # [FLYER-FIX-1117] two counters more: v2; 3: renamed (RENAME-1118)
SKIP_SPEED = 0.5                      # m/s: below it a landed flyer attacks / stops as vanilla
# [D62 2026-11-22] 0.5, as vanilla cavalry: pushed to about 0.5 m/s by the bodies in front, then engaged (was 2.0,
# from the td_skip test cave, never checked against vanilla; HISTORY AIR-DIVE-CONTINUOUS-W1 / PLOUGH-1121)
# [D64 2026-11-22] the hand-off speed is the flight entity's own walk speed (a flyer held below it by the bodies in
# front is held, and fights), at least SKIP_SPEED (kept as the floor when the record cannot be read: a null
# pointer). The entity's battle_entities record: +0x2d8, its walk_speed at +0x1c (run_speed at +0x20), read in game
# for 18 units of 12 types with six different walk speeds (probe walk2, HISTORY BRACE-ONCE-1122)
ENT_RECORD_OFF, REC_WALK_OFF = 0x2D8, 0x1C
FC_OFF, PARENT_OFF, LAYER_OFF, FLAGS_OFF = 0x128, 0x2E0, 0x104, 0xC4
STATE_OFF, VEL_OFF = 0x26C, 0xE0
# [D71, battle integ1] what the velocity integrator 0x14314e560 leaves on the entity: +0x118 / +0x11c the drive's
# planar momentum (mass x the speed it drives to), +0xb4 the mass
DRIVE_OFF, MASS_OFF = 0x118, 0xB4
FLYMODE_OFF = 0x710                   # [AIR-DIVE-RELEASE-W1] 0 = a ground mover
MOVING_STATES = (30, 33)
# [AIR-DIVE-BRACE-W1 2026-11-14] state 0 counts as moving only on the ground (+0x104 0): the storm
# dragon's touchdown tick (runs A1_storm, CONTENT_LEDGER §C11 AIR-DIVE-BRACE-W1)
LANDED_IDLE_STATE = 0
SPEED_OFF = 0x1C8                     # [AIR-DIVE-RELEASE-W1] scalar speed (0 on the landing tick)
MOVING_ATTACK_SLOTS = (484, 488)      # MOVING_ATTACK_1..5: these may start while fast
BUF_PLACEHOLDER = 0x1122334455667788
RESUME_PLACEHOLDER = 0x8877665544332211
ORIG_PLACEHOLDER = 0x2233445566778899       # the original callee of a call-site cave

# name: (pattern, at, stolen bytes, resume offset after the site or None)
CAVES = {
    # [PATCH-906 2026-12-08] 9.0.6.0 0x1431052f3, CA's rewritten block (37 bytes; 9.0.5 was 29 at 0x143096e20):
    # mov eax,[r9+0x104] / mov r10,r9 / dec eax / cmp eax,1 / mov al,[rdi+0xc4] / ja ground / test al,8 / je front /
    # ground: mov r8b,bl / test al,2 / je done / front: mov r8b,1 / done: (0x143105318). r10 is read later
    # (0x143105485 mov rcx,r10); eax and the flags are dead after it (movzx eax,r8b; no flag read before a write)
    "dv_through": ("41 8B 81 04 01 00 00 4D 8B D1 FF C8 83 F8 01 8A 87 C4 00 00 00 77 04 A8 08 74 07 44 8A C3 "
                   "A8 02 74 03 41 B0 01", 0, "41 8B 81 04 01 00 00 4D 8B D1", 37),
    "dv_skip": ("48 8B C4 48 89 58 08 48 89 70 10 48 89 78 18 4C 89 68 20 55 41 56 41 57 48 8B EC "
                "48 83 EC 40 48 8B 41 08 48 8B F9", 0, "48 8B C4 48 89 58 08", None),
    "dv_keep": ("40 53 48 83 EC 20 33 D2 48 8B D9 E8 08 30 FF FF 33 D2 48 8B CB",
                0, "40 53 48 83 EC 20 33 D2", None),
    # [AIR-DIVE-RELEASE-W1] 0x143263cef: movaps xmm2,xmm7 / mov rdx,rax / call 0x14307b4b0
    "dv_engage": ("0F 28 D7 48 8B D0 E8 ?? ?? ?? ?? 4C 8D 9C 24 A0 00 00 00",
                  0, "0F 28 D7 48 8B D0 E8", 11),
    # 0x143088d66: mov r9d,esi / call 0x14307b4b0 (then jmp 0x143088dba, left in place)
    "dv_reorder": ("44 8B CE E8 ?? ?? ?? ?? EB 4A F3 0F 10 87 9C 00 00 00",
                   0, "44 8B CE E8", 8),
    # 0x143088db0: movss [rbp+0x14],xmm0 / call 0x14307b5b8 (rcx = rdi, the order)
    "dv_reorder_move": ("F3 0F 11 45 14 E8 ?? ?? ?? ?? 48 8B 8F A8 00 00 00 48 85 C9",
                        0, "F3 0F 11 45 14 E8", 10),
    # 0x143093e30: movaps xmm2,xmm6 / mov rdx,rax / mov rcx,rsi / xor r9d,r9d /
    # call 0x14307b4b0 (then jmp 0x1430939af, left in place)
    "dv_attack_move": ("0F 28 D6 48 8B D0 48 8B CE 45 33 C9 E8 ?? ?? ?? ?? E9",
                       0, "0F 28 D6 48 8B D0 48 8B CE 45 33 C9 E8", 17),
    # 0x1430977eb: movss [rsp+0x74],xmm3 / call 0x14307b5b8 (rcx = rbx, the order) --
    # the order's per-tick step to a point ahead of its entity (0x14309764c,
    # called from the order update at 0x14308f3f5)
    "dv_tick_move": ("F3 0F 11 5C 24 74 E8 ?? ?? ?? ?? 0F 28 74 24 50 0F 28 7C 24 40",
                     0, "F3 0F 11 5C 24 74 E8", 11),
    # [AIR-DIVE-BRACE-W1] 0x143075dd8 entry: melee-engage (rcx = the entity that engages, rdx = the
    # parameters), the default vtable slot +0x4b0 (33 vtables; one class overrides it with
    # 0x143123338, which calls this). Both contact paths reach it: the pairwise collision's
    # contact-engage 0x14305dcac (call at 0x14305ddd8) and the per-model update's copy 0x143090e3c
    # (0x1430912de)
    "dv_contact": ("48 89 5C 24 08 48 89 74 24 10 57 48 83 EC 20 8B 81 24 03 00 00 48 8B F2 48 8B D9 85 C0 74 2F",
                   0, "48 89 5C 24 08 48 89 74 24 10", None),
    # [AIR-DIVE-BRACE-W1 round 2] 0x143098cc8: mov rdx,rax / xor r8d,r8d / mov rcx,rdi /
    # call 0x1431341b0 (then jmp 0x143098cdb, left in place) -- in the entity vfunc +0x490
    # 0x143098b04, the +0xb28 == 2 branch: stop at the current position (goal +0x1e0 = the snapped
    # +0x88 position, speed cap +0x180 = 0, +0x17c = 1)
    "dv_settle": ("48 8B D0 45 33 C0 48 8B CF E8 ?? ?? ?? ?? EB 03 45 8A FD 48 8B CF",
                  0, "48 8B D0 45 33 C0 48 8B CF E8", 14),
    # [AIR-DIVE-BRACE-W1 round 4] 0x14308f453: mov r8,[rbx+0x38] / mov rcx,rdi / call 0x14303969c (the flight
    # controller rdi: re-plan for the order's new path?), then test al,al / je -- in the order update
    # 0x14308f2xx; on yes the order aborts the controller's landing (0x14304cea0 at 0x14308f474)
    "dv_commit": ("4C 8B 43 38 48 8B CF E8 ?? ?? ?? ?? 84 C0 74 1A 33 D2 44 89 7B 30",
                  0, "4C 8B 43 38 48 8B CF E8", 12),
    # [D66 addendum] 0x143050269: mov rcx,rdi / call 0x143053bd4 (the per-model flight update; the one jump in,
    # 0x143050258, lands on the first byte), in the per-tick executor 0x143050114
    "dv_spent": ("48 8B CF E8 ?? ?? ?? ?? 8B 05 ?? ?? ?? ?? 0F 57 C9 48 8B 13",
                 0, "48 8B CF E8", SPENT_RESUME_LEN),
    # [D71] 0x14310776a: movss xmm10,[rbx+0xe0] -- in the per-entity movement update 0x143107624 (rbx = the entity),
    # the first read of the velocity after its integrator 0x14314e560 (0x143107704); no jump lands inside the range
    "dv_glide": ("F3 0F 11 8B CC 01 00 00 F3 44 0F 10 93 E0 00 00 00 F3 44 0F 10 83 E8 00 00 00 48 85 C9",
                 8, "F3 44 0F 10 93 E0 00 00 00", None),
}
# [AIR-DIVE-RELEASE-W1] call-site caves: where the original call's rel32 sits
# (memreader Plus ``reads``), the callee it must name, the instructions the
# cave redoes before the call, the mover's entity and its counter. Every
# jump into these functions that lands in a replaced range lands on its
# first byte (checked statically: 0x143088cb5 -> 0x143088d66,
# 0x143263c29 -> 0x143263cef; none into 0x143093e30..0x143093e40 or
# 0x1430977eb..0x1430977f5).
# [PATCH-906 2026-12-08] callees on 9.0.6.0 (out/site_check.txt): stop + re-path 0x1430e98b4 (9.0.5 0x14307b4b0),
# ground path-to 0x1430e99bc (0x14307b5b8), stop-at-point 0x142f75dec (0x1431341b0), the re-plan test 0x14300cd7c
# (0x14303969c), the per-model flight update 0x1430272cc (0x143053bd4); all byte-identical functions (§C)
CALL_SITES = {
    "dv_engage": {"call_at": 6, "callee": 0x1430E98B4, "entity": "rcx", "counter": ENGAGED_AT,
                  "pre": "    movaps xmm2, xmm7\n    mov rdx, rax\n"},
    "dv_reorder": {"call_at": 3, "callee": 0x1430E98B4, "entity": "rcx", "counter": REORDERED_AT,
                   "pre": "    mov r9d, esi\n"},
    "dv_reorder_move": {"call_at": 5, "callee": 0x1430E99BC, "entity": "qword ptr [rdi + 8]",
                        "counter": REORDERED_AT, "pre": "    movss dword ptr [rbp + 0x14], xmm0\n"},
    "dv_attack_move": {"call_at": 12, "callee": 0x1430E98B4, "entity": "rsi", "counter": ENGAGED_AT,
                       "pre": "    movaps xmm2, xmm6\n    mov rdx, rax\n    mov rcx, rsi\n    xor r9d, r9d\n"},
    "dv_tick_move": {"call_at": 6, "callee": 0x1430E99BC, "entity": "qword ptr [rbx + 8]",
                     "counter": REORDERED_AT, "pre": "    movss dword ptr [rsp + 0x74], xmm3\n"},
    "dv_settle": {"call_at": 9, "callee": 0x142F75DEC, "entity": "rdi", "counter": SETTLED_AT,
                  "pre": "    mov rdx, rax\n    xor r8d, r8d\n    mov rcx, rdi\n"},
    # [AIR-DIVE-BRACE-W1 round 4] not a skip on speed: commit_source (its own test, al = 0 when it skips)
    "dv_commit": {"call_at": 7, "callee": 0x14300CD7C, "entity": "rcx", "counter": COMMITTED_AT,
                  "pre": "    mov r8, qword ptr [rbx + 0x38]\n    mov rcx, rdi\n", "kind": "commit"},
    # [D66 addendum] not a skip: the call is always made, then spent_source asks the stop-flight wrapper
    "dv_spent": {"call_at": 3, "callee": 0x1430272CC, "entity": "qword ptr [rdi]", "counter": ENDED_AT,
                 "pre": "    mov rcx, rdi\n", "kind": "spent"},
}


def _fast_test(ent):
    """Flags after: 'jbe pass' skips unless ent is in a moving state and its
    planar velocity is above the skip speed (r10 = buffer; xmm0/1 saved).
    [AIR-DIVE-BRACE-W1] A moving state is 30, 33, or LANDED_IDLE_STATE (0)
    on the ground (+0x104 0) -- the storm dragon's touchdown tick.
    [D64] The skip speed is max(SKIP_SPEED, the entity's walk speed): its record (+0x2d8) +0x1c; a null record
    leaves SKIP_SPEED. rax is saved around the read."""
    if ent == "rax":
        raise SystemExit("[dive_cave_asm] REFUSING: _fast_test uses rax for the record")
    return f"""
    cmp dword ptr [{ent} + {STATE_OFF:#x}], {MOVING_STATES[0]}
    je moving
    cmp dword ptr [{ent} + {STATE_OFF:#x}], {MOVING_STATES[1]}
    je moving
    cmp dword ptr [{ent} + {STATE_OFF:#x}], {LANDED_IDLE_STATE}
    jne pass
    cmp dword ptr [{ent} + {LAYER_OFF:#x}], 0
    jne pass
moving:
    lea rsp, [rsp - 32]
    movdqu xmmword ptr [rsp], xmm0
    movdqu xmmword ptr [rsp + 16], xmm1
    movss xmm0, dword ptr [{ent} + {VEL_OFF:#x}]
    mulss xmm0, xmm0
    movss xmm1, dword ptr [{ent} + {VEL_OFF + 8:#x}]
    mulss xmm1, xmm1
    addss xmm0, xmm1
    movss xmm1, dword ptr [r10 + {SKIP_SPEED_AT}]
    push rax
    mov rax, qword ptr [{ent} + {ENT_RECORD_OFF:#x}]
    test rax, rax
    je walkdone
    maxss xmm1, dword ptr [rax + {REC_WALK_OFF:#x}]
walkdone:
    pop rax
    mulss xmm1, xmm1
    comiss xmm0, xmm1
    movdqu xmm0, xmmword ptr [rsp]
    movdqu xmm1, xmmword ptr [rsp + 16]
    lea rsp, [rsp + 32]
    jbe pass
"""


def _planar_speed_of(ent):
    """[D66] xmm0 = the planar speed of ent (sqrt of +0xe0^2 + +0xe8^2); xmm1 is overwritten (the callers save both)"""
    return f"""    movss xmm0, dword ptr [{ent} + {VEL_OFF:#x}]
    mulss xmm0, xmm0
    movss xmm1, dword ptr [{ent} + {VEL_OFF + 8:#x}]
    mulss xmm1, xmm1
    addss xmm0, xmm1
    sqrtss xmm0, xmm0
"""


def _planar_speed():
    """[D66] the planar speed of r9 (_window_test's mover)"""
    return _planar_speed_of("r9")


def _window_test(ent):
    """[AIR-DIVE-BRACE-W1 round 3] After a passed _fast_test: hold only within SLIDE_RELEASE_M of where this
    mover was first held since it last charged in the air. Table at SLIDE_AT, SLIDE_SLOTS x 16 bytes
    (qword key: 0 empty, 2 tombstone, the mover, the mover | 1 = released; dword x, dword z of the first
    hold), open addressing on key >> 4. First sight: claimed with one lock cmpxchg16b (key and point
    together, so no reader sees a key without its point), held. Past the radius: key | 1 (lock or), counted
    at RELEASED_AT, and 'jmp pass'. A released key, or a full table, passes at once. Falls through to the
    hold. Every register and xmm0 / xmm1 come back unchanged. A hold IN THE AIR (+0x104 not 0: dv_keep and
    dv_skip also hold a state-30 flyer on its way down) holds without touching the table, so the window
    starts where the flyer was first held on the ground (an airborne first hold would start it up to a
    dive-length before touchdown). Flags are not kept (every caller sets them again).
    [D66] Inside the radius the hold also needs the flyer to be still slowing down: its planar speed (+0xe0 / +0xe8)
    is kept per slot at SLIDE_V_AT as the lowest since the first hold (written on the claim, lowered on every later
    hold); a speed more than SLIDE_GAIN above that lowest ends the slide for good (key | 1, counted at SPED_AT) --
    bodies only slow a flyer, so a landed flyer speeding up is the engine's drive and the dive's momentum is spent.
    [D72] The over mark (OVER_BIT, dv_spent's) is masked off before the key is compared: an entry that is over is
    still this mover's entry, held or released as its RELEASED_BIT says, never a reason for a second entry."""
    d2 = struct.unpack("<I", struct.pack("<f", SLIDE_RELEASE_M * SLIDE_RELEASE_M))[0]
    gain = struct.unpack("<I", struct.pack("<f", SLIDE_GAIN))[0]
    return f"""
    cmp dword ptr [{ent} + {LAYER_OFF:#x}], 0
    jne wair
    push rax
    push rbx
    push rcx
    push rdx
    push r8
    push r9
    mov r9, {ent}
    lea rsp, [rsp - 32]
    movdqu xmmword ptr [rsp], xmm0
    movdqu xmmword ptr [rsp + 16], xmm1
    mov rax, r9
    shr rax, 4
    and eax, {SLIDE_SLOTS - 1}
    mov r8d, {SLIDE_SLOTS}
    xor ecx, ecx
wprobe:
    mov rdx, rax
    shl rdx, 4
    lea rbx, [r10 + rdx + {SLIDE_AT}]
    mov rdx, qword ptr [rbx]
    cmp rdx, 2
    je wtomb
    and rdx, {NOT_OVER}
    cmp rdx, r9
    je wfound
    xor rdx, 1
    cmp rdx, r9
    je wpass_out
    xor rdx, 1
    jmp wnot_tomb
wtomb:
    test rcx, rcx
    jne wnext
    mov rcx, rbx
    jmp wnext
wnot_tomb:
    test rdx, rdx
    jne wnext
    test rcx, rcx
    jne winsert
    mov rcx, rbx
    jmp winsert
wnext:
    inc eax
    and eax, {SLIDE_SLOTS - 1}
    dec r8d
    jne wprobe
    test rcx, rcx
    je wpass_out
winsert:
    mov r8, rcx
    mov rax, qword ptr [r8]
    mov rdx, qword ptr [r8 + 8]
    mov ecx, dword ptr [r9 + {POS_OFF + 8:#x}]
    shl rcx, 32
    mov ebx, dword ptr [r9 + {POS_OFF:#x}]
    or rcx, rbx
    mov rbx, r9
    lock cmpxchg16b xmmword ptr [r8]
    mov rax, r8
    sub rax, r10
    sub rax, {SLIDE_AT}
    shr rax, 4
{_planar_speed()}    movss dword ptr [r10 + rax*4 + {SLIDE_V_AT}], xmm0
    jmp whold
wfound:
    movss xmm0, dword ptr [r9 + {POS_OFF:#x}]
    subss xmm0, dword ptr [rbx + 8]
    mulss xmm0, xmm0
    movss xmm1, dword ptr [r9 + {POS_OFF + 8:#x}]
    subss xmm1, dword ptr [rbx + 12]
    mulss xmm1, xmm1
    addss xmm0, xmm1
    mov eax, {d2:#x}
    movd xmm1, eax
    comiss xmm0, xmm1
    jb wspeed
    lock or qword ptr [rbx], 1
    lock inc dword ptr [r10 + {RELEASED_AT}]
    jmp wpass_out
wspeed:
    mov rax, rbx
    sub rax, r10
    sub rax, {SLIDE_AT}
    shr rax, 4
{_planar_speed()}    movss xmm1, dword ptr [r10 + rax*4 + {SLIDE_V_AT}]
    comiss xmm0, xmm1
    jae wnot_lower
    movss dword ptr [r10 + rax*4 + {SLIDE_V_AT}], xmm0
    jmp whold
wnot_lower:
    subss xmm0, xmm1
    mov eax, {gain:#x}
    movd xmm1, eax
    comiss xmm0, xmm1
    jbe whold
    lock or qword ptr [rbx], 1
    lock inc dword ptr [r10 + {SPED_AT}]
wpass_out:
    movdqu xmm0, xmmword ptr [rsp]
    movdqu xmm1, xmmword ptr [rsp + 16]
    lea rsp, [rsp + 32]
    pop r9
    pop r8
    pop rdx
    pop rcx
    pop rbx
    pop rax
    jmp pass
whold:
    movdqu xmm0, xmmword ptr [rsp]
    movdqu xmm1, xmmword ptr [rsp + 16]
    lea rsp, [rsp + 32]
    pop r9
    pop r8
    pop rdx
    pop rcx
    pop rbx
    pop rax
wair:
"""


def _window_clear(ent):
    """[AIR-DIVE-BRACE-W1 round 3] dv_through, for a flyer charging IN THE AIR (+0x104 not 0): tombstone the
    mover's slide entry (the mover is its mount when it rides one), so its next landing gets a new window.
    [FLYER-FIX-1117] Not when the charging entity is engaged in melee (+0x324 1): a re-charge out of a melee
    lands with its window closed (_window_close), so it does not drag the enemy it was fighting.
    [D72] The entry is cleared whatever its marks (released, over): the next landing is a new dive."""
    return f"""
    cmp dword ptr [{ent} + {LAYER_OFF:#x}], 0
    je wclr_done
    cmp dword ptr [{ent} + {MELEE_OFF:#x}], 1
    jne wclr_go
    push r11
    mov r11, qword ptr [{ent} + {PARENT_OFF:#x}]
    test r11, r11
    cmove r11, {ent}
{_window_close("r11")}    pop r11
    jmp wclr_done
wclr_go:
    push rax
    push rcx
    push rdx
    push r8
    mov rcx, {ent}
    mov rax, qword ptr [rcx + {PARENT_OFF:#x}]
    test rax, rax
    cmovne rcx, rax
    mov rax, rcx
    shr rax, 4
    and eax, {SLIDE_SLOTS - 1}
    mov r8d, {SLIDE_SLOTS}
wclr_probe:
    mov rdx, rax
    shl rdx, 4
    mov rdx, qword ptr [r10 + rdx + {SLIDE_AT}]
    test rdx, rdx
    je wclr_out
    and rdx, {KEY_MASK}
    cmp rdx, rcx
    jne wclr_next
    mov rdx, rax
    shl rdx, 4
    mov qword ptr [r10 + rdx + {SLIDE_AT}], 2
    jmp wclr_out
wclr_next:
    inc eax
    and eax, {SLIDE_SLOTS - 1}
    dec r8d
    jne wclr_probe
wclr_out:
    pop r8
    pop rdx
    pop rcx
    pop rax
wclr_done:
"""


def _window_close(ent):
    """[FLYER-FIX-1117] End the mover's slide window for good: its entry (held or not yet released) is
    marked released (key | 1, counted once at CLOSED_AT); a mover with no entry gets one, already released,
    so a later ground re-charge in the same landing is never held (the window opens only on a fresh air
    charge, dv_through). A full table is left alone. Every register comes back; flags are not kept.
    [D72] As in _window_test, the over mark is masked off before the key is compared."""
    return f"""
    push rax
    push rbx
    push rcx
    push rdx
    push r8
    push r9
    mov r9, {ent}
    mov rax, r9
    shr rax, 4
    and eax, {SLIDE_SLOTS - 1}
    mov r8d, {SLIDE_SLOTS}
    xor ecx, ecx
cprobe:
    mov rdx, rax
    shl rdx, 4
    lea rbx, [r10 + rdx + {SLIDE_AT}]
    mov rdx, qword ptr [rbx]
    cmp rdx, 2
    je ctomb
    and rdx, {NOT_OVER}
    cmp rdx, r9
    je cfound
    xor rdx, 1
    cmp rdx, r9
    je cout
    xor rdx, 1
    jmp cnot_tomb
ctomb:
    test rcx, rcx
    jne cnext
    mov rcx, rbx
    jmp cnext
cnot_tomb:
    test rdx, rdx
    jne cnext
    test rcx, rcx
    jne cinsert
    mov rcx, rbx
    jmp cinsert
cnext:
    inc eax
    and eax, {SLIDE_SLOTS - 1}
    dec r8d
    jne cprobe
    test rcx, rcx
    je cout
cinsert:
    mov r8, rcx
    mov rax, qword ptr [r8]
    mov rdx, qword ptr [r8 + 8]
    mov ecx, dword ptr [r9 + {POS_OFF + 8:#x}]
    shl rcx, 32
    mov ebx, dword ptr [r9 + {POS_OFF:#x}]
    or rcx, rbx
    mov rbx, r9
    or rbx, 1
    lock cmpxchg16b xmmword ptr [r8]
    jne cout
    lock inc dword ptr [r10 + {CLOSED_AT}]
    jmp cout
cfound:
    lock bts qword ptr [rbx], 0
    jc cout
    lock inc dword ptr [r10 + {CLOSED_AT}]
cout:
    pop r9
    pop r8
    pop rdx
    pop rcx
    pop rbx
    pop rax
"""


def commit_source():
    """[AIR-DIVE-BRACE-W1 round 4, bobbing] dv_commit: redo the two instructions, then answer the re-plan
    test 0x14303969c "no" (al = 0, counted) for a flight controller (rcx) on its landing approach (phase 4
    or 5) whose entity is no more than COMMIT_M above the landing height, and, when the landing point is
    outside the band where the controller asks for the landing (0 < distance - radius < LAND_EVENT_M), move
    it LAND_AHEAD_M past the model's edge on the line to the old point -- otherwise the model hovers at the
    landing height (a 0.45 m flicker for 2.5-3 s: v1 left the point at the charge's through-goal, v2 put it
    under the model, both outside the band). Otherwise call the test with the original arguments. Mode 0:
    always called. Clobbers only what the call may (rax, rcx, r10, r11, xmm0-xmm5, flags)."""
    c = CALL_SITES["dv_commit"]
    bits = struct.unpack("<I", struct.pack("<f", COMMIT_M))[0]
    return f"""
{c["pre"]}    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne pass
    mov eax, dword ptr [rcx + {FC_PHASE_OFF:#x}]
    sub eax, 4
    cmp eax, 1
    ja pass
    mov r11, qword ptr [rcx]
    test r11, r11
    je pass
    movss xmm0, dword ptr [r11 + {POS_Y_OFF:#x}]
    subss xmm0, dword ptr [rcx + {FC_LAND_Y_OFF:#x}]
    mov eax, {bits:#x}
    movd xmm1, eax
    comiss xmm0, xmm1
    ja pass
    movss xmm0, dword ptr [rcx + {FC_LAND_X_OFF:#x}]
    subss xmm0, dword ptr [r11 + {POS_OFF:#x}]
    movss xmm1, dword ptr [rcx + {FC_LAND_Z_OFF:#x}]
    subss xmm1, dword ptr [r11 + {POS_OFF + 8:#x}]
    movaps xmm2, xmm0
    mulss xmm2, xmm2
    movaps xmm3, xmm1
    mulss xmm3, xmm3
    addss xmm2, xmm3
    sqrtss xmm2, xmm2
    movss xmm3, dword ptr [r11 + {RADIUS_OFF:#x}]
    movaps xmm4, xmm2
    subss xmm4, xmm3
    xorps xmm5, xmm5
    comiss xmm4, xmm5
    jbe ahead
    mov eax, {struct.unpack("<I", struct.pack("<f", LAND_EVENT_M))[0]:#x}
    movd xmm5, eax
    comiss xmm4, xmm5
    jb inband
ahead:
    mov eax, {struct.unpack("<I", struct.pack("<f", 1e-3))[0]:#x}
    movd xmm5, eax
    comiss xmm2, xmm5
    jbe inband
    mov eax, {struct.unpack("<I", struct.pack("<f", LAND_AHEAD_M))[0]:#x}
    movd xmm5, eax
    addss xmm5, xmm3
    divss xmm5, xmm2
    mulss xmm0, xmm5
    addss xmm0, dword ptr [r11 + {POS_OFF:#x}]
    movss dword ptr [rcx + {FC_LAND_X_OFF:#x}], xmm0
    mulss xmm1, xmm5
    addss xmm1, dword ptr [r11 + {POS_OFF + 8:#x}]
    movss dword ptr [rcx + {FC_LAND_Z_OFF:#x}], xmm1
inband:
    lock inc dword ptr [r10 + {COMMITTED_AT}]
    xor eax, eax
    jmp back
pass:
    mov rax, {ORIG_PLACEHOLDER:#x}
    call rax
back:
    mov r11, {RESUME_PLACEHOLDER:#x}
    jmp r11
"""


def _set_speed_copies():
    """[D71] each of SPEED_COPIES = xmm3 (the slot's lowest): the ground charge target the flight update wrote is
    replaced by the slide's own speed (D66 addendum 2 only lowered them)"""
    return "".join(f"""    movss dword ptr [rcx + {off:#x}], xmm3
""" for off in SPEED_COPIES)


def _spent_pre():
    """[D71] Before the flight update: for the FC's model ([rdi]) on the ground, in flight movement, with a flight
    controller and a held slide entry, lower the slot's lowest to the model's planar speed now (only the pair solver
    has changed the velocity since the last tick). Volatile registers only (rax, rdx, r8-r11, xmm0, xmm1); the
    call's own argument rcx is set after. Labels and registers differ from the post-call block on purpose.
    [D72] Not for an entry that is over (OVER_BIT): flight movement on the ground after the dive has ended is the
    engine's own take-off, and a flyer waiting to lift off stands still -- the lowest must not fall to that."""
    return f"""    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne pcall
    mov rdx, qword ptr [rdi]
    test rdx, rdx
    je pcall
    cmp qword ptr [rdx + {FC_OFF:#x}], 0
    je pcall
    cmp dword ptr [rdx + {LAYER_OFF:#x}], 0
    jne pcall
    cmp dword ptr [rdx + {FLYMODE_OFF:#x}], 0
    je pcall
    mov rax, rdx
    shr rax, 4
    and eax, {SLIDE_SLOTS - 1}
    mov r8d, {SLIDE_SLOTS}
pprobe:
    mov r11, rax
    shl r11, 4
    mov r9, qword ptr [r10 + r11 + {SLIDE_AT}]
    test r9, r9
    je pcall
    mov r11, r9
    and r11, {KEY_MASK}
    cmp r11, rdx
    je pfound
    inc eax
    and eax, {SLIDE_SLOTS - 1}
    dec r8d
    jne pprobe
    jmp pcall
pfound:
    test r9b, {RELEASED_BIT | OVER_BIT}
    jne pcall
{_planar_speed_of("rdx")}    minss xmm0, dword ptr [r10 + rax*4 + {SLIDE_V_AT}]
    movss dword ptr [r10 + rax*4 + {SLIDE_V_AT}], xmm0
pcall:
"""


def spent_source():
    """[D66 addendum] dv_spent: make the flight update call (rcx = rdi, the FC), then, in mode 1, for its model
    [FC] on the ground (+0x104 0), still in flight movement (+0x710 not 0), with a flight controller and an entry
    in the slide table (the model, held, or the model | 1, ended; read only), call the stop-flight wrapper
    (WRAPPER_FROM_RESUME past the resume, rcx = the model) -- dv_keep holds it or lets the stop run -- and count
    the model at ENDED_AT once it is out of flight movement. Resumes after the call. Keeps every non-volatile
    register (the executor needs rbx, rbp, rsi, rdi, r14, r15, xmm6); the stack is 16-byte aligned at the site.
    [D72] The entry belongs to one landed dive. An entry that is over (OVER_BIT) is left alone: no cap, no
    stop-flight call. An entry that is not over whose model is found on the ground OUT of flight movement -- right
    after the stop asked for here has run, or because the engine ended the flight some other way since the last
    tick -- and no faster than max(the skip speed, its walk speed) -- dv_keep's own bound of a slide, _fast_test --
    is marked over (lock cmpxchg on the key read again, so a slot that changed meanwhile is left). A model still
    faster than that is not marked: whenever the engine puts a flyer that is still fast back into flight movement,
    the stop is asked again, as in the 2026-11-23 release (the case the D66 addendum was made for). So nothing
    changes while the flyer is fast; the per-tick steps end once it has been slow on the ground, which every
    landed flyer is before it can take off again. (The first form marked at the first stop; both forms reached
    every target in the game, battles rchg_fix and rchg2_fix. What a flyer does between the release of its slide
    and its stop -- brake at once or run on about 10 m as a ground mover -- is the engine's and happens with the
    release itself: battles rchg_live and rchg2_live.) The slot's index is kept across the wrapper call on the
    stack."""
    c = CALL_SITES["dv_spent"]
    return f"""
{_spent_pre()}    sub rsp, 0x30
    mov qword ptr [rsp + 0x28], r10
{c["pre"]}    mov rax, {ORIG_PLACEHOLDER:#x}
    call rax
    mov r10, qword ptr [rsp + 0x28]
    add rsp, 0x30
    mov r11, {RESUME_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne back
    mov rcx, {c["entity"]}
    test rcx, rcx
    je back
    cmp qword ptr [rcx + {FC_OFF:#x}], 0
    je back
    cmp dword ptr [rcx + {LAYER_OFF:#x}], 0
    jne back
    mov rax, rcx
    shr rax, 4
    and eax, {SLIDE_SLOTS - 1}
    mov r8d, {SLIDE_SLOTS}
sprobe:
    mov rdx, rax
    shl rdx, 4
    mov r9, qword ptr [r10 + rdx + {SLIDE_AT}]
    test r9, r9
    je back
    mov rdx, r9
    and rdx, {KEY_MASK}
    cmp rdx, rcx
    je sfound
    inc eax
    and eax, {SLIDE_SLOTS - 1}
    dec r8d
    jne sprobe
    jmp back
sfound:
    test r9b, {OVER_BIT}
    jne back
    cmp dword ptr [rcx + {FLYMODE_OFF:#x}], 0
    je sover
    test r9b, 1
    jne sask
{_planar_speed_of("rcx")}    movss xmm1, dword ptr [r10 + rax*4 + {SLIDE_V_AT}]
    mov edx, {struct.unpack("<I", struct.pack("<f", 1e-3))[0]:#x}
    movd xmm5, edx
    comiss xmm0, xmm5
    jbe sask
    movaps xmm3, xmm1
    divss xmm1, xmm0
    movss xmm2, dword ptr [rcx + {VEL_OFF:#x}]
    mulss xmm2, xmm1
    movss dword ptr [rcx + {VEL_OFF:#x}], xmm2
    movss xmm2, dword ptr [rcx + {VEL_OFF + 8:#x}]
    mulss xmm2, xmm1
    movss dword ptr [rcx + {VEL_OFF + 8:#x}], xmm2
{_set_speed_copies()}    lock inc dword ptr [r10 + {CAPPED_AT}]
sask:
    push r10
    push r11
    sub rsp, 0x30
    mov qword ptr [rsp + 0x20], rax
    lea rax, [r11 + {WRAPPER_FROM_RESUME:#x}]
    call rax
    mov rax, qword ptr [rsp + 0x20]
    add rsp, 0x30
    pop r11
    pop r10
    mov rcx, {c["entity"]}
    cmp dword ptr [rcx + {FLYMODE_OFF:#x}], 0
    jne back
    lock inc dword ptr [r10 + {c["counter"]}]
sover:
{_planar_speed_of("rcx")}    movss xmm1, dword ptr [r10 + {SKIP_SPEED_AT}]
    mov rdx, qword ptr [rcx + {ENT_RECORD_OFF:#x}]
    test rdx, rdx
    je swalk
    maxss xmm1, dword ptr [rdx + {REC_WALK_OFF:#x}]
swalk:
    comiss xmm0, xmm1
    ja back
    shl rax, 4
    lea rdx, [r10 + rax + {SLIDE_AT}]
    mov rax, qword ptr [rdx]
    mov r8, rax
    and r8, {KEY_MASK}
    cmp r8, rcx
    jne back
    mov r8, rax
    or r8, {OVER_BIT}
    lock cmpxchg qword ptr [rdx], r8
back:
    jmp r11
"""


def call_skip_source(name):
    """[AIR-DIVE-RELEASE-W1] Redo the instructions before the call, then skip
    the call for a fast moving flyer (counted) or make it with the original
    arguments; resume after it. Clobbers only what the call itself may
    (rax, r10, r11, flags); xmm0 / xmm1 kept by the speed test."""
    c = CALL_SITES[name]
    if c.get("kind") == "commit":
        return commit_source()
    if c.get("kind") == "spent":
        return spent_source()
    return f"""
{c["pre"]}    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne pass
    mov r11, {c["entity"]}
    mov rax, qword ptr [r11 + {PARENT_OFF:#x}]
    test rax, rax
    cmovne r11, rax
    mov rax, qword ptr [r11 + {FC_OFF:#x}]
    test rax, rax
    je pass
    cmp dword ptr [r11 + {LAYER_OFF:#x}], 0
    jne pass
    cmp dword ptr [r11 + {FLYMODE_OFF:#x}], 0
    je pass
{_fast_test("r11")}
{_window_test("r11")}    lock inc dword ptr [r10 + {c["counter"]}]
    jmp back
pass:
    mov rax, {ORIG_PLACEHOLDER:#x}
    call rax
back:
    mov r11, {RESUME_PLACEHOLDER:#x}
    jmp r11
"""


def cave_source(name):
    if name in CALL_SITES:
        return call_skip_source(name)
    if name == "dv_through":
        return f"""
    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne orig
    mov r11, qword ptr [r9 + {FC_OFF:#x}]
    test r11, r11
    jne flyer
    mov r11, qword ptr [r9 + {PARENT_OFF:#x}]
    test r11, r11
    je orig
    mov r11, qword ptr [r11 + {FC_OFF:#x}]
    test r11, r11
    je orig
flyer:
{_window_clear("r9")}    lock inc dword ptr [r10 + {THROUGHS_AT}]
    mov r8b, bl
    jmp back
orig:
    mov eax, dword ptr [r9 + {LAYER_OFF:#x}]
    dec eax
    cmp eax, 1
    mov al, byte ptr [rdi + {FLAGS_OFF:#x}]
    ja ground
    test al, 8
    je one
ground:
    mov r8b, bl
    test al, 2
    je back
one:
    mov r8b, 1
back:
    mov r10, r9
    mov r11, {RESUME_PLACEHOLDER:#x}
    jmp r11
"""
    if name == "dv_skip":
        return f"""
    pushfq
    push r10
    push r11
    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne pass
    mov rax, qword ptr [rcx + 8]
    test rax, rax
    je pass
    mov r11, qword ptr [rax]
    test r11, r11
    je pass
    mov rax, qword ptr [r11 + {PARENT_OFF:#x}]
    test rax, rax
    cmovne r11, rax
    mov rax, qword ptr [r11 + {FC_OFF:#x}]
    test rax, rax
    je pass
    cmp dword ptr [r11 + {STATE_OFF:#x}], {MOVING_STATES[0]}
    je slotchk
    cmp dword ptr [r11 + {STATE_OFF:#x}], {MOVING_STATES[1]}
    jne strict
slotchk:
    mov eax, dword ptr [r10 + {SKIP_SPEED_AT}]
    cmp dword ptr [r11 + {SPEED_OFF:#x}], eax
    jl strict
    mov rax, qword ptr [rcx + 8]
    movzx eax, word ptr [rax + 8]
    sub eax, {MOVING_ATTACK_SLOTS[0]}
    cmp eax, {MOVING_ATTACK_SLOTS[1] - MOVING_ATTACK_SLOTS[0]}
    jbe pass
strict:
{_fast_test("r11")}
{_window_test("r11")}    lock inc dword ptr [r10 + {SKIPPED_AT}]
    pop r11
    pop r10
    popfq
    ret
pass:
    pop r11
    pop r10
    popfq
"""
    if name == "dv_contact":
        # [FLYER-FIX-1117] 'pass' ends the slide window (the engine takes this melee engage), 'pure' does not
        # touch it (not a landed flyer); a body already in melee with another unit is never carried.
        return f"""
    pushfq
    push rax
    push r10
    push r11
    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne pure
    mov r11, rcx
    test r11, r11
    je pure
    mov rax, qword ptr [r11 + {PARENT_OFF:#x}]
    test rax, rax
    cmovne r11, rax
    mov rax, qword ptr [r11 + {FC_OFF:#x}]
    test rax, rax
    je pure
    cmp dword ptr [r11 + {LAYER_OFF:#x}], 0
    jne pure
    cmp dword ptr [r11 + {FLYMODE_OFF:#x}], 0
    je pass
    test rdx, rdx
    je nobody
    mov rax, qword ptr [rdx + {BODY_OFF:#x}]
    test rax, rax
    je nobody
    cmp dword ptr [rax + {MELEE_OFF:#x}], 1
    jne nobody
    mov rax, qword ptr [rax + {ORDER_TARGET_OFF:#x}]
    test rax, rax
    je nobody
    mov rax, qword ptr [rax + {UNIT_OFF:#x}]
    cmp rax, qword ptr [rcx + {UNIT_OFF:#x}]
    je nobody
    lock inc dword ptr [r10 + {ENGAGED_BODY_AT}]
    jmp pass
nobody:
{_fast_test("r11")}
{_window_test("r11")}    lock inc dword ptr [r10 + {CONTACT_AT}]
    pop r11
    pop r10
    pop rax
    popfq
    ret
pass:
{_window_close("r11")}pure:
    pop r11
    pop r10
    pop rax
    popfq
"""
    if name == "dv_glide":
        # [D71] a held slide's planar velocity, before the engine reads it (falls through to the stolen load): the
        # integrator's result with the drive's pull taken away -- L the slot's lowest, s the planar speed now, t the
        # drive's speed (|momentum| / mass): min(L, s + max(0, L - t)) becomes the lowest and the speed (battle
        # integ1: the bodies' exchange is inside s, the drive pulls only on the touchdown tick); everything it
        # touches comes back but the velocity and the slot
        # [D72] not for an entry that is over (OVER_BIT): after the dive has ended, flight movement on the ground is
        # the engine's own take-off and its velocity is the engine's
        return f"""
    pushfq
    push rax
    push rdx
    push r8
    push r9
    push r10
    push r11
    sub rsp, 0x50
    movdqu xmmword ptr [rsp], xmm0
    movdqu xmmword ptr [rsp + 16], xmm1
    movdqu xmmword ptr [rsp + 32], xmm2
    movdqu xmmword ptr [rsp + 48], xmm3
    movdqu xmmword ptr [rsp + 64], xmm4
    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne gdone
    cmp qword ptr [rbx + {FC_OFF:#x}], 0
    je gdone
    cmp dword ptr [rbx + {LAYER_OFF:#x}], 0
    jne gdone
    cmp dword ptr [rbx + {FLYMODE_OFF:#x}], 0
    je gdone
    mov rax, rbx
    shr rax, 4
    and eax, {SLIDE_SLOTS - 1}
    mov r8d, {SLIDE_SLOTS}
gprobe:
    mov rdx, rax
    shl rdx, 4
    mov r9, qword ptr [r10 + rdx + {SLIDE_AT}]
    test r9, r9
    je gdone
    mov rdx, r9
    and rdx, {KEY_MASK}
    cmp rdx, rbx
    je gfound
    inc eax
    and eax, {SLIDE_SLOTS - 1}
    dec r8d
    jne gprobe
    jmp gdone
gfound:
    test r9b, {RELEASED_BIT | OVER_BIT}
    jne gdone
{_planar_speed_of("rbx")}    mov edx, {struct.unpack("<I", struct.pack("<f", 1e-3))[0]:#x}
    movd xmm1, edx
    comiss xmm0, xmm1
    jbe gdone
    movss xmm1, dword ptr [r10 + rax*4 + {SLIDE_V_AT}]
    movss xmm3, dword ptr [rbx + {MASS_OFF:#x}]
    xorps xmm2, xmm2
    comiss xmm3, xmm2
    jbe gkeep
    movss xmm2, dword ptr [rbx + {DRIVE_OFF:#x}]
    mulss xmm2, xmm2
    movss xmm4, dword ptr [rbx + {DRIVE_OFF + 4:#x}]
    mulss xmm4, xmm4
    addss xmm2, xmm4
    sqrtss xmm2, xmm2
    divss xmm2, xmm3
    movaps xmm3, xmm1
    subss xmm3, xmm2
    xorps xmm2, xmm2
    maxss xmm3, xmm2
    addss xmm3, xmm0
    minss xmm3, xmm1
    movaps xmm1, xmm3
    movss dword ptr [r10 + rax*4 + {SLIDE_V_AT}], xmm1
gkeep:
    divss xmm1, xmm0
    movss xmm2, dword ptr [rbx + {VEL_OFF:#x}]
    mulss xmm2, xmm1
    movss dword ptr [rbx + {VEL_OFF:#x}], xmm2
    movss xmm2, dword ptr [rbx + {VEL_OFF + 8:#x}]
    mulss xmm2, xmm1
    movss dword ptr [rbx + {VEL_OFF + 8:#x}], xmm2
    lock inc dword ptr [r10 + {GLIDED_AT}]
gdone:
    movdqu xmm0, xmmword ptr [rsp]
    movdqu xmm1, xmmword ptr [rsp + 16]
    movdqu xmm2, xmmword ptr [rsp + 32]
    movdqu xmm3, xmmword ptr [rsp + 48]
    movdqu xmm4, xmmword ptr [rsp + 64]
    add rsp, 0x50
    pop r11
    pop r10
    pop r9
    pop r8
    pop rdx
    pop rax
    popfq
"""
    if name == "dv_keep":
        return f"""
    pushfq
    push rax
    push r10
    push r11
    mov r10, {BUF_PLACEHOLDER:#x}
    cmp dword ptr [r10 + {MODE_AT}], 1
    jne pass
    mov rax, qword ptr [rcx + {FC_OFF:#x}]
    test rax, rax
    je pass
{_fast_test("rcx")}
{_window_test("rcx")}    lock inc dword ptr [r10 + {KEPT_AT}]
    pop r11
    pop r10
    pop rax
    popfq
    ret
pass:
    pop r11
    pop r10
    pop rax
    popfq
"""
    raise KeyError(name)


def assemble(name, source=None):
    from keystone import Ks, KS_ARCH_X86, KS_MODE_64
    code, _ = Ks(KS_ARCH_X86, KS_MODE_64).asm(source or cave_source(name), 0x1000)
    code = bytes(code)
    wants = ([BUF_PLACEHOLDER] + ([RESUME_PLACEHOLDER] if CAVES[name][3] else [])
             + ([ORIG_PLACEHOLDER] if name in CALL_SITES else []))
    for ph in wants:
        if code.count(struct.pack("<Q", ph)) != 1:
            raise SystemExit(f"[dive_cave_asm] REFUSING: placeholder {ph:#x} not in {name} exactly once")
    return code


# --- emulator checks ----------------------------------------------------------
def _uc():
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_64
    return Uc(UC_ARCH_X86, UC_MODE_64)


def _fill(code, buf, resume=0, orig=0):
    return (code.replace(struct.pack("<Q", BUF_PLACEHOLDER), struct.pack("<Q", buf))
            .replace(struct.pack("<Q", RESUME_PLACEHOLDER), struct.pack("<Q", resume))
            .replace(struct.pack("<Q", ORIG_PLACEHOLDER), struct.pack("<Q", orig)))


FAST, SLOW = (0.9, -14.97), (0.3, -0.3)   # [D62] SLOW |v| 0.42 m/s, below SKIP_SPEED 0.5 (was (1.0, -1.0), 1.41 under 2.0)
# [d15-1118] every rig's instruction budget is multiplied by this (1 here; the test-only marked caves of
# dive_mark_asm.py run more instructions per call and raise it while the shipped cases run on them)
STEP_FACTOR = 1


def check_through(code):
    """mode 1 + flyer (own or ridden) -> r8b = bl whatever +0x104 and the order
    flags hold, counted; otherwise the original's r8b -- [PATCH-906 2026-12-08] 9.0.6's rule: 1 when (+0x104 is
    1 or 2 and flag bit 0x08 is clear) or flag bit 0x02 is set, else bl; always resumes with r10 = r9 (CA's
    `mov r10, r9`, read after the block), other registers kept."""
    from unicorn import x86_const as X
    CODE, RESUME, BUF, STACK, OBJ = 0x100000, 0x120000, 0x200000, 0x400000, 0x500000
    keep = (X.UC_X86_REG_RCX, X.UC_X86_REG_RDX, X.UC_X86_REG_RBX, X.UC_X86_REG_RSI, X.UC_X86_REG_RDI,
            X.UC_X86_REG_RBP, X.UC_X86_REG_R9, X.UC_X86_REG_R15, X.UC_X86_REG_RSP)
    BL, fails, n = 0x5A, [], 0
    for mode in (1, 0):
        for fc_self, fc_parent in ((True, None), (False, True), (False, False), (False, None)):
            for layer in (0, 1, 2, 3):
                for flags in (0x0A, 0x04, 0x02, 0x00, 0x08, 0x0C, 0x0E):
                    n += 1
                    mu = _uc()
                    for base, size in ((CODE, 0x1000), (RESUME, 0x1000), (BUF, RIG_BUF), (STACK, 0x10000),
                                       (OBJ, 0x10000)):
                        mu.mem_map(base, size)
                    mu.mem_write(CODE, _fill(code, BUF, RESUME))
                    mu.mem_write(RESUME, b"\x90")
                    mu.mem_write(BUF + MODE_AT, struct.pack("<I", mode))
                    ent, parent, order = OBJ + 0x1000, OBJ + 0x3000, OBJ + 0x5000
                    mu.mem_write(ent + LAYER_OFF, struct.pack("<i", layer))
                    mu.mem_write(ent + FC_OFF, struct.pack("<Q", 0x77 if fc_self else 0))
                    mu.mem_write(ent + PARENT_OFF, struct.pack("<Q", parent if fc_parent is not None else 0))
                    mu.mem_write(parent + FC_OFF, struct.pack("<Q", 0x88 if fc_parent else 0))
                    mu.mem_write(order + FLAGS_OFF, struct.pack("<I", flags))
                    vals = {X.UC_X86_REG_RCX: 0xC1, X.UC_X86_REG_RDX: 0xD1, X.UC_X86_REG_RBX: 0xB100 | BL,
                            X.UC_X86_REG_RSI: 0x51, X.UC_X86_REG_RDI: order, X.UC_X86_REG_RBP: 0xB7,
                            X.UC_X86_REG_R8: 0x8888_7700, X.UC_X86_REG_R9: ent, X.UC_X86_REG_R15: 0xF5,
                            X.UC_X86_REG_RSP: STACK + 0x8000, X.UC_X86_REG_RAX: 0x5555_0000_1234}
                    for r, v in vals.items():
                        mu.reg_write(r, v)
                    mu.emu_start(CODE, RESUME + 1, count=100 * STEP_FACTOR)
                    flyer = fc_self or bool(fc_parent)
                    want = BL if (mode == 1 and flyer) else (
                        1 if (layer in (1, 2) and not flags & 8) or flags & 2 else BL)
                    r8 = mu.reg_read(X.UC_X86_REG_R8)
                    cnt = struct.unpack("<I", bytes(mu.mem_read(BUF + THROUGHS_AT, 4)))[0]
                    bad = [r for r in keep if mu.reg_read(r) != vals[r]]
                    if mu.reg_read(X.UC_X86_REG_R10) != ent:
                        bad.append("r10 != r9")
                    if (mu.reg_read(X.UC_X86_REG_RIP) != RESUME + 1 or r8 & 0xFF != want or r8 >> 8 != 0x8888_77
                            or bad or cnt != (1 if mode == 1 and flyer else 0)):
                        fails.append(f"through mode {mode} self {fc_self} parent {fc_parent} layer {layer} "
                                     f"flags {flags:#x}: r8 {r8:#x} want {want:#x} count {cnt} changed {bad}")
    return fails, n


def _ret_or_pass(name, code, build, want_ret):
    """Run ``code`` whose mover is set up by ``build(mu, obj)``; it must return
    to the caller (want_ret) or fall through to the cave end. -> (ok, why)."""
    from unicorn import UcError, x86_const as X
    CODE, BUF, STACK, OBJ, RET = 0x100000, 0x200000, 0x400000, 0x500000, 0x130000
    mu = _uc()
    for base, size in ((CODE, 0x1000), (BUF, RIG_BUF), (STACK, 0x10000), (OBJ, 0x10000), (RET, 0x1000)):
        mu.mem_map(base, size)
    mu.mem_write(CODE, _fill(code, BUF) + b"\x90")
    mu.mem_write(RET, b"\x90")
    mu.mem_write(BUF + SKIP_SPEED_AT, struct.pack("<f", SKIP_SPEED))
    rcx, mode = build(mu, OBJ, BUF)
    rsp = STACK + 0x8000
    mu.mem_write(rsp, struct.pack("<Q", RET))
    contact = name == "dv_contact"
    vals = {X.UC_X86_REG_RCX: rcx, X.UC_X86_REG_RSP: rsp, X.UC_X86_REG_RBX: 0xB1,
            X.UC_X86_REG_RBP: 0xB2, X.UC_X86_REG_RSI: 0xB3, X.UC_X86_REG_RDI: 0xB4, X.UC_X86_REG_R12: 0xC1,
            X.UC_X86_REG_R15: 0xC4, X.UC_X86_REG_R8: 0x8E8E, X.UC_X86_REG_RDX: OBJ + 0xF000 if contact else 0xD5,
            X.UC_X86_REG_EFLAGS: 0x202,
            X.UC_X86_REG_XMM0: 0x1111_2222_3333_4444_5555_6666_7777_8888,
            X.UC_X86_REG_XMM1: 0x9999_AAAA_BBBB_CCCC_DDDD_EEEE_FFFF_0000}
    if name in ("dv_keep", "dv_contact"):
        vals.update({X.UC_X86_REG_RAX: 0xAAAA, X.UC_X86_REG_R10: 0x1010, X.UC_X86_REG_R11: 0x1111})
    for r, v in vals.items():
        mu.reg_write(r, v)
    end = CODE + len(code)
    fault = None
    try:
        mu.emu_start(CODE, RET if want_ret else end, count=200 * STEP_FACTOR)
    except UcError as e:              # the cave went the other way: a failing case, reported below
        fault = str(e)
    rip, rsp_after = mu.reg_read(X.UC_X86_REG_RIP), mu.reg_read(X.UC_X86_REG_RSP)
    counter = {"dv_skip": SKIPPED_AT, "dv_contact": CONTACT_AT}.get(name, KEPT_AT)
    cnt = struct.unpack("<I", bytes(mu.mem_read(BUF + counter, 4)))[0]
    bad = [r for r in vals if r != X.UC_X86_REG_RSP and mu.reg_read(r) != vals[r]
           and not (name == "dv_skip" and r == X.UC_X86_REG_RAX)]
    ok = ((rip == RET and rsp_after == rsp + 8 and cnt == 1) if want_ret
          else (rip == end and rsp_after == rsp and cnt == 0))
    return ok and not bad and not fault, f"rip {rip:#x} rsp {rsp_after - rsp:+d} count {cnt} changed {bad} {fault or ''}"


# [D64] every test mover has a battle_entities record (+0x2d8) at TEST_RECORD_REL past it, walk speed TEST_WALK
# (above SKIP_SPEED and below every fast case); walk=None leaves the record pointer null
TEST_WALK, TEST_RECORD_REL = 2.5, 0xC00


def _mover(mu, ent, flyer, state, vel, layer=0, walk=TEST_WALK):
    mu.mem_write(ent + FC_OFF, struct.pack("<Q", 0x77 if flyer else 0))
    mu.mem_write(ent + ENT_RECORD_OFF, struct.pack("<Q", 0 if walk is None else ent + TEST_RECORD_REL))
    if walk is not None:
        mu.mem_write(ent + TEST_RECORD_REL + REC_WALK_OFF, struct.pack("<f", walk))
    mu.mem_write(ent + STATE_OFF, struct.pack("<i", state))
    mu.mem_write(ent + VEL_OFF, struct.pack("<fff", vel[0], 0.0, vel[1]))
    mu.mem_write(ent + LAYER_OFF, struct.pack("<i", layer))


NAN = float("nan")
# (mode, flyer, state, velocity, want the early return); the third is the
# landing tick measured in KS2_dragon (+0x23c 0, velocity still 15 m/s)
FAST_CASES = ((1, True, 30, FAST, True), (1, True, 33, (0.28, -11.35), True), (1, True, 30, (-10.6, -10.6), True),
              (1, True, 30, (0.0, 0.0), False), (1, True, 30, SLOW, False), (1, True, 33, (0.0, 0.0), False),
              (1, True, 55, FAST, False), (1, False, 30, FAST, False), (0, True, 30, FAST, False),
              (1, True, 30, (NAN, 3.0), False),
              # [AIR-DIVE-BRACE-W1] the storm dragon's touchdown tick (state 0, 12.5 m/s, on the ground)
              (1, True, 0, (-0.38, -12.48), True), (1, True, 0, (0.0, 0.0), False))
# [AIR-DIVE-BRACE-W1] (case, layer): state 0 in the air is not the landing tick
KEEP_LAYER_CASES = (((1, True, 0, (-0.38, -12.48), False), 2), ((1, True, 0, (-0.38, -12.48), False), 1),
                    ((1, True, 30, FAST, True), 2), ((1, True, 0, (-0.38, -12.48), True), 0))


# [AIR-DIVE-RELEASE-W1] (attack slot, scalar speed +0x1c8) for FAST_CASES, plus
# the moving-attack exception: (case, slot, scalar speed, want the early return)
SKIP_EXTRA = (((1, True, 30, FAST, None), 484, 15.0, False),     # genuinely moving: the strike goes ahead
              ((1, True, 30, FAST, None), 488, 15.0, False),
              ((1, True, 30, FAST, None), 489, 15.0, True),      # a jump attack is not a moving attack
              ((1, True, 30, FAST, None), 457, 15.0, True),      # a standing attack still waits
              ((1, True, 30, FAST, None), 484, 0.0, True),       # the landing tick (scalar 0)
              ((1, True, 30, FAST, None), 484, 0.3, True),       # [D62] under SKIP_SPEED 0.5 (was 1.5 under 2.0)
              ((1, True, 33, FAST, None), 484, 11.0, False),     # state 33 too (run Q1_mant)
              ((1, True, 55, FAST, None), 484, 11.0, False),     # an action: dv_skip passes it as before
              ((1, True, 30, FAST, None), 483, 15.0, True),
              ((1, True, 30, FAST, None), 484, -15.0, True))


def check_skip(code):
    fails, n = [], 0
    cases = [(c, 457, 0.0, c[4]) for c in FAST_CASES] + [
        ((m, f, st, v, None), slot, sp, want) for (m, f, st, v, _w), slot, sp, want in SKIP_EXTRA]
    for via_parent in (False, True):
        for (mode, flyer, state, vel, _w), slot, scalar, want in cases:
            n += 1

            def build(mu, obj, buf):
                ctx, attack, ent, parent = obj + 0x100, obj + 0x200, obj + 0x1000, obj + 0x3000
                mu.mem_write(buf + MODE_AT, struct.pack("<I", mode))
                mu.mem_write(ctx + 8, struct.pack("<Q", attack))
                mu.mem_write(attack, struct.pack("<Q", ent))
                mu.mem_write(attack + 8, struct.pack("<H", slot))
                mu.mem_write(ent + PARENT_OFF, struct.pack("<Q", parent if via_parent else 0))
                mover = parent if via_parent else ent
                _mover(mu, mover, flyer, state, vel)
                mu.mem_write(mover + SPEED_OFF, struct.pack("<f", scalar))
                return ctx, mode
            ok, why = _ret_or_pass("dv_skip", code, build, want)
            if not ok:
                fails.append(f"skip mode {mode} parent {via_parent} flyer {flyer} state {state} vel {vel} "
                             f"slot {slot} scalar {scalar}: {why}")
    return fails, n


# [D64] (state, velocity, the record's walk speed or None for a null record, want the early return): held only
# above max(SKIP_SPEED, walk)
KEEP_WALK_CASES = ((30, (0.0, -2.0), 2.5, False), (30, (0.0, -2.6), 2.5, True), (33, (0.0, -2.4), 2.5, False),
                   (30, (1.2, -1.6), 2.5, False), (30, (0.0, -2.0), None, True), (30, (0.0, -0.4), None, False),
                   (30, (0.0, -3.1), 3.2, False), (30, (0.0, -3.3), 3.2, True), (30, (0.0, -0.45), 0.2, False),
                   (30, (0.0, -0.6), 0.2, True))


def check_keep(code):
    fails, n = [], 0
    cases = ([(c, 0, TEST_WALK) for c in FAST_CASES] + [(c, layer, TEST_WALK) for c, layer in KEEP_LAYER_CASES]
             + [((1, True, state, vel, want), 0, walk) for state, vel, walk, want in KEEP_WALK_CASES])
    for (mode, flyer, state, vel, want), layer, walk in cases:
        n += 1

        def build(mu, obj, buf):
            ent = obj + 0x1000
            mu.mem_write(buf + MODE_AT, struct.pack("<I", mode))
            _mover(mu, ent, flyer, state, vel, layer, walk)
            return ent, mode
        ok, why = _ret_or_pass("dv_keep", code, build, want)
        if not ok:
            fails.append(f"keep mode {mode} flyer {flyer} state {state} vel {vel} layer {layer} walk {walk}: {why}")
    return fails, n


def check_contact(code):
    """[AIR-DIVE-BRACE-W1] dv_contact returns at once (counted) only for a flyer (own or ridden)
    that is on the ground, still in flight movement and fast; everything else falls through."""
    fails, n = [], 0
    # (case from FAST_CASES, layer, flight mode)
    cases = ([(c, 0, 4) for c in FAST_CASES]
             + [((1, True, 30, FAST, False), 2, 4), ((1, True, 30, FAST, False), 1, 4),
                ((1, True, 30, FAST, False), 0, 0), ((1, True, 33, FAST, True), 0, 6),
                ((1, True, 0, (-0.38, -12.48), False), 2, 4)])
    for via_parent in (False, True):
        for (mode, flyer, state, vel, want), layer, flymode in cases:
            n += 1

            def build(mu, obj, buf):
                ent, parent = obj + 0x1000, obj + 0x3000
                mu.mem_write(buf + MODE_AT, struct.pack("<I", mode))
                mu.mem_write(ent + PARENT_OFF, struct.pack("<Q", parent if via_parent else 0))
                mover = parent if via_parent else ent
                _mover(mu, mover, flyer, state, vel, layer)
                mu.mem_write(mover + FLYMODE_OFF, struct.pack("<i", flymode))
                return ent, mode
            ok, why = _ret_or_pass("dv_contact", code, build, want)
            if not ok:
                fails.append(f"contact mode {mode} parent {via_parent} flyer {flyer} state {state} vel {vel} "
                             f"layer {layer} flight {flymode}: {why}")
    # a null body falls through
    n += 1
    ok, why = _ret_or_pass("dv_contact", code, lambda mu, obj, buf: (mu.mem_write(buf + MODE_AT, struct.pack(
        "<I", 1)), (0, 1))[1], False)
    if not ok:
        fails.append(f"contact null body: {why}")
    return fails, n


def check_call_skip(name, code):
    """[AIR-DIVE-RELEASE-W1] mode 1 + a fast moving flyer (own, or the flyer
    the entity rides): the callee is not called, the counter rises, it
    resumes; otherwise the callee is called once with the original arguments
    (the redone instructions included) and it resumes. Callee-saved
    registers, xmm0 / xmm1 / xmm6 / xmm7 and rsp come back unchanged."""
    from unicorn import UC_HOOK_CODE, UcError
    from unicorn import x86_const as X
    CODE, RESUME, ORIG, BUF, STACK, OBJ = 0x100000, 0x120000, 0x130000, 0x200000, 0x400000, 0x500000
    c = CALL_SITES[name]
    keep = (X.UC_X86_REG_RBX, X.UC_X86_REG_RSI, X.UC_X86_REG_RDI, X.UC_X86_REG_RBP, X.UC_X86_REG_R12,
            X.UC_X86_REG_R15, X.UC_X86_REG_XMM0, X.UC_X86_REG_XMM1, X.UC_X86_REG_XMM6, X.UC_X86_REG_XMM7)
    fails, n = [], 0
    # (layer, flight mode): only a landed flyer still in flight movement is held
    cases = [(c_, 0, 4) for c_ in FAST_CASES] + [((1, True, 30, FAST, False), 2, 4),
                                                 ((1, True, 30, FAST, False), 0, 0),
                                                 ((1, True, 33, FAST, True), 0, 6)]
    for via_parent in (False, True):
        for (mode, flyer, state, vel, want_skip), layer, flymode in cases:
            n += 1
            mu = _uc()
            for base, size in ((CODE, 0x1000), (RESUME, 0x1000), (ORIG, 0x1000), (BUF, RIG_BUF),
                               (STACK, 0x10000), (OBJ, 0x10000)):
                mu.mem_map(base, size)
            mu.mem_write(CODE, _fill(code, BUF, RESUME, ORIG))
            mu.mem_write(RESUME, b"\x90")
            mu.mem_write(ORIG, b"\xc3")          # the callee: returns at once
            mu.mem_write(BUF + MODE_AT, struct.pack("<I", mode))
            mu.mem_write(BUF + SKIP_SPEED_AT, struct.pack("<f", SKIP_SPEED))
            ent, parent, order, frame = OBJ + 0x1000, OBJ + 0x3000, OBJ + 0x5000, STACK + 0x6000
            mu.mem_write(order + 8, struct.pack("<Q", ent))
            mu.mem_write(ent + PARENT_OFF, struct.pack("<Q", parent if via_parent else 0))
            _mover(mu, parent if via_parent else ent, flyer, state, vel)
            mover = parent if via_parent else ent
            mu.mem_write(mover + LAYER_OFF, struct.pack("<i", layer))
            mu.mem_write(mover + FLYMODE_OFF, struct.pack("<i", flymode))
            rsp = STACK + 0x8000
            vals = {X.UC_X86_REG_RCX: ent if c["entity"] == "rcx" else order, X.UC_X86_REG_RSP: rsp,
                    X.UC_X86_REG_RDI: ent if c["entity"] == "rdi" else order, X.UC_X86_REG_R8: 0x8E8E, X.UC_X86_REG_RBX: order if name == "dv_tick_move" else 0xB1,
                    X.UC_X86_REG_XMM3: 0x41200000,
                    X.UC_X86_REG_RSI: ent if c["entity"] == "rsi" else 0x5E5,
                    X.UC_X86_REG_RBP: frame, X.UC_X86_REG_R12: 0xC1, X.UC_X86_REG_R15: 0xC4,
                    X.UC_X86_REG_RAX: 0xFEED, X.UC_X86_REG_RDX: 0xD5, X.UC_X86_REG_R9: 0x99,
                    X.UC_X86_REG_XMM0: 0x41700000, X.UC_X86_REG_XMM1: 0x9999_AAAA,
                    X.UC_X86_REG_XMM2: 0x1234, X.UC_X86_REG_XMM6: 0x6666, X.UC_X86_REG_XMM7: 0x7777}
            for r, v in vals.items():
                mu.reg_write(r, v)
            calls = []

            def on_call(uc, _addr, _size, _data, calls=calls):
                calls.append((uc.reg_read(X.UC_X86_REG_RCX), uc.reg_read(X.UC_X86_REG_RDX),
                              uc.reg_read(X.UC_X86_REG_R9), uc.reg_read(X.UC_X86_REG_XMM2),
                              uc.reg_read(X.UC_X86_REG_RSP), uc.reg_read(X.UC_X86_REG_R8)))
            mu.hook_add(UC_HOOK_CODE, on_call, begin=ORIG, end=ORIG)
            fault = None
            try:
                mu.emu_start(CODE, RESUME + 1, count=300 * STEP_FACTOR)
            except UcError as exc:            # a fault is a failing case, reported below
                fault = str(exc)
            cnt = struct.unpack("<I", bytes(mu.mem_read(BUF + c["counter"], 4)))[0]
            bad = [r for r in keep if mu.reg_read(r) != vals[r]]
            want_args = {"dv_engage": (ent, 0xFEED, 0x99, 0x7777), "dv_reorder": (ent, 0xD5, 0x5E5, 0x1234),
                         "dv_reorder_move": (order, 0xD5, 0x99, 0x1234),
                         "dv_attack_move": (ent, 0xFEED, 0, 0x6666),
                         "dv_tick_move": (order, 0xD5, 0x99, 0x1234),
                         "dv_settle": (ent, 0xFEED, 0x99, 0x1234)}[name]
            stored = struct.unpack("<f", bytes(mu.mem_read(frame + 0x14, 4)))[0]
            ok = (mu.reg_read(X.UC_X86_REG_RIP) == RESUME + 1 and mu.reg_read(X.UC_X86_REG_RSP) == rsp
                  and not bad and not fault)
            if want_skip:
                ok = ok and cnt == 1 and not calls
            else:
                ok = (ok and cnt == 0 and len(calls) == 1 and calls[0][:4] == want_args
                      and calls[0][4] == rsp - 8)
            if name == "dv_reorder_move" and stored != 15.0:
                ok = False
            if name == "dv_tick_move" and struct.unpack("<f", bytes(mu.mem_read(rsp + 0x74, 4)))[0] != 10.0:
                ok = False
            if name == "dv_settle" and calls and calls[0][5] != 0:      # the redone xor r8d, r8d
                ok = False
            if not ok:
                fails.append(f"{name} mode {mode} parent {via_parent} flyer {flyer} state {state} vel {vel} "
                             f"layer {layer} flight {flymode}: "
                             f"count {cnt} calls {calls} changed {bad} {fault or ''}")
    return fails, n


def _window_rig(hold_code, through_code):
    """[AIR-DIVE-BRACE-W1 round 3] One machine, one buffer, both caves: the slide table must persist from
    call to call. -> (mu, hold(ent, x, z) -> 'held' / 'passed' / why, through(ent, layer), buffer)."""
    from unicorn import UC_HOOK_CODE, UcError
    from unicorn import x86_const as X
    HOLD, THR, RESUME, BUF, STACK, OBJ, RET = 0x100000, 0x110000, 0x120000, 0x200000, 0x400000, 0x500000, 0x130000
    mu = _uc()
    for base, size in ((HOLD, 0x1000), (THR, 0x1000), (RESUME, 0x1000), (BUF, RIG_BUF), (STACK, 0x10000),
                       (OBJ, 0x10000), (RET, 0x1000)):
        mu.mem_map(base, size)
    mu.mem_write(HOLD, _fill(hold_code, BUF) + b"\x90")
    mu.mem_write(THR, _fill(through_code, BUF, RESUME) + b"\x90")
    mu.mem_write(RET, b"\x90")
    mu.mem_write(RESUME, b"\x90")
    mu.mem_write(BUF + MODE_AT, struct.pack("<I", 1))
    mu.mem_write(BUF + SKIP_SPEED_AT, struct.pack("<f", SKIP_SPEED))
    end = HOLD + len(hold_code)
    stop = {}

    def on_code(uc, addr, _size, _data):
        stop["at"] = addr
        uc.emu_stop()
    for at in (RET, end, RESUME):
        mu.hook_add(UC_HOOK_CODE, on_code, begin=at, end=at)
    keep = (X.UC_X86_REG_RAX, X.UC_X86_REG_RBX, X.UC_X86_REG_RCX, X.UC_X86_REG_RDX, X.UC_X86_REG_RSI,
            X.UC_X86_REG_RDI, X.UC_X86_REG_RBP, X.UC_X86_REG_R8, X.UC_X86_REG_R9, X.UC_X86_REG_R10,
            X.UC_X86_REG_R11, X.UC_X86_REG_R12, X.UC_X86_REG_R15, X.UC_X86_REG_XMM0, X.UC_X86_REG_XMM1)

    params = OBJ + 0xF000

    def hold(ent, x, z, body=0):
        mu.mem_write(ent + POS_OFF, struct.pack("<f", x))
        mu.mem_write(ent + POS_OFF + 8, struct.pack("<f", z))
        mu.mem_write(params + BODY_OFF, struct.pack("<Q", body))
        rsp = STACK + 0x8000
        mu.mem_write(rsp, struct.pack("<Q", RET))
        vals = {r: 0x1000 + i for i, r in enumerate(keep)}
        vals[X.UC_X86_REG_RCX] = ent
        vals[X.UC_X86_REG_RDX] = params
        vals[X.UC_X86_REG_XMM0] = 0x1111_2222_3333_4444_5555_6666_7777_8888
        vals[X.UC_X86_REG_XMM1] = 0x9999_AAAA_BBBB_CCCC_DDDD_EEEE_FFFF_0000
        for r, v in vals.items():
            mu.reg_write(r, v)
        mu.reg_write(X.UC_X86_REG_RSP, rsp)
        mu.reg_write(X.UC_X86_REG_EFLAGS, 0x202)
        stop.clear()
        try:
            mu.emu_start(HOLD, 0, count=8000 * STEP_FACTOR)
        except UcError as exc:        # a fault is a failing case, reported by the caller
            return f"fault {exc}"
        bad = [r for r in vals if mu.reg_read(r) != vals[r]]
        if bad:
            return f"changed {bad}"
        if stop.get("at") == RET and mu.reg_read(X.UC_X86_REG_RSP) == rsp + 8:
            return "held"
        if stop.get("at") == end and mu.reg_read(X.UC_X86_REG_RSP) == rsp:
            return "passed"
        return f"stopped at {stop.get('at')} rsp {mu.reg_read(X.UC_X86_REG_RSP) - rsp:+d}"

    def through(ent, layer):
        mu.mem_write(ent + LAYER_OFF, struct.pack("<i", layer))
        for r, v in ((X.UC_X86_REG_R9, ent), (X.UC_X86_REG_RDI, OBJ + 0x9000), (X.UC_X86_REG_RBX, 0x5A),
                     (X.UC_X86_REG_RSP, STACK + 0x8000)):
            mu.reg_write(r, v)
        stop.clear()
        try:
            mu.emu_start(THR, 0, count=4000 * STEP_FACTOR)
        except UcError:               # a fault is a failing case: the caller sees False
            return False
        mu.mem_write(ent + LAYER_OFF, struct.pack("<i", 0))
        return stop.get("at") == RESUME
    return mu, hold, through, BUF


def _released(mu, buf):
    return struct.unpack("<I", bytes(mu.mem_read(buf + RELEASED_AT, 4)))[0]


def _slot_keys(mu, buf):
    raw = bytes(mu.mem_read(buf + SLIDE_AT, SLIDE_SLOTS * 16))
    return [struct.unpack_from("<Q", raw, i * 16)[0] for i in range(SLIDE_SLOTS)]


def check_window(hold_code, through_code):
    """[AIR-DIVE-BRACE-W1 round 3] The slide window, through dv_keep (rcx = the flyer): held within
    SLIDE_RELEASE_M of the first hold, released for good past it (counted once), a fresh window after an
    airborne charge (dv_through on the same flyer, not a ground one), flyers independent, a full table
    passes uncounted, and every register comes back on both exits."""
    fails, n = [], 0
    mu, hold, through, buf = _window_rig(hold_code, through_code)
    a, b = 0x501000, 0x503000
    for ent in (a, b):
        _mover(mu, ent, True, 30, FAST)
    r = SLIDE_RELEASE_M
    steps = [("a first hold", a, 3.0, 4.0, "held", 0), ("a 14 m out", a, 13.0, 14.0, "held", 0),
             ("b first hold far away", b, 300.0, 300.0, "held", 0),
             ("a just inside", a, 3.0 + r * 0.99, 4.0, "held", 0),
             ("a just past", a, 3.0 + r * 0.6, 4.0 + r * 0.81, "passed", 1),
             ("a back near the start: released for good", a, 3.0, 4.0, "passed", 1),
             ("b still inside its own window", b, 310.0, 300.0, "held", 1)]
    for label, ent, x, z, want, rel in steps:
        n += 1
        got = hold(ent, x, z)
        if got != want or _released(mu, buf) != rel:
            fails.append(f"window {label}: {got} released {_released(mu, buf)} (want {want}, {rel})")
    n += 1
    if not through(a, 0) or a not in [k & ~1 for k in _slot_keys(mu, buf)]:
        fails.append("window: a ground charge (layer 0) must not clear the entry")
    n += 1
    if not through(a, 2) or a in [k & ~1 for k in _slot_keys(mu, buf)] or 2 not in _slot_keys(mu, buf):
        fails.append("window: an airborne charge must tombstone the flyer's entry")
    for label, ent, x, z, want, rel in (("a new window after the air charge", a, 100.0, 100.0, "held", 1),
                                        ("a 15 m into the new window", a, 115.0, 100.0, "held", 1),
                                        ("a past the new window", a, 125.0, 100.0, "passed", 2)):
        n += 1
        got = hold(ent, x, z)
        if got != want or _released(mu, buf) != rel:
            fails.append(f"window {label}: {got} released {_released(mu, buf)} (want {want}, {rel})")
    # an airborne hold (state 30, layer 2) holds and leaves the table alone; the window starts on the ground
    c = 0x505000
    _mover(mu, c, True, 30, FAST, layer=2)
    n += 1
    got = hold(c, 500.0, 500.0)
    if got != "held" or c in [k & ~1 for k in _slot_keys(mu, buf)]:
        fails.append(f"window airborne hold: {got}, in the table {c in [k & ~1 for k in _slot_keys(mu, buf)]}")
    mu.mem_write(c + LAYER_OFF, struct.pack("<i", 0))
    for label, x, want, rel in (("c lands 30 m on", 530.0, "held", 2), ("c 15 m on the ground", 545.0, "held", 2),
                                ("c 21 m on the ground", 551.0, "passed", 3)):
        n += 1
        got = hold(c, x, 500.0)
        if got != want or _released(mu, buf) != rel:
            fails.append(f"window {label}: {got} released {_released(mu, buf)} (want {want}, {rel})")
    # a full table (no empty slot, no tombstone): a new flyer passes, uncounted
    mu2, hold2, _thr2, buf2 = _window_rig(hold_code, through_code)
    mu2.mem_write(buf2 + SLIDE_AT, b"".join(struct.pack("<QQ", 0x7000_0000 + 0x10 * (i + 1), 0)
                                            for i in range(SLIDE_SLOTS)))
    _mover(mu2, a, True, 30, FAST)
    n += 1
    got = hold2(a, 0.0, 0.0)
    if got != "passed" or _released(mu2, buf2) != 0:
        fails.append(f"window full table: {got} released {_released(mu2, buf2)} (want passed, 0)")
    # [D72] the over mark (dv_spent's) is not the hold caves' business: an entry that is over is still that flyer's
    # one entry -- held inside its window, released for good past it -- and an airborne charge clears it whatever
    # its marks, so the next landing opens a new window
    mu3, hold3, through3, buf3 = _window_rig(hold_code, through_code)
    _mover(mu3, a, True, 30, FAST)

    def entries():
        return [k for k in _slot_keys(mu3, buf3) if (k & KEY_MASK) == a]

    def mark_over():
        i = next(i for i, k in enumerate(_slot_keys(mu3, buf3)) if (k & KEY_MASK) == a)
        mu3.mem_write(buf3 + SLIDE_AT + i * 16, struct.pack("<Q", _slot_keys(mu3, buf3)[i] | OVER_BIT))
    hold3(a, 3.0, 4.0)
    mark_over()
    for label, x, want, keys, rel in (
            ("held and over, inside", 5.0, "held", [a | OVER_BIT], 0),
            ("held and over, past the window", 3.0 + r * 1.1, "passed", [a | OVER_BIT | RELEASED_BIT], 1),
            ("released and over, back inside", 3.0, "passed", [a | OVER_BIT | RELEASED_BIT], 1)):
        n += 1
        got = hold3(a, x, 4.0)
        if got != want or entries() != keys or _released(mu3, buf3) != rel:
            fails.append(f"window over mark {label}: {got} entries {[hex(k) for k in entries()]} released "
                         f"{_released(mu3, buf3)} (want {want}, {[hex(k) for k in keys]}, {rel})")
    n += 1
    if not through3(a, 2) or entries() or 2 not in _slot_keys(mu3, buf3):
        fails.append(f"window over mark: an airborne charge must clear an entry that is over, left "
                     f"{[hex(k) for k in entries()]}")
    n += 1
    got = hold3(a, 3.0, 4.0)
    if got != "held" or entries() != [a]:
        fails.append(f"window over mark, the next landing: {got} entries {[hex(k) for k in entries()]} (want held, "
                     f"a new entry with no mark)")
    hold3(a, 4.0, 4.0)
    mark_over()                                        # held and over again, cleared by the next air charge too
    n += 1
    if not through3(a, 2) or entries():
        fails.append("window over mark: an airborne charge must clear a held entry that is over")
    # a tombstone is not a key with marks: the probe goes on past it to the flyer's own entry
    mu4, hold4, _thr4, buf4 = _window_rig(hold_code, through_code)
    _mover(mu4, a, True, 30, FAST)
    home = (a >> 4) & (SLIDE_SLOTS - 1)
    mu4.mem_write(buf4 + SLIDE_AT + home * 16, struct.pack("<Q", 2))
    mu4.mem_write(buf4 + SLIDE_AT + ((home + 1) % SLIDE_SLOTS) * 16,
                  struct.pack("<Qff", a | RELEASED_BIT | OVER_BIT, 3.0, 4.0))
    n += 1
    got = hold4(a, 3.0, 4.0)
    keys = [k for k in _slot_keys(mu4, buf4) if k]
    if got != "passed" or keys != [2, a | RELEASED_BIT | OVER_BIT]:
        fails.append(f"window past a tombstone: {got} keys {[hex(k) for k in keys]} (want passed, the tombstone "
                     f"and the flyer's one released entry)")
    return fails, n


def check_over_close(contact_code, through_code):
    """[D72] _window_close (dv_contact, a landed flyer out of flight movement: the engine takes the melee engage)
    on an entry that is over: a held one is released in place and counted once, a released one is left, and no
    second entry is made for the flyer."""
    fails, n = [], 0
    f = 0x501000
    for label, marks, want_key, closed in (("held and over", OVER_BIT, f | OVER_BIT | RELEASED_BIT, 1),
                                           ("released and over", OVER_BIT | RELEASED_BIT,
                                            f | OVER_BIT | RELEASED_BIT, 0)):
        mu, hold, _through, buf = _window_rig(contact_code, through_code)
        _mover(mu, f, True, 30, FAST)
        mu.mem_write(f + FLYMODE_OFF, struct.pack("<i", 0))
        home = (f >> 4) & (SLIDE_SLOTS - 1)
        mu.mem_write(buf + SLIDE_AT + home * 16, struct.pack("<Qff", f | marks, 3.0, 4.0))
        for step in ("first engage", "second engage"):
            n += 1
            got = hold(f, 3.0, 4.0)
            keys = [k for k in _slot_keys(mu, buf) if k]
            if got != "passed" or keys != [want_key] or _counter(mu, buf, CLOSED_AT) != closed:
                fails.append(f"close over mark {label}, {step}: {got} keys {[hex(k) for k in keys]} closed "
                             f"{_counter(mu, buf, CLOSED_AT)} (want passed, [{want_key:#x}], {closed})")
    # a tombstone is not a key with marks: the probe goes on past it to the flyer's own entry
    mu, hold, _through, buf = _window_rig(contact_code, through_code)
    _mover(mu, f, True, 30, FAST)
    mu.mem_write(f + FLYMODE_OFF, struct.pack("<i", 0))
    home = (f >> 4) & (SLIDE_SLOTS - 1)
    mu.mem_write(buf + SLIDE_AT + home * 16, struct.pack("<Q", 2))
    mu.mem_write(buf + SLIDE_AT + ((home + 1) % SLIDE_SLOTS) * 16, struct.pack("<Qff", f | OVER_BIT, 3.0, 4.0))
    n += 1
    got = hold(f, 3.0, 4.0)
    keys = [k for k in _slot_keys(mu, buf) if k]
    if got != "passed" or keys != [2, f | OVER_BIT | RELEASED_BIT] or _counter(mu, buf, CLOSED_AT) != 1:
        fails.append(f"close past a tombstone: {got} keys {[hex(k) for k in keys]} closed "
                     f"{_counter(mu, buf, CLOSED_AT)} (want passed, the tombstone and the one entry released, 1)")
    return fails, n


def check_slide_speed(hold_code, through_code):
    """[D66] Inside the window the hold needs the flyer still slowing down: the lowest planar speed since the first
    hold is kept per slot; a speed more than SLIDE_GAIN above it ends the slide for good (counted at SPED_AT, not
    at RELEASED_AT); a fresh window after an airborne charge starts a fresh lowest speed; flyers are independent."""
    fails, n = [], 0
    mu, hold, through, buf = _window_rig(hold_code, through_code)
    a, b = 0x501000, 0x503000

    def at(ent, speed, x=3.0, z=4.0):
        mu.mem_write(ent + VEL_OFF, struct.pack("<f", 0.0))
        mu.mem_write(ent + VEL_OFF + 8, struct.pack("<f", -speed))
        return hold(ent, x, z)
    for ent in (a, b):
        _mover(mu, ent, True, 30, FAST)
    g = SLIDE_GAIN
    steps = [("a first hold at 14 m/s", a, 14.0, "held", 0),
             ("a slowed to 7", a, 7.0, "held", 0),
             ("b first hold at 9 (another flyer)", b, 9.0, "held", 0),
             ("a jitters up by less than the gain", a, 7.0 + g * 0.9, "held", 0),
             ("a slows further to 5", a, 5.0, "held", 0),
             ("a back to its old low 7: more than the gain above 5", a, 7.0, "passed", 1),
             ("a slow again (4, above TEST_WALK): released for good", a, 4.0, "passed", 1),
             ("b just under its gain", b, 9.0 + g * 0.95, "held", 1),
             ("b just over its gain", b, 9.0 + g * 1.05, "passed", 2)]
    for label, ent, v, want, sped in steps:
        n += 1
        got = at(ent, v)
        if got != want or _counter(mu, buf, SPED_AT) != sped or _released(mu, buf) != 0:
            fails.append(f"slide speed {label}: {got} sped {_counter(mu, buf, SPED_AT)} released "
                         f"{_released(mu, buf)} (want {want}, {sped}, 0)")
    n += 1
    if not through(a, 2):
        fails.append("slide speed: the airborne charge did not run")
    for label, v, want, sped in (("a new window: first hold at 12", 12.0, "held", 2),
                                 ("a slowed to 8 in the new window", 8.0, "held", 2),
                                 ("a up to 8.4 (under the gain)", 8.0 + g * 0.8, "held", 2),
                                 ("a up to 9 (over the gain above 8)", 9.0, "passed", 3)):
        n += 1
        got = at(a, v, 100.0, 100.0)
        if got != want or _counter(mu, buf, SPED_AT) != sped:
            fails.append(f"slide speed {label}: {got} sped {_counter(mu, buf, SPED_AT)} (want {want}, {sped})")
    # the speed is the planar one: x and z both count
    c = 0x505000
    _mover(mu, c, True, 30, FAST)
    mu.mem_write(c + VEL_OFF, struct.pack("<f", 6.0))
    mu.mem_write(c + VEL_OFF + 8, struct.pack("<f", -8.0))
    n += 1
    first = hold(c, 500.0, 500.0)                       # |v| = 10
    mu.mem_write(c + VEL_OFF, struct.pack("<f", 10.0))
    mu.mem_write(c + VEL_OFF + 8, struct.pack("<f", -3.0))
    second = hold(c, 500.0, 500.0)                      # |v| = 10.44: under the gain above 10
    mu.mem_write(c + VEL_OFF + 8, struct.pack("<f", -5.0))
    third = hold(c, 500.0, 500.0)                       # |v| = 11.18: over it
    if (first, second, third) != ("held", "held", "passed"):
        fails.append(f"slide speed planar: {first} {second} {third} (want held held passed)")
    return fails, n


def check_window_ridden(contact_code, through_code):
    """[AIR-DIVE-BRACE-W1 round 3] A rider (dv_contact, rcx = the rider): the window is keyed on the
    mount; released past the radius; and an airborne charge of the rider (dv_through) clears the mount's
    entry."""
    fails, n = [], 0
    mu, hold, through, buf = _window_rig(contact_code, through_code)
    rider, mount = 0x501000, 0x503000
    mu.mem_write(rider + PARENT_OFF, struct.pack("<Q", mount))
    _mover(mu, mount, True, 30, FAST)
    mu.mem_write(mount + FLYMODE_OFF, struct.pack("<i", 4))

    def at(x, z):
        mu.mem_write(mount + POS_OFF, struct.pack("<f", x))
        mu.mem_write(mount + POS_OFF + 8, struct.pack("<f", z))
        return hold(rider, 0.0, 0.0)          # the rider's own position must not matter
    n += 1
    got = at(0.0, 0.0)
    keys = [k & ~1 for k in _slot_keys(mu, buf)]
    if got != "held" or mount not in keys or rider in keys:
        fails.append(f"window ridden: {got}, keyed on the mount {mount in keys}, on the rider {rider in keys}")
    for label, x, want, rel in (("mount 15 m", 15.0, "held", 0), ("mount past", 25.0, "passed", 1),
                                ("mount back: released", 1.0, "passed", 1)):
        n += 1
        got = at(x, 0.0)
        if got != want or _released(mu, buf) != rel:
            fails.append(f"window ridden {label}: {got} released {_released(mu, buf)} (want {want}, {rel})")
    n += 1
    if not through(rider, 2) or mount in [k & ~1 for k in _slot_keys(mu, buf)]:
        fails.append("window ridden: the rider's airborne charge must clear the mount's entry")
    n += 1
    got = at(1.0, 0.0)
    if got != "held":
        fails.append(f"window ridden after the air charge: {got} (want held)")
    return fails, n


def _counter(mu, buf, at):
    return struct.unpack("<I", bytes(mu.mem_read(buf + at, 4)))[0]


def check_engaged(contact_code, through_code):
    """[FLYER-FIX-1117] dv_contact + dv_through on one buffer. A body already in melee (+0x324 1) whose
    target belongs to another unit is not carried: the engage goes through, counted, and the window closes.
    A body in melee with the flyer's own unit (this charge's own contact) or not in melee is carried. The
    first engage the engine takes ends the window for good, so a ground re-charge from that melee is never
    held; an air re-charge ordered while engaged keeps it closed, a fresh air charge opens a new one."""
    fails, n = [], 0
    mu, hold, through, buf = _window_rig(contact_code, through_code)
    obj = 0x500000
    f, g, e, t_other, t_own = obj + 0x1000, obj + 0x3000, obj + 0x5000, obj + 0x7000, obj + 0x9000
    unit_f, unit_x = 0x6600_0000, 0x7700_0000
    for ent in (f, g):
        _mover(mu, ent, True, 30, FAST)
        mu.mem_write(ent + FLYMODE_OFF, struct.pack("<i", 4))
        mu.mem_write(ent + UNIT_OFF, struct.pack("<Q", unit_f))
    mu.mem_write(t_other + UNIT_OFF, struct.pack("<Q", unit_x))
    mu.mem_write(t_own + UNIT_OFF, struct.pack("<Q", unit_f))

    def body(state, target):
        mu.mem_write(e + MELEE_OFF, struct.pack("<i", state))
        mu.mem_write(e + ORDER_TARGET_OFF, struct.pack("<Q", target))
        return e

    def speed(ent, fast):
        v = FAST if fast else SLOW
        mu.mem_write(ent + VEL_OFF, struct.pack("<fff", v[0], 0.0, v[1]))

    def step(label, got, want, counts):
        nonlocal n
        n += 1
        have = {k: _counter(mu, buf, at) for k, at in (("contact", CONTACT_AT), ("body", ENGAGED_BODY_AT),
                                                       ("closed", CLOSED_AT), ("released", RELEASED_AT))}
        if got != want or any(have[k] != v for k, v in counts.items()):
            fails.append(f"engaged {label}: {got} {have} (want {want}, {counts})")
    # a fresh landing: free bodies, and bodies fighting this flyer's own unit, are carried
    step("fresh: a free body", hold(f, 0.0, 0.0, body(0, 0)), "held", {"contact": 1, "body": 0, "closed": 0})
    step("fresh: no body", hold(f, 1.0, 0.0, 0), "held", {"contact": 2})
    step("fresh: a body fighting this unit", hold(f, 2.0, 0.0, body(1, t_own)), "held", {"contact": 3, "body": 0})
    step("fresh: a body in another state", hold(f, 3.0, 0.0, body(0x13, t_other)), "held", {"contact": 4, "body": 0})
    step("fresh: engaged, no target", hold(f, 3.5, 0.0, body(1, 0)), "held", {"contact": 5, "body": 0})
    # a body locked in melee with another unit: not carried, the window ends
    step("a body fighting another unit", hold(f, 4.0, 0.0, body(1, t_other)), "passed",
         {"contact": 5, "body": 1, "closed": 1})
    step("then a free body: window closed", hold(f, 5.0, 0.0, body(0, 0)), "passed",
         {"contact": 5, "body": 1, "closed": 1})
    # a second flyer: blocked (slow) -> the engine engages -> window closed; a ground re-charge is not held
    step("g first hold", hold(g, 100.0, 0.0, body(0, 0)), "held", {"contact": 6, "closed": 1})
    speed(g, False)
    step("g slowed: the engine engages", hold(g, 104.0, 0.0, body(0, 0)), "passed", {"contact": 6, "closed": 2})
    speed(g, True)
    n += 1
    if not through(g, 0):
        fails.append("engaged: a ground re-charge must resume")
    step("g ground re-charge into its melee", hold(g, 106.0, 0.0, body(1, t_own)), "passed",
         {"contact": 6, "closed": 2, "released": 0})
    # an air re-charge ordered while engaged keeps the window closed
    mu.mem_write(g + MELEE_OFF, struct.pack("<i", 1))
    n += 1
    if not through(g, 2):
        fails.append("engaged: an air re-charge must resume")
    mu.mem_write(g + MELEE_OFF, struct.pack("<i", 0))
    step("g lands from a re-charge out of melee", hold(g, 130.0, 0.0, body(0, 0)), "passed",
         {"contact": 6, "closed": 2})
    # a fresh air charge (not engaged) opens a new window
    n += 1
    if not through(g, 2):
        fails.append("engaged: a fresh air charge must resume")
    step("g lands from a fresh charge", hold(g, 200.0, 0.0, body(0, 0)), "held", {"contact": 7, "closed": 2})
    # a flyer that engaged without ever being held gets a closed entry: its later fast contacts are not held
    h = obj + 0xB000
    _mover(mu, h, True, 30, SLOW)
    mu.mem_write(h + FLYMODE_OFF, struct.pack("<i", 4))
    step("h slow first engage", hold(h, 300.0, 0.0, body(0, 0)), "passed", {"contact": 7, "closed": 3})
    n += 1
    if (h | 1) not in _slot_keys(mu, buf):
        fails.append("engaged: a flyer engaging with no entry must get a released one")
    speed(h, True)
    step("h fast again: not held", hold(h, 301.0, 0.0, body(0, 0)), "passed", {"contact": 7, "closed": 3})
    # a landed ground mover (+0x710 0) engaging closes its window too
    k = obj + 0xD000
    _mover(mu, k, True, 30, FAST)
    step("k ground mover engages", hold(k, 400.0, 0.0, body(0, 0)), "passed", {"contact": 7, "closed": 4})
    # an airborne flyer and a ground unit never touch the table
    a, u = obj + 0xE000, obj + 0xE800
    _mover(mu, a, True, 30, FAST, layer=2)
    mu.mem_write(a + FLYMODE_OFF, struct.pack("<i", 4))
    _mover(mu, u, False, 30, FAST)
    before = _slot_keys(mu, buf)
    step("airborne contact", hold(a, 0.0, 0.0, body(1, t_other)), "passed", {"body": 1, "closed": 4})
    step("ground unit contact", hold(u, 0.0, 0.0, body(1, t_other)), "passed", {"body": 1, "closed": 4})
    n += 1
    if _slot_keys(mu, buf) != before:
        fails.append("engaged: an airborne flyer or a ground unit changed the table")
    return fails, n


def check_engaged_ridden(contact_code, through_code):
    """[FLYER-FIX-1117] A rider (rcx) on a flying mount: the engaged-body test reads the rider's unit, the
    closed window is the mount's, and a rider's air re-charge out of melee keeps the mount's window closed."""
    fails, n = [], 0
    mu, hold, through, buf = _window_rig(contact_code, through_code)
    rider, mount, e, t = 0x501000, 0x503000, 0x505000, 0x507000
    mu.mem_write(rider + PARENT_OFF, struct.pack("<Q", mount))
    mu.mem_write(rider + UNIT_OFF, struct.pack("<Q", 0x6600_0000))
    _mover(mu, mount, True, 30, FAST)
    mu.mem_write(mount + FLYMODE_OFF, struct.pack("<i", 4))
    mu.mem_write(t + UNIT_OFF, struct.pack("<Q", 0x6600_0000))
    mu.mem_write(e + MELEE_OFF, struct.pack("<i", 1))
    mu.mem_write(e + ORDER_TARGET_OFF, struct.pack("<Q", t))
    n += 1
    got = hold(rider, 0.0, 0.0, e)
    if got != "held":
        fails.append(f"engaged ridden: a body fighting the rider's own unit: {got} (want held)")
    mu.mem_write(t + UNIT_OFF, struct.pack("<Q", 0x7700_0000))
    n += 1
    got = hold(rider, 0.0, 0.0, e)
    keys = _slot_keys(mu, buf)
    if got != "passed" or (mount | 1) not in keys or any(k & ~1 == rider for k in keys):
        fails.append(f"engaged ridden: a body fighting another unit: {got}, mount closed {(mount | 1) in keys}")
    # the rider re-charges in the air while engaged: the mount's entry stays closed
    mu.mem_write(rider + MELEE_OFF, struct.pack("<i", 1))
    n += 1
    if not through(rider, 2) or (mount | 1) not in _slot_keys(mu, buf):
        fails.append("engaged ridden: an air re-charge out of melee must keep the mount's window closed")
    mu.mem_write(rider + MELEE_OFF, struct.pack("<i", 0))
    n += 1
    if not through(rider, 2) or any(k & ~1 == mount for k in _slot_keys(mu, buf)):
        fails.append("engaged ridden: a fresh air charge must clear the mount's entry")
    # with no entry left, a re-charge out of melee writes a closed one for the mount, none for the rider
    mu.mem_write(rider + MELEE_OFF, struct.pack("<i", 1))
    n += 1
    keys = _slot_keys(mu, buf) if through(rider, 2) else []
    if (mount | 1) not in keys or any(k & ~1 == rider for k in keys):
        fails.append("engaged ridden: a re-charge out of melee with no entry must close the mount's window")
    mu.mem_write(rider + MELEE_OFF, struct.pack("<i", 0))
    return fails, n


def check_commit(code):
    """[AIR-DIVE-BRACE-W1 round 4] dv_commit: a controller on its landing approach (phase 4 / 5) within
    COMMIT_M of its landing height gets al = 0 (counted, the test not called); any other phase, a higher
    model, a null entity, or mode 0 calls the test once with the original arguments (rcx = rdi, rdx kept,
    r8 = [rbx + 0x38], r9b kept) and keeps its answer. Non-volatile registers and rsp come back."""
    from unicorn import UC_HOOK_CODE, UcError
    from unicorn import x86_const as X
    CODE, RESUME, ORIG, BUF, STACK, OBJ = 0x100000, 0x120000, 0x130000, 0x200000, 0x400000, 0x500000
    keep = (X.UC_X86_REG_RBX, X.UC_X86_REG_RSI, X.UC_X86_REG_RDI, X.UC_X86_REG_RBP, X.UC_X86_REG_R12,
            X.UC_X86_REG_R15, X.UC_X86_REG_XMM6, X.UC_X86_REG_XMM7)
    fails, n = [], 0
    # (mode, phase, height above the landing point, entity present, want the skip)
    cases = [(1, 4, 0.0, True, True), (1, 5, 1.7, True, True), (1, 5, COMMIT_M - 0.01, True, True),
             (1, 5, COMMIT_M + 0.01, True, False), (1, 4, 30.0, True, False), (1, 3, 0.5, True, False),
             (1, 6, 0.5, True, False), (1, 1, 0.0, True, False), (1, 2, 0.0, True, False),
             (0, 5, 1.0, True, False), (1, 5, 1.0, False, False), (1, 5, -0.5, True, True)]
    # (landing point, where dv_commit must leave it) for a model at (704.5, -101.25), radius 1.7: the
    # through-goal far ahead -> 6.7 m on the same line; already in the band (5 m on) -> kept; under the
    # model's edge (1 m on) -> 6.7 m on that line; exactly under the model -> kept (no direction)
    far = (718.0, -160.0)
    dx, dz = far[0] - 704.5, far[1] + 101.25
    k = 6.7 / (dx * dx + dz * dz) ** 0.5
    points = [(far, (704.5 + dx * k, -101.25 + dz * k)), ((704.5, -96.25), (704.5, -96.25)),
              ((705.5, -101.25), (704.5 + 6.7, -101.25)), ((704.5, -101.25), (704.5, -101.25))]
    for (mode, phase, dh, has_ent, want_skip), (pt, want_pt) in [(c_, p_) for c_ in cases for p_ in points]:
        pt = tuple(struct.unpack("<f", struct.pack("<f", v))[0] for v in pt)
        for answer in (0, 1):
            n += 1
            mu = _uc()
            for base, size in ((CODE, 0x1000), (RESUME, 0x1000), (ORIG, 0x1000), (BUF, RIG_BUF),
                               (STACK, 0x10000), (OBJ, 0x10000)):
                mu.mem_map(base, size)
            mu.mem_write(CODE, _fill(code, BUF, RESUME, ORIG))
            mu.mem_write(RESUME, b"\x90")
            mu.mem_write(ORIG, (b"\xb0\x01" if answer else b"\x30\xc0") + b"\xc3")   # mov al,1 / xor al,al; ret
            mu.mem_write(BUF + MODE_AT, struct.pack("<I", mode))
            fc, ent, order = OBJ + 0x1000, OBJ + 0x3000, OBJ + 0x5000
            mu.mem_write(fc, struct.pack("<Q", ent if has_ent else 0))
            mu.mem_write(fc + FC_LAND_Y_OFF, struct.pack("<f", 577.31))
            mu.mem_write(fc + FC_PHASE_OFF, struct.pack("<I", phase))
            mu.mem_write(ent + POS_Y_OFF, struct.pack("<f", 577.31 + dh))
            mu.mem_write(ent + POS_OFF, struct.pack("<f", 704.5))
            mu.mem_write(ent + POS_OFF + 8, struct.pack("<f", -101.25))
            mu.mem_write(ent + RADIUS_OFF, struct.pack("<f", 1.7))
            mu.mem_write(fc + FC_LAND_X_OFF, struct.pack("<f", pt[0]))
            mu.mem_write(fc + FC_LAND_Z_OFF, struct.pack("<f", pt[1]))
            mu.mem_write(order + 0x38, struct.pack("<Q", 0xC0FFEE))
            rsp = STACK + 0x8000
            vals = {X.UC_X86_REG_RDI: fc, X.UC_X86_REG_RBX: order, X.UC_X86_REG_RSP: rsp,
                    X.UC_X86_REG_RDX: order + 0x90, X.UC_X86_REG_R9: 0x01, X.UC_X86_REG_RCX: 0xBAD,
                    X.UC_X86_REG_R8: 0xBAD, X.UC_X86_REG_RAX: 0x5555_0000_0101, X.UC_X86_REG_RSI: 0x51,
                    X.UC_X86_REG_RBP: 0xB7, X.UC_X86_REG_R12: 0xC1, X.UC_X86_REG_R15: 0xF5,
                    X.UC_X86_REG_XMM6: 0x6666, X.UC_X86_REG_XMM7: 0x7777}
            for r, v in vals.items():
                mu.reg_write(r, v)
            calls = []
            mu.hook_add(UC_HOOK_CODE, lambda uc, _a, _s, _d, calls=calls: calls.append(
                (uc.reg_read(X.UC_X86_REG_RCX), uc.reg_read(X.UC_X86_REG_RDX), uc.reg_read(X.UC_X86_REG_R8),
                 uc.reg_read(X.UC_X86_REG_R9) & 0xFF, uc.reg_read(X.UC_X86_REG_RSP))), begin=ORIG, end=ORIG)
            fault = None
            try:
                mu.emu_start(CODE, RESUME + 1, count=200 * STEP_FACTOR)
            except UcError as exc:            # a fault is a failing case, reported below
                fault = str(exc)
            cnt = struct.unpack("<I", bytes(mu.mem_read(BUF + COMMITTED_AT, 4)))[0]
            al = mu.reg_read(X.UC_X86_REG_RAX) & 0xFF
            bad = [r for r in keep if mu.reg_read(r) != vals[r]]
            ok = (mu.reg_read(X.UC_X86_REG_RIP) == RESUME + 1 and mu.reg_read(X.UC_X86_REG_RSP) == rsp
                  and not bad and not fault)
            land = struct.unpack("<f", bytes(mu.mem_read(fc + FC_LAND_X_OFF, 4)))[0], \
                struct.unpack("<f", bytes(mu.mem_read(fc + FC_LAND_Z_OFF, 4)))[0]
            if want_skip:
                ok = ok and cnt == 1 and not calls and al == 0 and all(abs(a - b) < 1e-3 for a, b in zip(land, want_pt))
            else:
                ok = (ok and cnt == 0 and len(calls) == 1 and calls[0][:4] == (fc, order + 0x90, 0xC0FFEE, 1)
                      and calls[0][4] == rsp - 8 and al == answer and land == pt)
            if not ok:
                fails.append(f"commit mode {mode} phase {phase} dh {dh} entity {has_ent} answer {answer}: "
                             f"count {cnt} al {al} calls {calls} changed {bad} {fault or ''}")
    return fails, n


PULL_AT = 0x100     # [D71] the fake flight update's factor on the planar velocity (REC + PULL_AT, outside the cleared 64)
PULL = 0.75         # as the engine's ground charge pulled a landed zombie dragon, 14 -> 10.4 (battle land1)


def _spent_rig(spent_code, keep_code):
    """[D66 addendum] dv_spent at the executor's call site, a fake flight update (ORIG), and dv_keep at the
    stop-flight wrapper's address WRAPPER_FROM_RESUME past the resume, followed by a fake stop-flight that
    ends the flight movement (+0x710 = 0) and clobbers the volatile registers as a real call may. Both fakes
    record rcx, the stack at their entry and their calls. -> (mu, run(fc) -> dict, buffer)."""
    from keystone import Ks, KS_ARCH_X86, KS_MODE_64
    from unicorn import UC_HOOK_CODE, UcError
    from unicorn import x86_const as X
    CODE, ORIG, BUF, STACK, OBJ, REC, RESUME = 0x100000, 0x140000, 0x200000, 0x400000, 0x500000, 0x600000, 0x1000000
    wrapper = RESUME + WRAPPER_FROM_RESUME
    page = wrapper & ~0xFFF
    ks = Ks(KS_ARCH_X86, KS_MODE_64)
    orig = bytes(ks.asm(f"""
    mov rax, {REC:#x}
    mov qword ptr [rax], rcx
    mov qword ptr [rax + 8], rsp
    inc dword ptr [rax + 16]
    mov rdx, qword ptr [rcx]
    test rdx, rdx
    je opulled
    movss xmm0, dword ptr [rdx + {VEL_OFF:#x}]
    mulss xmm0, dword ptr [rax + {PULL_AT:#x}]
    movss dword ptr [rdx + {VEL_OFF:#x}], xmm0
    movss xmm0, dword ptr [rdx + {VEL_OFF + 8:#x}]
    mulss xmm0, dword ptr [rax + {PULL_AT:#x}]
    movss dword ptr [rdx + {VEL_OFF + 8:#x}], xmm0
opulled:
    mov r10, 0xdead10
    mov r11, 0xdead11
    ret
""", ORIG)[0])
    stop = bytes(ks.asm(f"""
    mov rax, {REC:#x}
    mov qword ptr [rax + 24], rcx
    mov qword ptr [rax + 32], rsp
    inc dword ptr [rax + 40]
    and dword ptr [rcx + {FLYMODE_OFF:#x}], 0
    mov rcx, 0xdeadc
    mov rdx, 0xdeadd
    mov r8, 0xdead8
    mov r9, 0xdead9
    mov r10, 0xdead10
    mov r11, 0xdead11
    ret
""", 0)[0])
    mu = _uc()
    for base_, size in ((CODE, 0x1000), (ORIG, 0x1000), (BUF, RIG_BUF), (STACK, 0x10000), (OBJ, 0x10000),
                        (REC, 0x1000), (RESUME, 0x1000), (page, 0x2000)):
        mu.mem_map(base_, size)
    mu.mem_write(CODE, _fill(spent_code, BUF, RESUME, ORIG))
    mu.mem_write(ORIG, orig)
    mu.mem_write(wrapper, _fill(keep_code, BUF) + stop)
    mu.mem_write(RESUME, b"\x90")
    mu.mem_write(BUF + MODE_AT, struct.pack("<I", 1))
    mu.mem_write(BUF + SKIP_SPEED_AT, struct.pack("<f", SKIP_SPEED))
    mu.mem_write(REC + PULL_AT, struct.pack("<f", PULL))
    seen = {}

    def on_code(uc, addr, _size, _data):
        seen["at"] = addr
        uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE, on_code, begin=RESUME, end=RESUME)
    keep = (X.UC_X86_REG_RBX, X.UC_X86_REG_RBP, X.UC_X86_REG_RSI, X.UC_X86_REG_RDI, X.UC_X86_REG_R12,
            X.UC_X86_REG_R13, X.UC_X86_REG_R14, X.UC_X86_REG_R15, X.UC_X86_REG_XMM6)

    def run(fc):
        mu.mem_write(REC, bytes(64))
        rsp = STACK + 0x8000                     # 16-byte aligned, as at the site
        vals = {r: 0x7000 + i for i, r in enumerate(keep)}
        vals[X.UC_X86_REG_RDI] = fc
        for r, v in vals.items():
            mu.reg_write(r, v)
        mu.reg_write(X.UC_X86_REG_RSP, rsp)
        seen.clear()
        try:
            mu.emu_start(CODE, 0, count=20000 * STEP_FACTOR)
        except UcError as exc:        # a fault is a failing case, reported by the caller
            return {"fault": str(exc)}
        rec = bytes(mu.mem_read(REC, 48))
        o_rcx, o_rsp, o_n = struct.unpack_from("<QQI", rec, 0)
        w_rcx, w_rsp, w_n = struct.unpack_from("<QQI", rec, 24)
        return {"resumed": seen.get("at") == RESUME and mu.reg_read(X.UC_X86_REG_RSP) == rsp,
                "changed": [r for r in vals if mu.reg_read(r) != vals[r]],
                "orig": o_n, "orig_ok": o_n == 0 or (o_rcx == fc and o_rsp % 16 == 8),
                "stops": w_n, "stop_rcx": w_rcx, "stop_ok": w_n == 0 or w_rsp % 16 == 8}
    run.stop_at = wrapper + len(keep_code)   # [D72] the fake stop-flight after dv_keep (a test hooks it)
    return mu, run, BUF


def check_spent(code):
    """[D66 addendum] dv_spent: the flight update is always called (rcx = the FC, aligned) and the executor's
    registers come back; in mode 1 a model on the ground, in flight movement, with a flight controller and a slide
    entry (held or ended, found past a tombstone or another key) gets the stop-flight wrapper (rcx = the model,
    aligned), which dv_keep holds while the slide lasts (fast and still slowing, inside the window) and lets stop
    otherwise -- below the walk speed, an ended entry, past the window, a non-moving state; a stopped model is
    counted at ENDED_AT, a held one not. [D71] The fake update pulls the planar velocity to PULL of itself, as the
    engine's ground charge does. Before it, a held entry's lowest becomes min(lowest, the planar speed); after it,
    the held model's planar velocity is set to that lowest (raised or lowered, direction kept) and the four speed
    copies to it, counted at CAPPED_AT; an ended entry, or no held entry, keeps the update's pulled velocity. No wrapper call in mode 0, in the air, for a ground mover, without
    an entry, for an empty FC, without a flight controller, or on a full table without the model. [D72] An entry
    that is over gets none of it; an entry is marked over when its model is on the ground out of flight movement
    (the stop asked here ran, or it was a ground mover) and no faster than max(the skip speed, its walk speed)."""
    fails, n = [], 0
    keep_code = assemble("dv_keep")
    model, other, fc = 0x501000, 0x503000, 0x508000
    home = (model >> 4) & (SLIDE_SLOTS - 1)

    def slot_at(i):
        return SLIDE_AT + (i % SLIDE_SLOTS) * 16

    cases = (
        # label, mode, layer, flymode, state, velocity (x, z), lowest, entry, at, has_fc, want stops, want stop ran,
        # want capped (the velocity set back to the lowest)
        ("mode 0", 0, 0, 4, 30, (0.0, -14.0), 7.0, "held", 0, True, 0, False, False),
        ("in the air", 1, 2, 4, 30, (0.0, -14.0), 7.0, "held", 0, True, 0, False, False),
        ("a ground mover", 1, 0, 0, 30, (0.0, -14.0), 7.0, "held", 0, True, 0, False, False),
        ("no entry", 1, 0, 4, 30, (0.0, -14.0), 7.0, None, 0, True, 0, False, False),
        ("no flight controller", 1, 0, 4, 30, (0.0, -14.0), 7.0, "held", 0, False, 0, False, False),
        ("held, at its lowest", 1, 0, 4, 30, (0.0, -14.0), 14.0, "held", 0, True, 1, False, False),
        ("held, slower than its lowest", 1, 0, 4, 30, (0.0, -5.0), 7.0, "held", 0, True, 1, False, False),
        # [D71] a speed below the lowest must lower it only for a held entry on the ground, in mode 1
        ("mode 0, slower", 0, 0, 4, 30, (0.0, -5.0), 7.0, "held", 0, True, 0, False, False),
        ("in the air, slower", 1, 2, 4, 30, (0.0, -5.0), 7.0, "held", 0, True, 0, False, False),
        ("ended entry, slower than its lowest", 1, 0, 4, 30, (0.0, -5.0), 7.0, "ended", 0, True, 1, True, False),
        ("held, past another key, slower", 1, 0, 4, 30, (0.0, -5.0), 7.0, "other", 0, True, 1, False, False),
        ("held, driven up a little", 1, 0, 4, 30, (0.0, -(7.0 + SLIDE_GAIN * 0.9)), 7.0, "held", 0, True, 1, False,
         True),
        ("held, driven up past the gain", 1, 0, 4, 30, (0.0, -9.0), 7.0, "held", 0, True, 1, False, True),
        ("held, driven up, diagonal", 1, 0, 4, 30, (6.0, -8.0), 5.0, "held", 0, True, 1, False, True),
        ("held, below the walk speed", 1, 0, 4, 30, (0.0, -2.0), 2.0, "held", 0, True, 1, True, False),
        ("ended entry, faster than its lowest", 1, 0, 4, 30, (0.0, -14.0), 7.0, "ended", 0, True, 1, True, False),
        ("held, past the window, driven up", 1, 0, 4, 30, (0.0, -14.0), 7.0, "held", SLIDE_RELEASE_M + 5.0, True, 1,
         True, True),
        ("held, an action state", 1, 0, 4, 55, (0.0, -14.0), 14.0, "held", 0, True, 1, True, False),
        ("held, past a tombstone, driven up", 1, 0, 4, 30, (0.0, -14.0), 7.0, "tomb", 0, True, 1, False, True),
        ("held, past another key", 1, 0, 4, 30, (0.0, -14.0), 14.0, "other", 0, True, 1, False, False),
        ("full table without it", 1, 0, 4, 30, (0.0, -14.0), 7.0, "full", 0, True, 0, False, False),
        # [D72] an entry that is over: flight movement on the ground is the engine's take-off -- no stop-flight
        # call, no cap, the lowest not lowered (the players' reports: a flyer that had dived could not lift off)
        ("over, taking off again, fast", 1, 0, 4, 30, (0.0, -14.0), 7.0, "over", 0, True, 0, False, False),
        ("over, taking off again, slow", 1, 0, 4, 30, (0.0, -5.0), 7.0, "over", 0, True, 0, False, False),
        ("over, waiting to lift off", 1, 0, 4, 0, (0.0, -0.01), 7.0, "over", 0, True, 0, False, False),
        ("over and ended, taking off again", 1, 0, 4, 30, (0.0, -5.0), 7.0, "over_ended", 0, True, 0, False, False),
        ("over, past another key", 1, 0, 4, 30, (0.0, -5.0), 7.0, "over_other", 0, True, 0, False, False),
        # [D72] out of flight movement on the ground with an entry that is not over yet: marked over once it is
        # no faster than its walk speed (TEST_WALK; the fake update leaves PULL of the velocity), nothing else.
        # Still fast: not marked -- the next tick's stop is asked as in the 2026-11-23 release
        ("a ground mover, ended entry", 1, 0, 0, 30, (0.0, -14.0), 7.0, "ended", 0, True, 0, False, False),
        ("a ground mover past another key", 1, 0, 0, 30, (0.0, -14.0), 7.0, "other", 0, True, 0, False, False),
        ("mode 0, a ground mover", 0, 0, 0, 30, (0.0, -14.0), 7.0, "held", 0, True, 0, False, False),
        ("in the air, out of flight movement", 1, 2, 0, 30, (0.0, -14.0), 7.0, "held", 0, True, 0, False, False),
        ("a ground mover, no flight controller", 1, 0, 0, 30, (0.0, -14.0), 7.0, "held", 0, False, 0, False, False),
        ("a slow ground mover", 1, 0, 0, 30, (0.0, -2.0), 7.0, "held", 0, True, 0, False, False),
        ("a slow ground mover, ended entry", 1, 0, 0, 30, (0.0, -2.0), 7.0, "ended", 0, True, 0, False, False),
        ("a slow ground mover past another key", 1, 0, 0, 30, (1.2, -1.6), 7.0, "other", 0, True, 0, False, False),
        ("a ground mover standing", 1, 0, 0, 0, (0.0, 0.0), 7.0, "held", 0, True, 0, False, False),
        ("a ground mover just below the walk speed", 1, 0, 0, 30, (0.0, -(TEST_WALK - 0.1) / PULL), 7.0, "ended", 0,
         True, 0, False, False),
        ("a ground mover just above the walk speed", 1, 0, 0, 30, (0.0, -(TEST_WALK + 0.1) / PULL), 7.0, "ended", 0,
         True, 0, False, False),
        ("a ground mover just above the walk speed, diagonal", 1, 0, 0, 30,
         (0.6 * (TEST_WALK + 0.1) / PULL, -0.8 * (TEST_WALK + 0.1) / PULL), 7.0, "ended", 0, True, 0, False, False),
        ("mode 0, a slow ground mover", 0, 0, 0, 30, (0.0, -2.0), 7.0, "held", 0, True, 0, False, False),
        ("in the air, slow, out of flight movement", 1, 2, 0, 30, (0.0, -2.0), 7.0, "held", 0, True, 0, False,
         False),
        ("a slow ground mover, no flight controller", 1, 0, 0, 30, (0.0, -2.0), 7.0, "held", 0, False, 0, False,
         False),
        # the stop asked here ran: over only when the model is slow after it
        ("ended entry, slow: the dive's last stop", 1, 0, 4, 30, (0.0, -2.0), 7.0, "ended", 0, True, 1, True, False),
        ("held past another key, below the walk speed", 1, 0, 4, 30, (0.0, -2.0), 2.0, "other", 0, True, 1, True,
         False),
        ("held past a tombstone, below the walk speed", 1, 0, 4, 30, (0.0, -2.0), 2.0, "tomb", 0, True, 1, True,
         False),
    )
    marks_of = {"ended": RELEASED_BIT, "over": OVER_BIT, "over_other": OVER_BIT,
                "over_ended": RELEASED_BIT | OVER_BIT}
    for label, mode, layer, fm, state, vel, lowest, entry, at, has_fc, want_stops, want_ran, _was_cap in cases:
        n += 1
        mu, run, buf = _spent_rig(code, keep_code)
        mu.mem_write(buf + MODE_AT, struct.pack("<I", mode))
        _mover(mu, model, has_fc, state, vel, layer=layer)
        speed = math.hypot(vel[0], vel[1])
        for off in SPEED_COPIES:
            mu.mem_write(model + off, struct.pack("<f", speed))
        mu.mem_write(model + FLYMODE_OFF, struct.pack("<i", fm))
        mu.mem_write(model + POS_OFF, struct.pack("<f", 3.0 + at))
        mu.mem_write(model + POS_OFF + 8, struct.pack("<f", 4.0))
        mu.mem_write(fc, struct.pack("<Q", model))
        slot = home
        if entry == "full":
            mu.mem_write(buf + SLIDE_AT, b"".join(struct.pack("<QQ", 0x7000_0000 + 0x10 * (i + 1), 0)
                                                  for i in range(SLIDE_SLOTS)))
        elif entry is not None:
            if entry == "tomb":
                mu.mem_write(buf + slot_at(home), struct.pack("<Q", 2))
                slot = home + 1
            elif entry in ("other", "over_other"):
                mu.mem_write(buf + slot_at(home), struct.pack("<Q", other))
                slot = home + 1
            key = model | marks_of.get(entry, 0)
            mu.mem_write(buf + slot_at(slot), struct.pack("<Qff", key, 3.0, 4.0))
            mu.mem_write(buf + SLIDE_V_AT + (slot % SLIDE_SLOTS) * 4, struct.pack("<f", lowest))
        got = run(fc)
        ran = struct.unpack("<i", bytes(mu.mem_read(model + FLYMODE_OFF, 4)))[0] == 0 and fm != 0
        ended = _counter(mu, buf, ENDED_AT)
        vx, _vy, vz = struct.unpack("<fff", bytes(mu.mem_read(model + VEL_OFF, 12)))
        scalars = [struct.unpack("<f", bytes(mu.mem_read(model + off, 4)))[0] for off in SPEED_COPIES]
        bad = []
        if "fault" in got:
            bad.append(got["fault"])
        else:
            if not got["resumed"] or got["changed"]:
                bad.append(f"resumed {got['resumed']} changed {got['changed']}")
            if got["orig"] != 1 or not got["orig_ok"]:
                bad.append(f"update calls {got['orig']} ok {got['orig_ok']}")
            if ran != want_ran or ended != (1 if want_ran else 0):
                bad.append(f"stop ran {ran} ended {ended} (want {want_ran})")
            if want_ran and (got["stop_rcx"] != model or not got["stop_ok"]):
                bad.append(f"stop rcx {got['stop_rcx']:#x} aligned {got['stop_ok']}")
            asked = _counter(mu, buf, KEPT_AT) + (1 if ran else 0)
            if asked != want_stops:
                bad.append(f"wrapper asked {asked} times (kept {_counter(mu, buf, KEPT_AT)}), want {want_stops}")
            held = mode == 1 and layer == 0 and fm != 0 and has_fc and entry in ("held", "tomb", "other")
            low = min(lowest, speed) if held else lowest
            if held:
                want_v = (vel[0] * low / speed, vel[1] * low / speed) + (low,) * len(SPEED_COPIES)
            else:
                want_v = (vel[0] * PULL, vel[1] * PULL) + (speed,) * len(SPEED_COPIES)
            got_v = (vx, vz, *scalars)
            got_low = (struct.unpack("<f", bytes(mu.mem_read(buf + SLIDE_V_AT + (slot % SLIDE_SLOTS) * 4, 4)))[0]
                       if entry not in (None, "full") else lowest)
            if (any(abs(a - b) > 1e-4 for a, b in zip(got_v, want_v)) or abs(got_low - low) > 1e-4
                    or _counter(mu, buf, CAPPED_AT) != (1 if held else 0)):
                bad.append(f"velocity / speeds {[round(v, 4) for v in got_v]} lowest {got_low:.4f} held "
                           f"{_counter(mu, buf, CAPPED_AT)} (want {[round(v, 4) for v in want_v]}, {low:.4f}, "
                           f"{int(held)})")
            if entry not in (None, "full"):
                # [D72] the key afterwards: over once the model is on the ground out of flight movement (the stop
                # ran, or it was a ground mover already) and no faster than its walk speed, in mode 1, with a
                # flight controller; else as it was
                slow = math.hypot(*want_v[:2]) <= max(SKIP_SPEED, TEST_WALK) + 1e-6
                marked = mode == 1 and layer == 0 and has_fc and (fm == 0 or ran) and slow
                # dv_keep, asked by the cave, releases a held slide that is past its window before the stop runs
                left = held and at > SLIDE_RELEASE_M
                want_key = key | (OVER_BIT if marked else 0) | (RELEASED_BIT if left else 0)
                got_key = struct.unpack("<Q", bytes(mu.mem_read(buf + slot_at(slot), 8)))[0]
                point = struct.unpack("<ff", bytes(mu.mem_read(buf + slot_at(slot) + 8, 8)))
                if got_key != want_key or point != (3.0, 4.0):
                    bad.append(f"key {got_key:#x} point {point} (want {want_key:#x}, (3.0, 4.0))")
                if entry in ("other", "over_other", "tomb"):
                    first = struct.unpack("<Q", bytes(mu.mem_read(buf + slot_at(home), 8)))[0]
                    if first != (2 if entry == "tomb" else other):
                        bad.append(f"the slot before it became {first:#x}")
        if bad:
            fails.append(f"spent {label}: " + "; ".join(bad))
    # [D72] the reports as a sequence on one machine: the dive ends -- the stop is asked on every tick the engine
    # has the flyer back in flight movement, until it is slow (then the entry is over) -- and after that the engine
    # puts the flyer in flight movement on the ground again, tick after tick, to take off: nothing is asked
    for label, entry_marks, lowest, braking in (
            # the ticks of the dive's end: (velocity before the tick, over after it)
            ("ended slide, braked over three ticks", RELEASED_BIT, 7.0,
             (((0.0, -8.7), False), ((0.0, -5.3), False), ((0.0, -2.2), True))),
            ("ended slide, slow at its first stop", RELEASED_BIT, 7.0, (((0.0, -2.0), True),)),
            ("slide ended below the walk speed", 0, 2.0, (((0.0, -2.0), True),))):
        n += 1
        mu, run, buf = _spent_rig(code, keep_code)
        _mover(mu, model, True, 30, braking[0][0])
        mu.mem_write(model + POS_OFF, struct.pack("<f", 3.0))
        mu.mem_write(model + POS_OFF + 8, struct.pack("<f", 4.0))
        mu.mem_write(fc, struct.pack("<Q", model))
        mu.mem_write(buf + slot_at(home), struct.pack("<Qff", model | entry_marks, 3.0, 4.0))
        mu.mem_write(buf + SLIDE_V_AT + home * 4, struct.pack("<f", lowest))
        trail, want = [], []
        for vel, over in braking:
            mu.mem_write(model + FLYMODE_OFF, struct.pack("<i", 4))
            mu.mem_write(model + VEL_OFF, struct.pack("<fff", vel[0], 0.0, vel[1]))
            got = run(fc)
            key_now = struct.unpack("<Q", bytes(mu.mem_read(buf + slot_at(home), 8)))[0]
            trail += [got.get("stops"), struct.unpack("<i", bytes(mu.mem_read(model + FLYMODE_OFF, 4)))[0],
                      bool(key_now & OVER_BIT), (key_now & KEY_MASK) == model]
            want += [1, 0, over, True]
        ended = _counter(mu, buf, ENDED_AT)
        # what the dive's own last tick left (a held slide is capped once more on it): nothing below may change it
        capped = _counter(mu, buf, CAPPED_AT)
        lowest = struct.unpack("<f", bytes(mu.mem_read(buf + SLIDE_V_AT + home * 4, 4)))[0]
        key_end = struct.unpack("<Q", bytes(mu.mem_read(buf + slot_at(home), 8)))[0]
        for vel in ((0.0, -0.01), (0.0, -6.0), (0.0, -14.0)):       # waiting to lift off, then moving off
            mu.mem_write(model + FLYMODE_OFF, struct.pack("<i", 4))
            mu.mem_write(model + VEL_OFF, struct.pack("<fff", vel[0], 0.0, vel[1]))
            got = run(fc)
            vx, _vy, vz = struct.unpack("<fff", bytes(mu.mem_read(model + VEL_OFF, 12)))
            fm_now = struct.unpack("<i", bytes(mu.mem_read(model + FLYMODE_OFF, 4)))[0]
            trail += [got.get("stops"), fm_now, round(vz / vel[1], 4) if "fault" not in got else got["fault"]]
            want += [0, 4, PULL]
        low_now = struct.unpack("<f", bytes(mu.mem_read(buf + SLIDE_V_AT + home * 4, 4)))[0]
        key_now = struct.unpack("<Q", bytes(mu.mem_read(buf + slot_at(home), 8)))[0]
        if (trail != want or ended != len(braking) or _counter(mu, buf, ENDED_AT) != ended
                or _counter(mu, buf, CAPPED_AT) != capped or abs(low_now - lowest) > 1e-6
                or key_now != key_end or key_end != model | entry_marks | OVER_BIT):
            fails.append(f"spent take-off after the dive ({label}): {trail} ended {ended} -> "
                         f"{_counter(mu, buf, ENDED_AT)} capped {capped} -> {_counter(mu, buf, CAPPED_AT)} lowest "
                         f"{lowest} -> {low_now} key {key_end:#x} -> {key_now:#x} (want {want}, {len(braking)}, key "
                         f"{model | entry_marks | OVER_BIT:#x})")
    # [D72] the bound of "slow" is max(the skip speed, the walk speed of the model's record), dv_keep's own: a
    # ground mover with an ended entry, the speed the update leaves, the record's walk speed (None: no record)
    for label, after, walk, over in (("no record, above the skip speed", 1.5, None, False),
                                     ("no record, below the skip speed", SKIP_SPEED * 0.6, None, True),
                                     ("a fast walker, below its walk speed", 4.5, 6.0, True),
                                     ("a fast walker, above its walk speed", 6.5, 6.0, False),
                                     ("a slow walker, below the skip speed", SKIP_SPEED * 0.8, 0.2, True),
                                     ("a slow walker, above the skip speed", SKIP_SPEED * 1.2, 0.2, False)):
        n += 1
        mu, run, buf = _spent_rig(code, keep_code)
        _mover(mu, model, True, 30, (0.0, -after / PULL), walk=walk)
        mu.mem_write(model + FLYMODE_OFF, struct.pack("<i", 0))
        mu.mem_write(fc, struct.pack("<Q", model))
        mu.mem_write(buf + slot_at(home), struct.pack("<Qff", model | RELEASED_BIT, 3.0, 4.0))
        got = run(fc)
        key_now = struct.unpack("<Q", bytes(mu.mem_read(buf + slot_at(home), 8)))[0]
        want_key = model | RELEASED_BIT | (OVER_BIT if over else 0)
        if "fault" in got or got.get("stops") != 0 or key_now != want_key:
            fails.append(f"spent over bound ({label}): {got} key {key_now:#x} (want no stop, {want_key:#x})")
    # [D72] the slot changes hands while the stop runs (another thread's air charge clears it, another flyer claims
    # it): the mark is for the key that was asked, so the new owner's entry is left exactly as it is
    n += 1
    mu, run, buf = _spent_rig(code, keep_code)
    _mover(mu, model, True, 30, (0.0, -2.0))       # slow after the stop: the mark is reached
    mu.mem_write(model + FLYMODE_OFF, struct.pack("<i", 4))
    mu.mem_write(fc, struct.pack("<Q", model))
    mu.mem_write(buf + slot_at(home), struct.pack("<Qff", model | RELEASED_BIT, 3.0, 4.0))
    from unicorn import UC_HOOK_CODE
    mu.hook_add(UC_HOOK_CODE, lambda uc, _a, _s, _d: uc.mem_write(buf + slot_at(home), struct.pack("<Q", other)),
                begin=run.stop_at, end=run.stop_at)
    got = run(fc)
    key_now = struct.unpack("<Q", bytes(mu.mem_read(buf + slot_at(home), 8)))[0]
    if "fault" in got or got.get("stops") != 1 or key_now != other:
        fails.append(f"spent slot changed hands during the stop: {got} key {key_now:#x} (want one stop, {other:#x})")
    # an empty FC: the update runs, nothing else
    n += 1
    mu, run, buf = _spent_rig(code, keep_code)
    mu.mem_write(fc, struct.pack("<Q", 0))
    got = run(fc)
    if "fault" in got or not got["resumed"] or got["orig"] != 1 or _counter(mu, buf, KEPT_AT):
        fails.append(f"spent an empty FC: {got}")
    return fails, n


def check_glide(code):
    """[D71] dv_glide on a synthetic entity (rbx), the stolen load after it: a held slide entry (mode 1, flight
    controller, on the ground, in flight movement; found past a tombstone or another key) has its planar velocity
    and its slot's lowest set to min(L, s + max(0, L - t)) (L the lowest, s the planar speed, t the drive momentum
    over the mass; L when the mass is not above 0), direction kept, the height component and every other register
    and xmm0-xmm4 back, counted at GLIDED_AT; xmm10 then reads the new +0xe0. Nothing changes for an ended entry, no
    entry, mode 0, the air, a ground mover, no flight controller or a near-zero velocity."""
    from keystone import Ks, KS_ARCH_X86, KS_MODE_64
    from unicorn import UcError
    from unicorn import x86_const as X
    CODE, BUF, STACK, OBJ = 0x100000, 0x200000, 0x400000, 0x500000
    stolen = bytes(Ks(KS_ARCH_X86, KS_MODE_64).asm("movss xmm10, dword ptr [rbx + 0xe0]", 0)[0])
    fails, n = [], 0
    ent, other = OBJ + 0x1000, OBJ + 0x3000
    home = (ent >> 4) & (SLIDE_SLOTS - 1)
    cases = (  # label, mode, layer, flymode, has_fc, entry, velocity, lowest, want held[, drive speed, mass]
        ("held, pulled up", 1, 0, 4, True, "held", (0.0, -10.4), 14.0, True),
        ("touchdown: pull and bodies", 1, 0, 4, True, "held", (0.24, -9.92), 14.0, True, 10.4, 5000.0),
        ("held, bodies took some", 1, 0, 4, True, "held", (0.31, -12.74), 14.0, True, 14.0, 5000.0),
        ("held, drive above the lowest", 1, 0, 4, True, "held", (0.0, -13.0), 14.0, True, 16.0, 5000.0),
        ("held, no mass", 1, 0, 4, True, "held", (0.0, -10.4), 14.0, True, 14.0, 0.0),
        ("held, pulled down", 1, 0, 4, True, "held", (6.0, -8.0), 7.0, True),
        ("held, diagonal at its lowest", 1, 0, 4, True, "held", (3.0, -4.0), 5.0, True),
        ("held past a tombstone", 1, 0, 4, True, "tomb", (0.0, -10.4), 14.0, True),
        ("held past another key", 1, 0, 4, True, "other", (0.0, -10.4), 14.0, True),
        ("ended", 1, 0, 4, True, "ended", (0.0, -10.4), 14.0, False),
        # [D72] an entry that is over is the engine's own take-off: the velocity and the lowest stay
        ("over, taking off again", 1, 0, 4, True, "over", (0.0, -10.4), 14.0, False),
        ("over, slower than the old lowest", 1, 0, 4, True, "over", (0.0, -3.0), 14.0, False),
        ("over and ended", 1, 0, 4, True, "over_ended", (0.0, -10.4), 14.0, False),
        ("no entry", 1, 0, 4, True, None, (0.0, -10.4), 14.0, False),
        ("mode 0", 0, 0, 4, True, "held", (0.0, -10.4), 14.0, False),
        ("in the air", 1, 2, 4, True, "held", (0.0, -10.4), 14.0, False),
        ("a ground mover", 1, 0, 0, True, "held", (0.0, -10.4), 14.0, False),
        ("no flight controller", 1, 0, 4, False, "held", (0.0, -10.4), 14.0, False),
        ("standing still", 1, 0, 4, True, "held", (0.0, 0.0), 14.0, False),
    )
    regs = {X.UC_X86_REG_RAX: 0x11, X.UC_X86_REG_RCX: 0x22, X.UC_X86_REG_RDX: 0x33, X.UC_X86_REG_R8: 0x44,
            X.UC_X86_REG_R9: 0x55, X.UC_X86_REG_R10: 0x66, X.UC_X86_REG_R11: 0x77, X.UC_X86_REG_XMM0: 0x1234,
            X.UC_X86_REG_XMM1: 0x5678, X.UC_X86_REG_XMM2: 0x9abc, X.UC_X86_REG_XMM3: 0xdef0,
            X.UC_X86_REG_XMM4: 0x2468}
    for case in cases:
        label, mode, layer, fm, has_fc, entry, vel, lowest, want = case[:9]
        drive, mass = case[9:] if len(case) > 9 else (10.4, 5000.0)
        for flags in (0x202, 0x8D7):
            n += 1
            mu = _uc()
            for b_, size in ((CODE, 0x2000), (BUF, RIG_BUF), (STACK, 0x10000), (OBJ, 0x10000)):
                mu.mem_map(b_, size)
            body = _fill(code, BUF) + stolen
            mu.mem_write(CODE, body)
            mu.mem_write(BUF + MODE_AT, struct.pack("<I", mode))
            mu.mem_write(ent + FC_OFF, struct.pack("<Q", OBJ + 0x8000 if has_fc else 0))
            mu.mem_write(ent + LAYER_OFF, struct.pack("<i", layer))
            mu.mem_write(ent + FLYMODE_OFF, struct.pack("<i", fm))
            mu.mem_write(ent + VEL_OFF, struct.pack("<fff", vel[0], -1.5, vel[1]))
            mu.mem_write(ent + MASS_OFF, struct.pack("<f", mass))
            mu.mem_write(ent + DRIVE_OFF, struct.pack("<ff", 0.6 * drive * mass, -0.8 * drive * mass))
            slot = home
            if entry is not None:
                if entry == "tomb":
                    mu.mem_write(BUF + SLIDE_AT + home * 16, struct.pack("<Q", 2))
                    slot = home + 1
                elif entry == "other":
                    mu.mem_write(BUF + SLIDE_AT + home * 16, struct.pack("<Q", other))
                    slot = home + 1
                key = ent | {"ended": RELEASED_BIT, "over": OVER_BIT,
                             "over_ended": RELEASED_BIT | OVER_BIT}.get(entry, 0)
                mu.mem_write(BUF + SLIDE_AT + (slot % SLIDE_SLOTS) * 16, struct.pack("<Qff", key, 0.0, 0.0))
                mu.mem_write(BUF + SLIDE_V_AT + (slot % SLIDE_SLOTS) * 4, struct.pack("<f", lowest))
            for r, v in regs.items():
                mu.reg_write(r, v)
            mu.reg_write(X.UC_X86_REG_RBX, ent)
            mu.reg_write(X.UC_X86_REG_RSP, STACK + 0x8000)
            mu.reg_write(X.UC_X86_REG_EFLAGS, flags)
            try:
                mu.emu_start(CODE, CODE + len(body), count=5000 * STEP_FACTOR)
            except UcError as exc:      # a fault is a failing case
                fails.append(f"glide {label}: faulted {exc}")
                continue
            bad = []
            changed = [r for r, v in regs.items() if mu.reg_read(r) != v]
            if changed or mu.reg_read(X.UC_X86_REG_RSP) != STACK + 0x8000 or mu.reg_read(X.UC_X86_REG_RBX) != ent \
                    or (mu.reg_read(X.UC_X86_REG_EFLAGS) & 0x8D5) != (flags & 0x8D5):
                bad.append(f"registers changed {changed}")
            vx, vy, vz = struct.unpack("<fff", bytes(mu.mem_read(ent + VEL_OFF, 12)))
            speed = math.hypot(*vel)
            new = min(lowest, speed + max(0.0, lowest - drive)) if mass > 0 else lowest
            k = new / speed if want else 1.0
            if entry is not None:
                got_low = struct.unpack("<f", bytes(mu.mem_read(BUF + SLIDE_V_AT + (slot % SLIDE_SLOTS) * 4, 4)))[0]
                if abs(got_low - (new if want else lowest)) > 1e-4:
                    bad.append(f"lowest {got_low:.4f} (want {new if want else lowest:.4f})")
            if abs(vx - vel[0] * k) > 1e-4 or abs(vz - vel[1] * k) > 1e-4 or vy != -1.5:
                bad.append(f"velocity {vx:.4f},{vy:.4f},{vz:.4f} (want {vel[0] * k:.4f},-1.5,{vel[1] * k:.4f})")
            x10 = struct.unpack("<f", struct.pack("<I", mu.reg_read(X.UC_X86_REG_XMM10) & 0xFFFFFFFF))[0]
            if abs(x10 - vx) > 1e-6:
                bad.append(f"xmm10 {x10} is not the stored +0xe0 {vx}")
            if _counter(mu, BUF, GLIDED_AT) != (1 if want else 0):
                bad.append(f"glided {_counter(mu, BUF, GLIDED_AT)} (want {int(want)})")
            if bad:
                fails.append(f"glide {label} flags {flags:#x}: " + "; ".join(bad))
    return fails, n


def _keep_and_window(code):
    f1, n1 = check_keep(code)
    f2, n2 = check_window(code, assemble("dv_through"))
    f3, n3 = check_slide_speed(code, assemble("dv_through"))           # [D66]
    return f1 + f2 + f3, n1 + n2 + n3


def _through_and_window(code):
    f1, n1 = check_through(code)
    f2, n2 = check_window(assemble("dv_keep"), code)
    f3, n3 = check_window_ridden(assemble("dv_contact"), code)
    f4, n4 = check_engaged(assemble("dv_contact"), code)
    f5, n5 = check_engaged_ridden(assemble("dv_contact"), code)
    f6, n6 = check_over_close(assemble("dv_contact"), code)             # [D72]
    return f1 + f2 + f3 + f4 + f5 + f6, n1 + n2 + n3 + n4 + n5 + n6


def _contact_and_window(code):
    f1, n1 = check_contact(code)
    f2, n2 = check_window_ridden(code, assemble("dv_through"))
    f3, n3 = check_engaged(code, assemble("dv_through"))
    f4, n4 = check_engaged_ridden(code, assemble("dv_through"))
    f5, n5 = check_over_close(code, assemble("dv_through"))             # [D72]
    return f1 + f2 + f3 + f4 + f5, n1 + n2 + n3 + n4 + n5


CHECKS = {"dv_through": _through_and_window, "dv_skip": check_skip, "dv_keep": _keep_and_window,
          "dv_engage": lambda code: check_call_skip("dv_engage", code),
          "dv_reorder": lambda code: check_call_skip("dv_reorder", code),
          "dv_reorder_move": lambda code: check_call_skip("dv_reorder_move", code),
          "dv_attack_move": lambda code: check_call_skip("dv_attack_move", code),
          "dv_tick_move": lambda code: check_call_skip("dv_tick_move", code),
          "dv_contact": _contact_and_window,
          "dv_settle": lambda code: check_call_skip("dv_settle", code),
          "dv_commit": check_commit,
          "dv_spent": check_spent, "dv_glide": check_glide}                                    # [D66 addendum]

# negative controls: each mutant must fail at least one case
MUTANTS = (
    ("through ignores the switch", "dv_through", "    jne orig\n    mov r11, qword ptr [r9 + 0x128]",
     "    nop\n    mov r11, qword ptr [r9 + 0x128]"),
    ("through keeps the flag", "dv_through", "    mov r8b, bl\n    jmp back", "    mov r8b, 1\n    jmp back"),
    ("through misses a ridden flyer", "dv_through", "    mov r11, qword ptr [r11 + 0x128]\n", "    mov r11, 0\n"),
    # [PATCH-906 2026-12-08] the 9.0.6 rule for non-flyers and the r10 copy CA's block leaves
    ("through runs the 9.0.5 rule", "dv_through", "    test al, 8\n    je one\n", "    jmp one\n"),
    ("through drops flag 0x02", "dv_through", "    test al, 2\n    je back\n", "    jmp back\n"),
    ("through leaves r10 the buffer", "dv_through", "back:\n    mov r10, r9\n", "back:\n"),
    ("skip on the old scalar speed", "dv_skip", "movss xmm0, dword ptr [r11 + 0xe0]",
     "movss xmm0, dword ptr [r11 + 0x23c]"),
    ("skip on state 30 only", "dv_skip", "    je moving\n", "    jne pass\n"),
    ("skip ignores the speed", "dv_skip", "    lea rsp, [rsp + 32]\n    jbe pass\n",
     "    lea rsp, [rsp + 32]\n    nop\n"),
    ("skip lets every attack of a moving flyer through", "dv_skip", "    cmp eax, 4\n    jbe pass\n",
     "    jmp pass\n"),
    ("skip lets the landing tick through", "dv_skip", "    jl strict\n", "    nop\n"),
    # [D64] the walk-speed hand-off
    ("keep ignores the walk speed", "dv_keep", "    maxss xmm1, dword ptr [rax + 0x1c]\n", "    nop\n"),
    ("keep reads the null record", "dv_keep", "    test rax, rax\n    je walkdone\n", "    nop\n"),
    ("keep takes the lower of the two", "dv_keep", "    maxss xmm1, dword ptr [rax + 0x1c]\n",
     "    minss xmm1, dword ptr [rax + 0x1c]\n"),
    ("keep reads run speed", "dv_keep", "    maxss xmm1, dword ptr [rax + 0x1c]\n",
     "    maxss xmm1, dword ptr [rax + 0x20]\n"),
    ("keep loses rax", "dv_keep", "walkdone:\n    pop rax\n", "walkdone:\n    pop r9\n"),
    ("keep for ground units too", "dv_keep", "    test rax, rax\n    je pass\n", "    test rax, rax\n    nop\n"),
    ("keep forgets xmm0", "dv_keep", "    movdqu xmm0, xmmword ptr [rsp]\n", ""),
    ("keep forgets the landed state 0", "dv_keep", "    cmp dword ptr [rcx + 0x26c], 0\n    jne pass\n",
     "    jmp pass\n"),
    ("keep holds state 0 in the air too", "dv_keep", "    cmp dword ptr [rcx + 0x104], 0\n    jne pass\nmoving:",
     "moving:"),
    ("engage forgets the landed state 0", "dv_engage", "    cmp dword ptr [r11 + 0x26c], 0\n    jne pass\n",
     "    jmp pass\n"),
    ("engage skips every call", "dv_engage", "    jbe pass\n", "    nop\n"),
    ("engage forgets xmm2", "dv_engage", "    movaps xmm2, xmm7\n", ""),
    ("engage misses a ridden flyer", "dv_engage", "    cmovne r11, rax\n", ""),
    ("engage in the air too", "dv_engage", "    cmp dword ptr [r11 + 0x104], 0\n    jne pass\n", ""),
    ("engage for ground movers too", "dv_engage", "    cmp dword ptr [r11 + 0x710], 0\n    je pass\n", ""),
    ("reorder forgets r9", "dv_reorder", "    mov r9d, esi\n", ""),
    ("reorder for ground units too", "dv_reorder", "    test rax, rax\n    je pass\n",
     "    test rax, rax\n    nop\n"),
    ("reorder move forgets the store", "dv_reorder_move", "    movss dword ptr [rbp + 0x14], xmm0\n", ""),
    ("attack move forgets the zero r9", "dv_attack_move", "    xor r9d, r9d\n", ""),
    ("attack move forgets the callee's entity", "dv_attack_move", "    mov rcx, rsi\n", ""),
    ("reorder move on the order, not its entity", "dv_reorder_move", "    mov r11, qword ptr [rdi + 8]\n",
     "    mov r11, rdi\n"),
    ("contact holds every body", "dv_contact", "    jbe pass\n", "    nop\n"),
    ("contact misses a ridden flyer", "dv_contact", "    cmovne r11, rax\n", ""),
    ("contact in the air too", "dv_contact", "    cmp dword ptr [r11 + 0x104], 0\n    jne pure\n    cmp dword ptr [r11 + 0x710]",
     "    cmp dword ptr [r11 + 0x710]"),
    ("contact for ground movers too", "dv_contact", "    cmp dword ptr [r11 + 0x710], 0\n    je pass\n", ""),
    ("contact for ground units too", "dv_contact", "    mov rax, qword ptr [r11 + 0x128]\n    test rax, rax\n    je pure\n",
     "    mov rax, qword ptr [r11 + 0x128]\n    test rax, rax\n    nop\n"),
    ("contact on the wrong register", "dv_contact", "    mov r11, rcx\n", "    mov r11, rdx\n"),
    ("contact forgets rax", "dv_contact", "    pop rax\n    popfq\n    ret\n", "    pop r11\n    popfq\n    ret\n"),
    ("tick move forgets the store", "dv_tick_move", "    movss dword ptr [rsp + 0x74], xmm3\n", ""),
    ("tick move on the order, not its entity", "dv_tick_move", "    mov r11, qword ptr [rbx + 8]\n",
     "    mov r11, rbx\n"),
    ("settle forgets the zero r8", "dv_settle", "    xor r8d, r8d\n", ""),
    ("settle forgets the callee's entity", "dv_settle", "    mov rcx, rdi\n", ""),
    ("settle forgets the goal", "dv_settle", "    mov rdx, rax\n", ""),
    ("settle holds every body", "dv_settle", "    jbe pass\n", "    nop\n"),
    ("settle in the air too", "dv_settle", "    cmp dword ptr [r11 + 0x104], 0\n    jne pass\n", ""),
    ("settle for ground movers too", "dv_settle", "    cmp dword ptr [r11 + 0x710], 0\n    je pass\n", ""),
    ("settle misses a ridden flyer", "dv_settle", "    cmovne r11, rax\n", ""),
    ("settle on the old counter", "dv_settle", "    lock inc dword ptr [r10 + 44]\n", "    lock inc dword ptr [r10 + 36]\n"),
    ("contact on the shared counter", "dv_contact", "    lock inc dword ptr [r10 + 40]\n",
     "    lock inc dword ptr [r10 + 32]\n"),
    # [AIR-DIVE-BRACE-W1 round 3] the slide window
    ("window never releases", "dv_keep", "    jb wspeed\n", "    jmp wspeed\n"),
    ("window starts in the air", "dv_keep", "    jne wair\n", "    nop\n"),
    # [AIR-DIVE-BRACE-W1 round 4] the landing commit
    ("commit at any height", "dv_commit", "    ja pass\n    movss xmm0, dword ptr [rcx + 0x10]",
     "    nop\n    movss xmm0, dword ptr [rcx + 0x10]"),
    ("commit in every phase", "dv_commit", "    cmp eax, 1\n    ja pass\n", "    cmp eax, 1\n    nop\n"),
    ("commit answers yes", "dv_commit", "    xor eax, eax\n    jmp back\n", "    mov eax, 1\n    jmp back\n"),
    ("commit in mode 0 too", "dv_commit", "    cmp dword ptr [r10 + 0], 1\n    jne pass\n",
     "    cmp dword ptr [r10 + 0], 1\n    nop\n"),
    ("commit forgets r8", "dv_commit", "    mov r8, qword ptr [rbx + 0x38]\n", ""),
    ("commit keeps the far landing point", "dv_commit", "    movss dword ptr [rcx + 0x10], xmm0\n", ""),
    ("commit moves only x", "dv_commit", "    movss dword ptr [rcx + 0x18], xmm1\n", ""),
    ("commit moves a point already in the band", "dv_commit", "    jb inband\n", "    nop\n"),
    ("commit ignores the radius", "dv_commit", "    addss xmm5, xmm3\n", ""),
    ("commit leaves a point under the model", "dv_commit", "    jbe ahead\n", "    jbe inband\n"),
    ("commit on the settle counter", "dv_commit", "    lock inc dword ptr [r10 + 52]\n",
     "    lock inc dword ptr [r10 + 44]\n"),
    ("window releases at once", "dv_keep", "    jb wspeed\n", "    nop\n"),
    # [D66] the hold ends when the flyer stops slowing down
    ("slide speed never ends", "dv_keep", "    jbe whold\n    lock or", "    jmp whold\n    lock or"),
    ("slide speed ends on any rise", "dv_keep", "    subss xmm0, xmm1\n    mov eax, 0x3f000000", "    subss xmm0, xmm1\n    mov eax, 0"),
    ("slide speed ignores rises", "dv_keep", "    subss xmm0, xmm1\n    mov eax", "    subss xmm0, xmm1\n    xorps xmm0, xmm0\n    mov eax"),
    ("slide speed lowest never lowered", "dv_keep", "    jae wnot_lower\n    movss dword ptr", "    jmp wnot_lower\n    movss dword ptr"),
    ("slide speed first hold not written", "dv_keep", "    movss dword ptr [r10 + rax*4 + 4160], xmm0\n    jmp whold\nwfound:", "    jmp whold\nwfound:"),
    ("slide speed on the window counter", "dv_keep", "    lock inc dword ptr [r10 + 5184]\n", "    lock inc dword ptr [r10 + 48]\n"),
    ("slide speed not sticky", "dv_keep", "    jbe whold\n    lock or qword ptr [rbx], 1\n", "    jbe whold\n"),
    ("slide speed on x only", "dv_keep", "    addss xmm0, xmm1\n    sqrtss", "    sqrtss"),
    ("slide speed squared", "dv_keep", "    sqrtss xmm0, xmm0\n", ""),
    ("window not sticky", "dv_keep", "    lock or qword ptr [rbx], 1\n", ""),
    ("window release uncounted", "dv_keep", "    lock inc dword ptr [r10 + 48]\n", ""),
    ("window on x only", "dv_keep", "    addss xmm0, xmm1\n    mov eax", "    mov eax"),
    ("window forgets xmm1 on release", "dv_keep",
     "    movdqu xmm1, xmmword ptr [rsp + 16]\n    lea rsp, [rsp + 32]\n    pop r9\n",
     "    lea rsp, [rsp + 32]\n    pop r9\n"),
    ("window full table holds", "dv_keep", "    test rcx, rcx\n    je wpass_out\n",
     "    test rcx, rcx\n    je whold\n"),
    ("window ignores a released key", "dv_contact", "    xor rdx, 1\n    cmp rdx, r9\n    je wpass_out\n",
     "    xor rdx, 1\n    cmp rdx, r9\n    nop\n"),
    ("through never clears", "dv_through", "    mov qword ptr [r10 + rdx + 64], 2\n", ""),
    ("through clears on a ground charge", "dv_through", "    je wclr_done\n", "    nop\n"),
    ("through clears the rider, not the mount", "dv_through", "    cmovne rcx, rax\n", ""),
    # [FLYER-FIX-1117] engaged bodies and the first engage
    ("contact carries a body in another unit's melee", "dv_contact",
     "    lock inc dword ptr [r10 + 60]\n    jmp pass\n", "    jmp nobody\n"),
    ("contact ignores whose melee the body is in", "dv_contact",
     "    cmp rax, qword ptr [rcx + 0x2e8]\n    je nobody\n", "    cmp rax, qword ptr [rcx + 0x2e8]\n    nop\n"),
    ("contact counts any engage state", "dv_contact",
     "    cmp dword ptr [rax + 0x324], 1\n    jne nobody\n", "    cmp dword ptr [rax + 0x324], 1\n    nop\n"),
    ("contact leaves the window open on the first engage", "dv_contact",
     "    lock bts qword ptr [rbx], 0\n", "    bt qword ptr [rbx], 0\n"),
    ("close inserts an open entry", "dv_contact", "    or rbx, 1\n    lock cmpxchg16b", "    lock cmpxchg16b"),
    ("close uncounted", "dv_contact", "    jc cout\n    lock inc dword ptr [r10 + 56]\n", "    jc cout\n"),
    ("engaged body uncounted", "dv_contact", "    lock inc dword ptr [r10 + 60]\n", ""),
    ("contact closes for a ground unit", "dv_contact", "    je pure\n    cmp dword ptr [r11 + 0x104], 0\n",
     "    je pass\n    cmp dword ptr [r11 + 0x104], 0\n"),
    ("contact closes for an airborne flyer", "dv_contact", "    cmp dword ptr [r11 + 0x104], 0\n    jne pure\n",
     "    cmp dword ptr [r11 + 0x104], 0\n    jne pass\n"),
    ("through clears an engaged re-charge", "dv_through", "    jne wclr_go\n", "    jmp wclr_go\n"),
    ("through closes the rider, not the mount", "dv_through",
     "    mov r11, qword ptr [r9 + 0x2e0]\n    test r11, r11\n    cmove r11, r9\n", "    mov r11, r9\n"),
    # [D66 addendum] dv_spent
    ("spent ignores the switch", "dv_spent", "    cmp dword ptr [r10 + 0], 1\n    jne back\n", "    nop\n"),
    ("spent asks in the air", "dv_spent", "    cmp dword ptr [rcx + 0x104], 0\n    jne back\n", "    nop\n"),
    ("spent asks a ground mover", "dv_spent", "    cmp dword ptr [rcx + 0x710], 0\n    je sover\n", ""),
    ("spent asks without an entry", "dv_spent", "    je sfound\n", "    jmp sfound\n"),
    ("spent ignores an ended entry", "dv_spent", "    and rdx, -4\n", "    nop\n"),
    ("spent caps an ended entry", "dv_spent", "    test r9b, 1\n    jne sask\n", "    nop\n"),
    # [D71] the hold: raised as well as lowered, lowered before the update by the bodies only
    ("spent never holds", "dv_spent", "    comiss xmm0, xmm5\n    jbe sask\n", "    jmp sask\n"),
    # [D71] dv_glide
    ("glide never sets", "dv_glide", "    comiss xmm0, xmm1\n    jbe gdone\n", "    jmp gdone\n"),
    ("glide ignores the switch", "dv_glide", "    cmp dword ptr [r10 + 0], 1\n    jne gdone\n", "    nop\n"),
    ("glide sets an ended entry", "dv_glide", "    test r9b, 3\n    jne gdone\n",
     "    test r9b, 2\n    jne gdone\n"),
    ("glide sets in the air", "dv_glide", "    cmp dword ptr [rbx + 0x104], 0\n    jne gdone\n", "    nop\n"),
    ("glide sets a ground mover", "dv_glide", "    cmp dword ptr [rbx + 0x710], 0\n    je gdone\n", "    nop\n"),
    ("glide sets without a flight controller", "dv_glide", "    cmp qword ptr [rbx + 0x128], 0\n    je gdone\n",
     "    nop\n"),
    ("glide sets x only", "dv_glide", "    mulss xmm2, xmm1\n    movss dword ptr [rbx + 0xe8], xmm2\n",
     "    movss dword ptr [rbx + 0xe8], xmm2\n"),
    ("glide probes one slot", "dv_glide", "    dec r8d\n    jne gprobe\n", "    nop\n    nop\n"),
    ("glide uncounted", "dv_glide", "    lock inc dword ptr [r10 + 5196]\n", "    nop\n"),
    ("glide loses xmm1", "dv_glide", "    movdqu xmm1, xmmword ptr [rsp + 16]\n", "    nop\n"),
    ("glide divides the wrong way", "dv_glide", "    divss xmm1, xmm0\n", "    divss xmm0, xmm1\n    movaps xmm1, xmm0\n"),
    ("glide gives back the bodies' loss", "dv_glide", "    minss xmm3, xmm1\n    movaps xmm1, xmm3\n", "    nop\n"),
    ("glide counts the pull as bodies", "dv_glide", "    maxss xmm3, xmm2\n    addss xmm3, xmm0\n",
     "    xorps xmm3, xmm3\n    addss xmm3, xmm0\n"),
    ("glide forgets the new lowest", "dv_glide", "    movss dword ptr [r10 + rax*4 + 4160], xmm1\n", "    nop\n"),
    ("glide loses xmm4", "dv_glide", "    movdqu xmm4, xmmword ptr [rsp + 64]\n", "    nop\n"),
    ("spent only caps (the D66 rule)", "dv_spent", "    movaps xmm3, xmm1\n",
     "    comiss xmm0, xmm1\n    jbe sask\n    movaps xmm3, xmm1\n"),
    ("spent lowest not lowered before the update", "dv_spent",
     "    movss dword ptr [r10 + rax*4 + 4160], xmm0\npcall:", "    nop\npcall:"),
    ("spent lowest raised before the update", "dv_spent", "    minss xmm0, dword ptr [r10 + rax*4 + 4160]\n",
     "    nop\n"),
    ("spent lowers an ended entry before the update", "dv_spent", "    test r9b, 3\n    jne pcall\n",
     "    test r9b, 2\n    jne pcall\n"),
    ("spent lowers in the air before the update", "dv_spent", "    cmp dword ptr [rdx + 0x104], 0\n    jne pcall\n",
     "    nop\n"),
    ("spent pre-check ignores the switch", "dv_spent", "    cmp dword ptr [r10 + 0], 1\n    jne pcall\n", "    nop\n"),
    ("spent pre-check probes one slot", "dv_spent", "    dec r8d\n    jne pprobe\n", "    nop\n    nop\n"),
    ("spent caps x only", "dv_spent", "    mulss xmm2, xmm1\n    movss dword ptr [rcx + 0xe8], xmm2\n",
     "    movss dword ptr [rcx + 0xe8], xmm2\n"),
    ("spent leaves +0x1c8", "dv_spent", "    movss dword ptr [rcx + 0x1c8], xmm3\n", "    nop\n"),
    ("spent leaves +0x23c", "dv_spent", "    movss dword ptr [rcx + 0x23c], xmm3\n", "    nop\n"),
    ("spent leaves +0x1a0", "dv_spent", "    movss dword ptr [rcx + 0x1a0], xmm3\n", "    nop\n"),
    ("spent leaves +0x238", "dv_spent", "    movss dword ptr [rcx + 0x238], xmm3\n", "    nop\n"),
    ("spent holds at the factor, not the lowest", "dv_spent", "    movaps xmm3, xmm1\n    divss", "    nop\n    divss"),
    ("spent caps uncounted", "dv_spent", "    lock inc dword ptr [r10 + 5192]\n", "    nop\n"),
    ("spent asks without a flight controller", "dv_spent", "    cmp qword ptr [rcx + 0x128], 0\n    je back\n",
     "    nop\n"),
    ("spent asks the FC, not its model", "dv_spent", "    mov rcx, qword ptr [rdi]\n    test rcx, rcx\n",
     "    mov rcx, rdi\n    test rcx, rcx\n"),
    ("spent skips the update", "dv_spent", "    call rax\n    mov r10, qword ptr [rsp + 0x28]",
     "    nop\n    mov r10, qword ptr [rsp + 0x28]"),
    ("spent loses the buffer across the update", "dv_spent", "    mov r10, qword ptr [rsp + 0x28]\n",
     "    mov r10, qword ptr [rsp + 0x20]\n"),
    ("spent wrong wrapper", "dv_spent", f"    lea rax, [r11 + {WRAPPER_FROM_RESUME:#x}]\n",
     f"    lea rax, [r11 + {WRAPPER_FROM_RESUME + 1:#x}]\n"),
    ("spent misaligned", "dv_spent", "    sub rsp, 0x30\n    mov qword ptr [rsp + 0x20], rax\n    lea rax",
     "    sub rsp, 0x28\n    mov qword ptr [rsp + 0x20], rax\n    lea rax"),
    ("spent loses the resume", "dv_spent", "    push r10\n    push r11\n", "    push r10\n    push r10\n"),
    ("spent counts a held model", "dv_spent", "    jne back\n    lock inc", "    nop\n    lock inc"),
    ("spent probes one slot", "dv_spent", "    inc eax\n    and eax, 255\n    dec r8d\n    jne sprobe\n",
     "    jmp back\n"),
    ("spent stops at a tombstone", "dv_spent", "    test r9, r9\n    je back\n",
     "    cmp r9, 2\n    jbe back\n"),
    ("spent probes a full table forever", "dv_spent", "    dec r8d\n    jne sprobe\n", "    jmp sprobe\n"),
    # [D72] the over mark: the per-tick steps end with the dive
    ("spent asks an entry that is over (the 2026-11-23 release)", "dv_spent", "    test r9b, 2\n    jne back\n", ""),
    ("spent never marks after its stop", "dv_spent", "    lock inc dword ptr [r10 + 5188]\nsover:\n",
     "    lock inc dword ptr [r10 + 5188]\n    jmp back\nsover:\n"),
    ("spent never marks a ground mover", "dv_spent", "    je sover\n", "    je back\n"),
    ("spent marks a model that is still fast (the first form of D72, battle rchg_fix)", "dv_spent",
     "    comiss xmm0, xmm1\n    ja back\n", ""),
    ("spent marks only a model that is still fast", "dv_spent", "    comiss xmm0, xmm1\n    ja back\n",
     "    comiss xmm0, xmm1\n    jbe back\n"),
    ("spent over ignores the walk speed", "dv_spent", "    maxss xmm1, dword ptr [rdx + 0x1c]\n", ""),
    ("spent over ignores the skip speed", "dv_spent", "    maxss xmm1, dword ptr [rdx + 0x1c]\n",
     "    movss xmm1, dword ptr [rdx + 0x1c]\n"),
    ("spent over reads a missing record", "dv_spent", "    test rdx, rdx\n    je swalk\n", ""),
    ("spent over looks at x only", "dv_spent", "    sqrtss xmm0, xmm0\n    movss xmm1, dword ptr [r10 + 16]\n",
     "    movss xmm0, dword ptr [rcx + 0xe0]\n    movss xmm1, dword ptr [r10 + 16]\n"),
    ("spent loses the slot across the stop", "dv_spent", "    mov rax, qword ptr [rsp + 0x20]\n", ""),
    ("spent marks the slot before it", "dv_spent", "    lea rdx, [r10 + rax + 64]\n    mov rax, qword ptr [rdx]\n",
     "    lea rdx, [r10 + rax + 48]\n    mov rax, qword ptr [rdx]\n"),
    ("spent marks another key's slot", "dv_spent", "    cmp r8, rcx\n    jne back\n    mov r8, rax\n",
     "    mov r8, rax\n"),
    ("spent marks released instead of over", "dv_spent", "    or r8, 2\n", "    or r8, 1\n"),
    ("spent mark drops the key", "dv_spent", "    mov r8, rax\n    or r8, 2\n", "    mov r8, 2\n"),
    ("spent lowers an entry that is over before the update", "dv_spent", "    test r9b, 3\n    jne pcall\n",
     "    test r9b, 1\n    jne pcall\n"),
    ("glide sets an entry that is over", "dv_glide", "    test r9b, 3\n    jne gdone\n",
     "    test r9b, 1\n    jne gdone\n"),
    ("window loses an entry that is over", "dv_keep", "    je wtomb\n    and rdx, -3\n", "    je wtomb\n"),
    ("window takes a tombstone for a key", "dv_keep", "    cmp rdx, 2\n    je wtomb\n", ""),
    ("close loses an entry that is over", "dv_contact", "    je ctomb\n    and rdx, -3\n", "    je ctomb\n"),
    ("close takes a tombstone for a key", "dv_contact", "    cmp rdx, 2\n    je ctomb\n", ""),
    ("through leaves an entry that is over", "dv_through", "    and rdx, -4\n", "    and rdx, -2\n"),
)


def run_checks():
    codes, fails, counts = {}, [], {}
    for name in CAVES:
        codes[name] = assemble(name)
        f, n = CHECKS[name](codes[name])
        fails += f
        counts[name] = n
    survivors = []
    for label, name, old, new in MUTANTS:
        src = cave_source(name)
        if src.count(old) < 1:
            raise SystemExit(f"[dive_cave_asm] REFUSING: mutant {label!r} does not apply")
        f, _n = CHECKS[name](assemble(name, src.replace(old, new, 1)))
        if not f:
            survivors.append(label)
    return codes, fails, counts, survivors


# --- site table -----------------------------------------------------------------
def layout():
    return {"bytes": BUFFER_BYTES, "mode_at": MODE_AT, "allowed_at": ALLOWED_AT, "magic_at": MAGIC_AT,
            "magic": MAGIC.decode(), "skip_speed_at": SKIP_SPEED_AT, "skipped_at": SKIPPED_AT,
            "throughs_at": THROUGHS_AT, "kept_at": KEPT_AT, "engaged_at": ENGAGED_AT,
            "reordered_at": REORDERED_AT, "contact_at": CONTACT_AT, "settled_at": SETTLED_AT,
            "released_at": RELEASED_AT, "slide_at": SLIDE_AT, "slide_slots": SLIDE_SLOTS,
            "committed_at": COMMITTED_AT, "closed_at": CLOSED_AT, "engaged_body_at": ENGAGED_BODY_AT,
            "slide_v_at": SLIDE_V_AT, "sped_at": SPED_AT, "ended_at": ENDED_AT, "capped_at": CAPPED_AT,
            "glided_at": GLIDED_AT}


def source_sha():
    norm = lambda s: "\n".join(line.strip() for line in s.splitlines() if line.strip())
    blob = json.dumps({"caves": {n: [list(CAVES[n]), norm(cave_source(n)),
                                     CALL_SITES[n]["call_at"] if n in CALL_SITES else None] for n in CAVES},
                       "layout": layout(), "skip_speed": SKIP_SPEED, "owner": OWNER,
                       "feature": FEATURE, "build": BUILD}, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def agreement_format():
    """The agreement step's ``format`` (whole, exact in a float32): players whose
    caves differ are told they run another version."""
    return 2 + int(source_sha()[:5], 16)


def template(code):
    return cave_site_text.bytes_template(code, BUF_PLACEHOLDER, RESUME_PLACEHOLDER,
                                         {ORIG_PLACEHOLDER: "{orig:8}"})


# [D66 addendum] the installer refuses unless dv_keep's site is this many bytes after dv_spent's (lib/dive.lua)
SITE_DISTANCES = f"    distances = {{ {{ from = 'dv_spent', to = 'dv_keep', bytes = {SPENT_DISTANCE} }} }},"


def site_lua(codes):
    skip_bits = struct.unpack("<I", struct.pack("<f", SKIP_SPEED))[0]
    if struct.unpack("<f", struct.pack("<f", float(skip_bits)))[0] != skip_bits:
        # game Lua numbers are float32: a value Lua writes with mr.uint32 must be exact in it
        raise SystemExit(f"[dive_cave_asm] REFUSING: skip speed bits {skip_bits:#x} are not exact in a float32")
    lines = [
        "-- dive_site.lua -- GENERATED by tools/pipelines/dive_cave_asm.py",
        "-- (--write-site); do not edit, rerun the generator. Pure data.",
        "-- [AIR-DIVE-MP-DIVE-W1 2026-11-12, §C8-61] The physics dive: three code caves",
        "-- (the charge goal of a flyer is the ground charge's through goal; a landed",
        "-- flyer that is still fast neither attacks nor stops flying), plus five",
        "-- call-site caves (AIR-DIVE-RELEASE-W1: nor is it re-pathed), as memreader",
        "-- Plus site-loader entries, plus the buffer layout lib/dive.lua writes.",
        "-- / 物理俯冲：代码洞的位点表与缓冲区布局（生成物）。",
        "return {",
        f"    owner = '{OWNER}',",
        f"    feature = '{FEATURE}',",
        "    entries = {",
    ]
    for name, (pattern, at, stolen, _resume) in CAVES.items():
        lines += cave_site_text.cave_entry_lines(
            name, FEATURE, pattern, at, stolen, template(codes[name]),
            CALL_SITES[name]["call_at"] if name in CALL_SITES else None)
    lay = layout()
    lines += [
        "    },",
        "    caves = { " + ", ".join(f"'{n}'" for n in CAVES) + " },",
        "    resume_at = { " + ", ".join(f"{n} = {CAVES[n][3]}" for n in CAVES if CAVES[n][3]) + " },",
        SITE_DISTANCES,
        "    layout = {",
        "        " + ", ".join(f"{k} = {v!r}".replace('"', "'") for k, v in lay.items()) + ",",
        "    },",
        f"    skip_speed = {SKIP_SPEED}, skip_speed_bits = {skip_bits},",
        f"    format = {agreement_format()},",
        f"    build = '{BUILD}',",
        f"    source_sha = '{source_sha()}',",
        "}",
    ]
    return "\n".join(lines) + "\n"


def check_site_file(mod_dir=MOD_DIR):
    """Offline (no keystone): the committed site table matches these sources. [D15, d15-1118 stage 5] The table
    is written by dive_cost_asm.py (these caves with the dive mark, plus dv_cost); its source sha folds in this
    file's source_sha(), so its check is this file's check too."""
    import dive_cost_asm
    return dive_cost_asm.check_site_file(mod_dir)


def check_exe(exe_path=EXE):
    """Offline: every site matches exactly once in the exe's code with the
    expected bytes at the site. Returns {name: virtual address}."""
    import pefile
    pe = pefile.PE(str(exe_path), fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    code = [(base + s.VirtualAddress, s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]
    found = {}
    for name, (pattern, at, stolen, _r) in CAVES.items():
        rx = re.compile(b"".join(b"." if t == "??" else re.escape(bytes([int(t, 16)])) for t in pattern.split()),
                        re.S)
        hits = [va + m.start() for va, data in code for m in rx.finditer(data)]
        if len(hits) != 1:
            raise RuntimeError(f"[dive_cave_asm] REFUSING: {name} matches {len(hits)} times in {exe_path}")
        want = bytes(int(t, 16) for t in stolen.split())
        sec_va, data = next((va, d) for va, d in code if va <= hits[0] < va + len(d))
        got = data[hits[0] - sec_va + at:hits[0] - sec_va + at + len(want)]
        if got != want:
            raise RuntimeError(f"[dive_cave_asm] REFUSING: {name} site bytes {got.hex()} != {want.hex()}")
        found[name] = hits[0] + at
        if name in CALL_SITES:      # [AIR-DIVE-RELEASE-W1] the call still names its callee
            off = hits[0] - sec_va + CALL_SITES[name]["call_at"]
            dest = hits[0] + CALL_SITES[name]["call_at"] + 5 + struct.unpack_from("<i", data, off + 1)[0]
            if data[off] != 0xE8 or dest != CALL_SITES[name]["callee"]:
                raise RuntimeError(f"[dive_cave_asm] REFUSING: {name} calls {dest:#x}, "
                                   f"not {CALL_SITES[name]['callee']:#x}")
    # [D66 addendum] dv_spent calls dv_keep's site (the stop-flight wrapper) at a fixed distance
    if (found["dv_spent"], found["dv_keep"]) != (SPENT_SITE, STOP_WRAPPER):
        raise RuntimeError(f"[dive_cave_asm] REFUSING: dv_spent / dv_keep at {found['dv_spent']:#x} / "
                           f"{found['dv_keep']:#x}, not {SPENT_SITE:#x} / {STOP_WRAPPER:#x}")
    return found


def main(argv):
    if "--check-exe" in argv:
        print("[dive_cave_asm] exe sites:", {k: hex(v) for k, v in check_exe().items()})
    codes, fails, counts, survivors = run_checks()
    if fails:
        raise SystemExit("[dive_cave_asm] emulator check FAILED:\n  " + "\n  ".join(fails))
    if survivors:
        raise SystemExit(f"[dive_cave_asm] REFUSING: mutants passed every case: {survivors}")
    print(f"[dive_cave_asm] caves {', '.join(f'{n} {len(codes[n])} B' for n in codes)}; emulator cases "
          f"{counts}; {len(MUTANTS)} mutants each caught")
    if "--write-site" in argv:
        # [D15, d15-1118 stage 5] this table alone would drop the dive mark and dv_cost
        raise SystemExit("[dive_cave_asm] REFUSING: the shipped dive site table is written by dive_cost_asm.py "
                         "--write-site (these caves with D15)")


if __name__ == "__main__":
    main(sys.argv[1:])
