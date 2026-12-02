#!/usr/bin/env python3
"""Analyse one run: splits, intervals, pacing, HR drift, best efforts, threshold estimate.

Usage:
  python run_analyze.py FILE [--units metric|imperial] [--hr-max 190] [--zones 120,140,155,170]
                             [--mode auto|steady|intervals] [--json out.json]

FILE can be .fit, .gpx, .tcx, .csv or a Strava streams .json.
Prints a Markdown report. Every number comes from the file; nothing is guessed.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

MOVING_SPEED = 0.8  # m/s; below this a runner is treated as stopped


# ----------------------------------------------------------------- helpers

def otsu(values, bins=60):
    """Otsu threshold for a 1-D sample. Returns (threshold, separability 0..1)."""
    vals = [v for v in values if v is not None]
    if len(vals) < 10:
        return None, 0.0
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9:
        return None, 0.0
    hist = [0] * bins
    for v in vals:
        hist[min(bins - 1, int((v - lo) / (hi - lo) * bins))] += 1
    total = len(vals)
    centers = [lo + (i + 0.5) * (hi - lo) / bins for i in range(bins)]
    mu_t = sum(h * c for h, c in zip(hist, centers)) / total
    var_t = sum(h * (c - mu_t) ** 2 for h, c in zip(hist, centers)) / total
    best, best_t, w0, sum0 = -1, None, 0, 0.0
    for i in range(bins - 1):
        w0 += hist[i]
        sum0 += hist[i] * centers[i]
        w1 = total - w0
        if w0 == 0 or w1 == 0:
            continue
        m0, m1 = sum0 / w0, (mu_t * total - sum0) / w1
        between = (w0 / total) * (w1 / total) * (m0 - m1) ** 2
        if between > best:
            best, best_t = between, lo + (i + 1) * (hi - lo) / bins
    return best_t, (best / var_t if var_t else 0.0)


def minetti_cost(g):
    """Energy cost of running (J/kg/m) at grade g (fraction), Minetti et al. 2002."""
    g = max(-0.45, min(0.45, g))
    return 155.4 * g ** 5 - 30.4 * g ** 4 - 43.3 * g ** 3 + 46.3 * g ** 2 + 19.5 * g + 3.6


def cadence_spm(act):
    """Return (list of spm per record or None, note). Doubles per-leg cadence."""
    cads = [r["cad"] for r in act.records if r["cad"] and r["speed"] and r["speed"] > MOVING_SPEED]
    if len(cads) < 30:
        return None, None
    med = sorted(cads)[len(cads) // 2]
    factor, note = 1.0, None
    if med < 120:
        factor = 2.0
        note = "Cadence in the file was per leg; doubled to steps per minute."
    return [r["cad"] * factor if r["cad"] else None for r in act.records], note


def segments_from_mask(mask, min_len):
    """Turn a boolean per-second mask into [start, end) runs, absorbing runs < min_len."""
    segs = []
    if not mask:
        return segs
    cur, start = mask[0], 0
    for i, m in enumerate(mask[1:], 1):
        if m != cur:
            segs.append([start, i, cur])
            cur, start = m, i
    segs.append([start, len(mask), cur])
    changed = True
    while changed and len(segs) > 1:
        changed = False
        shortest = min(range(len(segs)), key=lambda k: segs[k][1] - segs[k][0])
        if segs[shortest][1] - segs[shortest][0] < min_len:
            segs[shortest][2] = not segs[shortest][2]
            merged = []
            for s in segs:
                if merged and merged[-1][2] == s[2]:
                    merged[-1][1] = s[1]
                else:
                    merged.append(s)
            segs = merged
            changed = True
    return segs


# ----------------------------------------------------------------- analysis

def splits(act, split_m):
    xs = [r["t"] for r in act.records]
    ds = [r["dist"] for r in act.records]
    if not ds or ds[-1] is None:
        return []
    out, k = [], 1
    total = ds[-1]
    prev_t, prev_d = 0.0, ds[0]
    while prev_d < total - 1:
        target = min(prev_d + split_m, total)
        # time at which cumulative distance reaches target
        t_at = ec.interp(target, ds, xs)
        st = ec.segment_stats(act, prev_t, t_at)
        st["index"] = k
        st["distance"] = target - prev_d
        st["avg_speed"] = st["distance"] / st["elapsed"] if st["elapsed"] > 0 else None
        out.append(st)
        prev_t, prev_d = t_at, target
        k += 1
    return out


def detect_intervals(act, sec, mode):
    """Return dict with reps list or None, plus method and reason."""
    if mode == "steady":
        return {"reps": [], "method": None, "reason": "steady mode requested"}
    # 1) laps, if they look structured
    if len(act.laps) >= 4:
        lap_stats = [ec.segment_stats(act, lp["start_t"], lp["end_t"]) for lp in act.laps]
        speeds = [s["avg_speed"] for s in lap_stats]
        thr, sep = otsu(speeds, bins=20) if all(speeds) else (None, 0)
        if thr:
            fast = [s for s in speeds if s > thr]
            slow = [s for s in speeds if s <= thr]
            if len(fast) >= 2 and slow and ec.mean(fast) / ec.mean(slow) >= 1.2:
                mask_segs = [(lp["start_t"], lp["end_t"], sp > thr) for lp, sp in zip(act.laps, speeds)]
                return {"reps": _reps_from(act, mask_segs), "method": "device laps",
                        "reason": "laps alternate between fast and slow"}
    # 2) speed stream
    v = [r["speed"] if (r["speed"] is not None and not r["paused"]) else 0.0 for r in sec]
    vs = ec.centered_mean(v, 7)
    moving = [x for x in vs if x is not None and x > MOVING_SPEED]
    thr, sep = otsu(moving)
    if thr is None:
        return {"reps": [], "method": None, "reason": "not enough moving data"}
    fast = [x for x in moving if x > thr]
    slow = [x for x in moving if x <= thr]
    contrast = (ec.mean(fast) / ec.mean(slow)) if (fast and slow) else 1.0
    mask = [(x or 0) > thr for x in vs]
    segs = segments_from_mask(mask, 20)
    work = [s for s in segs if s[2] and s[1] - s[0] >= 30]
    if mode != "intervals" and (contrast < 1.2 or len(work) < 2 or sep < 0.6):
        return {"reps": [], "method": None,
                "reason": f"no clear fast/slow pattern (speed contrast {contrast:.2f}, "
                          f"separability {sep:.2f}, {len(work)} fast blocks)"}
    tsegs = [(sec[s[0]]["t"], sec[min(s[1], len(sec) - 1)]["t"], s[2] and s[1] - s[0] >= 30) for s in segs]
    return {"reps": _reps_from(act, tsegs), "method": "speed stream",
            "reason": f"speed contrast {contrast:.2f}, separability {sep:.2f}"}


def _reps_from(act, tsegs):
    """tsegs: list of (start_t, end_t, is_work). Build reps with following recovery."""
    reps = []
    for i, (a, b, w) in enumerate(tsegs):
        if not w:
            continue
        st = ec.segment_stats(act, a, b)
        rec = None
        if i + 1 < len(tsegs) and not tsegs[i + 1][2] and any(x[2] for x in tsegs[i + 2:]):
            ra, rb, _ = tsegs[i + 1]
            rec = ec.segment_stats(act, ra, rb)
            hr_end_rep = _hr_at(act, b)
            hr_end_rec = _hr_at(act, rb)
            if hr_end_rep and hr_end_rec:
                rec["hr_drop"] = hr_end_rep - hr_end_rec
        st["recovery"] = rec
        reps.append(st)
    for k, r in enumerate(reps, 1):
        r["index"] = k
    return reps


def _hr_at(act, t, window=5):
    vals = [r["hr"] for r in act.records if abs(r["t"] - t) <= window and r["hr"]]
    return ec.mean(vals)


def pacing(split_list):
    full = [s for s in split_list if s["distance"] >= 500 and s.get("avg_speed")]
    if len(full) < 3:
        return None
    paces = [1000.0 / s["avg_speed"] for s in full]
    c = ec.cv(paces)
    score = max(0, min(100, round(100 - c * 1000)))
    half = len(full) // 2
    first = sum(s["elapsed"] for s in full[:half]) / sum(s["distance"] for s in full[:half])
    second = sum(s["elapsed"] for s in full[-half:]) / sum(s["distance"] for s in full[-half:])
    diff = (second - first) / first * 100
    slope, _, r2 = ec.linreg(list(range(len(paces))), paces)
    return {"cv_pct": c * 100, "score": score, "first_half_pace": first * 1000,
            "second_half_pace": second * 1000, "half_diff_pct": diff,
            "trend_s_per_split": slope, "trend_r2": r2,
            "split_type": "negative split" if diff < -1 else ("positive split (slowed)" if diff > 1 else "even")}


def grade_series(act):
    """Per-record grade (fraction) from altitude smoothed over ~ +/-15 samples."""
    alts = [r["alt"] for r in act.records]
    if sum(1 for a in alts if a is not None) < len(alts) * 0.5:
        return None
    sm = ec.centered_mean(alts, 15)
    ds = [r["dist"] for r in act.records]
    out = []
    n = len(sm)
    for i in range(n):
        a, b = max(0, i - 10), min(n - 1, i + 10)
        if ds[a] is None or ds[b] is None or sm[a] is None or sm[b] is None or ds[b] - ds[a] < 10:
            out.append(0.0)
        else:
            out.append((sm[b] - sm[a]) / (ds[b] - ds[a]))
    return out


def gap_speed(act, grades):
    """Grade-adjusted average moving speed using Minetti's cost curve."""
    if grades is None:
        return None
    c0 = minetti_cost(0)
    eq, tm = 0.0, 0.0
    for (a, b), g in zip(zip(act.records, act.records[1:]), grades[1:]):
        dt = b["t"] - a["t"]
        if dt <= 0 or dt > 10 or not b["speed"] or b["speed"] < MOVING_SPEED:
            continue
        eq += b["speed"] * dt * minetti_cost(g) / c0
        tm += dt
    return eq / tm if tm else None


