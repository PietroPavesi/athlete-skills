#!/usr/bin/env python3
"""Copy shared code into every skill so each skill folder works on its own.

Edit files in src/common/ and src/scripts/, never inside skills/*/*/scripts. Then run:
  python tools/sync.py           # copy
  python tools/sync.py --check   # fail if any copy is stale (for CI)
"""
import filecmp
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
COMMON = ["athlete_core.py", "laps_analyze.py", "inspect_activity.py", "privacy_trim.py", "to_csv.py"]
# sport -> skill -> scripts it needs (from src/scripts or src/common)
SKILLS = {
    "running": {
        "running-session-review": [
            "run_analyze.py"
        ],
        "running-intervals": [
            "run_analyze.py",
            "plan_check.py"
        ],
        "running-training-load": [
            "run_analyze.py",
            "run_trend.py"
        ],
        "running-threshold": [
            "run_analyze.py",
            "run_trend.py",
            "athlete_calc.py"
        ],
        "running-race-review": [
            "race_analyze.py"
        ],
        "running-calculators": [
            "athlete_calc.py"
        ]
    },
    "cycling": {
        "ride-review": [
            "cyc_analyze.py"
        ],
        "climb-analysis": [
            "cyc_analyze.py",
            "climb_compare.py"
        ],
        "power-profile": [
            "cyc_analyze.py"
        ],
        "cycling-training-load": [
            "cyc_analyze.py",
            "cyc_trend.py"
        ],
        "indoor-workout-check": [
            "plan_check.py"
        ],
        "cycling-calculators": [
            "athlete_calc.py"
        ]
    },
    "hyrox-format": {
        "hyrox-race-review": [
            "hyrox_analyze.py"
        ],
        "hyrox-sim-progress": [
            "hyrox_analyze.py",
            "hyrox_compare.py"
        ],
        "hyrox-race-pacing-plan": [
            "hyrox_analyze.py",
            "hyrox_plan.py"
        ],
        "hyrox-station-session": [
            "station_session.py"
        ],
        "hyrox-race-briefing": [
            "hyrox_analyze.py",
            "hyrox_plan.py",
            "race_briefing.py"
        ]
    }
}


def plan():
    for sport, skills in SKILLS.items():
        for skill, scripts in skills.items():
            base = os.path.join(ROOT, "skills", sport, skill)
            for f in COMMON:
                yield os.path.join(SRC, "common", f), os.path.join(base, "scripts", f)
            for f in scripts:
                src = os.path.join(SRC, "scripts", f)
                if not os.path.exists(src):
                    src = os.path.join(SRC, "common", f)
                yield src, os.path.join(base, "scripts", f)
            yield os.path.join(SRC, "common", "inputs.md"), os.path.join(base, "reference", "inputs.md")


def main():
    check = "--check" in sys.argv
    stale = []
    for src, dst in plan():
        if os.path.exists(dst) and filecmp.cmp(src, dst, shallow=False):
            continue
        stale.append(os.path.relpath(dst, ROOT))
        if not check:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
    if check and stale:
        print("Out of date:\n  " + "\n  ".join(stale))
        sys.exit(1)
    print(f"{'Updated' if stale else 'All current'}: {len(stale)} file(s)")


if __name__ == "__main__":
    main()
