#!/usr/bin/env python3
"""Convert any supported activity file to a clean per-sample CSV
(t, ts, lat, lon, alt, dist, speed, hr, cad, power, temp), e.g. for plotting.

Usage: python to_csv.py FILE --out activity.csv [--no-gps]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-gps", action="store_true", help="drop coordinates from the output")
    a = ap.parse_args(argv)
    act = ec.load_activity(a.file)
    if a.no_gps:
        ec.trim_privacy(act, strip_all=True)
    ec.write_csv(act, a.out)
    print(f"Wrote {len(act.records)} rows to {a.out}")


if __name__ == "__main__":
    main()
