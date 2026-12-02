#!/usr/bin/env python3
"""Compare a planned workout with what was done: each step's target vs actual
pace, power or heart rate, and how many steps were on target.

The plan, as text:
  --plan-text "10:00 wu; 6x(800m @3:45/km, 1:30 rest); 10:00 cd"
  --plan-text "10:00 @150W; 4x(5:00 @280W, 3:00 @140W); 5:00 @130W"
or as a CSV (--plan plan.csv) with columns step,type,duration,distance,target.

A step is a duration (5:00, 90s) or a distance (800m, 1km, 1mi), then an optional
target after @: 280W, 260-300W, 90% (of --ftp), 3:45/km, 3:40-3:50/km, 7:00/mi,
160bpm, 150-160bpm. Words like wu, warm-up, cd, cool-down, rest, rec, jog or easy
set the step type; steps with a target are work unless named otherwise.

What was done:
  an activity file (FIT/GPX/TCX/CSV/Strava streams JSON): device laps are used
    when their count matches the plan; otherwise the plan is laid over the data
    in sequence from the best-fitting start (or --offset m:ss).
  or a lap table CSV (--laps laps.csv, the screenshot route): laps are paired
    with plan steps in order.

Usage:
  python plan_check.py ACTIVITY --plan-text "..." [--ftp 250] [--tolerance 3] [--offset 0:00] [--json out.json]
  python plan_check.py --laps laps.csv --plan plan.csv
"""
import argparse
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402

REST_WORDS = ("rest", "rec", "recovery", "jog", "easy", "float", "walk")
WU_WORDS = ("wu", "warm", "warmup", "warm-up")
CD_WORDS = ("cd", "cool", "cooldown", "cool-down")


# ------------------------------------------------------------------ plan

def parse_amount(tok):
    """'5:00', '90s', '20min' -> ('time', s); '800m', '1km', '1mi' -> ('dist', m)."""
    t = tok.strip().lower()
    m = re.fullmatch(r"([\d.]+)\s*(km|k|mi|m)", t)
    if m:
        v = float(m.group(1))
        return "dist", v * {"km": 1000, "k": 1000, "mi": 1609.344, "m": 1}[m.group(2)]
    m = re.fullmatch(r"([\d.]+)\s*(s|sec|secs|min|mins|h)", t)
    if m:
        v = float(m.group(1))
        return "time", v * {"s": 1, "sec": 1, "secs": 1, "min": 60, "mins": 60, "h": 3600}[m.group(2)]
    if ":" in t:
        s = ec.parse_duration(t)
        if s:
            return "time", s
    return None, None


def parse_target(raw, ftp=None):
    if not raw or not str(raw).strip():
        return None
    t = str(raw).strip().lower().replace(" ", "")
    m = re.fullmatch(r"([\d:.]+)(?:-([\d:.]+))?/(km|mi)", t)
    if m:
        per = 1000.0 if m.group(3) == "km" else 1609.344
        a = ec.parse_duration(m.group(1)) / per
        b = ec.parse_duration(m.group(2)) / per if m.group(2) else a
        # store pace targets as speed (m/s) so bigger = harder for every metric
        return {"metric": "pace", "lo": 1 / max(a, b), "hi": 1 / min(a, b), "range": bool(m.group(2)),
                "text": raw.strip()}
    m = re.fullmatch(r"([\d.]+)(?:-([\d.]+))?(w|bpm|%)", t)
    if m:
        a, b = float(m.group(1)), float(m.group(2) or m.group(1))
        metric = {"w": "power", "bpm": "hr", "%": "power"}[m.group(3)]
        if m.group(3) == "%":
            if not ftp:
                raise SystemExit(f"Target '{raw}' is a % of FTP: add --ftp.")
            a, b = a / 100 * ftp, b / 100 * ftp
        return {"metric": metric, "lo": min(a, b), "hi": max(a, b), "range": bool(m.group(2)), "text": raw.strip()}
    raise SystemExit(f"Can't read target '{raw}'. Use e.g. 280W, 260-300W, 90%, 3:45/km, 160bpm.")


