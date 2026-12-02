#!/usr/bin/env python3
"""End-to-end checks on synthetic samples. Run: python tests/test_cycling.py (or pytest)."""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples")
SCRIPTS = os.path.join(ROOT, "skills", "cycling", "ride-review", "scripts")


def setup_module(_=None):
    if not os.path.exists(os.path.join(SAMPLES, "ride_indoor_workout.csv")):
        subprocess.run([sys.executable, os.path.join(ROOT, "tests", "make_samples.py"), SAMPLES], check=True,
                       capture_output=True)


def run(script, *args):
    out = tempfile.mktemp(suffix=".json")
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args, "--json", out], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout, json.load(open(out))


def test_ride():
    _, d = run("cyc_analyze.py", os.path.join(SAMPLES, "ride_climbs.fit"), "--ftp", "260", "--weight", "72")
    cl = d["climbs"]
    assert len(cl) == 2
    assert 4800 < cl[0]["length"] < 5400 and 0.055 < cl[0]["avg_grade"] < 0.065
    assert 230 < d["ftp_estimate"] < 255 and 8 < d["coasting_pct"] < 16
    assert d["normalized_power"] > d["avg_power"]


def test_laps_table():
    p = tempfile.mktemp(suffix=".csv")
    open(p, "w").write("lap,distance,time,power,elev_gain\nClimb,5.1 km,24:51,255,302\nFlat,8 km,16:00,195,10\n")
    out, d = run("laps_analyze.py", p, "--sport", "cycling", "--weight", "72")
    assert "729 m/h" in out and "3.54" in out


def run_in(skill, script, *args):
    out = tempfile.mktemp(suffix=".json")
    p = subprocess.run([sys.executable, os.path.join(ROOT, "skills", "cycling", skill, "scripts", script), *args, "--json", out],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout, json.load(open(out))


def test_training_load_summary():
    from datetime import date, timedelta
    p = tempfile.mktemp(suffix=".csv")
    rows = ["date,tss"] + [f"{date(2026, 9, 1) + timedelta(days=i)},{70}" for i in range(0, 90, 2)]
    open(p, "w").write("\n".join(rows))
    _, d = run_in("cycling-training-load", "cyc_trend.py", "--summary-csv", p, "--weeks", "4")
    assert d["load_metric"] == "TSS" and 30 < d["fitness"] < 36 and len(d["weeks"]) == 4


def test_training_load_files():
    _, d = run_in("cycling-training-load", "cyc_trend.py", os.path.join(SAMPLES, "ride_climbs.fit"), "--ftp", "250")
    assert d["load_metric"] == "TSS" and d["weeks"][-1]["load"] > 50


def test_indoor_workout_check():
    _, d = run_in("indoor-workout-check", "plan_check.py", os.path.join(SAMPLES, "ride_indoor_workout.csv"),
                  "--plan-text", "10:00 @150W; 4x(5:00 @280W, 3:00 @140W); 5:00 @130W")
    types = [x["type"] for x in d["steps"]]
    assert types[0] == "warmup" and types[-1] == "cooldown" and types.count("work") == 4
    res = [x["result"] for x in d["steps"] if x["type"] == "work"]
    assert res[:2] == ["on target", "on target"] and res[-1] == "under"


def test_climb_compare():
    _, d = run_in("climb-analysis", "climb_compare.py", os.path.join(SAMPLES, "ride_climbs.fit"),
                  os.path.join(SAMPLES, "ride_climbs_later.fit"), "--weight", "72")
    assert len(d["climbs"]) == 2
    for c in d["climbs"]:
        a, b = c["efforts"]
        assert b["time"] < a["time"] and b["avg_power"] > a["avg_power"]


def test_calculators():
    _, d = run_in("cycling-calculators", "athlete_calc.py", "ftp", "--test", "20min=300", "--weight", "75")
    assert d["ftp"] == 285 and abs(d["w_per_kg"] - 3.8) < 1e-9 and len(d["zones"]) == 7
    _, d = run_in("cycling-calculators", "athlete_calc.py", "tss", "--duration", "1:00:00", "--np", "250", "--ftp", "250")
    assert abs(d["tss"] - 100) < 1e-9


if __name__ == "__main__":
    setup_module()
    bad = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            try:
                f(); print("PASS", k)
            except Exception as e:  # noqa: BLE001
                bad += 1; print("FAIL", k, repr(e))
    sys.exit(bool(bad))
