#!/usr/bin/env python3
"""[PATCH-906 2026-12-08, report S12] The campaign check: does the flyer mod turn on in a NEW CAMPAIGN on this game
build, and in a battle started from it? One launch, the given flyer pack + memreader Plus + a test pack
(flyer_bench.pack) that holds only the frontend driver (pipelines/campaign_frontend.lua, copied from the owner's HAR
repository), the campaign half (pipelines/campaign_check_bench.lua) and the battle half
(pipelines/campaign_check_battle.lua). The frontend clicks into a new Immortal Empires campaign as Karl Franz
(data/campaign_frontend_steps.txt); the campaign half records the first tick and every memreader Plus dialog on the UI
root (its "off for everyone" notice is such a dialog) for 90 s ("watch_done"), then makes a small army with a flying
unit beside a small greenskin army, attacks it and clicks the pre-battle panel's fight button; the battle half clicks
the deployment's start button and writes "battle_done" 60 s into the battle. Nothing ends the battle: this driver
closes the game once "battle_done" (or a failure) is written.

Refuses, touching nothing, when a Warhammer3 runs, the shared heavy-job lock exists, less than --min-free-gb is
available, memreader Plus is missing, or a file it would create already exists. Then it takes the shared lock, keeps
used_mods.txt (in memory and as used_mods.txt.flyer-bak), deploys, launches, waits (--timeout), closes the game it
started, copies the records out, removes what it put in and puts used_mods.txt back byte for byte.

Judged (``judge``), each check reported on its own; an empty or missing record is a failure:
  * campaign: first_tick, every memreader dialog observation "none" (the last one too), watch_done;
  * lua_mod_log.txt (this run's part): "[flyer_takeoff] allowed for this campaign's battles" and
    "[flyer_dive] allowed for this campaign's battles"; memreader Plus's "single player: on=" decision lines naming
    the features on; no "<owner> <feature> off:" line and no "ERROR" line from a flyer script;
  * battle: the pre-battle click, battle_loaded from_campaign=true, the phase Deployed, every battle memreader dialog
    observation "none", battle_done (60 s of battle, game alive); flyer_takeoff.txt and flyer_dive.txt each hold
    "BATTLE mp=false campaign=true on"; no flyer record holds a BATTLE ... off line, FAIL or ERROR.
usage (from wt/mod): python -P tools/pipelines/campaign_check.py --pack <flyer_dive_takeoff.pack> --out-dir <dir> [--dry-run]"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
__import__("rolepath")   # puts lib/ and pipelines/ on sys.path; must run before the imports below

import psutil  # noqa: E402 -- because rolepath must put the role dirs on sys.path first
import game_process as GP  # noqa: E402 -- same reason
from packfile import PACK_TYPE_MOD, write_pack_file  # noqa: E402 -- same reason

TOOLS = Path(__file__).resolve().parents[1]
GAME_ROOT = Path(os.environ.get("WH3_ROOT", r"D:\SteamLibrary\steamapps\common\Total War WARHAMMER III"))
MEMREADER_DIR = Path(os.environ.get("MEMREADER_DIR", r"D:\SteamLibrary\steamapps\workshop\content\1142710\3811098873"))
LOCK = Path(GP.HEAVY_LOCK)
BENCH_PACK = "flyer_bench.pack"
CMD_FILE, STATUS_FILE = "flyer_bench_cmd.txt", "flyer_bench_status.txt"
STEPS = TOOLS / "data" / "campaign_frontend_steps.txt"
BENCH_FILES = (("pipelines/campaign_frontend.lua", "script/_lib/mod/flyer_bench_frontend.lua"),
               ("pipelines/campaign_check_bench.lua", "script/campaign/mod/flyer_bench.lua"),
               ("pipelines/campaign_check_battle.lua", "script/battle/mod/flyer_bench_battle.lua"))
FLYER_LOGS = ("flyer_dive.txt", "flyer_takeoff.txt", "flyer_land.txt", "flyer_breath.txt")
LOGS = ("lua_mod_log.txt",) + FLYER_LOGS
CAMPAIGN_LOG = "lua_mod_log_campaign.txt"   # lua_mod_log.txt as it stood at watch_done (before the battle rewrote it)
BATTLE_ON = "BATTLE mp=false campaign=true on"
FINAL = ("battle_done", "bench_fail", "step_timeout", "step_unknown", "frontend_error")


def steps():
    lines = [ln.strip() for ln in STEPS.read_text("utf-8").splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        raise SystemExit(f"[campaign_check] REFUSING: {STEPS} has no frontend steps")
    return lines


def bench_entries():
    return [(inside, (TOOLS / src).read_bytes().replace(b"\r\n", b"\n")) for src, inside in BENCH_FILES]


def _last_says(status_lines, tag):
    """(ok, evidence): the last "<tag> ..." status line exists and ends with " none"."""
    lines = [ln for ln in status_lines if f" {tag} " in f" {ln} "]
    return bool(lines) and lines[-1].rstrip().endswith(" none"), lines[-1:]


def _seen(status_lines, tag):
    return sorted({ln.split(f" {tag} ", 1)[1].rstrip() for ln in status_lines if f" {tag} " in ln})


def judge(status_lines, mod_log, flyer_logs, dive=True):
    """{check: (ok, evidence)} and the overall verdict, from the bench's status lines, this run's lua_mod_log part and
    this run's part of each flyer record ({file name: text}). dive=False (the control pack, which has no dive): the
    dive's allowed line and BATTLE line are not required, and one memreader Plus decision line is enough."""
    checks = {}
    ends = lambda tag: [ln for ln in status_lines if ln.rstrip().endswith(" " + tag)]  # noqa: E731 -- because one use per check
    first = [ln for ln in status_lines if " first_tick " in f" {ln} "]
    checks["campaign first tick"] = (bool(first), first[:1])
    checks["no memreader Plus dialog on the UI root at the end"] = _last_says(status_lines, "mrp_dialogs_final")
    seen = _seen(status_lines, "mrp_dialogs")
    checks["no memreader Plus dialog seen while watching"] = (seen == ["none"], seen)
    checks["campaign watch finished"] = (bool(ends("watch_done")), ends("watch_done")[:1])
    clicks = [ln for ln in status_lines if " scene click button_attack" in ln]
    checks["battle started from the campaign (pre-battle fight button)"] = (bool(clicks), clicks[:1])
    loaded = [ln for ln in status_lines if " battle_loaded " in ln]
    checks["battle loaded from the campaign"] = (any("from_campaign=true" in ln for ln in loaded), loaded[:1])
    deployed = [ln for ln in status_lines if ln.rstrip().endswith(" battle phase Deployed")]
    checks["battle past deployment"] = (bool(deployed), deployed[:1])
    bseen = _seen(status_lines, "battle_mrp_dialogs")
    checks["no memreader Plus dialog in the battle"] = (bseen == ["none"], bseen)
    checks["no memreader Plus dialog in the battle at the end"] = _last_says(status_lines, "battle_mrp_dialogs_final")
    checks["battle ran 60 s (battle_done)"] = (bool(ends("battle_done")),
                                              [ln for ln in status_lines if any(f in ln for f in FINAL)][-1:])
    # the full pack: take-off and dive; the control pack (dive=False): take-off and the bobbing fix (flyer_land)
    owners = ("flyer_takeoff", "flyer_dive") if dive else ("flyer_takeoff", "flyer_land")
    for name in (f"{o}.txt" for o in owners):
        on = [ln for ln in flyer_logs.get(name, "").splitlines() if BATTLE_ON in ln]
        checks[f"{name}: {BATTLE_ON}"] = (bool(on), on[:1])
    bad = [f"{n}: {ln}" for n, text in flyer_logs.items() for ln in text.splitlines()
           if (" BATTLE " in f" {ln} " and " off" in ln) or " FAIL " in f" {ln} " or "ERROR" in ln]
    checks["no off / FAIL / ERROR line in the flyer records"] = (not bad, bad[:4])
    log = mod_log.splitlines()
    for line in (f"[{o}] allowed for this campaign's battles" for o in owners):
        checks[f"log: {line}"] = (any(line in ln for ln in log), [ln for ln in log if line in ln][:1])
    decisions = [ln for ln in log if " single player: on=" in ln]
    checks["memreader Plus decisions (single player) present"] = (len(decisions) >= (2 if dive else 1), decisions[:4])
    # campaign906_all: each campaign entry first logs "[<owner>] off: waiting for this campaign's agreement" (the state
    # before the agreement answers, flyer_takeoff.lua:45-47). Only that exact line, followed LATER by the same owner's
    # "allowed" line, is the normal start; every other "off:" line fails.
    def benign(i, ln):
        for o in ("flyer_takeoff", "flyer_dive", "flyer_land"):
            if ln.strip() == f"[{o}] off: waiting for this campaign's agreement":
                return any(f"[{o}] allowed for this campaign's battles" in later for later in log[i + 1:])
        return False
    offs = [ln for i, ln in enumerate(log) if " off:" in ln and ("flyer" in ln.lower() or "takeoff" in ln
                                                                 or "dive" in ln) and not benign(i, ln)]
    checks["no feature off line"] = (not offs, offs[:4])
    errors = [ln for ln in log if "ERROR" in ln and "flyer" in ln.lower()]
    checks["no ERROR from a flyer script"] = (not errors, errors[:4])
    return checks, ("PASS" if all(ok for ok, _ in checks.values()) else "FAIL")


