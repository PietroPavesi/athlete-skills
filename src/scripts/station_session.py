#!/usr/bin/env python3
"""Analyse a station or strength-endurance session: per exercise, sets, work and
rest time, time per rep (or per distance), slowdown across sets and consistency.

Input, as a CSV (typed, or transcribed from a whiteboard photo or app screenshot):
  set,exercise,reps,distance,time,rest,load,avg_hr
  1,Wall balls,25,,1:05,0:45,6 kg,
  1,SkiErg,,500,1:52,1:00,,
Only exercise and time are required; reps or distance makes rates possible.
"rest" is the rest after that set. Distances in metres (or with units: 1 km).

Or from a watch file with one lap per set and rest, labelled in order:
  python station_session.py FILE --labels "wallballs:25,rest,ski:500,rest,wallballs:25"
  (token = exercise[:reps or distance with unit, e.g. 500m], or rest; skip ignores a lap)

Usage:
  python station_session.py session.csv [--json out.json]
"""
import argparse
import csv
import os
import re
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

PER500 = ("ski", "row", "erg")


def parse_dist(raw):
    if raw is None or not str(raw).strip():
        return None
    s = str(raw).strip().lower().replace(" ", "")
    for unit, m in (("km", 1000.0), ("mi", 1609.344), ("m", 1.0)):
        if s.endswith(unit):
            return float(s[: -len(unit)]) * m
    return float(s)


def from_csv(path):
    sets = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for i, r in enumerate(csv.DictReader(f), 1):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            ex = r.get("exercise") or r.get("station") or r.get("movement")
            t = ec.parse_duration(r.get("time") or r.get("duration"))
            if not ex or not t:
                continue
            sets.append({"set": r.get("set") or str(i), "exercise": ex, "reps": ec._num(r.get("reps")),
                         "distance": parse_dist(r.get("distance")), "time": t,
                         "rest": ec.parse_duration(r.get("rest")) if r.get("rest") else None,
                         "load": r.get("load") or None, "avg_hr": ec._num(r.get("avg_hr") or r.get("hr"))})
    return sets


def from_file(path, labels):
    act = ec.load_activity(path)
    laps = act.laps
    toks = [t.strip() for t in labels.split(",")]
    if len(toks) != len(laps):
        print(f"The file has {len(laps)} laps but {len(toks)} labels were given. Laps:\n")
        for lp in laps:
            print(f"- lap {lp['index']}: {ec.fmt_duration(lp['end_t'] - lp['start_t'])}")
        raise SystemExit(1)
    sets, n = [], {}
    for tok, lp in zip(toks, laps):
        dur = lp["end_t"] - lp["start_t"]
        if tok.lower() == "skip":
            continue
        if tok.lower() == "rest":
            if sets:
                sets[-1]["rest"] = (sets[-1]["rest"] or 0) + dur
            continue
        name, _, amt = tok.partition(":")
        reps = dist = None
        if amt:
            if re.search(r"[a-z]", amt.lower()):
                dist = parse_dist(amt)
            else:
                reps = float(amt)
        n[name] = n.get(name, 0) + 1
        hr = ec.mean(r["hr"] for r in ec.slice_records(act, lp["start_t"], lp["end_t"]))
        sets.append({"set": str(n[name]), "exercise": name, "reps": reps, "distance": dist, "time": dur,
                     "rest": None, "load": None, "avg_hr": hr})
    return sets


def rate(s):
    """Seconds per unit of work, and the unit's label."""
    ex = s["exercise"].lower()
    if s["distance"]:
        if any(k in ex for k in PER500):
            return s["time"] / s["distance"] * 500, "per 500 m"
        return s["time"] / s["distance"] * 10, "per 10 m"
    if s["reps"]:
        return s["time"] / s["reps"], "per rep"
    return None, None


