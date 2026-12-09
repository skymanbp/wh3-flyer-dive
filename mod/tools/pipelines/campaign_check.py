#!/usr/bin/env python3
"""[PATCH-906 2026-12-08, report S12] The campaign check, part 1: does the flyer mod turn on in a NEW CAMPAIGN on this
game build? One launch, the given flyer pack + memreader Plus + a test pack (flyer_bench.pack) that holds only the
frontend driver (pipelines/campaign_frontend.lua, copied from the owner's HAR repository) and the campaign-side watcher
(pipelines/campaign_check_bench.lua). The frontend clicks into a new Immortal Empires campaign as Karl Franz
(data/campaign_frontend_steps.txt); the watcher records the first tick, every memreader Plus dialog on the UI root
(its "off for everyone" notice is such a dialog) for 90 s, then "bench_done". Nothing is clicked in the campaign.

Refuses, touching nothing, when a Warhammer3 runs, the shared heavy-job lock exists, less than --min-free-gb is
available, memreader Plus is missing, or a file it would create already exists. Then it takes the shared lock, keeps
used_mods.txt (in memory and as used_mods.txt.flyer-bak), deploys, launches, waits (--timeout), closes the game it
started, copies the records out, removes what it put in and puts used_mods.txt back byte for byte.

Judged (``judge``), each check reported on its own; an empty or missing record is a failure:
  * the watcher's first_tick, its last memreader dialog observation "none", and bench_done;
  * lua_mod_log.txt (this run's part): "[flyer_takeoff] allowed for this campaign's battles" and
    "[flyer_dive] allowed for this campaign's battles"; memreader Plus's "single player: on=" decision lines naming
    the features on; no "<owner> <feature> off:" line and no "ERROR" line from a flyer script.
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
               ("pipelines/campaign_check_bench.lua", "script/campaign/mod/flyer_bench.lua"))
LOGS = ("lua_mod_log.txt", "flyer_dive.txt", "flyer_takeoff.txt", "flyer_breath.txt")
ALLOWED = ("[flyer_takeoff] allowed for this campaign's battles", "[flyer_dive] allowed for this campaign's battles")
FINAL = ("bench_done", "bench_fail", "step_timeout", "step_unknown", "frontend_error")


def steps():
    lines = [ln.strip() for ln in STEPS.read_text("utf-8").splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        raise SystemExit(f"[campaign_check] REFUSING: {STEPS} has no frontend steps")
    return lines


def bench_entries():
    return [(inside, (TOOLS / src).read_bytes().replace(b"\r\n", b"\n")) for src, inside in BENCH_FILES]


def judge(status_lines, mod_log):
    """{check: (ok, evidence)} and the overall verdict, from the watcher's status lines and this run's lua_mod_log part."""
    checks = {}
    first = [ln for ln in status_lines if " first_tick " in f" {ln} "]
    checks["campaign first tick"] = (bool(first), first[:1])
    final_dialogs = [ln for ln in status_lines if " mrp_dialogs_final " in f" {ln} "]
    checks["no memreader Plus dialog on the UI root at the end"] = (
        bool(final_dialogs) and final_dialogs[-1].rstrip().endswith(" none"), final_dialogs[-1:])
    seen = sorted({ln.split(" mrp_dialogs ", 1)[1] for ln in status_lines if " mrp_dialogs " in ln})
    checks["no memreader Plus dialog seen while watching"] = (seen == ["none"], seen)
    checks["watcher finished"] = (any(ln.rstrip().endswith(" bench_done") for ln in status_lines),
                                  [ln for ln in status_lines if any(f in ln for f in FINAL)][-1:])
    log = mod_log.splitlines()
    for line in ALLOWED:
        checks[f"log: {line}"] = (any(line in ln for ln in log), [ln for ln in log if line in ln][:1])
    decisions = [ln for ln in log if " single player: on=" in ln]
    checks["memreader Plus decisions (single player) present"] = (len(decisions) >= 2, decisions[:4])
    offs = [ln for ln in log if " off:" in ln and ("flyer" in ln.lower() or "takeoff" in ln or "dive" in ln)]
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
    ap.add_argument("--timeout", type=float, default=900.0)
    ap.add_argument("--min-free-gb", type=float, default=7.0)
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
            "control": steps(), "bench_files": [inside for _s, inside in BENCH_FILES], "timeout_s": a.timeout}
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
        deadline, seen = time.time() + a.timeout, False
        while time.time() < deadline:
            time.sleep(2)
            st = (GAME_ROOT / STATUS_FILE).read_text("utf-8", errors="replace").splitlines() \
                if (GAME_ROOT / STATUS_FILE).exists() else []
            final = [ln for ln in st if any(f in ln for f in FINAL)]
            if final:
                verdict["why"], verdict["complete"] = final[-1], final[-1].rstrip().endswith("bench_done")
                break
            alive = own.alive()
            seen = seen or alive
            if seen and not alive:
                verdict["why"] = "the game exited before the watcher finished"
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
                (out / n).write_bytes(b[off:] if len(b) >= off else b)   # a log the game rewrote is kept whole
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
    mod_log = (out / "lua_mod_log.txt").read_text("utf-8", errors="replace") if (out / "lua_mod_log.txt").exists() else ""
    checks, result = judge(st, mod_log)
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
