#!/usr/bin/env python3
"""Cycling training load over weeks: TSS per ride, weekly totals, and the
fitness / fatigue / form model (42-day and 7-day exponentially weighted load,
often called CTL, ATL and TSB), with ramp rate.

Usage:
  # ride files with power (FIT/GPX/TCX/CSV/Strava streams JSON), one per ride
  python cyc_trend.py ride1.fit ride2.fit ... --ftp 250

  # a summary table (typed or from a screenshot): date,tss  or  date,duration,np
  python cyc_trend.py --summary-csv rides.csv [--ftp 250]

  # Strava connector activity lists (list_activities saved as JSON)
  python cyc_trend.py --strava-list page1.json page2.json [--ftp 250]

Options: --weeks 12, --as-of YYYY-MM-DD, --json out.json

Load per ride, in order of preference: TSS from power (needs --ftp), TSS given in
the table, then the Strava list's weighted average power with --ftp, then Strava
relative effort, then moving minutes. The report says which was used. Mixing
load types makes the numbers meaningless, so only one type is used per run.
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402
import cyc_analyze as ca  # noqa: E402

RIDE_TYPES = {"ride", "virtualride", "ebikeride", "gravelride", "mountainbikeride", "cycling", "bike",
              "indoor_cycling", "road_biking"}
CTL_DAYS, ATL_DAYS = 42, 7


def tss(dur_s, np_, ftp):
    IF = np_ / ftp
    return dur_s * np_ * IF / (ftp * 3600) * 100


def from_files(paths, ftp):
    out = []
    for p in paths:
        act = ec.load_activity(p)
        sec = ec.resample_1hz(act)
        row = {"date": act.start_time.date() if act.start_time else None, "name": os.path.basename(p),
               "duration": len(sec), "moving": ec.moving_time(act, ca.MOVING_SPEED), "distance": act.distance,
               "tss": None, "load": None, "source": "file"}
        if act.has("power", 0.3) and ftp:
            np_ = ca.normalized_power([r["power"] for r in sec])
            if np_:
                row["tss"] = tss(len(sec), np_, ftp)
                row["np"] = np_
        out.append(row)
    return out


def from_summary(path, ftp):
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            d = ec.parse_time(r.get("date"))
            if not d:
                continue
            dur = ec.parse_duration(r.get("duration") or r.get("moving_time") or r.get("time"))
            t = ec._num(r.get("tss") or r.get("load"))
            np_ = ec._num(r.get("np") or r.get("normalized_power"))
            if t is None and np_ and dur and ftp:
                t = tss(dur, np_, ftp)
            km = ec._num(r.get("distance")) or 0.0
            out.append({"date": d.date(), "name": r.get("name") or "ride", "duration": dur or 0, "moving": dur or 0,
                        "distance": km * 1000 if km < 1000 else km,
                        "tss": t, "load": None, "source": "table"})
    return out


def from_strava(paths, ftp):
    seen, out = set(), []
    for p in paths:
        with open(p) as f:
            data = json.load(f)
        acts = data.get("activities", data) if isinstance(data, dict) else data
        for a in acts:
            if a.get("id") in seen or str(a.get("sport_type", "")).lower() not in RIDE_TYPES:
                continue
            seen.add(a.get("id"))
            s = a.get("summary", a)
            day = ec.parse_time(a.get("start_local") or a.get("start_date_local") or a.get("start_date"))
            mv = s.get("moving_time") or 0
            wap = s.get("weighted_average_watts")
            t = tss(mv, wap, ftp) if (wap and ftp and s.get("device_watts", True)) else None
            out.append({"date": day.date(), "name": a.get("name"), "duration": mv, "moving": mv,
                        "distance": s.get("distance") or 0, "tss": t, "load": s.get("relative_effort"),
                        "source": "strava"})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--summary-csv")
    ap.add_argument("--strava-list", nargs="+")
    ap.add_argument("--ftp", type=float)
    ap.add_argument("--weeks", type=int, default=12)
    ap.add_argument("--as-of")
    ap.add_argument("--json")
    a = ap.parse_args(argv)

    rides = []
    if a.files:
        rides += from_files(a.files, a.ftp)
    if a.summary_csv:
        rides += from_summary(a.summary_csv, a.ftp)
    if a.strava_list:
        rides += from_strava(a.strava_list, a.ftp)
    rides = sorted([r for r in rides if r["date"]], key=lambda r: r["date"])
    if not rides:
        print("No rides found in the input.")
        return

    if all(r["tss"] is not None for r in rides):
        metric, key = "TSS", "tss"
    elif all(r["load"] is not None for r in rides):
        metric, key = "Strava relative effort", "load"
    elif any(r["tss"] is not None for r in rides):
        missing = sum(1 for r in rides if r["tss"] is None)
        metric, key = "TSS", "tss"
        print(f"> {missing} ride(s) have no TSS (no power, or no --ftp) and count as 0. Add --ftp or the TSS "
              "column to include them.\n")
    else:
        metric, key = "moving minutes", None
    for r in rides:
        r["load_used"] = (r[key] or 0.0) if key else r["moving"] / 60

    as_of = date.fromisoformat(a.as_of) if a.as_of else rides[-1]["date"]
    daily = defaultdict(float)
    for r in rides:
        daily[r["date"]] += r["load_used"]
    first = rides[0]["date"]
    ctl = atl = 0.0
    series = []
    d = first
    while d <= as_of:
        tsb = ctl - atl  # form uses yesterday's values
        ctl += (daily.get(d, 0) - ctl) / CTL_DAYS
        atl += (daily.get(d, 0) - atl) / ATL_DAYS
        series.append({"date": d, "load": daily.get(d, 0), "fitness": ctl, "fatigue": atl, "form": tsb})
        d += timedelta(days=1)
    by_day = {s["date"]: s for s in series}
    history_days = (as_of - first).days + 1

    res = {"as_of": as_of, "load_metric": metric, "history_days": history_days, "weeks": []}
    print(f"# Cycling training load to {as_of}\n")
    print(f"Rides: {len(rides)}. Load metric: {metric}. History: {history_days} days.\n")
    start = as_of - timedelta(days=as_of.weekday()) - timedelta(weeks=a.weeks - 1)
    print(f"## Weekly load\n\n| Week of | Rides | Time | Distance | {metric} | Fitness at week end | Ramp |\n"
          "|---|---|---|---|---|---|---|")
    prev_fit = by_day.get(start - timedelta(days=1), {}).get("fitness")
    for i in range(a.weeks):
        wk = start + timedelta(weeks=i)
        end = min(wk + timedelta(days=6), as_of)
        rs = [r for r in rides if wk <= r["date"] <= end]
        fit = by_day.get(end, {}).get("fitness")
        ramp = (fit - prev_fit) if (fit is not None and prev_fit is not None) else None
        prev_fit = fit if fit is not None else prev_fit
        row = {"week": wk, "rides": len(rs), "time_s": sum(r["moving"] for r in rs),
               "distance_m": sum(r["distance"] for r in rs), "load": sum(r["load_used"] for r in rs),
               "fitness": fit, "ramp": ramp}
        res["weeks"].append(row)
        t_txt = ec.fmt_duration(row["time_s"]) if row["time_s"] else ""
        d_txt = f"{row['distance_m'] / 1000:.0f} km" if row["distance_m"] else ""
        f_txt = "" if fit is None else f"{fit:.0f}"
        r_txt = "" if ramp is None else f"{ramp:+.1f}"
        print(f"| {wk} | {len(rs)} | {t_txt} | {d_txt} | {row['load']:.0f} | {f_txt} | {r_txt} |")

    now = series[-1]
    week_ago = by_day.get(as_of - timedelta(days=7))
    res.update({"fitness": now["fitness"], "fatigue": now["fatigue"],
                "form": now["fitness"] - now["fatigue"],
                "ramp_7d": (now["fitness"] - week_ago["fitness"]) if week_ago else None})
    print("\n## Fitness, fatigue and form today\n")
    print("| Measure | Value | Meaning |\n|---|---|---|")
    print(f"| Fitness (42-day load, CTL) | {now['fitness']:.0f} | long-term average daily load |")
    print(f"| Fatigue (7-day load, ATL) | {now['fatigue']:.0f} | recent average daily load |")
    print(f"| Form (fitness minus fatigue, TSB) | {res['form']:+.0f} | after today's load; negative = carrying fatigue, positive = fresher |")
    if res["ramp_7d"] is not None:
        print(f"| Ramp (fitness change over 7 days) | {res['ramp_7d']:+.1f} | how fast fitness is building |")
    print("\nMethod: exponentially weighted daily load with 42-day and 7-day time constants, as in Banister's "
          "impulse-response model and Coggan's training-stress approach.")
    if history_days < CTL_DAYS:
        print(f"\n> Only {history_days} days of history. Fitness starts from zero, so it reads low until there are "
              "about six weeks of data.")
    if metric != "TSS":
        print(f"\n> Using {metric} instead of TSS. The model works the same way, but the values are not comparable "
              "with TSS-based numbers from other tools.")
    if a.json:
        res["daily"] = series[-a.weeks * 7:]
        ec.write_json(res, a.json)
    return res


if __name__ == "__main__":
    main()