def decoupling(act, sec, warmup_s=600, cooldown_s=120):
    """Aerobic decoupling (Pa:HR) over the steady part of the run."""
    if not act.has("hr", 0.5):
        return None, "no heart-rate data"
    start = warmup_s
    end = sec[-1]["t"] - cooldown_s
    if end - start < 20 * 60:
        return None, "needs at least 20 minutes after a 10-minute warm-up"
    mid = (start + end) / 2

    def ef(a, b):
        rows = [r for r in sec if a <= r["t"] < b and not r["paused"] and r["hr"] and
                r["speed"] and r["speed"] > MOVING_SPEED]
        if len(rows) < 60:
            return None, None, None
        sp = ec.mean(r["speed"] for r in rows)
        hr = ec.mean(r["hr"] for r in rows)
        return sp / hr, sp, hr

    ef1, sp1, hr1 = ef(start, mid)
    ef2, sp2, hr2 = ef(mid, end)
    if not ef1 or not ef2:
        return None, "not enough clean samples"
    return {"ef1": ef1, "ef2": ef2, "speed1": sp1, "speed2": sp2, "hr1": hr1, "hr2": hr2,
            "decoupling_pct": (ef1 - ef2) / ef1 * 100, "window": (start, end)}, None


BEST_DISTANCES = [(400, "400 m"), (1000, "1 km"), (1609.344, "1 mile"), (5000, "5 km"),
                  (10000, "10 km"), (21097.5, "half marathon"), (42195, "marathon")]
