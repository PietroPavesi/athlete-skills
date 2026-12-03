# Athlete Skills: Cycling

**Sport skills that help you understand your own riding.**

Athlete Skills: Cycling is a set of [Agent Skills](https://agentskills.io) for AI assistants. Each skill teaches the assistant one kind of cycling analysis. Give it a ride file, your Strava data, a screenshot or a few lines of text, and it works out the numbers with small Python scripts, then explains what they mean for your riding.

It is built for one rider looking at their own data. It is not a coaching platform and it does not give medical advice.

> Status: early. Every skill below has working scripts tested on synthetic data (v0.3). Each skill has its own page on the [website](https://pietropavesi.github.io/athlete-skills/cycling/). Real-world files from more devices will shake out edge cases: please open an issue if something looks wrong.

## How it works

1. **You share your data**: a file, Strava, a screenshot or photo, or text.
2. **The assistant turns it into numbers it can trust.** Files and Strava data are parsed by scripts. Screenshots, photos and text are transcribed into a table, which the assistant shows you to confirm before using it.
3. **Scripts compute every metric.** Same input, same answer, every time. The assistant never estimates a number it can calculate.
4. **The assistant explains** the two or three things that matter, in plain language, and says where each number came from.

## Skills

| Skill | What it answers | Download |
|---|---|---|
| [`ride-review`](https://pietropavesi.github.io/athlete-skills/cycling/ride-review/) | How did this ride go? Distance, moving time, speed, elevation, time and effort on climbs, flats and descents, coasting vs pedalling, cadence | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/ride-review.zip) |
| [`climb-analysis`](https://pietropavesi.github.io/athlete-skills/cycling/climb-analysis/) | How did I ride the climbs? Detects each climb (length, gain, average and max grade), time, VAM, power and W/kg, first-half vs second-half pacing, and the same climbs across rides | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/climb-analysis.zip) |
| [`power-profile`](https://pietropavesi.github.io/athlete-skills/cycling/power-profile/) | What can I hold, and what's my FTP? Best power from 5 seconds to 60 minutes, FTP estimate, Normalized Power, variability, intensity factor, TSS, time in power zones | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/power-profile.zip) |
| [`cycling-training-load`](https://pietropavesi.github.io/athlete-skills/cycling/cycling-training-load/) | Am I fresh or tired? TSS per ride, weekly load, fitness, fatigue and form (42-day and 7-day weighted load), ramp rate | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/cycling-training-load.zip) |
| [`indoor-workout-check`](https://pietropavesi.github.io/athlete-skills/cycling/indoor-workout-check/) | Did I do the workout as planned? Each step's target vs actual power or heart rate, time in range, steps on target, fade across efforts | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/indoor-workout-check.zip) |
| [`cycling-calculators`](https://pietropavesi.github.io/athlete-skills/cycling/cycling-calculators/) | Quick numbers: FTP from a 20-minute, 8-minute, 60-minute or ramp test, power zones with W/kg, TSS, speed conversion, sweat rate | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/cycling-calculators.zip) |

## What you can give it

| Input | Examples | How it is used |
|---|---|---|
| Activity files | `.fit` (best: carries power and cadence), `.gpx`, `.tcx`, `.csv` | Parsed and cleaned by the scripts |
| Strava | Through the Strava connector in your assistant | Streams and laps are saved to a file, then parsed. If Strava says power is estimated rather than from a power meter, power analysis is skipped |
| Screenshots and photos | Bike computer summary pages, Strava or Garmin Connect lap tables, a power curve from your training app, a trainer app's workout summary | Values are read into a table and confirmed with you. Unreadable values are left blank, never guessed |
| Text | "20 min at 255 W average, then 4 x 5 min at 290 W", or pasted lap data | Turned into the same table format |

Screenshots and text give fewer details than a file. The assistant tells you which metrics it can't compute from them (for example Normalized Power needs second-by-second power).

## Install

**Claude Code:**
```
/plugin marketplace add PietroPavesi/athlete-skills
/plugin install cycling@athlete-skills
```
This installs only the cycling skills. From a terminal: `claude plugin marketplace add PietroPavesi/athlete-skills`, then `claude plugin install cycling@athlete-skills`.

**Claude apps (claude.ai, desktop):** download one skill's zip (links in the table above, or the [latest release](https://github.com/PietroPavesi/athlete-skills/releases/latest); [cycling-skills.zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/cycling-skills.zip) holds them all, but the app takes one skill zip at a time) and upload it under Settings > Capabilities > Skills. Code execution must be on. Or add `PietroPavesi/athlete-skills` as a plugin marketplace under Customize > Plugins.

**Other coding agents** (through the open-source [skills CLI](https://github.com/vercel-labs/skills) from Vercel Labs, Node.js 22 or later):
```
npx skills add PietroPavesi/athlete-skills --skill power-profile
```
Repeat `--skill` for more, or use `--list` to see every skill in the library.

**Any assistant that runs Python:** upload a skill folder and ask it to follow `SKILL.md`.

## Try it

- "Here's my Sunday ride. Did I start the long climb too hard?"
- "What's my FTP estimate from this ride, and how long did I spend in each zone?"
- "Screenshot of my Zwift workout summary. Did I hold the target power on the intervals?"
- "How much of this ride was I coasting?"

## Methods

| Metric | Method |
|---|---|
| Terrain split | Altitude smoothed over 200 m; each 100 m classed as climb (2.5% or steeper), descent or flat. The threshold is adjustable |
| Climb detection | Climbing stretches of at least 500 m and 25 m gain, allowing short easings |
| VAM | Vertical metres climbed per hour |
| Normalized Power | 30-second rolling average of power, fourth-power mean, fourth root |
| FTP estimate | 95% of best 20-minute power. Fair only if those 20 minutes were a hard, steady effort |
| Intensity factor, TSS | Normalized Power / FTP; TSS from duration, NP and FTP |
| Power zones | Coggan's 7 zones, as a percentage of FTP |
| Coasting | Moving with cadence (or power, if no cadence sensor) near zero |
| Same climb across rides | Climbs matched by start and finish position (within 150 m), or by length and gain without GPS |
| Fitness, fatigue, form | Daily load averaged with 42-day and 7-day exponential weighting (Banister's impulse-response model, as used for CTL, ATL and TSB); form = fitness minus fatigue; ramp = weekly change in fitness |
| Plan vs actual | Device laps when their count matches the plan; otherwise the plan is laid over the file and each hard/easy boundary snaps to the sharpest nearby change in power. Time in range uses 3-second power |
| FTP from tests | 95% of a 20-minute test, 90% of an 8-minute test, 75% of the best minute in a 1-minute-step ramp test. Population averages, labelled as estimates |

## Privacy

Ride files show where you live and train. The scripts never print coordinates, and every skill can blank GPS near your start, finish or home before you share anything. Your data stays in your assistant's sandbox; the skills don't send it anywhere.

## Strava

Using the Strava connector to analyse your own data is fine. Strava's [API Agreement](https://www.strava.com/legal/api) does not allow using Strava data to train AI or machine-learning models. These skills don't do that, and you shouldn't use them to build training datasets from Strava data.

## Limits

- Training insight only. Not medical advice. Pain, numbness or heart symptoms belong with a doctor or physio.
- FTP and zones are training estimates, not lab results.
- Without a power meter, there are no power metrics. The skills don't estimate power from speed.
- Indoor and virtual rides: grade and speed come from the app, not the road.

## Part of Athlete Skills

This folder is one sport in the [Athlete Skills](https://github.com/PietroPavesi/athlete-skills) library. All sports share the same file parser in `src/common/`. See the main README for how the repository is organised.

## Contributing

Issues and pull requests are welcome, especially sample files from devices we haven't tested (remove GPS first) and corrections to the methods.

## Licence

[MIT](../../LICENSE). Use it, change it, share it; keep the copyright notice.
