#!/usr/bin/env python3
"""Analyse a lap or split table: the route for screenshots, photos and typed splits.

When the athlete shares a screenshot of a lap table, a photo of a machine display
or splits as text, transcribe the values into a CSV, show it to the athlete to
confirm, then run this script. Leave a cell empty when it can't be read.

CSV columns (header names are matched loosely; only time is required):
  lap        label or number (optional)
  type       work / rest / warmup / cooldown (optional; otherwise detected)
  distance   metres, or with unit: "800", "0.8 km", "1 mi"
  time       lap time: "3:02", "1:02:03", "182"
  avg_hr     bpm (optional)
  avg_power  W (optional)
  elev_gain  m (optional)

Usage:
  python laps_analyze.py laps.csv --sport running|cycling [--weight 72] [--units imperial] [--json out.json]
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

ALIASES = {
    "lap": ["lap", "split", "#", "name", "segment", "rep", "interval"],
    "type": ["type", "kind", "phase", "step"],
    "distance": ["distance", "dist", "distance_m", "distance_km", "km", "meters", "metres"],
    "time": ["time", "lap_time", "duration", "split_time", "moving_time", "elapsed"],
    "avg_hr": ["avg_hr", "hr", "heart_rate", "avg_heart_rate", "bpm", "heartrate"],
    "avg_power": ["avg_power", "power", "watts", "avg_watts", "w"],
    "elev_gain": ["elev_gain", "elevation_gain", "gain", "ascent", "elev", "climb"],
}


def parse_distance(raw, header):
    if raw is None or not str(raw).strip():
        return None
    s = str(raw).strip().lower().replace(",", ".")
    mult = 1.0
    for unit, m in (("km", 1000.0), ("mi", 1609.344), ("m", 1.0)):
        if s.endswith(unit):
            s = s[: -len(unit)].strip()
            mult = m
            break
    else:
        if header in ("distance_km", "km"):
            mult = 1000.0
    try:
        v = float(s)
    except ValueError:
        return None
    if mult == 1.0 and header not in ("distance_m", "meters", "metres") and v < 50:
        mult = 1000.0  # bare small numbers are kilometres ("0.8", "5")
    return v * mult


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("Empty table.")
    cols = {c.strip().lower().replace(" ", "_"): c for c in rows[0] if c}
    m = {}
    for key, names in ALIASES.items():
        for n in names:
            if n in cols:
                m[key] = (cols[n], n)
                break
    if "time" not in m:
        raise SystemExit("The table needs a time column (e.g. 'time' with values like 3:02).")
    laps = []
    for i, r in enumerate(rows, 1):
        t = ec.parse_duration(r.get(m["time"][0]))
        if t is None or t <= 0:
            continue
        lap = {"lap": (r.get(m["lap"][0]) or str(i)).strip() if "lap" in m else str(i),
               "type": (r.get(m["type"][0]) or "").strip().lower() if "type" in m else "",
               "time": t,
               "distance": parse_distance(r.get(m["distance"][0]), m["distance"][1]) if "distance" in m else None}
        for k in ("avg_hr", "avg_power", "elev_gain"):
            lap[k] = ec._num(r.get(m[k][0])) if k in m else None
        laps.append(lap)
    return laps


def classify(laps):
    """Mark work/rest if not given, using a split of lap speeds when they alternate."""
    if any(l["type"] for l in laps):
        return "from table"
    sp = [l["distance"] / l["time"] if l["distance"] else None for l in laps]
    if len([s for s in sp if s]) < 4:
        return None
    vals = sorted(s for s in sp if s)
    best_thr, best_ratio = None, 1.0
    for i in range(1, len(vals)):
        lo, hi = vals[:i], vals[i:]
        ratio = ec.mean(hi) / ec.mean(lo)
        if ratio > best_ratio:
            best_ratio, best_thr = ratio, (vals[i - 1] + vals[i]) / 2
    if best_ratio < 1.2:
        return None
    for l, s in zip(laps, sp):
        name = l["lap"].lower()
        if name.startswith(("wu", "warm")):
            l["type"] = "warmup"
        elif name.startswith(("cd", "cool")):
            l["type"] = "cooldown"
        else:
            l["type"] = "work" if (s and s > best_thr) else "rest"
    return f"detected (fast laps {best_ratio:.2f}x the speed of slow laps)"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--sport", choices=["running", "cycling"], default="running")
    ap.add_argument("--weight", type=float)
    ap.add_argument("--units", choices=["metric", "imperial"], default="metric")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    U = a.units
    laps = load(a.file)
    run = a.sport == "running"
    total_t = sum(l["time"] for l in laps)
    total_d = sum(l["distance"] or 0 for l in laps)
    res = {"laps": laps, "total_time": total_t, "total_distance": total_d}

    print(f"# Lap table analysis ({a.sport})\n")
    print("Source: lap or split table (from a file, screenshot, photo or text). Values were transcribed and "
          "should be confirmed by the athlete.\n")
    print("| Total time | Total distance | Average |\n|---|---|---|")
    avg = (total_d / total_t) if total_d else None
    avg_s = (ec.fmt_pace(avg, U) if run else (f"{avg * 3.6:.1f} km/h" if avg else "n/a"))
    print(f"| {ec.fmt_duration(total_t)} | {ec.fmt_dist(total_d, U) if total_d else 'n/a'} | {avg_s} |")

    how = classify(laps)
    print("\n## Laps\n")
    hdr = "| Lap | Type | Distance | Time | " + ("Pace" if run else "Speed") + " | Avg HR |"
    if not run:
        hdr += " Power |" + (" W/kg |" if a.weight else "") + " VAM |"
    print(hdr)
    print("|" + "---|" * (hdr.count("|") - 1))
    for l in laps:
        sp = l["distance"] / l["time"] if l["distance"] else None
        rate = ec.fmt_pace(sp, U) if run else (f"{sp * 3.6:.1f} km/h" if sp else "-")
        line = (f"| {l['lap']} | {l['type'] or '-'} | {(str(round(l['distance'])) + ' m') if l['distance'] else '-'} | "
                f"{ec.fmt_duration(l['time'])} | {rate} | {round(l['avg_hr']) if l['avg_hr'] else '-'} |")
        if not run:
            p = l["avg_power"]
            line += f" {(str(round(p)) + ' W') if p else '-'} |"
            if a.weight:
                line += f" {(f'{p / a.weight:.2f}') if p else '-'} |"
            vam = l["elev_gain"] / l["time"] * 3600 if l["elev_gain"] else None
            line += f" {(str(round(vam)) + ' m/h') if vam else '-'} |"
        print(line)

    work = [l for l in laps if l["type"] == "work"]
    if work and len(work) >= 2:
        print(f"\n## Work laps ({how})\n")
        wt = [l["time"] / (l["distance"] / 1000) if l["distance"] else l["time"] for l in work]
        unit = "s/km" if all(l["distance"] for l in work) else "s"
        fade = (wt[-1] - wt[0]) / wt[0] * 100
        res["work"] = {"count": len(work), "cv_pct": ec.cv(wt) * 100, "fade_pct": fade}
        print(f"- {len(work)} work laps. Consistency: CV {ec.cv(wt) * 100:.1f}% of {'pace' if unit == 's/km' else 'time'}.")
        print(f"- Last vs first: {fade:+.1f}% ({'slower' if fade > 0 else 'faster'}).")
        if not run and all(l["avg_power"] for l in work):
            pw = [l["avg_power"] for l in work]
            print(f"- Power first {pw[0]:.0f} W, last {pw[-1]:.0f} W, CV {ec.cv(pw) * 100:.1f}%.")
        hrs = [l["avg_hr"] for l in work if l["avg_hr"]]
        if len(hrs) >= 2:
            print(f"- Avg HR first {hrs[0]:.0f}, last {hrs[-1]:.0f} bpm.")
    else:
        full = [l for l in laps if l["distance"] and l["type"] not in ("warmup", "cooldown", "rest")]
        if len(full) >= 3:
            ds = [l["distance"] for l in full]
            if max(ds) / min(ds) < 1.3:  # comparable splits
                paces = [l["time"] / (l["distance"] / 1000) for l in full]
                c = ec.cv(paces)
                half = len(full) // 2
                p1 = sum(l["time"] for l in full[:half]) / sum(l["distance"] for l in full[:half])
                p2 = sum(l["time"] for l in full[-half:]) / sum(l["distance"] for l in full[-half:])
                diff = (p2 - p1) / p1 * 100
                score = max(0, min(100, round(100 - c * 1000)))
                res["pacing"] = {"score": score, "cv_pct": c * 100, "half_diff_pct": diff}
                print("\n## Pacing\n")
                print(f"- Even-pacing score {score}/100 (100 minus 10 x split CV%; CV {c * 100:.1f}%). "
                      "Our own heuristic, not a standard.")
                kind = "negative split" if diff < -1 else ("slowed in the second half" if diff > 1 else "even")
                print(f"- Second half vs first half: {diff:+.1f}% ({kind}).")
    print("\nFrom a lap table, metrics that need second-by-second data (heart-rate drift, Normalized Power, "
          "climb detection, best efforts) are not available.")
    if a.json:
        ec.write_json(res, a.json)


if __name__ == "__main__":
    main()
