#!/usr/bin/env python3
"""End-to-end checks on synthetic samples. Run: python tests/test_running.py (or pytest)."""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples")
SCRIPTS = os.path.join(ROOT, "skills", "running", "running-training-load", "scripts")


def setup_module(_=None):
    if not os.path.exists(os.path.join(SAMPLES, "race_10k.gpx")):
        subprocess.run([sys.executable, os.path.join(ROOT, "tests", "make_samples.py"), SAMPLES], check=True,
                       capture_output=True)


def run(script, *args):
    out = tempfile.mktemp(suffix=".json")
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args, "--json", out], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout, json.load(open(out))


def s(n):
    return os.path.join(SAMPLES, n)


def test_intervals():
    _, d = run("run_analyze.py", s("run_intervals.tcx"))
    assert len(d["intervals"]["reps"]) == 6
    assert 185 < d["avg_cadence_spm"] < 200


def test_steady_drift():
    _, d = run("run_analyze.py", s("run_long_drift.gpx"))
    assert d["intervals"]["reps"] == [] and 2 < d["decoupling"]["decoupling_pct"] < 6
    assert "critical_speed_estimate" not in d


def test_strava_json():
    _, d = run("run_analyze.py", s("strava_streams_run.json"))
    assert 5.2e3 < d["distance_m"] < 5.4e3


def test_trend_strava():
    _, d = run("run_trend.py", "--strava-list", s("strava_activity_list.json"))
    assert len(d["weeks"]) == 12 and 0.7 < d["acute_chronic_ratio"] < 1.4


def test_trend_summary_csv():
    p = tempfile.mktemp(suffix=".csv")
    rows = ["date,distance,moving_time,load"] + [f"2026-10-{d:02d},{8 + d % 3},{45 + d}:00,{50 + d}" for d in range(1, 31, 2)]
    open(p, "w").write("\n".join(rows))
    _, d = run("run_trend.py", "--summary-csv", p, "--weeks", "4")
    assert d["load_metric"] == "load from your table" and sum(w["runs"] for w in d["weeks"]) > 0


def test_laps_table():
    p = tempfile.mktemp(suffix=".csv")
    open(p, "w").write("lap,distance,time,avg_hr\nWU,2 km,11:40,138\n1,800,3:02,168\nr,200,1:30,140\n2,800,3:00,170\n"
                       "r,200,1:31,141\n3,800,3:05,171\nr,200,1:29,142\n4,800,2:58,172\n")
    _, d = run("laps_analyze.py", p, "--sport", "running")
    assert d["work"]["count"] == 4


def run_in(skill, script, *args):
    out = tempfile.mktemp(suffix=".json")
    p = subprocess.run([sys.executable, os.path.join(ROOT, "skills", "running", skill, "scripts", script), *args, "--json", out],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout, json.load(open(out))


def test_race_review():
    out, d = run_in("running-race-review", "race_analyze.py", os.path.join(SAMPLES, "race_10k.gpx"),
                    "--goal", "42:30", "--distance", "10k")
    assert d["race"] == "10 km" and len(d["splits"]) == 10
    assert d["halves"]["difference_s"] > 30 and d["fade_s_per_unit"] > 15 and d["vs_goal_s"] > 0
    assert d["splits"][0]["banked_s"] > 0 > d["splits"][-1]["banked_s"]


def test_race_review_from_splits():
    p = tempfile.mktemp(suffix=".csv")
    open(p, "w").write("lap,distance,time\n" + "\n".join(f"{i},1 km,{t}" for i, t in
                       enumerate(["4:10", "4:12", "4:15", "4:20", "4:25"], 1)))
    _, d = run_in("running-race-review", "race_analyze.py", "--laps", p, "--goal", "21:00")
    assert d["race"] == "5 km" and abs(d["time_s"] - 1282) < 1 and d["halves"]["difference_s"] > 0


def test_plan_vs_actual():
    _, d = run_in("running-intervals", "plan_check.py", os.path.join(SAMPLES, "run_intervals.tcx"),
                  "--plan-text", "10:00 wu; 6x(3:00 @3:45/km, 1:30 rest); 8:00 cd")
    work = [x for x in d["steps"] if x["type"] == "work"]
    assert len(work) == 6 and d["summary"]["on_target"] >= 3 and d["summary"]["work_change"] > 0
    assert all(abs(x["actual_time_s"] - 180) <= 3 for x in work)


def test_calculators():
    _, d = run_in("running-calculators", "athlete_calc.py", "predict", "--result", "10k=42:30")
    assert abs(d["predictions_s"]["5 km"] - 2550 * 0.5 ** 1.06) < 1
    _, d = run_in("running-calculators", "athlete_calc.py", "vdot", "--result", "10k=42:30")
    assert 47.5 < d["vdot"] < 49.5
    _, d = run_in("running-threshold", "athlete_calc.py", "cs", "--result", "1600=5:40", "--result", "5k=19:50")
    assert 3.9 < d["critical_speed_ms"] < 4.1 and 150 < d["d_prime_m"] < 350
    _, d = run_in("running-calculators", "athlete_calc.py", "sweat", "--pre-kg", "72.4", "--post-kg", "71.3",
                  "--duration", "1:00:00", "--drink-l", "0.5")
    assert abs(d["sweat_rate_l_per_h"] - 1.6) < 1e-6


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
