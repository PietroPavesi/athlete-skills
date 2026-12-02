#!/usr/bin/env python3
"""Generate the per-sport pages from one template. Run: python tools/build_pages.py"""
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GH = "https://github.com/PietroPavesi"

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="claude:viewport-fit-sides" content="cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700&family=Barlow:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<header class="nav"><div class="wrap">
  <a class="brand" href="../index.html"><i></i>Athlete Skills</a>
  <nav><a href="../running/index.html">Running</a><a href="../cycling/index.html">Cycling</a><a href="../hyrox-format/index.html">Hyrox-format</a><a href="{repo}">GitHub</a></nav>
</div></header>
<main>
"""

FOOT = """</main>
<footer class="band"><div class="wrap">
  <div><a class="brand" href="../index.html"><i></i>Athlete Skills</a><p class="small mt">Sport skills for AI assistants. Independent project. Not affiliated with Strava, HYROX or any assistant provider.</p></div>
  <div><h3>Sports</h3><ul><li><a href="../running/index.html">Running</a></li><li><a href="../cycling/index.html">Cycling</a></li><li><a href="../hyrox-format/index.html">Hyrox-format</a></li></ul></div>
  <div><h3>Code</h3><ul><li><a href="{gh}/athlete-skills-running">athlete-skills-running</a></li><li><a href="{gh}/athlete-skills-cycling">athlete-skills-cycling</a></li><li><a href="{gh}/athlete-skills-hyrox-format">athlete-skills-hyrox-format</a></li></ul></div>
  <div><h3>About</h3><ul><li><a href="https://agentskills.io">Agent Skills format</a></li><li><a href="https://www.strava.com/legal/api">Strava API terms</a></li><li><a href="{gh}/athlete-skills/blob/main/LICENSE">MIT licence</a></li></ul></div>
</div></footer>
<script>
{{
  document.querySelectorAll('.prompt button').forEach(b=>b.addEventListener('click',async()=>{{
    const t=b.parentElement.querySelector('span').textContent;
    try{{await navigator.clipboard.writeText(t);b.textContent='Copied';}}catch(e){{b.textContent='Select and copy';}}
    setTimeout(()=>{{b.textContent='Copy';}},1800);
  }}));
}}
</script>
</body>
</html>
"""

INPUTS = [
    ("Files", "FIT, GPX, TCX or CSV exported from your watch, bike computer or app."),
    ("Strava", "Through the Strava connector in your assistant. Your own activities only."),
    ("Screenshots and photos", "Watch screens, lap tables, machine displays, results pages. Values are read into a table you confirm; unreadable ones stay blank."),
    ("Text", "Splits or a workout typed or pasted in plain words."),
]


def esc(s):
    return html.escape(s, quote=True)


def page(p):
    repo = f"{GH}/{p['repo']}"
    out = [HEAD.format(title=esc(p["title"]), desc=esc(p["desc"]), repo=repo)]
    out.append(f"""<section class="band"><div class="wrap hero">
  <div class="crumb"><a href="../index.html">Home</a> / {esc(p['name'])}</div>
  <h1>{p['h1']}</h1>
  <p><span class="tag live">v0.2, MIT licence</span></p>
  <p class="lede">{esc(p['lede'])}</p>
  <div class="ctas"><a class="btn solid" href="#install">Install the skills</a><a class="btn" href="{repo}">GitHub repository</a></div>
  <div class="answer" aria-label="Example analysis">
    <div class="chart"><p class="cap">{esc(p['pic_cap'])}</p>{p['picture']}</div>
    <div class="says"><p class="cap">What your assistant tells you</p><ul>
      {''.join(f'<li><strong>{esc(a)}</strong>{esc(b)}</li>' for a, b in p['findings'])}
    </ul><p class="note">Example output from a synthetic test file.</p></div>
  </div>
  {('<p class="note">' + esc(p['disclaimer']) + '</p>') if p.get('disclaimer') else ''}
