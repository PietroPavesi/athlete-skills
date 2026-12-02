#!/usr/bin/env python3
"""Running trends across many activities: weekly volume, load change, pace and
efficiency trends, best efforts and a critical-speed threshold estimate.

Usage:
  # from Strava connector output (list_activities / search_activities saved as JSON)
  python run_trend.py --strava-list acts_page1.json [acts_page2.json ...] [--weeks 12]

  # from a summary table (e.g. transcribed from a screenshot): date,distance,moving_time[,load]
  python run_trend.py --summary-csv runs.csv

  # from activity files (FIT/GPX/TCX/CSV/streams JSON), one per run
  python run_trend.py run1.fit run2.gpx ... [--hr-max 190]

Options: --units metric|imperial, --as-of YYYY-MM-DD, --json out.json
"""
import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402
import run_analyze as ra  # noqa: E402

RUN_TYPES = {"run", "trailrun", "virtualrun", "running", "treadmill", "trail run"}


def load_strava_lists(paths):
    seen, out = set(), []
    for p in paths:
        with open(p) as f:
            data = json.load(f)
        acts = data.get("activities", data) if isinstance(data, dict) else data
        for a in acts:
            if a.get("id") in seen:
                continue
            seen.add(a.get("id"))
            if str(a.get("sport_type", "")).lower() not in RUN_TYPES:
                continue
            s = a.get("summary", a)
            day = ec.parse_time(a.get("start_local") or a.get("start_date_local") or a.get("start_date"))
            out.append({"date": day.date(), "name": a.get("name"), "distance": s.get("distance") or 0,
                        "moving": s.get("moving_time") or 0, "load": s.get("relative_effort"),
                        "avg_hr": s.get("average_heartrate") or s.get("avg_heartrate"),
                        "source": "strava"})
    return out


def load_summary_csv(path):
    import csv as _csv
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in _csv.DictReader(f):
            r = {k.strip().lower(): v for k, v in r.items() if k}
            sport = (r.get("sport") or "run").strip().lower()
            if sport not in RUN_TYPES:
                continue
            day = ec.parse_time(r.get("date"))
            if day is None:
                continue
            dist = ec._num(r.get("distance_m"))
            if dist is None:
                km = ec._num(r.get("distance_km") or r.get("distance"))
                dist = km * 1000 if (km is not None and km < 400) else km
            mov = ec.parse_duration(r.get("moving_time") or r.get("time") or r.get("duration"))
            out.append({"date": day.date(), "name": r.get("name") or "run", "distance": dist or 0,
                        "moving": mov or 0, "load": ec._num(r.get("load")), "avg_hr": ec._num(r.get("avg_hr")),
                        "source": "table"})
    return out


def load_files(paths, hr_max):
    out = []
    for p in paths:
        act = ec.load_activity(p)
        sec = ec.resample_1hz(act)
        mt = ec.moving_time(act, ra.MOVING_SPEED)
        bd, bt = ra.best_efforts(sec)
        iv = ra.detect_intervals(act, sec, "auto")
        dc, _ = ra.decoupling(act, sec) if not iv["reps"] else (None, None)
        hrs = [r["hr"] for r in act.records if r["hr"]]
        out.append({"date": act.start_time.date() if act.start_time else None,
                    "name": os.path.basename(p), "distance": act.distance, "moving": mt,
                    "load": ra.edwards_trimp(act, hr_max) if (hr_max and hrs) else None,
                    "avg_hr": ec.mean(hrs), "best_t": bt, "best_d": bd,
                    "steady": not iv["reps"], "ef": (act.distance / mt / ec.mean(hrs)) if (hrs and mt) else None,
                    "decoupling": dc["decoupling_pct"] if dc else None, "source": "file"})
    return out


