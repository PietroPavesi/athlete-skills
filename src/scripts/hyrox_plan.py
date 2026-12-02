#!/usr/bin/env python3
"""Turn a goal time into a split plan for a Hyrox-format race, scaled from the
athlete's own past races or sims, with cumulative checkpoints.

Usage:
  python hyrox_plan.py --goal 1:20:00 PAST1 [PAST2 ...] [--even-runs] [--json out.json]

Each PAST is anything hyrox_analyze.py accepts (watch lap file or splits CSV).
The plan keeps the athlete's own proportions: each segment's share of total time,
averaged over the past races given. --even-runs keeps the total run time but
spreads it evenly over the 8 runs.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402
import hyrox_analyze as ha  # noqa: E402


def seg_order():
    order = []
    for i in range(8):
        order += [f"Run {i + 1}", ha.STATIONS[i]]
    return order


def seg_time(res, name):
    if name == "Roxzone":
        return res["rox_total"] or None
    return next((s["time"] for s in res["segments"] if s["name"] == name), None)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--goal", required=True)
    ap.add_argument("--even-runs", action="store_true")
    ap.add_argument("--layout", default="auto")
    ap.add_argument("--labels")
    ap.add_argument("--skip-first", type=int, default=0)
    ap.add_argument("--skip-last", type=int, default=0)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    goal = ec.parse_duration(a.goal)
    if not goal:
        raise SystemExit("Give the goal as h:mm:ss, e.g. --goal 1:20:00.")
    results = [ha.analyse(f, a.layout, a.labels, a.skip_first, a.skip_last) for f in a.files]
    order = seg_order()
    rox_modes = {r["roxzone"] for r in results}
    with_rox = all(r["rox_total"] for r in results)
    if with_rox:
        order.append("Roxzone")
    missing = [s for s in order if any(seg_time(r, s) is None for r in results)]
    if missing:
        raise SystemExit("These segments are missing from at least one past race, so a full plan isn't possible: "
                         + ", ".join(missing) + ". Fill them in or leave that race out.")

    totals = [sum(seg_time(r, s) for s in order) for r in results]
    shares = {s: ec.mean(seg_time(r, s) / t for r, t in zip(results, totals)) for s in order}
    plan = {s: shares[s] * goal for s in order}
    if a.even_runs:
        run_total = sum(plan[f"Run {i}"] for i in range(1, 9))
        for i in range(1, 9):
            plan[f"Run {i}"] = run_total / 8
    latest = results[-1]
    latest_total = totals[-1]
    change_pct = (goal - latest_total) / latest_total * 100

    print(f"# Hyrox-format pacing plan: {ec.fmt_duration(goal)}\n")
    print(f"Based on {len(results)} past race(s) or sim(s): "
          + ", ".join(f"{os.path.basename(f)} ({ec.fmt_duration(t)})" for f, t in zip(a.files, totals)) + ".")
    print(f"Goal vs most recent: {change_pct:+.1f}% ({goal - latest_total:+.0f} s).\n")
    if len(rox_modes) > 1:
        print("> Roxzone was recorded differently across these races (inside run laps in some), so run and "
              "Roxzone shares are approximate.\n")
    if not with_rox:
        print("> No separate Roxzone time in the past data, so transitions are inside the run (or station) "
              "times of this plan.\n")
    print("| Segment | Plan | Pace | Most recent | Change | Checkpoint |\n|---|---|---|---|---|---|")
    cum, rows = 0.0, []
    for s in order:
        cum += plan[s]
        last = seg_time(latest, s)
        pace = ""
        if s.startswith("Run"):
            pace = f"{ec.fmt_duration(plan[s])} /km"
        elif s in ("SkiErg", "Row"):
            pace = f"{ec.fmt_duration(plan[s] / 2)} /500 m"
        elif s == "Wall Balls":
            pace = f"{plan[s] / 100:.1f} s/rep"
        rows.append({"segment": s, "plan_s": plan[s], "share": shares[s], "most_recent_s": last,
                     "change_s": plan[s] - last, "checkpoint_s": cum})
        print(f"| {s} | {ec.fmt_duration(plan[s])} | {pace} | {ec.fmt_duration(last)} | {plan[s] - last:+.0f} s | "
              f"{ec.fmt_duration(cum)} |")
    run_t = sum(plan[f"Run {i}"] for i in range(1, 9))
    st_t = sum(plan[s] for s in ha.STATIONS)
    print(f"\nRunning {ec.fmt_duration(run_t)} (average {ec.fmt_duration(run_t / 8)} per km), stations "
          f"{ec.fmt_duration(st_t)}" + (f", Roxzone {ec.fmt_duration(plan['Roxzone'])}" if with_rox else "") + ".")
    print("\n## How this plan was made\n")
    print("- Each segment keeps its average share of your total time in the races above, scaled to the goal. "
          "It assumes every segment changes by the same percentage. In practice, stations limited by strength "
          "or technique may not, so treat it as a starting point.")
    if a.even_runs:
        print("- Runs are spread evenly (same total run time). Your past races faded, so even runs mean a "
              "slower start than you're used to.")
    if len(results) == 1:
        print("- Only one past race: one bad station there shapes the whole plan. Add more races or sims if "
              "you have them.")
    out = {"goal_s": goal, "past_totals_s": totals, "change_vs_latest_pct": change_pct, "segments": rows,
           "run_total_s": run_t, "station_total_s": st_t}
    if a.json:
        ec.write_json(out, a.json)
    return out


if __name__ == "__main__":
    main()