def preflight(min_free_gb, created):
    why = []
    game = GP.running_game_refusal()
    if game:
        why.append(game)
    if LOCK.exists():
        why.append(f"the shared lock is held: {LOCK.read_text('utf-8', errors='replace').strip()}")
    avail = psutil.virtual_memory().available / 2**30
    if avail < min_free_gb:
        why.append(f"available memory {avail:.2f} GB < {min_free_gb} GB")
    if not (MEMREADER_DIR / "memreader_plus.pack").is_file():
        why.append(f"memreader Plus missing in {MEMREADER_DIR}")
    left = [str(p) for p in created if p.exists()]
    if left:
        why.append("left by an earlier run: " + ", ".join(left))
    return why, avail


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pack", required=True, help="the flyer pack to check (copied into data/ under its own name)")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--timeout", type=float, default=1200.0)
    ap.add_argument("--min-free-gb", type=float, default=7.0)
    ap.add_argument("--no-dive", action="store_true", help="the control pack: judged without the dive's lines")
    a = ap.parse_args(argv)
    pack, out = Path(a.pack), Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    data, used = GAME_ROOT / "data", GAME_ROOT / "used_mods.txt"
    write_pack_file(str(out / BENCH_PACK), bench_entries(), PACK_TYPE_MOD)
    used_lines = [f'add_working_directory "{MEMREADER_DIR}";', 'mod "memreader_plus.pack";',
                  f'mod "{pack.name}";', f'mod "{BENCH_PACK}";']
    created = [data / pack.name, data / BENCH_PACK, GAME_ROOT / CMD_FILE, GAME_ROOT / STATUS_FILE,
               used.with_name(used.name + ".flyer-bak")]
    plan = {"pack": str(pack), "pack_sha256": hashlib.sha256(pack.read_bytes()).hexdigest(), "used_mods": used_lines,
            "control": steps(), "bench_files": [inside for _s, inside in BENCH_FILES], "timeout_s": a.timeout,
            "dive_judged": not a.no_dive}
    (out / "plan.json").write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
    why, avail = preflight(a.min_free_gb, created)
    (out / "preflight.txt").write_text(("REFUSED: " + "; ".join(why) if why else f"clear ({avail:.2f} GB)") + "\n",
                                       encoding="utf-8")
    if a.dry_run:
        print(json.dumps(plan, indent=1))
        print("preflight:", "; ".join(why) or f"clear ({avail:.2f} GB available)")
        return 0
    if why:
        print("[campaign_check] REFUSED: " + "; ".join(why))
        return 6
    token = f"flyer_campaign_check pid {os.getpid()} {time.strftime('%Y-%m-%d %H:%M:%S')}"
    fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)   # raises if taken since the preflight: nothing touched
    os.write(fd, token.encode())
    os.close(fd)
    saved = used.read_bytes() if used.exists() else None
    bak = used.with_name(used.name + ".flyer-bak")
    bak.write_bytes(saved if saved is not None else b"")
    offsets = {n: (GAME_ROOT / n).stat().st_size if (GAME_ROOT / n).exists() else 0 for n in LOGS}
    own, verdict = None, {"complete": False, "why": None}
    try:
        shutil.copyfile(pack, data / pack.name)
        shutil.copyfile(out / BENCH_PACK, data / BENCH_PACK)
        (GAME_ROOT / CMD_FILE).write_text("\n".join(plan["control"]) + "\n", encoding="utf-8")
        used.write_text("\n".join(used_lines) + "\n", encoding="utf-8")
        own = GP.OwnGame()
        print(f"[campaign_check] launch {time.strftime('%H:%M:%S')}", flush=True)
        subprocess.Popen(["cmd", "/c", f'start /d "{GAME_ROOT}" Warhammer3.exe used_mods.txt;'], cwd=str(GAME_ROOT))
        deadline, seen, snapped = time.time() + a.timeout, False, False
        while time.time() < deadline:
            time.sleep(2)
            st = (GAME_ROOT / STATUS_FILE).read_text("utf-8", errors="replace").splitlines() \
                if (GAME_ROOT / STATUS_FILE).exists() else []
            # [campaign906_ctl] the game rewrites lua_mod_log.txt when the battle loads, so the campaign's lines are
            # copied once the campaign watch is over and before the scene's battle can load
            if not snapped and any(ln.rstrip().endswith(" watch_done") for ln in st):
                snapped = True
                if (GAME_ROOT / "lua_mod_log.txt").exists():
                    shutil.copyfile(GAME_ROOT / "lua_mod_log.txt", out / CAMPAIGN_LOG)
            final = [ln for ln in st if any(f in ln for f in FINAL)]
            if final:
                verdict["why"], verdict["complete"] = final[-1], final[-1].rstrip().endswith("battle_done")
                break
            alive = own.alive()
            seen = seen or alive
            if seen and not alive:
                verdict["why"] = "the game exited before battle_done"
                break
            dialog = GP.game_error_dialog()
            if dialog:
                verdict["why"] = f"the game shows an error dialog: {dialog}"
                break
        else:
            verdict["why"] = f"no final status line within {a.timeout:.0f} s"
    finally:
        if own is not None:
            own.kill()
            own.wait_gone(60)
        for n in (STATUS_FILE,):
            if (GAME_ROOT / n).exists():
                shutil.copyfile(GAME_ROOT / n, out / n)
        for n, off in offsets.items():
            p = GAME_ROOT / n
            if p.exists():
                b = p.read_bytes()
                # lua_mod_log.txt is rewritten by the game at each load (never appended across launches): kept whole;
                # the flyer records are appended: this run's part
                whole = n == "lua_mod_log.txt" or len(b) < off
                (out / n).write_bytes(b if whole else b[off:])
        for p in (data / pack.name, data / BENCH_PACK, GAME_ROOT / CMD_FILE, GAME_ROOT / STATUS_FILE):
            if p.exists():
                p.unlink()
        if saved is None:
            if used.exists():
                used.unlink()
        else:
            used.write_bytes(saved)
        if (used.read_bytes() if used.exists() else None) == saved:
            bak.unlink()
        if LOCK.is_file() and LOCK.read_text().strip() == token:
            LOCK.unlink()
    st = (out / STATUS_FILE).read_text("utf-8", errors="replace").splitlines() if (out / STATUS_FILE).exists() else []
    text = lambda n: (out / n).read_text("utf-8", errors="replace") if (out / n).exists() else ""  # noqa: E731 -- because a missing record reads as empty and the judge fails it
    checks, result = judge(st, text(CAMPAIGN_LOG) + "\n" + text("lua_mod_log.txt"), {n: text(n) for n in FLYER_LOGS},
                           dive=not a.no_dive)
    result = result if verdict["complete"] else "FAIL"
    rec = {"verdict": result, "run": verdict, "checks": {k: {"ok": ok, "evidence": ev} for k, (ok, ev) in checks.items()},
           "used_mods_restored": (used.read_bytes() if used.exists() else None) == saved,
           "game_left": bool(GP.game_pids()), "lock_released": not (LOCK.is_file() and LOCK.read_text().strip() == token)}
    (out / "verdict.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, (ok, ev) in checks.items():
        print(("OK   " if ok else "FAIL ") + k, ev[:1])
    print("VERDICT", result, verdict["why"])
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