</div></section>
""")
    out.append('<section class="band tint"><div class="wrap"><h2>Skills in this repository</h2><div class="skills mt">')
    for code, text, status in p["skills"]:
        cls = "tag live" if status.startswith("v0.") else "tag"
        out.append(f'<div class="skill"><code>{esc(code)}</code><p>{esc(text)}</p><span class="{cls}">{esc(status)}</span></div>')
    out.append("</div></div></section>")
    out.append('<section class="band"><div class="wrap"><h2>What you can give it</h2><div class="inputs mt">')
    for h, t in INPUTS:
        out.append(f"<div><h3>{esc(h)}</h3><p>{esc(t)}</p></div>")
    out.append(f'</div><p class="note">{esc(p["input_note"])}</p>')
    out.append('<h2 class="mt">Try asking</h2><div class="prompts mt">')
    for q in p["prompts"]:
        out.append(f'<div class="prompt"><span>{esc(q)}</span><button type="button">Copy</button></div>')
    out.append("</div></div></section>")
    rp = p["repo"]
    cmds = [("Claude Code", f"/plugin install {rp} --marketplace PietroPavesi/{rp}"),
            ("Claude Code, from a terminal", f"claude plugin install {rp} --marketplace PietroPavesi/{rp}"),
            ("Other coding agents (skills CLI)", f"npx skills add PietroPavesi/{rp}")]
    rows = "".join(f'<p class="cmdlabel">{esc(l)}</p><div class="prompt cmd"><span>{esc(c)}</span><button type="button">Copy</button></div>' for l, c in cmds)
    out.append(f"""<section class="band red" id="install"><div class="wrap split">
  <div><h2>Install in one line</h2><p class="mt">Free and open source. Copy the command for the tool you use.</p></div>
  <div>
    {rows}
    <h3 class="mt">Claude apps (claude.ai, desktop)</h3><p>Add <code>PietroPavesi/{rp}</code> as a plugin marketplace under Customize, Plugins, Add marketplace. Or download a skill zip from the <a href="{repo}/releases">releases page</a> and upload it under Settings, Capabilities, Skills. Code execution must be on.</p>
    <h3>Any assistant that runs Python</h3><p>Upload a skill folder and ask it to follow <code>SKILL.md</code>.</p>
  </div>