def step_type(words, target):
    w = " ".join(words).lower()
    if any(re.search(rf"\b{re.escape(x)}\b", w) for x in WU_WORDS):
        return "warmup"
    if any(re.search(rf"\b{re.escape(x)}\b", w) for x in CD_WORDS):
        return "cooldown"
    if any(re.search(rf"\b{re.escape(x)}\b", w) for x in REST_WORDS):
        return "rest"
    return "work" if target else "rest"


def parse_step_text(s, ftp):
    s = s.strip()
    target = None
    if "@" in s:
        s, traw = s.split("@", 1)
        parts = traw.split()
        target = parse_target(parts[0], ftp)
        s = s + " " + " ".join(parts[1:])
    words = s.split()
    if not words:
        raise SystemExit("Empty step in the plan.")
    kind, amt = parse_amount(words[0])
    if kind is None:
        raise SystemExit(f"Each step starts with a duration or distance (5:00, 90s, 800m). Got '{s.strip()}'.")
    typ = step_type(words[1:], target)
    auto = target is not None and typ == "work" and not any(w.lower() in ("work", "on", "hard") for w in words[1:])
    return {"kind": kind, "amount": amt, "target": target, "type": typ, "label": " ".join(words[1:]), "auto": auto}


def split_top(text):
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch in ";," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return [x.strip() for x in out if x.strip()]


def parse_plan_text(text, ftp=None):
    steps = []
    for item in split_top(text):
        m = re.fullmatch(r"(\d+)\s*[x×]\s*\((.*)\)", item, re.S)
        m2 = re.fullmatch(r"(\d+)\s*[x×]\s*(.+)", item, re.S)
        if m:
            inner = [parse_step_text(x, ftp) for x in split_top(m.group(2))]
            for i in range(int(m.group(1))):
                steps += [dict(x, rep=i + 1) for x in inner]
        elif m2:
            st = parse_step_text(m2.group(2), ftp)
            steps += [dict(st, rep=i + 1) for i in range(int(m2.group(1)))]
        else:
            steps.append(parse_step_text(item, ftp))
    return classify(steps)


def classify(steps):
    """Steps with a target but no type word: hard ones are work, easier ones rest,
    an easy first step is the warm-up and an easy last step the cool-down."""
    auto = [st for st in steps if st.get("auto") and st["target"]]
    mids = [(st["target"]["lo"] + st["target"]["hi"]) / 2 for st in steps if st["target"]]
    if not auto or not mids:
        return steps
    lo, hi = min(mids), max(mids)
    if hi / lo < 1.12:
        return steps  # all similar: every targeted step is work
    cut = (lo + hi) / 2
    for st in auto:
        mid = (st["target"]["lo"] + st["target"]["hi"]) / 2
        st["type"] = "work" if mid >= cut else "rest"
    if steps[0] in auto and steps[0]["type"] == "rest":
        steps[0]["type"] = "warmup"
    if steps[-1] in auto and steps[-1]["type"] == "rest" and len(steps) > 2:
        steps[-1]["type"] = "cooldown"
    return steps


def parse_plan_csv(path, ftp=None):
    steps = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            target = parse_target(r.get("target"), ftp)
            if r.get("distance"):
                kind, amt = parse_amount(r["distance"] if re.search(r"[a-z]", r["distance"]) else r["distance"] + "m")
            else:
                kind, amt = "time", ec.parse_duration(r.get("duration"))
            if not amt:
                raise SystemExit(f"Plan row needs a duration or distance: {r}")
            typ = (r.get("type") or "").lower() or step_type([r.get("step", "")], target)
            auto = not r.get("type") and typ == "work"
            steps.append({"kind": kind, "amount": amt, "target": target, "type": typ, "label": r.get("step", ""),
                          "auto": auto})
    return classify(steps)


