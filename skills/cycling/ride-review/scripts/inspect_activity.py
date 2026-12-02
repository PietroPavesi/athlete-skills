#!/usr/bin/env python3
"""Inspect any activity file: format, sport, duration, distance, channels,
sampling, gaps, laps and data-quality notes. Run this first on an unknown file.

Usage: python inspect_activity.py FILE [FILE ...] [--sport running] [--laps]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402


def inspect(path, sport=None, show_laps=False):
    act = ec.load_activity(path, sport=sport)
    recs = act.records
    print(f"## {os.path.basename(path)}\n")
    if not recs:
        print("No samples found.\n")
        return
    dts = [b["t"] - a["t"] for a, b in zip(recs, recs[1:]) if b["t"] > a["t"]]
    med = sorted(dts)[len(dts) // 2] if dts else None
    gaps = [(a["t"], b["t"] - a["t"]) for a, b in zip(recs, recs[1:]) if b["t"] - a["t"] > 10]
    gain, loss = ec.elevation_gain([r["alt"] for r in recs])
    print("| Field | Value |\n|---|---|")
    print(f"| Source | {act.source} |")
    print(f"| Sport (from file) | {act.sport} |")
    if act.start_time:
        print(f"| Start (UTC) | {act.start_time:%Y-%m-%d %H:%M:%S} |")
    print(f"| Samples | {len(recs)} (median interval {med if med is not None else 'n/a'} s) |")
    print(f"| Elapsed | {ec.fmt_duration(act.duration)} |")
    print(f"| Distance | {ec.fmt_dist(act.distance)} |")
    print(f"| Channels | {', '.join(ec.channels_summary(act)) or 'none'} |")
    if act.has("alt"):
        print(f"| Elevation gain / loss | {gain:.0f} m / {loss:.0f} m |")
    for k, lab in (("hr", "Heart rate"), ("power", "Power"), ("cad", "Cadence (raw)")):
        vals = [r[k] for r in recs if r[k] is not None]
        if vals:
            print(f"| {lab} min / avg / max | {min(vals):.0f} / {ec.mean(vals):.0f} / {max(vals):.0f} |")
    print(f"| Laps | {len(act.laps)} |")
    print(f"| Gaps > 10 s | {len(gaps)}"
          + (f" (longest {ec.fmt_duration(max(g[1] for g in gaps))} at {ec.fmt_duration(max(gaps, key=lambda g: g[1])[0])})"
             if gaps else "") + " |")
    if show_laps and act.laps:
        print("\n| Lap | Start | Duration | Distance | Avg HR |\n|---|---|---|---|---|")
        for lp in act.laps:
            st = ec.segment_stats(act, lp["start_t"], lp["end_t"])
            print(f"| {lp['index']} | {ec.fmt_duration(lp['start_t'])} | {ec.fmt_duration(lp['end_t'] - lp['start_t'])} | "
                  f"{(st.get('distance') or 0):.0f} m | {(st.get('avg_hr') or 0):.0f} |")
    if act.notes:
        print("\nNotes:")
        for n in act.notes:
            print(f"- {n}")
    print()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--sport")
    ap.add_argument("--laps", action="store_true")
    a = ap.parse_args(argv)
    for f in a.files:
        inspect(f, a.sport, a.laps)


if __name__ == "__main__":
    main()
