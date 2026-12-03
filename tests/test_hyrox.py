#!/usr/bin/env python3
"""End-to-end checks on synthetic samples. Run: python tests/test_hyrox.py (or pytest)."""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples")
SCRIPTS = os.path.join(ROOT, "skills", "hyrox-format", "hyrox-sim-progress", "scripts")


def setup_module(_=None):
    if not os.path.exists(os.path.join(SAMPLES, "hyrox_splits_sim2.csv")):
        subprocess.run([sys.executable, os.path.join(ROOT, "tests", "make_samples.py"), SAMPLES], check=True,
                       capture_output=True)


def run(script, *args, js=True):
    out = tempfile.mktemp(suffix=".json")
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args] + (["--json", out] if js else []),
                       capture_output=True, text=True)
    return p, (json.load(open(out)) if js and p.returncode == 0 else None)


def s(n):
    return os.path.join(SAMPLES, n)


def test_16_laps():
    p, d = run("hyrox_analyze.py", s("hyrox_sim_16laps.fit"))
    assert p.returncode == 0, p.stderr
    assert [x["name"] for x in d["segments"]][:4] == ["Run 1", "SkiErg", "Run 2", "Sled Push"]
    assert d["run_fade"]["last_vs_first_pct"] > 15


def test_32_laps():
    p, d = run("hyrox_analyze.py", s("hyrox_sim_32laps.tcx"))
    assert d["roxzone"] == "separate" and 400 < d["rox_total"] < 600


def test_strava_laps():
    p, d = run("hyrox_analyze.py", s("strava_hyrox_with_laps.json"))
    assert len([x for x in d["segments"] if x["kind"] == "run"]) == 8


def test_splits_and_compare():
    p, d = run("hyrox_analyze.py", s("hyrox_splits_sim2.csv"))
    assert abs(d["total"] - (84 * 60 + 36)) < 1
    p, _ = run("hyrox_compare.py", s("hyrox_splits_sim1.csv"), s("hyrox_splits_sim2.csv"), js=False)
    assert p.returncode == 0 and "Biggest improvements" in p.stdout


def test_unmappable_laps_explains():
    p, _ = run("hyrox_analyze.py", s("ride_climbs.fit"), js=False)
    assert p.returncode != 0 and "--labels" in p.stderr


def run_in(skill, script, *args):
    out = tempfile.mktemp(suffix=".json")
    p = subprocess.run([sys.executable, os.path.join(ROOT, "skills", "hyrox-format", skill, "scripts", script), *args, "--json", out],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout, json.load(open(out))


def test_pacing_plan():
    _, d = run_in("hyrox-race-pacing-plan", "hyrox_plan.py", "--goal", "1:20:00", s("hyrox_splits_sim1.csv"),
                  s("hyrox_splits_sim2.csv"))
    assert abs(sum(x["plan_s"] for x in d["segments"]) - 4800) < 1 and len(d["segments"]) == 17
    assert abs(d["segments"][-1]["checkpoint_s"] - 4800) < 1 and d["change_vs_latest_pct"] < 0


def test_station_session():
    p = tempfile.mktemp(suffix=".csv")
    open(p, "w").write("set,exercise,reps,distance,time,rest\n1,Wall balls,25,,1:05,0:45\n1,SkiErg,,500,1:52,1:00\n"
                       "2,Wall balls,25,,1:09,0:45\n2,SkiErg,,500,1:55,1:00\n3,Wall balls,25,,1:14,\n")
    _, d = run_in("hyrox-station-session", "station_session.py", p)
    wb = d["exercises"][0]
    assert d["sets"] == 5 and wb["sets"] == 3 and abs(wb["last_vs_first_pct"] - (74 - 65) / 65 * 100) < 0.01
    assert d["exercises"][1]["unit"] == "per 500 m"


VENUE = """item,kind,where,detail,source
Start,start,bottom left corner,,map
Running track,run,outer loop around the hall,counter-clockwise,inferred
Roxzone in,rox_in,centre left,,map
Roxzone out,rox_out,centre right,,map
1 SkiErg,station,centre lane top,,map
2 Sled Push,station,centre lane,,map
3 Sled Pull,station,centre lane,,map
4 Burpee Broad Jumps,station,right lane,,map
5 Row,station,right lane,,map
6 Farmers Carry,station,top right,,map
7 Sandbag Lunges,station,top lane,,map
Water,water,next to Roxzone out,,map
Finish,finish,bottom right,,map
"""


def test_race_briefing():
    d = tempfile.mkdtemp()
    venue, event, plan = (os.path.join(d, n) for n in ("venue.csv", "event.csv", "plan.json"))
    open(venue, "w").write(VENUE)
    open(event, "w").write("key,value,source\nCheck-in,opens 60 min before your wave,event\n")
    subprocess.run([sys.executable, os.path.join(ROOT, "skills", "hyrox-format", "hyrox-race-briefing", "scripts",
                    "hyrox_plan.py"), "--goal", "1:20:00", s("hyrox_splits_sim1.csv"), "--json", plan], check=True,
                   capture_output=True)
    out, r = run_in("hyrox-race-briefing", "race_briefing.py", venue, "--event", event, "--plan", plan,
                    "--wave", "10:40", "--arrive", "60")
    assert r["stations_missing"] == ["Wall Balls"] and r["standard_order"] and not r["problems"]
    segs = [w["segment"] for w in r["walkthrough"]]
    assert segs[0] == "Start" and segs[-1] == "Finish" and segs.count("Roxzone in") == 8
    assert any("laps" in q for q in r["open_questions"]) and any("Wall Balls" in q for q in r["open_questions"])
    assert r["timeline"]["Arrive"] == "09:40" and r["timeline"]["Planned finish"] == "12:00"
    assert "(inferred)" in out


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
