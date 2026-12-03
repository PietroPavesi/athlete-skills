#!/usr/bin/env python3
"""Race-day briefing for a Hyrox-format race from the athlete's venue map (transcribed),
event information they paste, and optionally their pacing plan.

Usage:
  python race_briefing.py venue.csv [--event event.csv] [--plan plan.json]
                          [--wave 10:40] [--arrive 60] [--json out.json]

venue.csv (one row per thing on the map; transcribe the map, then let the athlete confirm):
  item,kind,where,detail,source
  kind:   start | finish | run | rox_in | rox_out | station | water | medic | crossing | other
  where:  plain position on the map, e.g. "bottom left", "centre lane, right side"
  detail: only what the map shows, e.g. "2 laps" next to a station, "counter-clockwise"
  source: map (printed on the map) | inferred (read from the drawing, not written) | event | athlete

event.csv (optional, facts the athlete pasted from the official event page or athlete guide):
  key,value,source

plan.json: output of hyrox_plan.py --json (targets and checkpoints per segment).
--wave / --arrive: the athlete's start time and how many minutes early they want to arrive.

The script never adds rules, distances, weights or lap counts. Anything not in the inputs is
listed as an open question to check at the official briefing.
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athlete_core as ec  # noqa: E402
import hyrox_analyze as ha  # noqa: E402

KINDS = {"start", "finish", "run", "rox_in", "rox_out", "station", "water", "medic", "crossing", "other"}
SOURCES = {"map", "inferred", "event", "athlete"}


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def label(r):
    src = r.get("source") or "map"
    return "" if src == "map" else f" ({src})"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("venue")
    ap.add_argument("--event")
    ap.add_argument("--plan")
    ap.add_argument("--wave", help="your start time, HH:MM")
    ap.add_argument("--arrive", type=int, help="minutes before your start you want to arrive")
    ap.add_argument("--json")
    a = ap.parse_args(argv)

    rows = read_rows(a.venue)
    problems = []
    for i, r in enumerate(rows, 2):
        if r.get("kind") not in KINDS:
            problems.append(f"line {i}: unknown kind '{r.get('kind')}'")
        if (r.get("source") or "map") not in SOURCES:
            problems.append(f"line {i}: unknown source '{r.get('source')}'")
    by = lambda k: [r for r in rows if r.get("kind") == k]  # noqa: E731

    # stations: map names to the standard format and check the order on the map
    stations = []
    for r in by("station"):
        raw = r["item"].lstrip("0123456789.):# ").strip()
        name = ha.canonical_name(raw)[0] if raw else None
        stations.append({**r, "name": name if name in ha.STATIONS else None})
    named = [s["name"] for s in stations if s["name"]]
    missing = [s for s in ha.STATIONS if s not in named]
    unknown = [s["item"] for s in stations if not s["name"]]
    dupes = sorted({n for n in named if named.count(n) > 1})
    station_at = {s["name"]: s for s in stations if s["name"]}
    in_order = named == [x for x in ha.STATIONS if x in named]

    plan = {}
    if a.plan:
        with open(a.plan) as f:
            for seg in json.load(f).get("segments", []):
                plan[seg["segment"]] = seg

    run_rows = by("run")
    run_where = "; ".join(r["where"] + label(r) for r in run_rows)
    run_detail = "; ".join(r["detail"] for r in run_rows if r.get("detail"))
    rin, rout = by("rox_in"), by("rox_out")

    print("# Race briefing\n")
    srcs = {}
    for r in rows:
        srcs[r.get("source") or "map"] = srcs.get(r.get("source") or "map", 0) + 1
    print("Sources: " + ", ".join(f"{n} from {k}" for k, n in sorted(srcs.items())) +
          ". Items marked (inferred) are read from the drawing, not written on the map.\n")
    if problems:
        print("> Check the venue table: " + "; ".join(problems) + "\n")

    print("## Station order\n")
    if not missing and not unknown and not dupes:
        print("All 8 stations found on the map.")
    if named:
        print(("- The stations as transcribed follow the standard order." if in_order else
               "- The stations as transcribed are not in the standard order: " + ", ".join(named) +
               ". Check the transcription; the walkthrough below uses the standard order."))
    if missing:
        print("- Not found on the map: " + ", ".join(missing) + ".")
    if unknown:
        print("- Not recognised as a standard station: " + ", ".join(unknown) + ".")
    if dupes:
        print("- Listed more than once: " + ", ".join(dupes) + ".")

    print("\n## Walkthrough\n")
    head = "| Segment | Where | What the map shows |" + (" Target | Checkpoint |" if plan else "")
    print(head + "\n|" + "---|" * (5 if plan else 3))
    walk = []

    def row(seg, where, detail):
        p = plan.get(seg)
        cells = [seg, where or "not on the map", detail or ""]
        if plan:
            cells += [ec.fmt_duration(p["plan_s"]) if p else "", ec.fmt_duration(p["checkpoint_s"]) if p else ""]
        walk.append({"segment": seg, "where": where, "detail": detail,
                     "plan_s": p["plan_s"] if p else None, "checkpoint_s": p["checkpoint_s"] if p else None})
        print("| " + " | ".join(cells) + " |")

    st = by("start")
    row("Start", "; ".join(r["where"] + label(r) for r in st), "; ".join(r["detail"] for r in st if r.get("detail")))
    for i, name in enumerate(ha.STATIONS, 1):
        row(f"Run {i}", run_where, run_detail)
        if rin:
            row("Roxzone in", "; ".join(r["where"] + label(r) for r in rin), "")
        s = station_at.get(name)
        row(name, (s["where"] + label(s)) if s else "", s.get("detail", "") if s else "")
        if rout:
            row("Roxzone out", "; ".join(r["where"] + label(r) for r in rout), "")
    fin = by("finish")
    row("Finish", "; ".join(r["where"] + label(r) for r in fin), "; ".join(r["detail"] for r in fin if r.get("detail")))
    if plan and "Roxzone" in plan:
        print(f"\nPlanned Roxzone time in total: {ec.fmt_duration(plan['Roxzone']['plan_s'])}.")

    print("\n## On the course\n")
    points = {}
    for k, title in (("water", "Water"), ("medic", "Medic"), ("crossing", "Crossing points")):
        items = by(k)
        points[k] = [r["where"] for r in items]
        if items:
            print(f"- {title} ({len(items)}): " + "; ".join(r["where"] + label(r) for r in items) + ".")
    if not any(points.values()) and not by("other"):
        print("- No water, medic or crossing points on the transcribed map.")
    for r in by("other"):
        print(f"- {r['item']}: {r['where']}{label(r)}" + (f" - {r['detail']}" if r.get("detail") else "") + ".")

    open_q = []
    if not any("lap" in (r.get("detail") or "").lower() for r in run_rows):
        open_q.append("How many laps make up each 1 km run, and where laps are counted")
    if not rin or not rout:
        open_q.append("Where the Roxzone entry and exit are")
    if not st:
        open_q.append("Where the start is")
    if not fin:
        open_q.append("Where the finish is")
    if missing:
        open_q.append("Where these stations are: " + ", ".join(missing))
    if not by("water"):
        open_q.append("Where water is available")
    print("\n## Check at the official briefing\n")
    print("\n".join(f"- {q}." for q in open_q) if open_q else "- Nothing missing from the map transcription. "
          "Rules and standards still come from the official briefing and rulebook.")

    event = read_rows(a.event) if a.event else []
    if event:
        print("\n## Event information\n\n| Item | Value | Source |\n|---|---|---|")
        for r in event:
            print(f"| {r.get('key')} | {r.get('value')} | {r.get('source') or 'event'} |")

    timeline = []
    if a.wave:
        t0 = datetime.strptime(a.wave, "%H:%M")
        print("\n## Your timeline\n")
        if a.arrive:
            timeline.append(("Arrive", (t0 - timedelta(minutes=a.arrive)).strftime("%H:%M")))
        timeline.append(("Start", t0.strftime("%H:%M")))
        if plan:
            last = max((p["checkpoint_s"] for p in plan.values()), default=None)
            if last:
                timeline.append(("Planned finish", (t0 + timedelta(seconds=last)).strftime("%H:%M")))
        for k, v in timeline:
            print(f"- {k}: {v}")
        print("\nTimes use your start time" + (" and your arrival buffer" if a.arrive else "") +
              ". Check-in and warm-up rules come from the event information.")

    res = {"stations_found": named, "stations_missing": missing, "stations_unknown": unknown,
           "duplicates": dupes, "standard_order": in_order, "walkthrough": walk, "points": points, "open_questions": open_q,
           "event": event, "timeline": dict(timeline), "sources": srcs, "problems": problems}
    if a.json:
        ec.write_json(res, a.json)
    return res


if __name__ == "__main__":
    main()
