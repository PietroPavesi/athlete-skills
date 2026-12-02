#!/usr/bin/env python3
"""Small training calculators. Every formula is a published, public method; the
source is named in the output. Results are estimates for training, not tests.

Usage:
  python athlete_calc.py pace --pace 4:30/km              # convert pace / speed
  python athlete_calc.py pace --speed "30 km/h"
  python athlete_calc.py pace --time 42:30 --distance 10k  # pace for a result
  python athlete_calc.py predict --result 10k=42:30 [--result 5k=20:10] [--exponent 1.06]
  python athlete_calc.py cs --result 1600=5:40 --result 5k=19:50 [--result 3200=12:10]
  python athlete_calc.py vdot --result 10k=42:30
  python athlete_calc.py hrzones --hr-max 190 [--hr-rest 50]
  python athlete_calc.py rtss --duration 1:00:00 --pace 5:00/km --threshold-pace 4:20/km
  python athlete_calc.py ftp --test 20min=270 [--weight 72]   # also 8min=300, ramp=330
  python athlete_calc.py powerzones --ftp 250 [--weight 72]
  python athlete_calc.py tss --duration 1:30:00 --np 220 --ftp 250
  python athlete_calc.py sweat --pre-kg 72.4 --post-kg 71.3 --duration 1:15:00 --drink-l 0.5 [--urine-l 0]

Distances: 5k, 10k, half, marathon, mile, 400, 1600, "1.5 km", "3 mi" (bare numbers
under 50 are km, larger are metres). Times: m:ss or h:mm:ss. Add --json out.json to
any command to save the numbers.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

NAMED = {"marathon": 42195.0, "half": 21097.5, "half marathon": 21097.5, "hm": 21097.5,
         "mile": 1609.344, "5k": 5000.0, "10k": 10000.0, "15k": 15000.0, "10 mile": 16093.44,
         "3k": 3000.0, "1500": 1500.0}
STANDARD = [(1500, "1500 m"), (1609.344, "1 mile"), (3000, "3 km"), (5000, "5 km"), (10000, "10 km"),
            (15000, "15 km"), (21097.5, "Half marathon"), (42195, "Marathon")]


def parse_dist(s):
    s = str(s).strip().lower()
    if s in NAMED:
        return NAMED[s]
    t = s.replace(" ", "")
    for unit, m in (("km", 1000.0), ("k", 1000.0), ("mi", 1609.344), ("m", 1.0)):
        if t.endswith(unit):
            try:
                return float(t[: -len(unit)]) * m
            except ValueError:
                break
    try:
        v = float(t)
    except ValueError:
        raise SystemExit(f"Can't read distance '{s}'. Use e.g. 5k, 10k, half, 1600, '3 mi'.")
    return v * 1000 if v < 50 else v


def parse_pace(s):
    """'4:30/km', '7:15/mi', '1:45/100m', '2:00/500m' -> seconds per metre."""
    s = str(s).strip().lower().replace(" ", "")
    if "/" not in s:
        s += "/km"
    t, unit = s.split("/", 1)
    sec = ec.parse_duration(t)
    per = {"km": 1000.0, "mi": 1609.344, "mile": 1609.344}.get(unit)
    if per is None:
        per = parse_dist(unit)
    if not sec or not per:
        raise SystemExit(f"Can't read pace '{s}'. Use e.g. 4:30/km or 7:15/mi.")
    return sec / per


def parse_speed(s):
    s = str(s).strip().lower().replace(" ", "")
    for unit, k in (("km/h", 1 / 3.6), ("kph", 1 / 3.6), ("mph", 0.44704), ("m/s", 1.0)):
        if s.endswith(unit):
            return float(s[: -len(unit)]) * k
    return float(s) / 3.6


def parse_result(s):
    if "=" not in s:
        raise SystemExit(f"Results look like 10k=42:30, got '{s}'.")
    d, t = s.split("=", 1)
    dist, sec = parse_dist(d), ec.parse_duration(t)
    if not sec:
        raise SystemExit(f"Can't read time in '{s}'.")
    return dist, sec


def fp(sec_per_m, per=1000.0):
    return ec.fmt_duration(sec_per_m * per)


def label(d):
    for v, n in STANDARD:
        if abs(v - d) < 1:
            return n
    return f"{d / 1000:g} km" if d >= 1000 else f"{d:g} m"


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")


# ------------------------------------------------------------------ running

def cmd_pace(a, res):
    if a.time and a.distance:
        spm = ec.parse_duration(a.time) / parse_dist(a.distance)
    elif a.pace:
        spm = parse_pace(a.pace)
    elif a.speed:
        spm = 1 / parse_speed(a.speed)
    else:
        raise SystemExit("Give --pace, --speed, or --time with --distance.")
    v = 1 / spm
    res.update({"speed_ms": v, "pace_s_per_km": spm * 1000, "pace_s_per_mi": spm * 1609.344})
    print("## Pace and speed\n")
    table(["Measure", "Value"], [
        ["Pace per km", fp(spm)], ["Pace per mile", fp(spm, 1609.344)], ["Per 400 m", fp(spm, 400)],
        ["Per 500 m (rowing, SkiErg)", fp(spm, 500)], ["Per 100 m", fp(spm, 100)],
        ["Speed", f"{v * 3.6:.2f} km/h = {v / 0.44704:.2f} mph = {v:.2f} m/s"]])
    print("\n## Finish times at this pace\n")
    rows = [[n, ec.fmt_duration(d * spm)] for d, n in STANDARD]
    res["finish_times_s"] = {n: d * spm for d, n in STANDARD}
    table(["Distance", "Time"], rows)


def cmd_predict(a, res):
    results = sorted(parse_result(r) for r in a.result)
    exp, src = a.exponent, f"Riegel's formula T2 = T1 x (D2/D1)^{a.exponent}"
    if len(results) >= 2 and not a.fixed_exponent:
        xs = [math.log(d) for d, _ in results]
        ys = [math.log(t) for _, t in results]
        slope = ec.linreg(xs, ys)[0]
        if slope and 1.0 < slope < 1.2:
            exp, src = slope, f"Riegel's formula with your own exponent {slope:.3f}, fitted to your {len(results)} results"
        else:
            print(f"Your results give an exponent of {slope:.3f}, outside the plausible 1.00 to 1.20; "
                  f"using {a.exponent} instead. Check the times.\n")
    based = ", ".join(f"{label(d)} in {ec.fmt_duration(t)}" for d, t in results)
    print(f"## Race time predictions\n\nMethod: {src}. Based on {based}; each distance uses your nearest result.\n")
    rows, pred = [], {}
    for d, n in STANDARD:
        # predict from the nearest result in distance
        bd, bt = min(results, key=lambda r: abs(math.log(r[0] / d)))
        t = bt * (d / bd) ** exp
        pred[n] = t
        rows.append([n, ec.fmt_duration(t), fp(t / d), fp(t / d, 1609.344)])
    table(["Distance", "Predicted time", "Pace /km", "Pace /mi"], rows)
    res.update({"exponent": exp, "predictions_s": pred})
    print("\nPredictions assume equal training for the distance. Longer races (half, marathon) need the endurance "
          "to match; without long runs, expect slower than predicted.")


def cmd_cs(a, res):
    results = sorted(parse_result(r) for r in a.result)
    if len(results) < 2:
        raise SystemExit("Critical speed needs at least two results of different length.")
    ts = [t for _, t in results]
    ds = [d for d, _ in results]
    cs, dprime, _ = ec.linreg(ts, ds)
    if not cs or cs <= 0 or dprime < 0:
        raise SystemExit("These results don't fit the distance-time model (D' would be negative). Check the times.")
    res.update({"critical_speed_ms": cs, "d_prime_m": dprime, "method": "linear distance-time model"})
    print("## Critical speed\n\nMethod: linear distance-time model, distance = CS x time + D' "
          f"(Monod and Scherrer's critical power concept, widely applied to running), fitted to {len(results)} results.\n")
    table(["Measure", "Value"], [
        ["Critical speed (CS)", f"{fp(1 / cs)} /km = {fp(1 / cs, 1609.344)} /mi ({cs * 3.6:.2f} km/h)"],
        ["D' (distance above CS)", f"{dprime:.0f} m"]])
    print("\n| Result | Model time | Your time | Difference |\n|---|---|---|---|")
    for d, t in results:
        mt = (d - dprime) / cs
        print(f"| {label(d)} | {ec.fmt_duration(mt)} | {ec.fmt_duration(t)} | {t - mt:+.0f} s |")
    out = [t for t in ts if t < 120 or t > 30 * 60]
    if out:
        print("\nNote: the model works best for efforts between about 2 and 30 minutes. Results outside that "
              "range make CS less reliable.")
    print("\nCS sits close to the boundary between heavy and severe effort: roughly a pace you could hold for "
          "30 to 60 minutes when fresh.")


def vo2_cost(v_m_min):
    return -4.60 + 0.182258 * v_m_min + 0.000104 * v_m_min ** 2


def pct_max(t_min):
    return 0.8 + 0.1894393 * math.exp(-0.012778 * t_min) + 0.2989558 * math.exp(-0.1932605 * t_min)


def vdot_of(d, t):
    tm = t / 60
    return vo2_cost(d / tm) / pct_max(tm)


def time_for_vdot(vdot, d):
    lo, hi = d / 1000 * 60 * 1.5, d / 1000 * 60 * 20  # 1:30/km .. 20:00/km
    for _ in range(80):
        mid = (lo + hi) / 2
        if vdot_of(d, mid) > vdot:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cmd_vdot(a, res):
    rows = []
    vals = []
    for r in a.result:
        d, t = parse_result(r)
        v = vdot_of(d, t)
        vals.append(v)
        rows.append([label(d), ec.fmt_duration(t), f"{v:.1f}"])
    print("## VDOT\n\nMethod: Daniels and Gilbert (1979) oxygen cost and time-to-exhaustion equations.\n")
    table(["Result", "Time", "VDOT"], rows)
    v = max(vals)
    print(f"\n## Equivalent performances (VDOT {v:.1f})\n")
    eq = {}
    rows = []
    for d, n in STANDARD:
        t = time_for_vdot(v, d)
        eq[n] = t
        rows.append([n, ec.fmt_duration(t), fp(t / d)])
    table(["Distance", "Equivalent time", "Pace /km"], rows)
    # pace for a 60-minute all-out effort, a common threshold reference
    lo, hi = 1.0, 8.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if vo2_cost(mid * 60) / pct_max(60) < v:
            lo = mid
        else:
            hi = mid
    res.update({"vdot": v, "equivalents_s": eq, "sixty_min_pace_s_per_km": 1000 / lo})
    print(f"\nPace you could race for about 60 minutes at this VDOT: {fp(1 / lo)} /km. Often used as a threshold "
          "reference.")
    if len(vals) > 1:
        print(f"\nYour results range from VDOT {min(vals):.1f} to {max(vals):.1f}. The highest is used above; a "
              "lower value at long distances usually means endurance, not speed, is the limiter.")


def cmd_hrzones(a, res):
    pcts = [(0.50, 0.60), (0.60, 0.70), (0.70, 0.80), (0.80, 0.90), (0.90, 1.00)]
    names = ["Z1 Very easy", "Z2 Easy", "Z3 Moderate", "Z4 Hard", "Z5 Very hard"]
    if a.hr_rest:
        hrr = a.hr_max - a.hr_rest
        f = lambda p: a.hr_rest + p * hrr  # noqa: E731
        method = f"Karvonen (heart-rate reserve: max {a.hr_max:.0f}, rest {a.hr_rest:.0f})"
    else:
        f = lambda p: p * a.hr_max  # noqa: E731
        method = f"percentage of max heart rate ({a.hr_max:.0f})"
    zones = [(n, round(f(lo)), round(f(hi))) for n, (lo, hi) in zip(names, pcts)]
    res.update({"method": method, "zones": [{"zone": n, "low": lo, "high": hi} for n, lo, hi in zones]})
    print(f"## Heart-rate zones\n\nMethod: {method}, five zones at 50/60/70/80/90/100%.\n")
    table(["Zone", "From", "To"], [[n, lo, hi] for n, lo, hi in zones])
    print("\nZones are only as good as the max heart rate. Use a measured max from a hard effort or race, not "
          "220 minus age.")


def cmd_rtss(a, res):
    dur = ec.parse_duration(a.duration)
    spm, thr = parse_pace(a.pace), parse_pace(a.threshold_pace)
    IF = thr / spm
    tss = dur / 3600 * IF ** 2 * 100
    res.update({"intensity_factor": IF, "tss": tss})
    print("## Pace-based training stress\n\nMethod: intensity = threshold pace / session pace; stress = hours x "
          "intensity squared x 100 (the pace-based analogue of cycling TSS).\n")
    table(["Measure", "Value"], [["Intensity", f"{IF:.2f}"], ["Training stress", f"{tss:.0f}"]])
    print("\nUse grade-adjusted pace for hilly runs if you have it; raw pace understates hill effort. 100 = one "
          "hour at threshold.")


# ------------------------------------------------------------------ cycling

COGGAN = [(0.0, 0.55, "Z1 Active recovery"), (0.56, 0.75, "Z2 Endurance"), (0.76, 0.90, "Z3 Tempo"),
          (0.91, 1.05, "Z4 Threshold"), (1.06, 1.20, "Z5 VO2max"), (1.21, 1.50, "Z6 Anaerobic"),
          (1.51, None, "Z7 Neuromuscular")]
FTP_FACTORS = {"20min": (0.95, "95% of a 20-minute all-out test (Allen and Coggan)"),
               "8min": (0.90, "90% of the better 8-minute test (Carmichael protocol)"),
               "60min": (1.00, "a 60-minute all-out effort (the definition of FTP)"),
               "ramp": (0.75, "75% of the best 1-minute power in a 1-minute-step ramp test (common trainer-app convention)")}


def zones_table(ftp, weight, res):
    rows, out, prev = [], [], None
    for lo, hi, n in COGGAN:
        lw = 0 if prev is None else prev + 1
        hw = round(hi * ftp) if hi else None
        prev = hw
        out.append({"zone": n, "low_w": lw, "high_w": hw})
        wk = f"{lw / weight:.1f} to {hw / weight:.1f}" if (weight and hw) else (f"{lw / weight:.1f}+" if weight else "")
        rows.append([n, f"{lw} to {hw}" if hw else f"{lw}+"] + ([wk] if weight else []))
    res["zones"] = out
    print(f"\n## Power zones (Coggan, FTP {ftp:.0f} W)\n")
    table(["Zone", "Watts"] + (["W/kg"] if weight else []), rows)


def cmd_ftp(a, res):
    k, v = a.test.split("=", 1)
    k = k.strip().lower().replace(" ", "").replace("minutes", "min").replace("-", "")
    if k not in FTP_FACTORS:
        raise SystemExit("Test types: 20min, 8min, 60min, ramp. Example: --test 20min=270")
    f, desc = FTP_FACTORS[k]
    ftp = float(v) * f
    res.update({"ftp": ftp, "method": desc})
    print(f"## FTP estimate\n\nMethod: {desc}.\n")
    rows = [["FTP", f"{ftp:.0f} W"]]
    if a.weight:
        rows.append(["W/kg", f"{ftp / a.weight:.2f}"])
        res["w_per_kg"] = ftp / a.weight
    table(["Measure", "Value"], rows)
    zones_table(ftp, a.weight, res)
    print("\nThe factor is a population average. If the estimate feels off in training, a longer steady effort "
          "(40 to 60 minutes) is the better check.")


def cmd_powerzones(a, res):
    res["ftp"] = a.ftp
    zones_table(a.ftp, a.weight, res)


def cmd_tss(a, res):
    dur = ec.parse_duration(a.duration)
    IF = a.np / a.ftp
    tss = dur * a.np * IF / (a.ftp * 3600) * 100
    res.update({"intensity_factor": IF, "tss": tss})
    print("## Training stress (cycling)\n\nMethod: TSS = seconds x NP x IF / (FTP x 3600) x 100 (Coggan).\n")
    table(["Measure", "Value"], [["Intensity factor", f"{IF:.2f}"], ["TSS", f"{tss:.0f}"]])
    print("\nUse Normalized Power, not average power, for variable rides. 100 = one hour at FTP.")


# ------------------------------------------------------------------ general

def cmd_sweat(a, res):
    hours = ec.parse_duration(a.duration) / 3600
    loss = a.pre_kg - a.post_kg + a.drink_l - (a.urine_l or 0)
    rate = loss / hours
    pct = (a.pre_kg - a.post_kg) / a.pre_kg * 100
    res.update({"sweat_loss_l": loss, "sweat_rate_l_per_h": rate, "body_mass_change_pct": -pct})
    print("## Sweat rate\n\nMethod: (weight before - weight after + fluid drunk - urine) / hours. 1 kg of weight "
          "lost is taken as about 1 litre of sweat.\n")
    table(["Measure", "Value"], [["Sweat loss", f"{loss:.2f} L"], ["Sweat rate", f"{rate:.2f} L/h"],
                                 ["Body-mass change", f"{-pct:+.1f}%"]])
    print("\nWeigh with minimal, dry clothing both times. The rate changes with heat, humidity and intensity, so "
          "repeat the test in conditions like your race. This is a measurement, not a drinking prescription.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pace")
    p.add_argument("--pace"); p.add_argument("--speed"); p.add_argument("--time"); p.add_argument("--distance")
    p = sub.add_parser("predict")
    p.add_argument("--result", action="append", required=True)
    p.add_argument("--exponent", type=float, default=1.06)
    p.add_argument("--fixed-exponent", action="store_true", help="don't fit an exponent to several results")
    p = sub.add_parser("cs"); p.add_argument("--result", action="append", required=True)
    p = sub.add_parser("vdot"); p.add_argument("--result", action="append", required=True)
    p = sub.add_parser("hrzones"); p.add_argument("--hr-max", type=float, required=True); p.add_argument("--hr-rest", type=float)
    p = sub.add_parser("rtss")
    p.add_argument("--duration", required=True); p.add_argument("--pace", required=True)
    p.add_argument("--threshold-pace", required=True)
    p = sub.add_parser("ftp"); p.add_argument("--test", required=True); p.add_argument("--weight", type=float)
    p = sub.add_parser("powerzones"); p.add_argument("--ftp", type=float, required=True); p.add_argument("--weight", type=float)
    p = sub.add_parser("tss")
    p.add_argument("--duration", required=True); p.add_argument("--np", type=float, required=True)
    p.add_argument("--ftp", type=float, required=True)
    p = sub.add_parser("sweat")
    for n in ("--pre-kg", "--post-kg"):
        p.add_argument(n, type=float, required=True)
    p.add_argument("--duration", required=True); p.add_argument("--drink-l", type=float, default=0.0)
    p.add_argument("--urine-l", type=float, default=0.0)
    for s in sub.choices.values():
        s.add_argument("--json")
    a = ap.parse_args(argv)
    res = {"command": a.cmd}
    globals()["cmd_" + a.cmd](a, res)
    if a.json:
        ec.write_json(res, a.json)
    return res


if __name__ == "__main__":
    main()