# ------------------------------------------------------------------ actuals

def actual_from_rows(rows):
    mv = [r for r in rows if not r["paused"]]
    if not rows:
        return {}
    d0 = next((r["dist"] for r in rows if r["dist"] is not None), None)
    d1 = next((r["dist"] for r in reversed(rows) if r["dist"] is not None), None)
    dist = (d1 - d0) if (d0 is not None and d1 is not None) else None
    pw = [r["power"] for r in mv if r["power"] is not None]
    if len(pw) >= 3:
        pw = ec.rolling_mean(pw, 3)[2:]  # 3-second average, as most head units show
    return {"time": len(rows), "distance": dist,
            "pace": (dist / len(rows)) if dist else None,
            "power": ec.mean(r["power"] for r in mv), "hr": ec.mean(r["hr"] for r in mv), "power_samples": pw}


def signal(sec, steps):
    """Smoothed stream used to find step boundaries: power if the plan uses power, else speed."""
    metric = "power" if any(st["target"] and st["target"]["metric"] == "power" for st in steps) else "speed"
    raw = [r[metric] if r[metric] is not None else 0.0 for r in sec]
    if not any(raw):
        return None
    return ec.centered_mean(raw, 3)


def snap(sig, j, lo, hi, w=10, reach=25):
    """Move a boundary to the sharpest change in the signal within +/-reach seconds."""
    best, bj = -1.0, j
    for k in range(max(lo + w, j - reach), min(hi - w, j + reach) + 1):
        c = abs(sum(sig[k:k + w]) - sum(sig[k - w:k])) / w
        if c > best:
            best, bj = c, k
    return bj


def is_hard(st):
    return st["type"] == "work"


def lay_steps(sec, steps, start, sig=None):
    """Cut the 1 Hz data into consecutive windows following the plan from `start`.
    Boundaries between work and easy steps snap to the sharpest change nearby, so
    small differences in rep length don't pile up across the session."""
    out, i = [], int(start)
    n = len(sec)
    if sig and 10 < i < n - 10 and is_hard(steps[0]):
        i = snap(sig, i, 0, n)
    for k, st in enumerate(steps):
        if i >= n - 1:
            out.append(None)
            continue
        if st["kind"] == "time":
            j = min(n, i + int(round(st["amount"])))
        else:
            d0 = sec[i]["dist"] or 0.0
            j = i
            while j < n and ((sec[j]["dist"] or d0) - d0) < st["amount"]:
                j += 1
        nxt = steps[k + 1] if k + 1 < len(steps) else None
        if sig and nxt and is_hard(nxt) != is_hard(st) and j < n - 10:
            j = snap(sig, j, i + 5, n)
        out.append((i, j))
        i = j
    return out


def fit_cost(sec, steps, start, sig=None):
    cost, w = 0.0, 0.0
    for st, win in zip(steps, lay_steps(sec, steps, start, sig)):
        if not st["target"] or not win or win[1] - win[0] < 5:
            continue
        a = actual_from_rows(sec[win[0]:win[1]]).get(st["target"]["metric"])
        if not a:
            continue
        mid = (st["target"]["lo"] + st["target"]["hi"]) / 2
        dur = win[1] - win[0]
        cost += dur * ((a - mid) / mid) ** 2
        w += dur
    return cost / w if w else float("inf")


