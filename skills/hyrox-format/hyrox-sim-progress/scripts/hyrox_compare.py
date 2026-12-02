#!/usr/bin/env python3
"""Compare several Hyrox-format races or sims (oldest first): per-segment progress.

Usage:
  python hyrox_compare.py SIM1 SIM2 [SIM3 ...] [--labels ...] [--json out.json]

Each SIM is anything hyrox_analyze.py accepts (lap file or splits CSV).
Pass them in date order; the last one is compared with the first and the previous.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402
import hyrox_analyze as ha  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--layout", default="auto")
    ap.add_argument("--labels")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if len(a.files) < 2:
        raise SystemExit("Need at least two races or sims to compare.")
    results = [ha.analyse(f, a.layout, a.labels) for f in a.files]
    names = [f"#{i + 1}" for i in range(len(results))]
    rows = [f"Run {i}" for i in range(1, 9)]
    order = []
    for i in range(8):
        order += [f"Run {i + 1}", ha.STATIONS[i]]
    order.append("Roxzone")

    def seg_time(res, name):
        if name == "Roxzone":
            return res["rox_total"] or None
        return next((s["time"] for s in res["segments"] if s["name"] == name), None)

    print("# Hyrox-format progress\n")
    for n, r, f in zip(names, results, a.files):
        d = f" ({r['date']:%Y-%m-%d})" if r.get("date") else ""
        print(f"- {n}: {os.path.basename(f)}{d}, total {ec.fmt_duration(r['total'])}, "
              f"Roxzone {r['roxzone']}")
    print("\n| Segment | " + " | ".join(names) + " | Last vs first |")
    print("|---|" + "---|" * (len(names) + 1))
    deltas = []
    for seg in order:
        ts = [seg_time(r, seg) for r in results]
        if all(t is None for t in ts):
            continue
        d = (ts[-1] - ts[0]) if (ts[-1] is not None and ts[0] is not None) else None
        if d is not None:
            deltas.append((seg, d))
        print(f"| {seg} | " + " | ".join(ec.fmt_duration(t) if t else "-" for t in ts) +
              f" | {(f'{d:+.0f} s') if d is not None else '-'} |")
    for label, key in (("Running total", "run_total"), ("Stations total", "station_total"),
                       ("**Total**", "total")):
        ts = [r[key] for r in results]
        print(f"| {label} | " + " | ".join(ec.fmt_duration(t) for t in ts) + f" | {ts[-1] - ts[0]:+.0f} s |")
    fades = [r.get("run_fade", {}).get("last_vs_first_pct") for r in results]
    if all(f is not None for f in fades):
        print("\nRun fade (Run 8 vs Run 1): " + ", ".join(f"{n} {f:+.1f}%" for n, f in zip(names, fades)))
    if any(r["roxzone"] != results[0]["roxzone"] for r in results):
        print("\n> Roxzone was recorded differently across these files, so run and Roxzone rows are not "
              "fully like-for-like.")
    deltas.sort(key=lambda x: x[1])
    print("\n## Biggest improvements\n")
    for s, d in deltas[:3]:
        print(f"- {s}: {d:+.0f} s")
    print("\n## Least improved or slower\n")
    for s, d in deltas[-3:][::-1]:
        print(f"- {s}: {d:+.0f} s")
    if a.json:
        ec.write_json({"files": a.files, "results": results}, a.json)


if __name__ == "__main__":
    main()
