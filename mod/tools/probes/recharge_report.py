"""Report of a recharge run (D72): does a flyer that has landed once reach its target again?

Reads a run folder written by flyer_run.py (driver scenario ``recharge`` with ``recharge_away_ms``, plus the
recharge probe pack): status.txt (the orders), hp.txt (P lines: flyer and target positions, melee, flying),
flyer_recharge_probe.txt (per flight entity: position, speed, state, layer, flight movement, engage state) and
flyer_dive.txt (the mod's counters; absent in a vanilla run).

Per lane and per attack order: the distance flyer - target at the order, the smallest distance and the seconds
flying and in melee in its window -- from the order to the lane's next order (move-away or attack), or to the end
of the record for the last one. Per unit and per attack order, from the probe: samples on the ground in flight
movement, how often flight movement was switched on while on the ground (a take-off that is ended and asked for
again shows as many switches), and the mean speed on the ground. Then the counter lines.

A lane FAILS an order when the flyer neither got within REACH_M of its target nor was in melee in the window.
Exit code 1 when a record is missing or empty, 2 when a lane fails, 0 otherwise.

usage: python -P tools/probes/recharge_report.py <run folder>
"""
import re
import sys
from pathlib import Path

REACH_M = 12.0


def windows(lane_orders, t_end):
    """[(t0, t1, n)] of a lane's attack orders: each window ends at the lane's next order, the last at t_end"""
    times = sorted(lane_orders)
    out = []
    for i, (t0, kind, n) in enumerate(times):
        if kind == "attack":
            out.append((t0, times[i + 1][0] if i + 1 < len(times) else t_end, n))
    return out


def need(run, name):
    p = run / name
    if not p.is_file() or not p.stat().st_size:
        raise SystemExit(f"[recharge_report] MISSING: {p} is absent or empty")
    return p.read_text("utf-8", errors="replace")


def orders(status):
    """{lane: [(t_s, kind, n)]} from 'push attack <lane> #<n>' / 'push away <lane> #<n>' status lines"""
    out = {}
    for line in status.splitlines():
        m = re.match(r"\s*(\d+)\s+push (attack|away) (\d+) #(\d+) ok=true", line)
        if m:
            out.setdefault(int(m.group(3)), []).append((int(m.group(1)) / 1000.0, m.group(2), int(m.group(4))))
    return out


def push_rows(hp):
    out = {}
    for raw in hp.splitlines():
        p = raw.split()
        if len(p) == 10 and p[0] == "P":
            out.setdefault(int(p[2]), []).append((int(p[1]) / 1000.0, float(p[3]), float(p[4]), float(p[5]),
                                                  float(p[6]), p[7] == "true", p[8] == "true", p[9] == "true"))
    return out


def probe_rows(text):
    """({uid: unit key}, {uid: [(t_s, [(x, z, speed, state, layer, flymode, melee)])]})"""
    units, rows = {}, {}
    for raw in text.splitlines():
        p = raw.split()
        if p[:1] == ["UNIT"] and len(p) >= 3:
            units[p[1]] = p[2]
        elif p[:1] == ["P"] and len(p) >= 4:
            cells = []
            for c in p[3:]:
                x, z, sp, st, layer, fm, melee = c.split(":")
                cells.append((float(x), float(z), float(sp), int(st), int(layer), int(fm), int(melee)))
            rows.setdefault(p[2], []).append((int(p[1]) / 1000.0, cells))
        elif p[:1] == ["FAIL"]:
            raise SystemExit(f"[recharge_report] the probe reported: {raw}")
    return units, rows


def main(argv):
    run = Path(argv[0])
    status, hp, probe = need(run, "status.txt"), need(run, "hp.txt"), need(run, "flyer_recharge_probe.txt")
    ords, push = orders(status), push_rows(hp)
    units, rows = probe_rows(probe)
    if not ords or not push or not rows:
        raise SystemExit(f"[recharge_report] MISSING: orders {len(ords)} lanes, P lines {len(push)} lanes, probe "
                         f"{len(rows)} units")
    failed = []
    t_end = max(x[0] for r in push.values() for x in r)
    print(f"window: from each attack order to the lane's next order; reach = within {REACH_M:.0f} m or in melee")
    print("lane order      t_s  window_s  dist_at_order  min_dist  flying_s  melee_s  verdict")
    for lane in sorted(ords):
        r = push.get(lane, [])
        for t0, t1, n in windows(ords[lane], t_end):
            win = [x for x in r if t0 <= x[0] <= t1]
            if not win:
                failed.append(f"lane {lane} attack #{n}: no position record in its window")
                continue
            dist = [((x[1] - x[3]) ** 2 + (x[2] - x[4]) ** 2) ** 0.5 for x in win]
            melee_s, fly_s = sum(0.1 for x in win if x[6]), sum(0.1 for x in win if x[7])
            ok = min(dist) <= REACH_M or melee_s > 0
            if not ok:
                failed.append(f"lane {lane} attack #{n}: never closer than {min(dist):.1f} m, no melee")
            print(f"{lane:4d} attack#{n} {t0:6.1f} {t1 - t0:9.1f} {dist[0]:14.1f} {min(dist):9.1f} {fly_s:9.1f} "
                  f"{melee_s:8.1f}  {'reached' if ok else 'NOT REACHED'}")
    print()
    print("unit (probe)                                      order      ground+flight samples  flight switched on"
          " (ground)  mean ground speed")
    lanes = sorted(ords)
    for i, uid in enumerate(sorted(rows, key=lambda u: int(u) if u.isdigit() else 0)):
        lane = lanes[i] if i < len(lanes) else None
        for t0, t1, n in windows(ords.get(lane, []), t_end):
            win = [(t, cells) for t, cells in rows[uid] if t0 <= t <= t1]
            ground_fm = switched = 0
            speeds, last = [], {}
            for _t, cells in win:
                for k, c in enumerate(cells):
                    if c[4] == 0:
                        speeds.append(c[2])
                        if c[5] != 0:
                            ground_fm += 1
                            if last.get(k) == 0:
                                switched += 1
                        last[k] = c[5]
                    else:
                        last[k] = None
            mean = sum(speeds) / len(speeds) if speeds else float("nan")
            print(f"{uid:>5} {units.get(uid, '?'):45.45} attack#{n} {ground_fm:22d} {switched:28d} {mean:18.2f}")
    print()
    dive = run / "flyer_dive.txt"
    if dive.is_file() and dive.stat().st_size:
        for line in dive.read_text("utf-8", errors="replace").splitlines():
            m = re.search(r"(BATTLE .*|(?:NOW|END) ).*?(flights ended after the slide \d+).*?(slide speeds held at "
                          r"their lowest \d+)?", line)
            if "BATTLE" in line:
                print(line.strip()[:160])
            elif m:
                t = re.search(r"flyer charges aimed through \d+", line)
                print(line.split(" flyer charges")[0].strip()[-40:], "|", t.group(0) if t else "", "|",
                      m.group(2), "|", re.search(r"slide speeds held at their lowest \d+", line).group(0))
    else:
        print("no flyer_dive.txt in this run (a vanilla run has none)")
    if failed:
        print("\nFAILED:\n  " + "\n  ".join(failed))
        return 2
    print("\nevery lane reached its target after every attack order")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