BEST_DURATIONS = [(180, "3 min"), (360, "6 min"), (720, "12 min"), (1200, "20 min"),
                  (1800, "30 min"), (3600, "60 min")]


def best_efforts(sec):
    ts = [r["t"] for r in sec]
    ds = [r["dist"] for r in sec]
    if not ds or ds[-1] is None:
        return {}, {}
    out_d = {}
    total = ds[-1] - ds[0]
    for dist, label in BEST_DISTANCES:
        if total < dist:
            continue
        best = None
        j = 0
        for i in range(len(ds)):
            while j < len(ds) and ds[j] - ds[i] < dist:
                j += 1
            if j >= len(ds):
                break
            # interpolate exact crossing time between j-1 and j
            d0, d1 = ds[j - 1] - ds[i], ds[j] - ds[i]
            frac = (dist - d0) / (d1 - d0) if d1 > d0 else 0
            t = (ts[j - 1] + frac * (ts[j] - ts[j - 1])) - ts[i]
            if best is None or t < best:
                best = t
        if best:
            out_d[label] = best
    out_t = {}
    for dur, label in BEST_DURATIONS:
        d, _ = ec.best_distance_in_time(sec, dur)
        if d:
            out_t[label] = {"distance": d, "speed": d / dur}
    return out_d, out_t


