#!/usr/bin/env python3
"""Review a running race: result vs goal, splits with time banked or lost against
an even goal pace, first vs second half, pace and heart rate by quarter, fade and
stops.

Usage:
  python race_analyze.py RACE_FILE [--goal 1:45:00] [--distance half] [--units imperial] [--json out.json]
  python race_analyze.py --laps splits.csv [--goal 45:00] [--distance 10k]

RACE_FILE can be .fit, .gpx, .tcx, .csv or a Strava streams .json. A lap table CSV
(from a screenshot or typed splits) uses the columns of laps_analyze.py:
lap,distance,time,avg_hr. --distance takes 5k, 10k, half, marathon or a number;
otherwise the measured distance is used (and snapped to a standard race distance
when within 3%).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

RACES = [(5000, "5 km"), (10000, "10 km"), (15000, "15 km"), (16093.44, "10 miles"), (21097.5, "half marathon"),
         (42195, "marathon")]
NAMED = {"5k": 5000, "10k": 10000, "15k": 15000, "10mi": 16093.44, "half": 21097.5, "hm": 21097.5,
         "marathon": 42195}


def parse_distance(s):
    t = str(s).strip().lower().replace(" ", "")
    if t in NAMED:
        return float(NAMED[t])
    for unit, m in (("km", 1000.0), ("k", 1000.0), ("mi", 1609.344), ("m", 1.0)):
        if t.endswith(unit):
            return float(t[: -len(unit)]) * m
    v = float(t)
    return v * 1000 if v < 50 else v


def snap_distance(d):
    for v, n in RACES:
        if abs(d - v) / v < 0.03:
            return v, n
    return d, f"{d / 1000:.2f} km"


def points_from_file(path):
    act = ec.load_activity(path)
    sec = ec.resample_1hz(act)
    if not sec or not any(r["dist"] for r in sec):
        raise SystemExit("The file has no distance data, so splits can't be computed.")
    # trim idle time before the start and after the finish
    d = [r["dist"] or 0.0 for r in sec]
    i0 = next((i for i, x in enumerate(d) if x - d[0] > 5), 0)
    i1 = next((i for i in range(len(d) - 1, -1, -1) if d[-1] - d[i] > 5), len(d) - 1) + 1
    sec = sec[max(0, i0 - 1):i1 + 1]
    t0, d0 = sec[0]["t"], sec[0]["dist"] or 0.0
    pts = [((r["dist"] or d0) - d0, r["t"] - t0, r["hr"]) for r in sec]
    moving = sum(1 for r in sec if not r["paused"] and r["speed"] and r["speed"] >= 0.8)
    return pts, moving, act


def splits_from_points(pts, mark, total):
    ds = [p[0] for p in pts]
    ts = [p[1] for p in pts]
    out, prev_d, prev_t = [], 0.0, 0.0
    k = 1
    while prev_d < total - 1:
        d = min(k * mark, total)
        t = ec.interp(d, ds, ts)
        hrs = [p[2] for p in pts if prev_t <= p[1] <= t and p[2] is not None]
        out.append({"split": k, "to_m": d, "distance": d - prev_d, "time": t - prev_t, "cum_time": t,
                    "avg_hr": ec.mean(hrs)})
        prev_d, prev_t = d, t
        k += 1
    return out


def splits_from_laps(path):
    import laps_analyze as la
    laps = la.load(path)
    out, cd, ct = [], 0.0, 0.0
    for i, lp in enumerate(laps, 1):
        if not lp.get("distance") or not lp.get("time"):
            raise SystemExit(f"Lap {lp.get('lap')} needs both distance and time for a race review.")
        cd += lp["distance"]
        ct += lp["time"]
        out.append({"split": i, "to_m": cd, "distance": lp["distance"], "time": lp["time"], "cum_time": ct,
                    "avg_hr": lp.get("avg_hr")})
    return out


def time_at(splits, d):
    prev_d, prev_t = 0.0, 0.0
    for s in splits:
        if d <= s["to_m"] + 1e-6:
            f = (d - prev_d) / (s["to_m"] - prev_d) if s["to_m"] > prev_d else 1
            return prev_t + f * (s["cum_time"] - prev_t)
        prev_d, prev_t = s["to_m"], s["cum_time"]
    return splits[-1]["cum_time"]


def pace(sec, dist, per):
    return ec.fmt_duration(sec / dist * per) if dist else "n/a"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--laps")
    ap.add_argument("--goal")
    ap.add_argument("--distance")
    ap.add_argument("--units", choices=["metric", "imperial"], default="metric")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    per = 1609.344 if a.units == "imperial" else 1000.0
    unit = "mi" if a.units == "imperial" else "km"
    res = {"notes": []}

    if a.laps:
        splits = splits_from_laps(a.laps)
        measured = splits[-1]["to_m"]
        moving, source = None, "lap table"
    elif a.file:
        pts, moving, act = points_from_file(a.file)
        measured = pts[-1][0]
        source = "file"
    else:
        raise SystemExit("Give a race file or --laps.")

    if a.distance:
        race_d = parse_distance(a.distance)
        name = snap_distance(race_d)[1]
    else:
        race_d, name = snap_distance(measured)
    if not a.laps:
        # scale GPS distance to the race distance so splits sit on real km marks
        scale = race_d / measured if measured else 1.0
        if abs(scale - 1) > 0.005:
            res["notes"].append(f"Watch measured {measured / 1000:.2f} km for a {name}; splits are scaled to the race "
                                f"distance ({(scale - 1) * 100:+.1f}%). GPS usually reads long in races.")
        pts = [(d * scale, t, h) for d, t, h in pts]
        splits = splits_from_points(pts, per, race_d)
    total = splits[-1]["cum_time"]
    goal = ec.parse_duration(a.goal) if a.goal else None

    res.update({"source": source, "race": name, "distance_m": race_d, "time_s": total, "goal_s": goal,
                "measured_m": measured})
    print(f"# Race review: {name}\n")
    print("| Measure | Value |\n|---|---|")
    print(f"| Finish time | {ec.fmt_duration(total)} |")
    print(f"| Average pace | {pace(total, race_d, per)} /{unit} |")
    if goal:
        diff = total - goal
        print(f"| Goal | {ec.fmt_duration(goal)} ({pace(goal, race_d, per)} /{unit}) |")
        print(f"| vs goal | {'+' if diff >= 0 else '-'}{ec.fmt_duration(abs(diff))} "
              f"({'slower' if diff > 0 else 'faster'}) |")
        res["vs_goal_s"] = diff
    if moving is not None and total - moving > 15:
        print(f"| Stopped | {ec.fmt_duration(total - moving)} (moving {ec.fmt_duration(moving)}) |")
        res["stopped_s"] = total - moving
    hrs = [s["avg_hr"] for s in splits if s["avg_hr"]]
    if hrs:
        print(f"| Average HR | {ec.mean(hrs):.0f} bpm |")

    # ---- splits
    print(f"\n## Splits\n")
    head = "| Split | Time | Pace | HR |" + (" vs even goal pace |" if goal else "")
    print(head + "\n|" + "---|" * (head.count("|") - 1))
    res["splits"] = []
    for s in splits:
        row = {"split": s["split"], "to_m": s["to_m"], "time_s": s["time"], "pace_s": s["time"] / s["distance"] * per,
               "avg_hr": s["avg_hr"]}
        line = (f"| {s['to_m'] / per:.2f} {unit} | {ec.fmt_duration(s['time'])} | "
                f"{pace(s['time'], s['distance'], per)} | {s['avg_hr']:.0f} |" if s["avg_hr"] else
                f"| {s['to_m'] / per:.2f} {unit} | {ec.fmt_duration(s['time'])} | "
                f"{pace(s['time'], s['distance'], per)} | |")
        if goal:
            bank = goal * s["to_m"] / race_d - s["cum_time"]
            row["banked_s"] = bank
            line += f" {'ahead' if bank >= 0 else 'behind'} {abs(bank):.0f} s |"
        res["splits"].append(row)
        print(line)

    # ---- halves and quarters
    half = time_at(splits, race_d / 2)
    h1, h2 = half, total - half
    res["halves"] = {"first_s": h1, "second_s": h2, "difference_s": h2 - h1}
    kind = "negative split" if h2 < h1 - 5 else ("even split" if abs(h2 - h1) <= 5 else "positive split")
    print(f"\n## Halves\n\nFirst half {ec.fmt_duration(h1)}, second half {ec.fmt_duration(h2)}: "
          f"{kind} ({h2 - h1:+.0f} s).")

    print("\n## By quarter\n\n| Quarter | Pace | HR | Pace vs Q1 |\n|---|---|---|---|")
    qs = []
    for q in range(4):
        d0, d1 = race_d * q / 4, race_d * (q + 1) / 4
        t0, t1 = time_at(splits, d0), time_at(splits, d1)
        if a.laps:
            hr = ec.mean(s["avg_hr"] for s in splits if d0 < s["to_m"] <= d1 + 1)
        else:
            hr = ec.mean(p[2] for p in pts if t0 <= p[1] <= t1)
        qs.append({"pace_s": (t1 - t0) / (d1 - d0) * per, "avg_hr": hr})
    for i, q in enumerate(qs):
        dv = round(q["pace_s"] - qs[0]["pace_s"]) + 0
        hr_txt = f"{q['avg_hr']:.0f}" if q["avg_hr"] else ""
        print(f"| Q{i + 1} | {ec.fmt_duration(q['pace_s'])} /{unit} | {hr_txt} | {dv:+.0f} s |")
    res["quarters"] = qs
    fade = qs[3]["pace_s"] - qs[0]["pace_s"]
    res["fade_s_per_unit"] = fade
    lines = [f"- Last quarter vs first: {fade:+.0f} s/{unit} (positive = slower)."]
    if qs[0]["avg_hr"] and qs[3]["avg_hr"]:
        dh = qs[3]["avg_hr"] - qs[0]["avg_hr"]
        lines.append(f"- Heart rate last quarter vs first: {dh:+.0f} bpm.")
        res["hr_change_bpm"] = dh
    full = [s for s in res["splits"] if splits[s["split"] - 1]["distance"] >= per * 0.9]
    if full:
        fast = min(full, key=lambda s: s["pace_s"])
        slow = max(full, key=lambda s: s["pace_s"])
        lines.append(f"- Fastest split ended at {fast['to_m'] / per:.0f} {unit} ({ec.fmt_duration(fast['pace_s'])}), "
                     f"slowest at {slow['to_m'] / per:.0f} {unit} ({ec.fmt_duration(slow['pace_s'])}).")
    if goal:
        behind_from = None
        for s in res["splits"]:
            if s["banked_s"] < 0:
                behind_from = behind_from or s
            else:
                behind_from = None
        if behind_from and res["vs_goal_s"] > 0:
            lines.append(f"- Behind goal pace from {behind_from['to_m'] / per:.0f} {unit} to the finish.")
            res["behind_goal_from_m"] = behind_from["to_m"]
    print("\n## Pacing\n\n" + "\n".join(lines))
    alts = [r["alt"] for r in act.records if r["alt"] is not None] if not a.laps else []
    if alts and ec.elevation_gain(alts)[0] > race_d / 1000 * 10:
        res["notes"].append("Hills change split times. Check the elevation before reading a slow split as fading.")
    if res["notes"]:
        print("\n## Notes\n\n" + "\n".join(f"- {n}" for n in res["notes"]))
    if a.json:
        ec.write_json(res, a.json)
    return res


if __name__ == "__main__":
    main()
