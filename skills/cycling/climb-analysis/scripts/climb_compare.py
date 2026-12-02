#!/usr/bin/env python3
"""Compare the same climbs across several rides: time, VAM, power, W/kg and heart
rate for each matched climb, oldest ride first.

Climbs are detected in every ride (as in cyc_analyze.py) and matched by where they
start and finish (within --match-m metres, GPS needed). Without GPS, climbs are
matched by length and gain within 10%. Coordinates are never printed.

Usage:
  python climb_compare.py RIDE1 RIDE2 [RIDE3 ...] [--weight 72] [--climb-grade 2.5] [--match-m 150] [--json out.json]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402
import cyc_analyze as ca  # noqa: E402


def pos_at(act, t):
    best = min(act.records, key=lambda r: abs(r["t"] - t))
    return (best["lat"], best["lon"]) if best.get("lat") is not None else None


def ride_climbs(path, grade):
    act = ec.load_activity(path)
    sec = ec.resample_1hz(act)
    has_pow, has_cad = act.has("power", 0.3), act.has("cad", 0.3)
    out = []
    for cl in ca.find_climbs(ca.terrain_chunks(act, sec, grade), grade):
        rows = [r for c in cl["chunks"] for r in c["rows"]]
        s = ca.summarise_rows(rows, has_cad, has_pow)
        t = cl["t1"] - cl["t0"]
        out.append({"length": cl["length"], "gain": cl["gain"], "avg_grade": cl["avg_grade"], "time": t,
                    "vam": cl["gain"] / t * 3600 if t else None, "avg_power": s["avg_power"], "avg_hr": s["avg_hr"],
                    "start": pos_at(act, cl["t0"]), "end": pos_at(act, cl["t1"])})
    return act, out


def same(a, b, match_m):
    if a["start"] and b["start"] and a["end"] and b["end"]:
        return (ec.haversine(*a["start"], *b["start"]) <= match_m and
                ec.haversine(*a["end"], *b["end"]) <= match_m)
    return abs(a["length"] - b["length"]) / a["length"] < 0.1 and abs(a["gain"] - b["gain"]) / a["gain"] < 0.1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--weight", type=float)
    ap.add_argument("--climb-grade", type=float, default=2.5)
    ap.add_argument("--match-m", type=float, default=150.0)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if len(a.files) < 2:
        raise SystemExit("Give at least two rides.")
    rides = []
    for f in a.files:
        act, cls = ride_climbs(f, a.climb_grade)
        rides.append({"file": os.path.basename(f), "date": act.start_time, "climbs": cls})
    rides.sort(key=lambda r: (r["date"] is None, r["date"]))

    # group climbs: each climb in any ride joins the first group it matches
    groups = []
    for ri, r in enumerate(rides):
        for cl in r["climbs"]:
            g = next((g for g in groups if ri not in g["by_ride"] and same(g["ref"], cl, a.match_m)), None)
            if g is None:
                g = {"ref": cl, "by_ride": {}}
                groups.append(g)
            g["by_ride"][ri] = cl
    shared = [g for g in groups if len(g["by_ride"]) >= 2]

    print("# Climbs across rides\n")
    for i, r in enumerate(rides, 1):
        d = f"{r['date']:%Y-%m-%d}" if r["date"] else "no date"
        print(f"- Ride {i}: {r['file']} ({d}), {len(r['climbs'])} climb(s)")
    out = {"rides": [{"file": r["file"], "date": r["date"]} for r in rides], "climbs": []}
    if not shared:
        print("\nNo climb appears in more than one ride. Check that the rides share a route, or adjust --match-m.")
    for k, g in enumerate(shared, 1):
        ref = g["ref"]
        print(f"\n## Climb {k}: {ref['length'] / 1000:.2f} km, {ref['gain']:.0f} m gain, "
              f"{ref['avg_grade'] * 100:.1f}% average\n")
        print("| Ride | Time | VAM | Avg power | Avg HR |\n|---|---|---|---|---|")
        rows = []
        for ri in sorted(g["by_ride"]):
            cl = g["by_ride"][ri]
            pw = "-"
            if cl["avg_power"]:
                pw = f"{cl['avg_power']:.0f} W" + (f" ({cl['avg_power'] / a.weight:.2f} W/kg)" if a.weight else "")
            print(f"| Ride {ri + 1} | {ec.fmt_duration(cl['time'])} | {cl['vam']:.0f} m/h | {pw} | "
                  f"{round(cl['avg_hr']) if cl['avg_hr'] else '-'} |")
            rows.append({"ride": ri + 1, **{x: cl[x] for x in ("time", "vam", "avg_power", "avg_hr", "length", "gain")}})
        first, last = rows[0], rows[-1]
        print(f"\nLast vs first: {last['time'] - first['time']:+.0f} s"
              + (f", {last['avg_power'] - first['avg_power']:+.0f} W" if first["avg_power"] and last["avg_power"] else "")
              + (f", {last['avg_hr'] - first['avg_hr']:+.0f} bpm" if first["avg_hr"] and last["avg_hr"] else "") + ".")
        out["climbs"].append({"length": ref["length"], "gain": ref["gain"], "efforts": rows})
    print("\nWind, temperature, bike and how fresh you were all change climb times. Power is the fairest "
          "comparison when you have it.")
    if a.json:
        ec.write_json(out, a.json)
    return out


if __name__ == "__main__":
    main()