def monday(d):
    return d - timedelta(days=d.weekday())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--strava-list", nargs="+")
    ap.add_argument("--summary-csv")
    ap.add_argument("--weeks", type=int, default=12)
    ap.add_argument("--hr-max", type=float)
    ap.add_argument("--units", choices=["metric", "imperial"], default="metric")
    ap.add_argument("--as-of")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    U = a.units

    runs = []
    if a.strava_list:
        runs += load_strava_lists(a.strava_list)
    if a.summary_csv:
        runs += load_summary_csv(a.summary_csv)
    if a.files:
        runs += load_files(a.files, a.hr_max)
    runs = [r for r in runs if r["date"]]
    if not runs:
        print("No runs found in the input.")
        return
    runs.sort(key=lambda r: r["date"])
    as_of = date.fromisoformat(a.as_of) if a.as_of else runs[-1]["date"]
    start = monday(as_of) - timedelta(weeks=a.weeks - 1)
    window = [r for r in runs if start <= r["date"] <= as_of]
    load_name = "Strava relative effort" if any(r["source"] == "strava" and r["load"] for r in window) \
        else "load from your table" if any(r["source"] == "table" and r["load"] for r in window) \
        else ("Edwards TRIMP" if any(r["load"] for r in window) else "moving minutes")
    for r in runs:
        if r["load"] is None:
            r["load_used"] = r["moving"] / 60 if load_name == "moving minutes" else 0.0
        else:
            r["load_used"] = r["load"]

    weeks = defaultdict(list)
    for r in window:
        weeks[monday(r["date"])].append(r)
    res = {"as_of": as_of, "load_metric": load_name, "weeks": []}
    print(f"# Running trends, {a.weeks} weeks to {as_of}\n")
    print(f"Runs in window: {len(window)}. Load metric: {load_name}.\n")
    print("## Weekly volume\n")
    print("| Week of | Runs | Distance | Moving time | Longest | Avg pace | Load |\n|---|---|---|---|---|---|---|")
    wk_dist = []
    wk_pace = []
    for i in range(a.weeks):
        wk = start + timedelta(weeks=i)
        rs = weeks.get(wk, [])
        d = sum(r["distance"] for r in rs)
        t = sum(r["moving"] for r in rs)
        longest = max((r["distance"] for r in rs), default=0)
        load = sum(r["load_used"] for r in rs)
        sp = d / t if t else None
        wk_dist.append(d)
        wk_pace.append(1000 / sp if sp else None)
        res["weeks"].append({"week": wk, "runs": len(rs), "distance": d, "moving": t,
                             "longest": longest, "load": load})
        print(f"| {wk} | {len(rs)} | {ec.fmt_dist(d, U)} | {ec.fmt_duration(t)} | {ec.fmt_dist(longest, U)} | "
              f"{ec.fmt_pace(sp, U)} | {load:.0f} |")

    slope, _, r2 = ec.linreg(list(range(len(wk_dist))), wk_dist)
    pslope, _, pr2 = ec.linreg(list(range(len(wk_pace))), wk_pace)
    print("\n## Trends\n")
    if slope is not None:
        print(f"- Weekly distance trend: {slope / 1000:+.2f} km per week (r2 {r2:.2f}).")
    if pslope is not None:
        print(f"- Average pace trend: {pslope:+.1f} s/km per week (negative means faster; r2 {pr2:.2f}). "
              "This mixes easy and hard runs, so read it as a rough signal.")
    res["distance_trend_m_per_week"], res["pace_trend_s_per_km_per_week"] = slope, pslope

    # acute vs chronic load and monotony, as of `as_of`
    daily = defaultdict(float)
    for r in runs:
        if r["date"] <= as_of:
            daily[r["date"]] += r["load_used"]
    acute = sum(daily.get(as_of - timedelta(days=k), 0) for k in range(7))
    chronic = sum(daily.get(as_of - timedelta(days=k), 0) for k in range(28)) / 4
    print("\n## Load change\n")
    if chronic > 0 and (as_of - runs[0]["date"]).days >= 27:
        ratio = acute / chronic
        res["acute_chronic_ratio"] = ratio
        print(f"- Last 7 days load {acute:.0f} vs 4-week weekly average {chronic:.0f}: ratio **{ratio:.2f}**.")
        print("  Ratios well above 1 mean this week was bigger than usual, below 1 lighter. The ratio is a rough "
              "way to see sudden changes in load; it does not predict injury on its own.")
    else:
        print("- Need at least 4 weeks of history for an acute vs chronic comparison.")
    last7 = [daily.get(as_of - timedelta(days=k), 0) for k in range(7)]
    m, s = ec.mean(last7), ec.stdev(last7)
    if m and s:
        res["monotony"] = m / s
        print(f"- Monotony (Foster) over the last 7 days: {m / s:.2f}; strain {acute * m / s:.0f}. "
              "Higher monotony means the days were similar in load.")

    filed = [r for r in window if r["source"] == "file"]
    if filed:
        print("\n## From activity files\n")
        b3 = max((r["best_t"].get("3 min", {}).get("distance", 0) for r in filed), default=0)
        b12 = max((r["best_t"].get("12 min", {}).get("distance", 0) for r in filed), default=0)
        if b3 and b12 and b3 / 180 > 1.05 * b12 / 720:
            cs = (b12 - b3) / 540
            res["critical_speed"] = cs
            print(f"- Critical speed from best 3-min ({b3:.0f} m) and best 12-min ({b12:.0f} m) across these "
                  f"files: **{ec.fmt_pace(cs, U)}** (an estimate of threshold pace; only as good as how hard "
                  "those efforts were).")
        steady = [r for r in filed if r["steady"] and r["ef"]]
        if len(steady) >= 3:
            sl, _, r2e = ec.linreg([(r["date"] - steady[0]["date"]).days for r in steady],
                                   [r["ef"] * 60 for r in steady])
            print(f"- Efficiency on steady runs (metres per minute per bpm): {steady[0]['ef'] * 60:.2f} -> "
                  f"{steady[-1]['ef'] * 60:.2f}; trend {sl * 7:+.3f} per week (r2 {r2e:.2f}). Rising means "
                  "faster at the same heart rate. Weather and terrain affect it.")
        print("\n| Date | File | Dist | Best 1 km | Best 5 km | Decoupling |\n|---|---|---|---|---|---|")
        for r in filed:
            print(f"| {r['date']} | {r['name']} | {ec.fmt_dist(r['distance'], U)} | "
                  f"{ec.fmt_duration(r['best_d'].get('1 km'))} | {ec.fmt_duration(r['best_d'].get('5 km'))} | "
                  f"{(str(round(r['decoupling'], 1)) + '%') if r['decoupling'] is not None else '-'} |")
    if a.json:
        ec.write_json(res, a.json)
        print(f"\nJSON written to {a.json}")


if __name__ == "__main__":
    main()
