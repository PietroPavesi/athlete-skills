#!/usr/bin/env python3
"""Remove GPS points near the start/end of an activity (or near a home point)
and write a cleaned copy. Distance, HR, power etc. are kept, so analysis results
do not change. Use before sharing a file, a map or a route.

Usage:
  python privacy_trim.py FILE --out trimmed.gpx [--radius 500] [--home LAT,LON]
                              [--no-start-end] [--strip-all]
Output format follows the --out extension: .gpx or .csv
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--radius", type=float, default=500.0, help="metres (default 500)")
    ap.add_argument("--home", help="LAT,LON of a place to hide, in addition to start/end")
    ap.add_argument("--no-start-end", action="store_true", help="only trim around --home")
    ap.add_argument("--strip-all", action="store_true", help="remove every GPS coordinate")
    a = ap.parse_args(argv)
    act = ec.load_activity(a.file)
    home = tuple(float(x) for x in a.home.split(",")) if a.home else None
    before = sum(1 for r in act.records if r["lat"] is not None)
    n = ec.trim_privacy(act, a.radius, home=home, trim_start_end=not a.no_start_end, strip_all=a.strip_all)
    ext = os.path.splitext(a.out)[1].lower()
    if ext == ".gpx":
        ec.write_gpx(act, a.out)
    else:
        ec.write_csv(act, a.out)
    print(f"Removed {n} of {before} GPS points; wrote {a.out}. "
          "Coordinates are not printed here on purpose.")


if __name__ == "__main__":
    main()