def best_start(sec, steps, sig):
    if all(st["kind"] == "time" for st in steps):
        total = int(sum(st["amount"] for st in steps))
        slack = max(0, len(sec) - total)
    else:
        slack = max(0, len(sec) // 3)
    slack = min(slack, 1800)
    best = (float("inf"), 0)
    for s in range(0, slack + 1, 5):
        best = min(best, (fit_cost(sec, steps, s, sig), s))
    lo = max(0, best[1] - 5)
    for s in range(lo, min(slack, best[1] + 5) + 1):
        best = min(best, (fit_cost(sec, steps, s, sig), s))
    return best[1]


def from_activity(path, steps, offset):
    act = ec.load_activity(path)
    sec = ec.resample_1hz(act)
    if not sec:
        raise SystemExit("No samples in the file.")
    laps = [lp for lp in act.laps if lp["end_t"] - lp["start_t"] >= 3]
    if len(laps) == len(steps) and offset is None:
        acts = [actual_from_rows(sec[int(lp["start_t"]):int(lp["end_t"]) + 1]) for lp in laps]
        return acts, "device laps (count matches the plan)", None
    sig = signal(sec, steps)
    start = offset if offset is not None else best_start(sec, steps, sig)
    wins = lay_steps(sec, steps, start, sig)
    start = wins[0][0] if wins and wins[0] else start
    acts = [actual_from_rows(sec[w[0]:w[1]]) if w else {} for w in wins]
    how = ("plan laid over the data from " + ec.fmt_duration(start) +
           (" (your --offset)" if offset is not None else " (best fit to the targets)"))
    if laps and offset is None:
        how += f"; the file has {len(laps)} laps vs {len(steps)} plan steps, so laps were not used"
    return acts, how, start


def from_laps(path, steps):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import laps_analyze as la
    laps = la.load(path)
    acts = []
    for lp in laps:
        d, t = lp.get("distance"), lp.get("time")
        acts.append({"time": t, "distance": d, "pace": (d / t) if (d and t) else None,
                     "power": lp.get("avg_power"), "hr": lp.get("avg_hr"), "power_samples": []})
    note = None
    if len(acts) != len(steps):
        note = (f"The table has {len(acts)} laps and the plan {len(steps)} steps; paired in order up to "
                f"{min(len(acts), len(steps))}. Check warm-up and cool-down rows.")
    return acts, "lap table, paired in order", note


# ------------------------------------------------------------------ report

def fmt_val(metric, v):
    if v is None:
        return "n/a"
    if metric == "pace":
        return ec.fmt_duration(1000 / v) + "/km"
    if metric == "power":
        return f"{v:.0f} W"
    return f"{v:.0f} bpm"


def fmt_amount(st):
    if st["kind"] == "time":
        return ec.fmt_duration(st["amount"])
    return f"{st['amount'] / 1000:g} km" if st["amount"] >= 1000 else f"{st['amount']:.0f} m"


def judge(st, act, tol):
    tg = st["target"]
    v = act.get(tg["metric"]) if act else None
    if v is None:
        return None, None, None
    lo, hi = (tg["lo"], tg["hi"]) if tg["range"] else (tg["lo"] * (1 - tol), tg["hi"] * (1 + tol))
    mid = (tg["lo"] + tg["hi"]) / 2
    status = "on target" if lo <= v <= hi else ("over" if v > hi else "under")
    if tg["metric"] == "pace":
        diff = f"{1000 / v - 1000 / mid:+.0f} s/km"
        status = {"over": "faster", "under": "slower"}.get(status, status)
    else:
        diff = f"{v - mid:+.0f} {'W' if tg['metric'] == 'power' else 'bpm'} ({(v - mid) / mid * 100:+.1f}%)"
    in_range = None
    if tg["metric"] == "power" and act.get("power_samples"):
        ps = act["power_samples"]
        in_range = sum(1 for p in ps if lo <= p <= hi) / len(ps) * 100
    return status, diff, in_range


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("activity", nargs="?")
    ap.add_argument("--laps", help="lap table CSV instead of an activity file")
    ap.add_argument("--plan", help="plan CSV")
    ap.add_argument("--plan-text", help="plan as text")
    ap.add_argument("--ftp", type=float)
    ap.add_argument("--tolerance", type=float, default=3.0, help="percent either side of a single-value target")
    ap.add_argument("--offset", help="where step 1 starts in the file, m:ss")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if not (a.plan or a.plan_text):
        raise SystemExit("Give the plan with --plan-text or --plan.")
    steps = parse_plan_csv(a.plan, a.ftp) if a.plan else parse_plan_text(a.plan_text, a.ftp)
    tol = a.tolerance / 100
    note = None
    if a.laps:
        acts, how, note = from_laps(a.laps, steps)
    elif a.activity:
        off = ec.parse_duration(a.offset) if a.offset else None
        acts, how, _ = from_activity(a.activity, steps, off)
    else:
        raise SystemExit("Give an activity file or --laps.")

    print(f"# Plan vs actual\n\n{len(steps)} planned steps. Matching: {how}.\n")
    if note:
        print(f"Note: {note}\n")
    print("| # | Step | Planned | Target | Actual | Difference | Result |\n|---|---|---|---|---|---|---|")
    res_steps, hit, judged = [], 0, 0
    work_vals = []
    for i, st in enumerate(steps):
        act = acts[i] if i < len(acts) else {}
        row = {"step": i + 1, "type": st["type"], "planned": fmt_amount(st),
               "target": st["target"]["text"] if st["target"] else None,
               "actual_time_s": act.get("time") if act else None,
               "actual_distance_m": act.get("distance") if act else None}
        if st["target"]:
            status, diff, inr = judge(st, act, tol)
            v = act.get(st["target"]["metric"]) if act else None
            row.update({"metric": st["target"]["metric"], "actual": v, "result": status, "diff": diff,
                        "time_in_range_pct": inr})
            if status:
                judged += 1
                hit += status == "on target"
            if st["type"] == "work" and v:
                work_vals.append(v)
            res_txt = (status or "no data") + (f" ({inr:.0f}% of time in range, 3 s power)" if inr is not None else "")
            actual_txt = fmt_val(st["target"]["metric"], v)
        else:
            diff, res_txt = "", ""
            bits = []
            if act and act.get("pace"):
                bits.append(fmt_val("pace", act["pace"]))
            if act and act.get("power"):
                bits.append(fmt_val("power", act["power"]))
            if act and act.get("hr"):
                bits.append(fmt_val("hr", act["hr"]))
            actual_txt = ", ".join(bits) or "n/a"
        if act and act.get("distance"):
            actual_txt += f", {act['distance']:.0f} m"
        if act and act.get("time") and (st["kind"] == "dist" or abs(act["time"] - st["amount"]) > 3):
            actual_txt += f" in {ec.fmt_duration(act['time'])}"
        res_steps.append(row)
        print(f"| {i + 1} | {st['type']} | {fmt_amount(st)} | {st['target']['text'] if st['target'] else ''} | "
              f"{actual_txt} | {diff or ''} | {res_txt} |")

    summary = {"steps": len(steps), "steps_with_target": judged, "on_target": hit}
    print("\n## Summary\n")
    if judged:
        print(f"- On target: {hit} of {judged} steps with a target (single values allow +/-{a.tolerance:g}%; "
              "ranges are used as given).")
    if len(work_vals) >= 3:
        first, last = work_vals[0], work_vals[-1]
        metric = next(st["target"]["metric"] for st in steps if st["type"] == "work" and st["target"])
        if metric == "pace":
            change = (1000 / last - 1000 / first)
            print(f"- Last work step vs first: {change:+.0f} s/km (positive = slower).")
        else:
            change = (last - first) / first * 100
            print(f"- Last work step vs first: {change:+.1f}%.")
        cvv = ec.cv(work_vals) * 100
        print(f"- Work-step consistency: CV {cvv:.1f}% (lower = more even).")
        summary.update({"work_change": change, "work_cv_pct": cvv})
    print("- Matching from the data stream is accurate to a few seconds per step; lap-button data is exact.")
    out = {"matching": how, "note": note, "steps": res_steps, "summary": summary}
    if a.json:
        ec.write_json(out, a.json)
    return out


if __name__ == "__main__":
    main()
