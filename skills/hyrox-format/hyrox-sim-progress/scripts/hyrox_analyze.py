#!/usr/bin/env python3
"""Analyse a Hyrox-format race or simulation: 8 x (1 km run + station), plus Roxzone.

Two kinds of input:
  1. A watch file with laps (FIT/TCX, or Strava streams JSON that includes laps),
     where the athlete pressed lap at each change.
  2. A splits CSV (e.g. typed from a results page): columns segment,time.

Usage:
  python hyrox_analyze.py FILE [--layout auto|16|24|31|32] [--labels run,ski,run,push,...]
                               [--skip-first N] [--skip-last N] [--targets targets.csv]
                               [--json out.json]

Lap layouts understood by --layout auto:
  16 laps: run, station, run, station, ...          (Roxzone time is inside the laps)
  24 laps: run, roxzone, station, ...               (one transition lap per station)
  31/32 laps: run, rox-in, station, rox-out, ...    (32 = with a final rox-out lap)
Anything else: pass --labels with one token per lap. Tokens:
  run, rox, ski, push, pull, bbj, row, farmers, lunges, wallballs, skip
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

STATIONS = ["SkiErg", "Sled Push", "Sled Pull", "Burpee Broad Jumps", "Row", "Farmers Carry",
            "Sandbag Lunges", "Wall Balls"]
# standard work per station (distances are the same across divisions; loads differ)
STATION_WORK = {"SkiErg": (1000, "m"), "Sled Push": (50, "m"), "Sled Pull": (50, "m"),
                "Burpee Broad Jumps": (80, "m"), "Row": (1000, "m"), "Farmers Carry": (200, "m"),
                "Sandbag Lunges": (100, "m"), "Wall Balls": (100, "reps")}
TOKENS = {"ski": "SkiErg", "skierg": "SkiErg", "push": "Sled Push", "pull": "Sled Pull",
          "bbj": "Burpee Broad Jumps", "burpees": "Burpee Broad Jumps", "row": "Row",
          "farmers": "Farmers Carry", "carry": "Farmers Carry", "lunges": "Sandbag Lunges",
          "wallballs": "Wall Balls", "wb": "Wall Balls", "run": "run", "rox": "rox", "skip": "skip"}
NAME_ALIASES = [
    ("SkiErg", ["skierg", "ski erg", "ski", "ski-erg"]),
    ("Sled Push", ["sled push", "push", "sledpush"]),
    ("Sled Pull", ["sled pull", "pull", "sledpull"]),
    ("Burpee Broad Jumps", ["burpee broad jump", "burpee broad jumps", "bbj", "burpees", "burpee"]),
    ("Row", ["row", "rowing", "rower"]),
    ("Farmers Carry", ["farmers carry", "farmer's carry", "farmers", "farmer carry", "carry"]),
    ("Sandbag Lunges", ["sandbag lunges", "lunges", "sandbag lunge", "lunge"]),
    ("Wall Balls", ["wall balls", "wallballs", "wall ball", "wallball"]),
]


# ----------------------------------------------------------------- input: laps

def layout_tokens(n):
    seq = []
    if n == 16:
        for i in range(8):
            seq += ["run", STATIONS[i]]
    elif n == 24:
        for i in range(8):
            seq += ["run", "rox", STATIONS[i]]
    elif n in (31, 32):
        for i in range(8):
            seq += ["run", "rox", STATIONS[i], "rox"]
        if n == 31:
            seq = seq[:-1]
    else:
        return None
    return seq


def parse_labels(s):
    out = []
    for tok in s.split(","):
        t = tok.strip().lower().replace(" ", "").replace("_", "")
        if t not in TOKENS:
            raise SystemExit(f"Unknown lap label '{tok}'. Use: {', '.join(sorted(set(TOKENS)))}")
        out.append(TOKENS[t])
    return out


def from_activity(path, layout, labels, skip_first, skip_last):
    act = ec.load_activity(path)
    laps = act.laps[skip_first:len(act.laps) - skip_last if skip_last else None]
    if not laps:
        raise SystemExit("No laps in this file. Hyrox analysis needs laps (press lap at every change) "
                         "or a splits CSV. If only streams exist, list them and agree boundaries with the athlete.")
    if labels:
        seq = parse_labels(labels)
    else:
        n = len(laps) if layout == "auto" else int(layout)
        seq = layout_tokens(n)
    if seq is None or len(seq) != len(laps):
        lines = [f"Found {len(laps)} laps; cannot map them automatically "
                 f"(expected 16, 24, 31 or 32). Lap list:"]
        for i, lp in enumerate(laps, 1 + skip_first):
            st = ec.segment_stats(act, lp["start_t"], lp["end_t"])
            lines.append(f"  lap {i}: {ec.fmt_duration(lp['end_t'] - lp['start_t'])}, "
                         f"{(st.get('distance') or 0):.0f} m, avg HR {st.get('avg_hr') or 0:.0f}")
        lines.append("Re-run with --labels (one token per lap) and/or --skip-first/--skip-last.")
        raise SystemExit("\n".join(lines))
    segs, run_i, last_station = [], 0, None
    for tok, lp in zip(seq, laps):
        if tok == "skip":
            continue
        st = ec.segment_stats(act, lp["start_t"], lp["end_t"])
        dur = lp.get("timer") or (lp["end_t"] - lp["start_t"])
        if tok == "run":
            run_i += 1
            name, kind = f"Run {run_i}", "run"
        elif tok == "rox":
            name, kind = "Roxzone", "rox"
        else:
            name, kind = tok, "station"
            last_station = tok
        segs.append({"name": name, "kind": kind, "time": dur, "avg_hr": st.get("avg_hr"),
                     "max_hr": st.get("max_hr"), "measured_distance": st.get("distance")})
    rox_mode = "separate" if any(s["kind"] == "rox" for s in segs) else "inside laps"
    return segs, rox_mode, act


# ----------------------------------------------------------------- input: splits CSV

def canonical_name(raw):
    s = raw.strip().lower().replace("_", " ").replace("-", " ")
    s = " ".join(s.split())
    if "rox" in s or "transition" in s:
        return "Roxzone", "rox"
    if s.startswith("total") or s in ("finish", "overall", "final time"):
        return "Total", "total"
    if "run" in s:
        digits = "".join(ch for ch in s if ch.isdigit())
        num = digits[-1] if digits else None
        return (f"Run {num}" if num else "Run"), "run"
    for name, aliases in NAME_ALIASES:
        if any(s == a or s.startswith(a) for a in aliases):
            return name, "station"
    return raw.strip(), "unknown"


def from_splits(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise SystemExit("Empty splits file.")
    header = [h.strip().lower() for h in rows[0]]
    has_header = any(h in ("segment", "name", "station", "split", "time", "duration") for h in header)
    body = rows[1:] if has_header else rows
    ni, ti = 0, 1
    if has_header:
        for i, h in enumerate(header):
            if h in ("segment", "name", "station", "part"):
                ni = i
            if h in ("time", "duration", "split time", "split"):
                ti = i
    segs, total, run_i, unknown = [], None, 0, []
    for r in body:
        if len(r) <= max(ni, ti) or not r[ni].strip():
            continue
        name, kind = canonical_name(r[ni])
        t = ec.parse_duration(r[ti])
        if t is None:
            continue
        if kind == "total":
            total = t
            continue
        if kind == "unknown":
            unknown.append(r[ni])
            continue
        if kind == "run" and name == "Run":
            run_i += 1
            name = f"Run {run_i}"
        segs.append({"name": name, "kind": kind, "time": t, "avg_hr": None, "max_hr": None,
                     "measured_distance": None})
    if unknown:
        print(f"> Ignored unrecognised rows: {', '.join(unknown)}\n")
    rox = [s for s in segs if s["kind"] == "rox"]
    if len(rox) > 1:  # many roxzone rows -> one total row
        segs = [s for s in segs if s["kind"] != "rox"] + [{"name": "Roxzone", "kind": "rox",
                                                            "time": sum(s["time"] for s in rox),
                                                            "avg_hr": None, "max_hr": None,
                                                            "measured_distance": None}]
    rox_mode = "separate" if rox else ("inside runs" if total is None else "derived")
    if total is not None and not rox:
        gap = total - sum(s["time"] for s in segs)
        if gap > 0:
            segs.append({"name": "Roxzone", "kind": "rox", "time": gap, "avg_hr": None,
                         "max_hr": None, "measured_distance": None, "derived": True})
    return segs, rox_mode


# ----------------------------------------------------------------- analysis

def analyse(path, layout="auto", labels=None, skip_first=0, skip_last=0):
    ext = os.path.splitext(path)[1].lower()
    act = None
    if ext == ".csv" and _looks_like_splits(path):
        segs, rox_mode = from_splits(path)
        source = "splits"
    else:
        segs, rox_mode, act = from_activity(path, layout, labels, skip_first, skip_last)
        source = "laps"
    runs = [s for s in segs if s["kind"] == "run"]
    stations = [s for s in segs if s["kind"] == "station"]
    rox = [s for s in segs if s["kind"] == "rox"]
    total = sum(s["time"] for s in segs)
    res = {"file": os.path.basename(path), "source": source, "roxzone": rox_mode,
           "date": act.start_time if act else None, "segments": segs, "total": total,
           "run_total": sum(s["time"] for s in runs), "station_total": sum(s["time"] for s in stations),
           "rox_total": sum(s["time"] for s in rox)}
    warn = []
    if len(runs) != 8:
        warn.append(f"Expected 8 runs, found {len(runs)}.")
    missing = [st for st in STATIONS if st not in [s["name"] for s in stations]]
    if missing:
        warn.append(f"Missing stations: {', '.join(missing)}.")
    res["warnings"] = warn
    rt = [s["time"] for s in runs]
    if len(rt) >= 3:
        slope, _, r2 = ec.linreg(list(range(1, len(rt) + 1)), rt)
        res["run_fade"] = {
            "first": rt[0], "last": rt[-1], "fastest": min(rt), "slowest": max(rt),
            "last_vs_first_pct": (rt[-1] - rt[0]) / rt[0] * 100,
            "slope_s_per_run": slope, "r2": r2, "cv_pct": ec.cv(rt) * 100,
            "first_half_avg": ec.mean(rt[:len(rt) // 2]), "second_half_avg": ec.mean(rt[len(rt) // 2:]),
        }
        # run after each station vs what the athlete's own fade trend predicts for that run
        order = [s for s in segs if s["kind"] in ("run", "station")]
        run_idx = {s["name"]: k for k, s in enumerate(runs, 1)}
        after = []
        for i, s in enumerate(order):
            if s["kind"] == "station":
                nxt = next((x for x in order[i + 1:] if x["kind"] == "run"), None)
                if nxt and slope is not None:
                    k = run_idx[nxt["name"]]
                    pred = ec.mean(rt) + slope * (k - (len(rt) + 1) / 2)
                    after.append({"station": s["name"], "next_run": nxt["name"],
                                  "delta_vs_trend": nxt["time"] - pred})
        res["run_after_station"] = after
    return res


def _looks_like_splits(path):
    with open(path, encoding="utf-8-sig") as f:
        head = f.read(2000).lower()
    return any(k in head for k in ("skierg", "ski erg", "wall ball", "sled", "segment", "roxzone"))


# ----------------------------------------------------------------- report

def report(res, targets=None):
    print(f"# Hyrox-format race analysis: {res['file']}\n")
    if res.get("date"):
        print(f"Date (UTC): {res['date']:%Y-%m-%d %H:%M}  ")
    print(f"Source: {'watch laps' if res['source'] == 'laps' else 'splits table'}; "
          f"Roxzone: {res['roxzone']}.\n")
    for w in res["warnings"]:
        print(f"> Warning: {w}")
    T = res["total"]
    print("## Summary\n\n| Part | Time | Share |\n|---|---|---|")
    print(f"| **Total** | **{ec.fmt_duration(T)}** | 100% |")
    print(f"| Running (8 x 1 km) | {ec.fmt_duration(res['run_total'])} | {res['run_total'] / T * 100:.0f}% |")
    print(f"| Stations | {ec.fmt_duration(res['station_total'])} | {res['station_total'] / T * 100:.0f}% |")
    if res["rox_total"]:
        derived = any(s.get("derived") for s in res["segments"])
        print(f"| Roxzone{' (total minus parts)' if derived else ''} | {ec.fmt_duration(res['rox_total'])} | "
              f"{res['rox_total'] / T * 100:.0f}% |")
    elif res["roxzone"] in ("inside laps", "inside runs"):
        print("| Roxzone | included in the run laps | - |")

    has_hr = any(s.get("avg_hr") for s in res["segments"])
    tgt = targets or {}
    print("\n## Segments\n")
    hdr = "| Segment | Time | Pace / rate |" + (" Avg HR | Max HR |" if has_hr else "") + \
          (" Target | Gap |" if tgt else "")
    print(hdr)
    print("|" + "---|" * (hdr.count("|") - 1))
    for s in res["segments"]:
        if s["kind"] == "run":
            rate = f"{ec.fmt_duration(s['time'])} /km (nominal 1 km)"
        elif s["kind"] == "station":
            work, unit = STATION_WORK.get(s["name"], (None, None))
            if s["name"] in ("SkiErg", "Row"):
                rate = f"{ec.fmt_duration(s['time'] / 2)} /500 m"
            elif unit == "reps":
                rate = f"{s['time'] / work:.1f} s/rep"
            elif work:
                rate = f"{s['time'] / work * 10:.1f} s per 10 m"
            else:
                rate = "-"
        else:
            rate = "-"
        line = f"| {s['name']} | {ec.fmt_duration(s['time'])} | {rate} |"
        if has_hr:
            line += f" {s['avg_hr'] or 0:.0f} | {s['max_hr'] or 0:.0f} |"
        if tgt:
            t = tgt.get(s["name"])
            line += (f" {ec.fmt_duration(t)} | {s['time'] - t:+.0f} s |" if t else " - | - |")
        print(line)

    rf = res.get("run_fade")
    if rf:
        print("\n## Run fade\n")
        print(f"- Run 1 {ec.fmt_duration(rf['first'])}, Run 8 {ec.fmt_duration(rf['last'])}: "
              f"{rf['last_vs_first_pct']:+.1f}%.")
        print(f"- Fastest {ec.fmt_duration(rf['fastest'])}, slowest {ec.fmt_duration(rf['slowest'])}, "
              f"spread CV {rf['cv_pct']:.1f}%.")
        print(f"- Trend {rf['slope_s_per_run']:+.1f} s per run (r2 {rf['r2']:.2f}); first four average "
              f"{ec.fmt_duration(rf['first_half_avg'])}, last four {ec.fmt_duration(rf['second_half_avg'])}.")
        if res["roxzone"] in ("inside laps", "inside runs"):
            print("- Run laps include Roxzone walking, so they read slower than pure 1 km running.")
        if res.get("run_after_station"):
            print("\nRun after each station, compared with what your own fade trend predicts for that run "
                  "(positive = slower than the trend, so that station may be costing you on the next run):\n")
            print("| Station | Next run | vs trend |\n|---|---|---|")
            for x in res["run_after_station"]:
                print(f"| {x['station']} | {x['next_run']} | {x['delta_vs_trend']:+.0f} s |")

    st = sorted([s for s in res["segments"] if s["kind"] == "station"], key=lambda s: -s["time"])
    if st:
        print("\n## Where the station time went\n")
        for s in st:
            print(f"- {s['name']}: {ec.fmt_duration(s['time'])} ({s['time'] / res['station_total'] * 100:.0f}% "
                  "of station time)")
    if tgt:
        gaps = [(s["name"], s["time"] - tgt[s["name"]]) for s in res["segments"] if s["name"] in tgt]
        gaps.sort(key=lambda g: -g[1])
        print("\n## Biggest gaps to your targets\n")
        for n, g in gaps[:5]:
            print(f"- {n}: {g:+.0f} s")
    print("\nStandard work per station: SkiErg 1000 m, sled push 50 m, sled pull 50 m, burpee broad jumps "
          "80 m, row 1000 m, farmers carry 200 m, sandbag lunges 100 m, wall balls 100 reps. Loads depend on "
          "division. Check your event's rules.")


def load_targets(path):
    segs, _ = from_splits(path)
    return {s["name"]: s["time"] for s in segs}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--layout", default="auto", choices=["auto", "16", "24", "31", "32"])
    ap.add_argument("--labels")
    ap.add_argument("--skip-first", type=int, default=0)
    ap.add_argument("--skip-last", type=int, default=0)
    ap.add_argument("--targets", help="CSV segment,time with the athlete's own target splits")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    res = analyse(a.file, a.layout, a.labels, a.skip_first, a.skip_last)
    report(res, load_targets(a.targets) if a.targets else None)
    if a.json:
        ec.write_json(res, a.json)
        print(f"\nJSON written to {a.json}")


if __name__ == "__main__":
    main()