def fmt_rate(v, unit):
    if v is None:
        return ""
    if unit == "per 500 m":
        return f"{ec.fmt_duration(v)} /500 m"
    return f"{v:.1f} s {unit}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--labels")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if a.file.lower().endswith(".csv") and not a.labels:
        sets = from_csv(a.file)
    else:
        if not a.labels:
            raise SystemExit("For a watch file, pass --labels with one token per lap (see --help).")
        sets = from_file(a.file, a.labels)
    if not sets:
        raise SystemExit("No sets found. The CSV needs at least exercise and time columns.")

    groups = OrderedDict()
    for s in sets:
        groups.setdefault(s["exercise"].strip().lower(), []).append(s)
    work = sum(s["time"] for s in sets)
    rest = sum(s["rest"] or 0 for s in sets)
    res = {"sets": len(sets), "work_s": work, "rest_s": rest, "exercises": []}
    print("# Station session\n")
    print("| Measure | Value |\n|---|---|")
    print(f"| Sets | {len(sets)} across {len(groups)} exercise(s) |")
    print(f"| Work time | {ec.fmt_duration(work)} |")
    if rest:
        print(f"| Rest time | {ec.fmt_duration(rest)} |")
        print(f"| Work share | {work / (work + rest) * 100:.0f}% (work / (work + rest)) |")
        res["work_share_pct"] = work / (work + rest) * 100

    for key, ss in groups.items():
        name = ss[0]["exercise"]
        rates = [rate(s) for s in ss]
        unit = next((u for _, u in rates if u), None)
        vals = [v for v, _ in rates if v is not None]
        print(f"\n## {name}\n")
        print("| Set | Work | Time | Rate | Rest after | HR |\n|---|---|---|---|---|---|")
        for s, (v, u) in zip(ss, rates):
            hr_txt = f"{s['avg_hr']:.0f}" if s["avg_hr"] else ""
            rest_txt = ec.fmt_duration(s["rest"]) if s["rest"] else ""
            amt = (f"{s['reps']:g} reps" if s["reps"] else (f"{s['distance']:g} m" if s["distance"] else ""))
            if s["load"]:
                amt += f" @ {s['load']}"
            print(f"| {s['set']} | {amt} | {ec.fmt_duration(s['time'])} | {fmt_rate(v, u)} | "
                  f"{rest_txt} | {hr_txt} |")
        ex = {"exercise": name, "sets": len(ss), "work_s": sum(s["time"] for s in ss),
              "total_reps": sum(s["reps"] or 0 for s in ss) or None,
              "total_distance_m": sum(s["distance"] or 0 for s in ss) or None, "unit": unit}
        lines = []
        if len(vals) >= 2:
            first, last = vals[0], vals[-1]
            ex["last_vs_first_pct"] = (last - first) / first * 100
            ex["cv_pct"] = ec.cv(vals) * 100
            lines.append(f"- Last set vs first: {ex['last_vs_first_pct']:+.1f}% time {unit} (positive = slower).")
            lines.append(f"- Consistency: CV {ex['cv_pct']:.1f}% across {len(vals)} sets (lower = more even).")
            if len(vals) >= 3:
                slope = ec.linreg(list(range(len(vals))), vals)[0]
                ex["slope_per_set"] = slope
                lines.append(f"- Trend: {slope:+.2f} s {unit} per set.")
        rests = [s["rest"] for s in ss if s["rest"]]
        if rests:
            ex["avg_rest_s"] = ec.mean(rests)
            ratio = ec.mean(s["time"] for s in ss) / ec.mean(rests)
            ex["work_rest_ratio"] = ratio
            lines.append(f"- Average rest {ec.fmt_duration(ec.mean(rests))}; work to rest {ratio:.1f} : 1.")
        if not vals:
            lines.append("- Add reps or distance to see rates and slowdown.")
        print("\n" + "\n".join(lines))
        res["exercises"].append(ex)
    if a.json:
        res["detail"] = sets
        ec.write_json(res, a.json)
    return res


if __name__ == "__main__":
    main()
