#!/usr/bin/env python3
"""Analyse one ride: terrain split (climb/flat/descent), climbs, power metrics,
FTP estimate, coasting vs pedalling, cadence.

Usage:
  python cyc_analyze.py FILE [--ftp 250] [--weight 72] [--hr-max 190]
                             [--climb-grade 2.5] [--units metric|imperial] [--json out.json]

FILE can be .fit, .gpx, .tcx, .csv or a Strava streams .json.
Prints a Markdown report. Every number is computed from the file.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

MOVING_SPEED = 1.0  # m/s
CHUNK = 100.0       # metres per terrain chunk


def fmt_speed(ms, units):
    if ms is None:
        return "n/a"
    return f"{ms * 2.23694:.1f} mph" if units == "imperial" else f"{ms * 3.6:.1f} km/h"


# ----------------------------------------------------------------- power

def normalized_power(p1hz):
    if len(p1hz) < 30:
        return None
    roll = ec.rolling_mean([p if p is not None else 0.0 for p in p1hz], 30)[29:]
    return (sum(x ** 4 for x in roll) / len(roll)) ** 0.25


POWER_WINDOWS = [(5, "5 s"), (60, "1 min"), (300, "5 min"), (1200, "20 min"), (3600, "60 min")]
COGGAN = [(0.55, "Z1 Active recovery"), (0.75, "Z2 Endurance"), (0.90, "Z3 Tempo"),
          (1.05, "Z4 Threshold"), (1.20, "Z5 VO2max"), (1.50, "Z6 Anaerobic"), (None, "Z7 Neuromuscular")]


# ----------------------------------------------------------------- terrain

def terrain_chunks(act, sec, climb_grade):
    """Split the ride into fixed-distance chunks with grade and stats."""
    pts = [(r["dist"], r["alt"], r["t"]) for r in act.records
           if r["dist"] is not None and r["alt"] is not None]
    if len(pts) < 20 or pts[-1][0] - pts[0][0] < 1000:
        return []
    ds = [p[0] for p in pts]
    alts = [p[1] for p in pts]
    ts = [p[2] for p in pts]
    # altitude on a 10 m grid, smoothed over +/-100 m
    grid = [ds[0] + 10 * i for i in range(int((ds[-1] - ds[0]) // 10) + 1)]
    galt = [ec.interp(g, ds, alts) for g in grid]
    sm = ec.centered_mean(galt, 10)
    chunks = []
    step = int(CHUNK // 10)
    sec_t = [r["t"] for r in sec]
    for i in range(0, len(grid) - step, step):
        d0, d1 = grid[i], grid[i + step]
        t0, t1 = ec.interp(d0, ds, ts), ec.interp(d1, ds, ts)
        grade = (sm[i + step] - sm[i]) / (d1 - d0)
        kind = "climb" if grade >= climb_grade / 100 else ("descent" if grade <= -climb_grade / 100 else "flat")
        rows = sec[int(t0):int(t1) + 1]
        chunks.append({"d0": d0, "d1": d1, "t0": t0, "t1": t1, "grade": grade, "kind": kind,
                       "alt0": sm[i], "alt1": sm[i + step], "rows": rows})
    return chunks


def is_coasting(row, has_cad, has_pow):
    if row["paused"] or not row["speed"] or row["speed"] < MOVING_SPEED:
        return None  # not moving
    if has_cad and row["cad"] is not None:
        return row["cad"] < 5
    if has_pow and row["power"] is not None:
        return row["power"] < 5
    return None


def summarise_rows(rows, has_cad, has_pow):
    mv = [r for r in rows if not r["paused"] and r["speed"] and r["speed"] >= MOVING_SPEED]
    co = [is_coasting(r, has_cad, has_pow) for r in mv]
    co = [c for c in co if c is not None]
    out = {"moving_s": len(mv),
            "avg_power": ec.mean(r["power"] for r in mv) if has_pow else None,
            "avg_hr": ec.mean(r["hr"] for r in mv),
            "avg_cad": ec.mean(r["cad"] for r in mv if r["cad"] and r["cad"] >= 5) if has_cad else None,
            "coast_pct": (sum(co) / len(co) * 100) if co else None}
    if out["coast_pct"] is not None and out["coast_pct"] > 80:
        out["avg_cad"] = None  # almost no pedalling: an average would mislead
    return out


def find_climbs(chunks, climb_grade, min_len=500, min_gain=25):
    climbs, cur, gap = [], [], []
    for c in chunks:
        if c["kind"] == "climb":
            if gap and cur:
                cur += gap
            gap = []
            cur.append(c)
        elif cur and len(gap) < 2 and c["grade"] > -0.02:
            gap.append(c)  # tolerate a short easing
        else:
            if cur:
                climbs.append(cur)
            cur, gap = [], []
    if cur:
        climbs.append(cur)
    out = []
    for cl in climbs:
        length = cl[-1]["d1"] - cl[0]["d0"]
        gain = cl[-1]["alt1"] - cl[0]["alt0"]
        if length < min_len or gain < min_gain:
            continue
        out.append({"d0": cl[0]["d0"], "d1": cl[-1]["d1"], "t0": cl[0]["t0"], "t1": cl[-1]["t1"],
                    "length": length, "gain": gain, "avg_grade": gain / length,
                    "max_grade": max(c["grade"] for c in cl), "chunks": cl})
    return out


# ----------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--ftp", type=float)
    ap.add_argument("--weight", type=float, help="body weight in kg, for W/kg")
    ap.add_argument("--hr-max", type=float)
    ap.add_argument("--climb-grade", type=float, default=2.5, help="percent grade that counts as climbing")
    ap.add_argument("--units", choices=["metric", "imperial"], default="metric")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    U = a.units

    act = ec.load_activity(a.file)
    if act.sport not in ("cycling", "unknown", "training"):
        print(f"> Note: file says sport is '{act.sport}'. Analysing as a ride anyway.\n")
    sec = ec.resample_1hz(act)
    has_pow = act.has("power", 0.3)
    has_cad = act.has("cad", 0.3)
    mt = ec.moving_time(act, MOVING_SPEED)
    dist = act.distance
    gain, loss = ec.elevation_gain([r["alt"] for r in act.records])
    hrs = [r["hr"] for r in act.records if r["hr"]]
    res = {"file": act.source, "start_time": act.start_time, "distance_m": dist, "elapsed_s": act.duration,
           "moving_s": mt, "gain_m": gain, "loss_m": loss, "notes": list(act.notes)}

    print(f"# Ride analysis: {os.path.basename(a.file)}\n")
    if act.start_time:
        print(f"Date (UTC): {act.start_time:%Y-%m-%d %H:%M}  ")
    print(f"Data channels: {', '.join(ec.channels_summary(act)) or 'none'}\n")
    print("## Summary\n\n| Metric | Value |\n|---|---|")
    print(f"| Distance | {ec.fmt_dist(dist, U)} |")
    print(f"| Elapsed / moving time | {ec.fmt_duration(act.duration)} / {ec.fmt_duration(mt)} |")
    print(f"| Avg moving speed | {fmt_speed(dist / mt if mt else None, U)} |")
    if act.has("alt"):
        print(f"| Elevation gain / loss | {gain:.0f} m / {loss:.0f} m |")
    if hrs:
        print(f"| Avg / max HR | {ec.mean(hrs):.0f} / {max(hrs):.0f} bpm |")

    p1 = [r["power"] for r in sec] if has_pow else []
    if has_pow:
        ap_ = ec.mean(p for p in p1 if p is not None)
        np_ = normalized_power(p1)
        work = sum(p for p in p1 if p) / 1000
        res.update({"avg_power": ap_, "normalized_power": np_, "work_kj": work})
        print(f"| Avg power (incl. zeros) | {ap_:.0f} W |")
        if np_:
            print(f"| Normalized Power | {np_:.0f} W |")
            print(f"| Variability index (NP/avg) | {np_ / ap_:.2f} |")
        print(f"| Work | {work:.0f} kJ |")
        if a.ftp and np_:
            IF = np_ / a.ftp
            tss = (len(p1) * np_ * IF) / (a.ftp * 3600) * 100
            res.update({"intensity_factor": IF, "tss": tss})
            print(f"| Intensity factor / TSS (FTP {a.ftp:.0f} W) | {IF:.2f} / {tss:.0f} |")
        if a.weight:
            print(f"| Avg power per kg | {ap_ / a.weight:.2f} W/kg |")

    # ---- terrain
    chunks = terrain_chunks(act, sec, a.climb_grade)
    if chunks:
        print(f"\n## Terrain split (climb >= {a.climb_grade}%, descent <= -{a.climb_grade}%, "
              f"{CHUNK:.0f} m chunks)\n")
        print("| Terrain | Distance | Time | Share of time | Avg speed | Avg power | Avg HR | Cadence | Coasting |")
        print("|---|---|---|---|---|---|---|---|---|")
        tot_t = sum(c["t1"] - c["t0"] for c in chunks) or 1
        res["terrain"] = {}
        for kind in ("climb", "flat", "descent"):
            cs = [c for c in chunks if c["kind"] == kind]
            if not cs:
                continue
            d = sum(c["d1"] - c["d0"] for c in cs)
            t = sum(c["t1"] - c["t0"] for c in cs)
            rows = [r for c in cs for r in c["rows"]]
            s = summarise_rows(rows, has_cad, has_pow)
            res["terrain"][kind] = {"distance": d, "time": t, **s}
            print(f"| {kind} | {ec.fmt_dist(d, U)} | {ec.fmt_duration(t)} | {t / tot_t * 100:.0f}% | "
                  f"{fmt_speed(d / t if t else None, U)} | "
                  f"{(str(round(s['avg_power'])) + ' W') if s['avg_power'] is not None else '-'} | "
                  f"{(str(round(s['avg_hr']))) if s['avg_hr'] else '-'} | "
                  f"{(str(round(s['avg_cad'])) + ' rpm') if s['avg_cad'] else '-'} | "
                  f"{(str(round(s['coast_pct'])) + '%') if s['coast_pct'] is not None else '-'} |")

        climbs = find_climbs(chunks, a.climb_grade)
        res["climbs"] = []
        print("\n## Climbs\n")
        if not climbs:
            print("No climbs of at least 500 m and 25 m gain.")
        else:
            print("| # | Starts at | Length | Gain | Avg / max grade | Time | Speed | VAM | Avg power | "
                  "Power 1st/2nd half | Avg HR |")
            print("|---|---|---|---|---|---|---|---|---|---|---|")
            for k, cl in enumerate(climbs, 1):
                t = cl["t1"] - cl["t0"]
                rows = [r for c in cl["chunks"] for r in c["rows"]]
                s = summarise_rows(rows, has_cad, has_pow)
                vam = cl["gain"] / t * 3600 if t else None
                half = None
                if has_pow:
                    mid = (cl["t0"] + cl["t1"]) / 2
                    p_a = ec.mean(r["power"] for r in rows if r["t"] < mid)
                    p_b = ec.mean(r["power"] for r in rows if r["t"] >= mid)
                    if p_a and p_b:
                        half = (p_a, p_b)
                pw = "-"
                if s["avg_power"] is not None:
                    pw = f"{s['avg_power']:.0f} W"
                    if a.weight:
                        pw += f" ({s['avg_power'] / a.weight:.2f} W/kg)"
                cl_res = {k2: v for k2, v in cl.items() if k2 != "chunks"}
                cl_res.update({"time": t, "vam": vam, **s, "power_halves": half})
                res["climbs"].append(cl_res)
                print(f"| {k} | {ec.fmt_dist(cl['d0'], U)} | {ec.fmt_dist(cl['length'], U)} | {cl['gain']:.0f} m | "
                      f"{cl['avg_grade'] * 100:.1f}% / {cl['max_grade'] * 100:.1f}% | {ec.fmt_duration(t)} | "
                      f"{fmt_speed(cl['length'] / t if t else None, U)} | {vam:.0f} m/h | {pw} | "
                      f"{(f'{half[0]:.0f} / {half[1]:.0f} W') if half else '-'} | "
                      f"{(str(round(s['avg_hr']))) if s['avg_hr'] else '-'} |")
            print("\nPacing note: a second-half power more than ~10% below the first half usually means the climb "
                  "was started too hard. VAM = vertical metres per hour.")
    else:
        print("\nNo terrain split: the file lacks distance with altitude (indoor ride or missing data).")

    # ---- pedalling
    if has_cad or has_pow:
        mv = [r for r in sec if not r["paused"] and r["speed"] and r["speed"] >= MOVING_SPEED]
        if not mv and not act.has("speed"):
            mv = [r for r in sec if not r["paused"]]  # indoor without speed
        co = [is_coasting(r, has_cad, has_pow) if r["speed"] else
              ((r["cad"] or 0) < 5 if has_cad else (r["power"] or 0) < 5) for r in mv]
        co = [c for c in co if c is not None]
        if co:
            pct = sum(co) / len(co) * 100
            res["coasting_pct"] = pct
            print("\n## Pedalling vs coasting\n")
            print(f"Moving time pedalling: {ec.fmt_duration(len(co) - sum(co))} "
                  f"({100 - pct:.0f}%), coasting: {ec.fmt_duration(sum(co))} ({pct:.0f}%). "
                  f"Coasting = moving with {'cadence' if has_cad else 'power'} near zero.")
        if has_cad:
            ped = [r["cad"] for r in mv if r["cad"] and r["cad"] >= 5]
            bins = [(0, 60), (60, 70), (70, 80), (80, 90), (90, 100), (100, 999)]
            if ped:
                print(f"\nAverage pedalling cadence {ec.mean(ped):.0f} rpm.\n")
                print("| Cadence | Share of pedalling time |\n|---|---|")
                for lo, hi in bins:
                    n = sum(1 for c in ped if lo <= c < hi)
                    lab = f"<{hi}" if lo == 0 else (f">={lo}" if hi == 999 else f"{lo}-{hi - 1}")
                    print(f"| {lab} rpm | {n / len(ped) * 100:.0f}% |")
                res["avg_pedal_cadence"] = ec.mean(ped)

    # ---- power curve & FTP
    if has_pow:
        print("\n## Best power\n\n| Duration | Best avg power |" + (" W/kg |" if a.weight else "") +
              "\n|---|---|" + ("---|" if a.weight else ""))
        bests = {}
        for w, lab in POWER_WINDOWS:
            v, _ = ec.best_window_avg(p1, w)
            if v is not None:
                bests[lab] = v
                print(f"| {lab} | {v:.0f} W |" + (f" {v / a.weight:.2f} |" if a.weight else ""))
        res["best_power"] = bests
        if "20 min" in bests:
            est = 0.95 * bests["20 min"]
            res["ftp_estimate"] = est
            print(f"\n**FTP estimate: {est:.0f} W** (95% of best 20-min power, the common field-test rule). "
                  "It is only a fair estimate if those 20 minutes were a hard, steady effort; otherwise it "
                  "underestimates. A dedicated test or several hard rides give a better number.")
        if a.ftp:
            print(f"\n## Time in power zones (FTP {a.ftp:.0f} W, Coggan zones)\n")
            print("| Zone | Range | Time | Share |\n|---|---|---|---|")
            mvp = [r["power"] for r in sec if not r["paused"] and r["power"] is not None]
            lo = 0.0
            for frac, name in COGGAN:
                hi = frac * a.ftp if frac else None
                n = sum(1 for p in mvp if p >= lo and (hi is None or p < hi))
                rng = f"{lo:.0f}-{hi:.0f} W" if hi else f">={lo:.0f} W"
                print(f"| {name} | {rng} | {ec.fmt_duration(n)} | {n / max(1, len(mvp)) * 100:.0f}% |")
                lo = hi or lo
    else:
        print("\nNo power data: FTP estimate and power metrics are not available. "
              "Climb analysis uses speed, VAM and heart rate instead.")

    if res["notes"]:
        print("\n## Data notes\n")
        for n in res["notes"]:
            print(f"- {n}")
    if a.json:
        ec.write_json(res, a.json)
        print(f"\nJSON written to {a.json}")


if __name__ == "__main__":
    main()
