# Athlete Skills

**Turn Claude into your Sport Analyst.**

Free add-ons for Claude and other AI assistants. Share a workout, Strava activity, notes or screenshot. The skills handle the math; your AI explains what it means.

Website: https://pietropavesi.github.io/athlete-skills/ (one page per skill, guides, stories and FAQ)

## How it works

1. **Install** a skill, a whole sport, or everything (see [Install](#install)).
2. **Share** your data: a watch file, a Strava activity, a screenshot or photo, or plain text. Add what you're training for and anything that matters, such as your goal, the conditions or how you felt.
3. **Call** the skill by asking your question in plain words, or by naming it. The assistant runs its scripts on your data.
4. **Ask** follow-up questions. The assistant explains the results and says where each number came from.

## Scripts compute. AI explains.

- **Numbers you can trust.** Every pace, split and watt comes from code that gives the same answer every time. The assistant never guesses a number it can calculate.
- **Your data, your questions.** Made for one athlete looking at their own training. Not a coaching platform.
- **Any input.** Watch files, Strava, screenshots, photos of a machine display or results page, or splits typed as text. Values read from images are shown to you to confirm first.
- **Works where you already are.** Built on the open [Agent Skills](https://agentskills.io) format. Use it in Claude today, and in other assistants that support Agent Skills or can run Python.

## Sports

One repository, one plugin per sport. 17 skills today. Install only the sport you need, a single skill, or everything.

| Sport | Skills | Website | Details |
|---|---|---|---|
| Running | 6: session review, intervals and plan vs actual, training load, threshold, race review, calculators | [running](https://pietropavesi.github.io/athlete-skills/running/) | [skills/running](skills/running) |
| Cycling | 6: ride review, climbs, power profile, training load, indoor workout check, calculators | [cycling](https://pietropavesi.github.io/athlete-skills/cycling/) | [skills/cycling](skills/cycling) |
| Hyrox-format racing | 5: race review, sim progress, race pacing plan, station sessions, race-day briefing | [hyrox-format](https://pietropavesi.github.io/athlete-skills/hyrox-format/) | [skills/hyrox-format](skills/hyrox-format) |
| Swimming, triathlon, strength | | | Planned |

## All skills

| Sport | Skill | What it does | Download |
|---|---|---|---|
| Running | [Session review](https://pietropavesi.github.io/athlete-skills/running/running-session-review/) | Everything about one run: how the splits went, how even your pacing was, how hilly it was in effort terms, and whether your heart rate drifted on a steady run. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-session-review.zip) |
| Running | [Intervals and plan vs actual](https://pietropavesi.github.io/athlete-skills/running/running-intervals/) | Finds your reps and recoveries automatically, then shows how consistent they were. Tell it the workout you planned and it checks every step against its target. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-intervals.zip) |
| Running | [Training load](https://pietropavesi.github.io/athlete-skills/running/running-training-load/) | Looks across weeks of running to show whether your volume and load are building steadily, jumping, or dropping. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-training-load.zip) |
| Running | [Threshold pace](https://pietropavesi.github.io/athlete-skills/running/running-threshold/) | Estimates the pace you could hold for roughly 30 to 60 minutes, from hard efforts in your files or from two or more recent race results. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-threshold.zip) |
| Running | [Race review](https://pietropavesi.github.io/athlete-skills/running/running-race-review/) | Shows where a race was won or lost: at each split, how far ahead or behind an even run at your goal pace you were, and how pace and heart rate changed by quarter. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-race-review.zip) |
| Running | [Calculators](https://pietropavesi.github.io/athlete-skills/running/running-calculators/) | Quick what-if numbers with published formulas, each named in the answer. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-calculators.zip) |
| Cycling | [Ride review](https://pietropavesi.github.io/athlete-skills/cycling/ride-review/) | The whole ride at a glance: where the time went on climbs, flats and descents, how much you pedalled vs coasted, and your cadence. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/ride-review.zip) |
| Cycling | [Climb analysis](https://pietropavesi.github.io/athlete-skills/cycling/climb-analysis/) | Finds every climb in a ride and shows how you paced it. Give it several rides on the same roads and it compares the same climbs over time. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/climb-analysis.zip) |
| Cycling | [Power profile](https://pietropavesi.github.io/athlete-skills/cycling/power-profile/) | Your best power for every duration in a ride, an FTP estimate, and how hard the ride was relative to your FTP. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/power-profile.zip) |
| Cycling | [Training load](https://pietropavesi.github.io/athlete-skills/cycling/cycling-training-load/) | Tracks fitness, fatigue and form over weeks, so you can see whether you're building, carrying fatigue or fresh for an event. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/cycling-training-load.zip) |
| Cycling | [Indoor workout check](https://pietropavesi.github.io/athlete-skills/cycling/indoor-workout-check/) | Lays your planned workout over what you actually rode, step by step, and shows whether you held each target. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/indoor-workout-check.zip) |
| Cycling | [Calculators](https://pietropavesi.github.io/athlete-skills/cycling/cycling-calculators/) | Quick cycling numbers with published formulas, each named in the answer. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/cycling-calculators.zip) |
| Hyrox-format | [Race review](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-race-review/) | Breaks a race or sim into every run, station and Roxzone, shows how your runs faded, and which stations cost you most on the next run. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-race-review.zip) |
| Hyrox-format | [Sim progress](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-sim-progress/) | Compares any number of your races and sims segment by segment, oldest first. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-sim-progress.zip) |
| Hyrox-format | [Race pacing plan](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-race-pacing-plan/) | Turns your goal time into target splits and checkpoints, using your own past races' proportions instead of other people's averages. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-race-pacing-plan.zip) |
| Hyrox-format | [Station session](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-station-session/) | Reviews a station or strength-endurance workout from your notes, a whiteboard photo or watch laps. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-station-session.zip) |
| Hyrox-format | [Race briefing](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-race-briefing/) | Turns the venue map you upload and the event information you paste into a race-day plan: what happens where, what to check and when. | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-race-briefing.zip) |

## Install

**Claude Code** (one sport at a time):
```
/plugin marketplace add PietroPavesi/athlete-skills
/plugin install running@athlete-skills
```
Use `cycling@athlete-skills` or `hyrox-format@athlete-skills` for the other sports.

**Claude apps (claude.ai, desktop):** download a skill zip and upload it under Settings > Capabilities > Skills. Code execution must be on. The app takes one skill zip at a time.

| Download | What's inside |
|---|---|
| `<skill>.zip` | One skill. Links in the table above, on each skill's page, or in the [latest release](https://github.com/PietroPavesi/athlete-skills/releases/latest) |
| [running-skills.zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-skills.zip), [cycling-skills.zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/cycling-skills.zip), [hyrox-format-skills.zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-format-skills.zip) | Every skill zip of one sport |
| [athlete-skills-all.zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/athlete-skills-all.zip) | All 17 skill zips, in one folder per sport |

The same downloads are in the Download menu at the top of the website.

**Other coding agents** ([skills CLI](https://github.com/vercel-labs/skills) from Vercel Labs):
```
npx skills add PietroPavesi/athlete-skills --skill running-race-review
npx skills add PietroPavesi/athlete-skills --list
```

## Repository layout

```
.claude-plugin/marketplace.json   the plugin marketplace: one plugin per sport
skills/<sport>/                   a plugin: README, .claude-plugin/plugin.json and one folder per skill
skills/<sport>/<skill>/           SKILL.md, scripts/, reference/ (what gets installed or zipped)
src/common/                       shared parser, lap tables, calculators, plan checker, privacy trim, input guide
src/scripts/                      sport scripts
tools/sync.py                     copies src/ into every skill folder
tools/build_zips.py               builds dist/<skill>.zip, dist/<sport>-skills.zip and dist/athlete-skills-all.zip
tools/build_pages.py              builds the website pages (home, sports, one page per skill, About, FAQ, ...)
tools/site_data.py, site_skills.py, site_pages.py   website content
tests/                            synthetic sample generator and end-to-end tests (python tests/run_all.py)
index.html, assets/, <sport>/     the website (GitHub Pages); <sport>/<skill>/ holds each skill's page
```

Edit `src/`, never the copies inside `skills/`. Then run `python tools/sync.py` and `python tests/run_all.py`. For website changes, edit the `tools/site_*.py` files and run `python tools/build_pages.py`. A release with one zip per skill is published when the version in `.claude-plugin/marketplace.json` changes.

## Notes

- Training insight only, never medical advice.
- Strava's [API Agreement](https://www.strava.com/legal/api) does not allow using Strava data to train AI models. These skills only analyse your own data on request.
- Independent project. Not affiliated with Strava, HYROX or any assistant provider. "Hyrox" only describes the race format.
- The race briefing skill does not browse the HYROX website, because its terms don't allow automated access or AI use. You paste or screenshot your event information instead.
- Earlier versions lived in separate repositories per sport (athlete-skills-running, -cycling, -hyrox-format). Those are archived; this repository replaces them.

## Licence

[MIT](LICENSE). Use it, change it, share it; keep the copyright notice.

Not covered by MIT: the photos (`assets/hero-*` for running, cycling and Hyrox-format, also used in `assets/og.jpg`) are © Pietro, all rights reserved. The fonts in `assets/fonts` (Inter, JetBrains Mono) are under the SIL Open Font License 1.1.