def hr_zones(act, bounds):
    """Time in zones; bounds are ascending bpm upper limits for Z1..Z(n)."""
    times = [0.0] * (len(bounds) + 1)
    for a, b in zip(act.records, act.records[1:]):
        dt = b["t"] - a["t"]
        if dt <= 0 or dt > 10 or b["hr"] is None:
            continue
        z = sum(1 for x in bounds if b["hr"] > x)
        times[z] += dt
    return times


def edwards_trimp(act, hr_max):
    total = 0.0
    for a, b in zip(act.records, act.records[1:]):
        dt = b["t"] - a["t"]
        if dt <= 0 or dt > 10 or b["hr"] is None:
            continue
        pct = b["hr"] / hr_max
        w = 5 if pct >= .9 else 4 if pct >= .8 else 3 if pct >= .7 else 2 if pct >= .6 else 1 if pct >= .5 else 0
        total += w * dt / 60
    return total


# ----------------------------------------------------------------- report

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--units", choices=["metric", "imperial"], default="metric")
    ap.add_argument("--hr-max", type=float)
    ap.add_argument("--zones", help="comma-separated bpm upper bounds, e.g. 120,140,155,170")
    ap.add_argument("--mode", choices=["auto", "steady", "intervals"], default="auto")
    ap.add_argument("--json")
    a = ap.parse_args(argv)

    act = ec.load_activity(a.file)
    if act.sport not in ("running", "unknown", "training", "hiking"):
        print(f"> Note: file says sport is '{act.sport}'. Analysing as a run anyway.\n")
    U = a.units
    split_m = 1609.344 if U == "imperial" else 1000.0
    sec = ec.resample_1hz(act)
    mt = ec.moving_time(act, MOVING_SPEED)
    dist = act.distance
    res = {"file": act.source, "start_time": act.start_time, "distance_m": dist,
           "elapsed_s": act.duration, "moving_s": mt, "notes": list(act.notes)}

    cads, cad_note = cadence_spm(act)
    if cad_note:
        res["notes"].append(cad_note)
    grades = grade_series(act)
    gain, loss = ec.elevation_gain([r["alt"] for r in act.records])
    gap = gap_speed(act, grades) if gain > 20 else None
    hrs = [r["hr"] for r in act.records if r["hr"]]

    print(f"# Run analysis: {os.path.basename(a.file)}\n")
    if act.start_time:
        print(f"Date (UTC): {act.start_time:%Y-%m-%d %H:%M}  ")
    print(f"Data channels: {', '.join(ec.channels_summary(act)) or 'none'}\n")
    print("## Summary\n")
    print("| Metric | Value |\n|---|---|")
    print(f"| Distance | {ec.fmt_dist(dist, U)} |")
    print(f"| Elapsed time | {ec.fmt_duration(act.duration)} |")
    print(f"| Moving time | {ec.fmt_duration(mt)} |")
    avg_sp = dist / mt if mt else None
    print(f"| Avg moving pace | {ec.fmt_pace(avg_sp, U)} |")
    if gap:
        print(f"| Grade-adjusted pace (Minetti model) | {ec.fmt_pace(gap, U)} |")
    if hrs:
        print(f"| Avg / max HR | {ec.mean(hrs):.0f} / {max(hrs):.0f} bpm |")
    if cads:
        cm = ec.mean(c for c, r in zip(cads, act.records) if c and r["speed"] and r["speed"] > MOVING_SPEED)
        print(f"| Avg cadence (moving) | {cm:.0f} spm |")
        res["avg_cadence_spm"] = cm
    if act.has("alt"):
        print(f"| Elevation gain / loss | {gain:.0f} m / {loss:.0f} m |")
    res.update({"avg_speed": avg_sp, "gap_speed": gap, "avg_hr": ec.mean(hrs),
                "max_hr": max(hrs) if hrs else None, "gain_m": gain, "loss_m": loss})

    sp = splits(act, split_m)
    res["splits"] = sp
    print(f"\n## Splits (per {'mile' if U == 'imperial' else 'km'})\n")
    print("| # | Dist | Time | Pace | Avg HR | Elev +/- |\n|---|---|---|---|---|---|")
    for s in sp:
        hr = f"{s['avg_hr']:.0f}" if s.get("avg_hr") else "-"
        el = f"{s.get('alt_change', 0):+.0f} m" if s.get("alt_change") is not None else "-"
        print(f"| {s['index']} | {ec.fmt_dist(s['distance'], U)} | {ec.fmt_duration(s['elapsed'])} | "
              f"{ec.fmt_pace(s['avg_speed'], U)} | {hr} | {el} |")

    iv = detect_intervals(act, sec, a.mode)
    res["intervals"] = iv
    reps = iv["reps"]
    print("\n## Workout structure\n")
    if reps:
        print(f"Detected **{len(reps)} work intervals** from {iv['method']} ({iv['reason']}). "
              "Boundaries from the speed stream are accurate to roughly +/-10 s.\n")
        print("| Rep | Time | Dist | Pace | Avg HR | Max HR | Recovery | Rec pace | HR drop in rec |")
        print("|---|---|---|---|---|---|---|---|---|")
        for r in reps:
            rc = r["recovery"]
            print(f"| {r['index']} | {ec.fmt_duration(r['elapsed'])} | {r['distance']:.0f} m | "
                  f"{ec.fmt_pace(r['avg_speed'], U)} | {r['avg_hr'] or 0:.0f} | {r['max_hr'] or 0:.0f} | "
                  f"{ec.fmt_duration(rc['elapsed']) if rc else '-'} | "
                  f"{ec.fmt_pace(rc['avg_speed'], U) if rc else '-'} | "
                  f"{(str(round(rc['hr_drop'])) + ' bpm') if rc and rc.get('hr_drop') else '-'} |")
        rp = [1000 / r["avg_speed"] for r in reps if r["avg_speed"]]
        if len(rp) >= 2:
            fade = (rp[-1] - rp[0]) / rp[0] * 100
            c = ec.cv(rp) * 100
            res["interval_consistency"] = {"cv_pct": c, "fade_pct": fade}
            print(f"\nRep pace consistency: CV {c:.1f}% (lower is more even). "
                  f"Last rep vs first: {fade:+.1f}% pace "
                  f"({'slower' if fade > 0 else 'faster'}).")
            hr_rep = [r["avg_hr"] for r in reps if r["avg_hr"]]
            if len(hr_rep) >= 2:
                print(f"Avg HR first rep {hr_rep[0]:.0f} bpm, last rep {hr_rep[-1]:.0f} bpm.")
    else:
        print(f"Treated as a continuous run: {iv['reason']}.")

    if not reps:
        pc = pacing(sp)
        res["pacing"] = pc
        if pc:
            print("\n## Pacing\n")
            print(f"- Even-pacing score: **{pc['score']}/100** (100 minus 10 x split-pace CV%; "
                  f"CV here {pc['cv_pct']:.1f}%). This is an EPICALLY heuristic, not a standard.")
            print(f"- First half {ec.fmt_duration(pc['first_half_pace'])}/km, second half "
                  f"{ec.fmt_duration(pc['second_half_pace'])}/km: {pc['split_type']} "
                  f"({pc['half_diff_pct']:+.1f}%).")
            if pc["trend_r2"] is not None and pc["trend_r2"] > 0.5:
                print(f"- Steady drift of {pc['trend_s_per_split']:+.1f} s per split (r2 {pc['trend_r2']:.2f}).")

        dc, why = decoupling(act, sec)
        res["decoupling"] = dc
        print("\n## Heart-rate drift (aerobic decoupling)\n")
        if dc:
            w0, w1 = dc["window"]
            print(f"Window {ec.fmt_duration(w0)} to {ec.fmt_duration(w1)}, split into two halves.\n")
            print("| Half | Pace | Avg HR | Efficiency (m/min per bpm) |\n|---|---|---|---|")
            print(f"| 1st | {ec.fmt_pace(dc['speed1'], U)} | {dc['hr1']:.0f} | {dc['ef1'] * 60:.2f} |")
            print(f"| 2nd | {ec.fmt_pace(dc['speed2'], U)} | {dc['hr2']:.0f} | {dc['ef2'] * 60:.2f} |")
            print(f"\nDecoupling: **{dc['decoupling_pct']:.1f}%**. A common rule of thumb treats under 5% "
                  "as well-coupled for that effort; heat, hills, fuelling and sleep all move this number, "
                  "so compare like-for-like runs over time.")
        else:
            print(f"Not computed: {why}.")

    bd, bt = best_efforts(sec)
    res["best_distance_times"], res["best_duration_efforts"] = bd, bt
    if bd or bt:
        print("\n## Best efforts inside this run\n")
        if bd:
            print("| Distance | Best time | Pace |\n|---|---|---|")
            for _, label in BEST_DISTANCES:
                if label in bd:
                    d = next(x for x, l in BEST_DISTANCES if l == label)
                    print(f"| {label} | {ec.fmt_duration(bd[label])} | {ec.fmt_pace(d / bd[label], U)} |")
        if bt:
            print("\n| Duration | Distance | Pace |\n|---|---|---|")
            for _, label in BEST_DURATIONS:
                if label in bt:
                    print(f"| {label} | {bt[label]['distance']:.0f} m | {ec.fmt_pace(bt[label]['speed'], U)} |")
        hard = ("3 min" in bt and "12 min" in bt and
                bt["3 min"]["speed"] > 1.05 * bt["12 min"]["speed"])
        if "3 min" in bt and "12 min" in bt and not hard:
            print("\nThreshold estimate skipped: the best 3-min pace is not clearly faster than the "
                  "best 12-min pace, so this run has no hard efforts to model.")
        if hard:
            d3, d12 = bt["3 min"]["distance"], bt["12 min"]["distance"]
            cs = (d12 - d3) / (720 - 180)
            dprime = d3 - cs * 180
            res["critical_speed_estimate"] = {"cs": cs, "d_prime": dprime}
            print(f"\n**Threshold estimate (critical speed, 3 and 12 min model): {ec.fmt_pace(cs, U)}** "
                  f"(D' {dprime:.0f} m). Only meaningful if both windows were near all-out efforts; "
                  "from a normal training run it will underestimate. Use run_trend.py across several "
                  "hard sessions or races for a better estimate.")

    if a.zones or a.hr_max:
        if a.zones:
            bounds = [float(x) for x in a.zones.split(",")]
        else:
            bounds = [a.hr_max * p for p in (0.6, 0.7, 0.8, 0.9)]
        zt = hr_zones(act, bounds)
        res["hr_zone_seconds"] = zt
        print("\n## Time in heart-rate zones\n")
        print("| Zone | Range (bpm) | Time | Share |\n|---|---|---|---|")
        tot = sum(zt) or 1
        edges = [0] + bounds + [None]
        for i, t in enumerate(zt):
            rng = f"{edges[i]:.0f}-{edges[i + 1]:.0f}" if edges[i + 1] else f">{edges[i]:.0f}"
            print(f"| Z{i + 1} | {rng} | {ec.fmt_duration(t)} | {t / tot * 100:.0f}% |")
        if a.hr_max:
            tr = edwards_trimp(act, a.hr_max)
            res["edwards_trimp"] = tr
            print(f"\nTraining load (Edwards TRIMP, HRmax {a.hr_max:.0f}): **{tr:.0f}**")

    if res["notes"]:
        print("\n## Data notes\n")
        for n in res["notes"]:
            print(f"- {n}")
    if a.json:
        ec.write_json(res, a.json)
        print(f"\nJSON written to {a.json}")


if __name__ == "__main__":
    main()