</div></section>
""")

    out.append('<section class="band"><div class="wrap split"><div><h2>Methods</h2><p class="mt lede">Every method is written down, so you can check it.</p></div><div class="scroll"><table><thead><tr><th>Metric</th><th>How it is computed</th></tr></thead><tbody>')
    for m, how in p["methods"]:
        out.append(f"<tr><td>{esc(m)}</td><td>{esc(how)}</td></tr>")
    out.append('</tbody></table></div></div></section>')
    out.append('<section class="band tint"><div class="wrap split"><div><h2>Questions</h2></div><div class="faq">')
    for q, a in p["faq"] + COMMON_FAQ:
        out.append(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>")
    out.append("</div></div></section>")
    out.append(FOOT.format(gh=GH))
    return "".join(out)


COMMON_FAQ = [
    ("Is this medical advice?", "No. The skills give training insight only. If something hurts or your heart rate behaves strangely, talk to a doctor or physio."),
    ("Where does my data go?", "The scripts run inside your assistant's code sandbox and send nothing anywhere else. They never print GPS coordinates, and can blank GPS near your home before you share a file."),
    ("Can I use Strava data?", "Yes, for analysing your own activities. Strava's API terms do not allow using its data to train AI models, which these skills don't do."),
]

# ---------------------------------------------------------------- running
splits = [321, 320, 321, 322, 320, 321, 322, 321, 321, 322, 321, 322, 321]
hr = [148, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 161]
run_pic = '<div class="bars">' + "".join(
    f'<div class="bar"><span>Km {i + 1}</span><b style="width:{(h - 120) / 45 * 100:.0f}%"></b><span>{s // 60}:{s % 60:02d} · {h} bpm</span></div>'
    for i, (s, h) in enumerate(zip(splits, hr))) + "</div>"

RUN = dict(
    slug="running", repo="athlete-skills-running", name="Running", title="Athlete Skills: Running",
    desc="Sport skills that help AI assistants analyse your own runs: splits, intervals and plan vs actual, race review, load, threshold pace and calculators.",
    h1="Running", lede="Splits, intervals against your plan, race pacing, training load, threshold pace and quick calculators, worked out from your own runs.",
    pic_cap="Sunday long run, 13 km. Heart rate per km (bars start at 120 bpm), with pace",
    picture=run_pic,
    findings=[("Pacing score 98 out of 100", "Every km within a couple of seconds of 5:21."),
              ("Heart-rate drift 3.4%", "Heart rate rose from about 153 to 158 bpm at the same pace between the two halves."),
              ("No threshold estimate", "There were no hard efforts in this run, so the skill says so instead of guessing.")],
    skills=[("running-session-review", "How did this run go? Splits, moving time, pacing score, grade-adjusted pace, heart-rate drift, best efforts, cadence.", "v0.2"),
            ("running-intervals", "Finds work and recovery blocks, rep pace, consistency, fade and heart-rate recovery, and checks every step against your planned workout.", "v0.2"),
            ("running-training-load", "Weekly distance, time and load, 7-day vs 4-week load ratio, monotony, pace and efficiency trends.", "v0.2"),
            ("running-threshold", "Critical speed from your best efforts in files, or from two or more race results, plus VDOT.", "v0.2"),
            ("running-race-review", "Result vs goal, time ahead or behind goal pace at every split, halves, pace and heart rate by quarter, fade.", "v0.2"),
            ("running-calculators", "Pace conversion, race prediction, critical speed, VDOT, heart-rate zones, training stress, sweat rate.", "v0.2")],
    input_note="A screenshot or a typed split list gives fewer details than a file. The assistant tells you which metrics need second-by-second data, like heart-rate drift.",
    prompts=["Here's this morning's FIT file. How even were my intervals?",
             "Using my Strava runs from the last 8 weeks, is my load building too fast?",
             "This is a photo of my treadmill screen after the tempo run. What was my pace per km?",
             "My splits were 4:45, 4:41, 4:50, 4:58, 5:06. Did I go out too fast?",
             "Here's my half marathon. I wanted 1:45. Where did it go wrong?",
             "I ran 5k in 20:10 and 10k in 42:30. What could I run for a half?"],
    methods=[("Interval detection", "Device laps when they alternate fast and slow, otherwise a two-group split of smoothed speed. Boundaries within about 10 seconds."),
             ("Pacing score", "100 minus 10 x the variation of split pace (%). Our own rule of thumb, not a standard."),
             ("Grade-adjusted pace", "Energy cost of running on slopes from Minetti et al. (2002)."),
             ("Heart-rate drift", "Speed per heartbeat in the first vs second half of the steady part, after a 10-minute warm-up."),
             ("Threshold estimate", "Critical speed from best 3-minute and 12-minute efforts. Only as good as how hard those were."),
             ("Training load", "Strava relative effort, or Edwards TRIMP with your max heart rate, or moving minutes."),
             ("Plan vs actual", "Device laps when they match the plan; otherwise each work/rest boundary snaps to the sharpest nearby change in speed."),
             ("Race review", "Splits scaled to the race distance, compared with an even run at goal pace."),
             ("Race prediction", "Riegel's formula, or your own exponent fitted to two or more results."),
             ("Critical speed from races", "Linear distance-time model fitted to your results."),
             ("VDOT", "Daniels and Gilbert (1979) equations."),
             ("Heart-rate zones", "50 to 100% of max heart rate, or of heart-rate reserve (Karvonen).")],
    faq=[("Does it work with treadmill runs?", "Yes, from the file or a photo of the screen. Treadmill distance depends on calibration, so pace is only as accurate as the machine.")],
)

# ---------------------------------------------------------------- cycling
segs = [(10, 0), (5.1, .059), (5.0, -.06), (8, 0), (2.1, .075), (2.2, -.07), (2.2, 0)]
pts, d, a = [(0, 120)], 0.0, 120.0
for L, g in segs:
    d += L
    a += L * 1000 * g
    pts.append((d, a))
D, amin, amax = pts[-1][0], 100, 450


def xy(p):
    return p[0] / D * 1000, 200 - (p[1] - amin) / (amax - amin) * 190


line = " ".join(f"{x:.1f},{y:.1f}" for x, y in map(xy, pts))
climbs = ""
for i in (1, 4):
    x0, _ = xy(pts[i])
    x1, _ = xy(pts[i + 1])
    climbs += f'<rect x="{x0:.1f}" y="0" width="{x1 - x0:.1f}" height="200" fill="var(--tint)"/>'
cyc_pic = (f'<div class="profile"><svg viewBox="0 0 1000 200" preserveAspectRatio="none" aria-hidden="true">{climbs}'
           f'<polygon points="0,200 {line} 1000,200" fill="var(--blue)" opacity=".18"/>'
           f'<polyline points="{line}" fill="none" stroke="var(--blue)" stroke-width="3" vector-effect="non-scaling-stroke"/>'
           f'</svg></div><div class="legend"><span><i style="background:var(--tint);border:1px solid var(--line)"></i>Detected climbs</span>'
           f'<span>Climb 1 starts at 9.9 km</span><span>Climb 2 starts at 28.0 km</span></div>')

CYC = dict(
    slug="cycling", repo="athlete-skills-cycling", name="Cycling", title="Athlete Skills: Cycling",
    desc="Sport skills that help AI assistants analyse your own rides: climbs, power, FTP, training load, structured workouts and calculators.",
    h1="Cycling", lede="Climbs and how you paced them, your power profile and FTP, fitness and fatigue over weeks, and how your trainer workouts matched the plan.",
    pic_cap="Saturday ride, 34.5 km, 464 m climbing. Elevation profile",
    picture=cyc_pic,
    findings=[("Climb 1: 5.1 km at 5.9%", "255 W average, 255 W in the first half and 254 W in the second. Evenly paced."),
              ("Climb 2: 2.1 km at 7.5%", "Climbed at 805 vertical metres per hour, 274 W."),
              ("Coasting 12% of moving time", "All of it on the descents. FTP estimate 242 W from the best 20 minutes.")],
    skills=[("ride-review", "Distance, moving time, speed, elevation, time on climbs, flats and descents, coasting and cadence.", "v0.2"),
            ("climb-analysis", "Each climb's length, gain, grade, time, VAM, power and pacing, and the same climbs compared across rides.", "v0.2"),
            ("power-profile", "Best power from 5 seconds to 60 minutes, FTP estimate, Normalized Power, intensity factor, TSS, zones.", "v0.2"),
            ("cycling-training-load", "TSS per ride, weekly load, fitness, fatigue and form, ramp rate.", "v0.2"),
            ("indoor-workout-check", "Each step's target vs actual power, time in range, steps on target and fade, from a file or a screenshot.", "v0.2"),
            ("cycling-calculators", "FTP from a 20-minute, 8-minute or ramp test, power zones with W/kg, TSS, sweat rate.", "v0.2")],
    input_note="Normalized Power and climb pacing need second-by-second data from a file or Strava. From a screenshot the assistant works with the totals it can read.",
    prompts=["Here's my Sunday ride. Did I start the long climb too hard?",
             "What's my FTP estimate from this ride, and how long was I in each zone?",
             "Screenshot of my trainer workout summary. Did I hold the target power?",
             "How much of this ride was I coasting?",
             "Here are my rides from the last two months with FTP 250. Am I fresh for Sunday's race?"],
    methods=[("Terrain split", "Altitude smoothed over 200 m; each 100 m classed as climb (2.5% or steeper), descent or flat."),
             ("Climbs", "Climbing stretches of at least 500 m and 25 m gain, allowing short easings."),
             ("Normalized Power", "30-second rolling average of power, fourth-power mean, fourth root."),
             ("FTP estimate", "95% of best 20-minute power. Fair only after a hard, steady 20 minutes."),
             ("Power zones", "Coggan's 7 zones as a share of FTP."),
             ("Coasting", "Moving with cadence, or power without a cadence sensor, near zero."),
             ("Fitness, fatigue, form", "Daily load with 42-day and 7-day exponential weighting (Banister's model); form = fitness minus fatigue."),
             ("Plan vs actual", "Steps matched by laps or by the sharpest change in power; time in range uses 3-second power."),
             ("FTP from tests", "95% of 20 minutes, 90% of 8 minutes, 75% of the best ramp minute. Population averages.")],
    faq=[("I don't have a power meter. Is it still useful?", "Yes: terrain, climbs with speed and VAM, heart rate and cadence. The skills don't estimate power from speed.")],
)

# ---------------------------------------------------------------- hyrox
times = [285, 270, 294, 200, 303, 260, 312, 330, 321, 285, 330, 110, 339, 300, 348, 400]
hy_pic = ('<div class="strip" aria-hidden="true">' + "".join(
    f'<span class="{"st" if i % 2 else ""}" style="height:{t / 400 * 100:.0f}%"></span>' for i, t in enumerate(times)) +
    '</div><div class="legend"><span><i style="background:var(--blue)"></i>Runs 1 to 8</span>'
    '<span><i style="background:var(--red)"></i>Stations, SkiErg to wall balls</span></div>')

HYX = dict(
    slug="hyrox-format", repo="athlete-skills-hyrox-format", name="Hyrox-format", title="Athlete Skills: Hyrox-format",
    desc="Sport skills that help AI assistants analyse your own Hyrox-format races and sims: runs, stations, Roxzone, progress, pacing plans and station sessions.",
    h1="Hyrox-format racing", lede="Every run, station and Roxzone, your progress across sims, a pacing plan for your goal time and your station sessions, from watch laps, Strava, a photo or typed splits.",
    pic_cap="Saturday sim, 16 laps. Time per segment",
    picture=hy_pic,
    findings=[("1:18:07 total, 54% running", "Stations took 35:55; Roxzone was inside the run laps."),
              ("Run fade +22%", "Run 1 took 4:45 and Run 8 5:48, slowing about 9 seconds per run."),
              ("Wall balls was the longest station", "6:40, 19% of station time, about 4 seconds per rep.")],
    skills=[("race-review", "Time per run and station, Roxzone, SkiErg and row pace, wall-ball rate, run fade, which stations slowed the next run.", "v0.2"),
            ("sim-progress", "Compares races and sims segment by segment: biggest improvements, least improved, fade over time.", "v0.2"),
            ("race-pacing-plan", "Target splits and cumulative checkpoints for your goal time, scaled from your own past races and sims.", "v0.2"),
            ("station-session", "Sets, time per rep or per distance, slowdown across sets and work-to-rest ratio, from notes, a photo or watch laps.", "v0.2")],
    input_note="The skills compare you only with your own races, sims and targets. They don't invent typical or elite split times.",
    prompts=["Here's a screenshot of my results page. Where did I lose the most time?",
             "Compare my three sims from this autumn. What improved and what didn't?",
             "These are my watch laps from Saturday's sim. How bad was my run fade?",
             "Run 1 4:31, SkiErg 4:20, Run 2 4:52 ... which station hurts my next run most?",
             "I want to go under 1:20 next month. What splits should I aim for?",
             "Photo of today's whiteboard: 5 rounds of 25 wall balls and 500 m ski. Did I slow down?"],
    methods=[("Run pace", "Run lap time over a nominal 1 km. Indoor GPS distance is shown but not used."),
             ("Station rates", "SkiErg and row per 500 m, wall balls per rep, carries and lunges per 10 m."),
             ("Roxzone", "From separate laps, a Roxzone row, or total time minus all segments."),
             ("Run fade", "Run 8 vs Run 1, trend in seconds per run, first four vs last four."),
             ("Station cost", "How much slower the next run was than your own fade trend predicts."),
             ("Progress", "Segment-by-segment difference between races or sims, oldest first."),
             ("Pacing plan", "Each segment's average share of your past total time, scaled to the goal."),
             ("Station sessions", "Time per rep, per 10 m or per 500 m per set; last vs first set, trend and variation.")],
    faq=[("My watch laps don't match the 16-lap pattern.", "The skill shows your lap list with time, distance and heart rate, and agrees the mapping with you before computing anything.")],
    disclaimer="Independent project, not affiliated with, endorsed by or sponsored by HYROX. The name only describes the race format.",
)

for p in (RUN, CYC, HYX):
    os.makedirs(os.path.join(ROOT, p["slug"]), exist_ok=True)
    with open(os.path.join(ROOT, p["slug"], "index.html"), "w") as f:
        f.write(page(p))
    print("wrote", p["slug"] + "/index.html")
