# Athlete Skills: Running

**Sport skills that help you understand your own running.**

Athlete Skills: Running is a set of [Agent Skills](https://agentskills.io) for AI assistants. Each skill teaches the assistant one kind of running analysis. Give it a watch file, your Strava data, a screenshot or a few lines of text, and it works out the numbers with small Python scripts, then explains what they mean for your training.

It is built for one athlete looking at their own data. It is not a coaching platform and it does not give medical advice.

> Status: early. Every skill below has working scripts tested on synthetic data (v0.3). Each skill has its own page on the [website](https://pietropavesi.github.io/athlete-skills/running/). Real-world files from more devices will shake out edge cases: please open an issue if something looks wrong.

## How it works

1. **You share your data**: a file, Strava, a screenshot or photo, or text.
2. **The assistant turns it into numbers it can trust.** Files and Strava data are parsed by scripts. Screenshots, photos and text are transcribed into a table, which the assistant shows you to confirm before using it.
3. **Scripts compute every metric.** Same input, same answer, every time. The assistant never estimates a number it can calculate.
4. **The assistant explains** the two or three things that matter, in plain language, and says where each number came from.

## Skills

| Skill | What it answers | Download |
|---|---|---|
| [`running-session-review`](https://pietropavesi.github.io/athlete-skills/running/running-session-review/) | How did this run go? Splits, moving vs elapsed time, pacing score, grade-adjusted pace, heart-rate drift (aerobic decoupling), best efforts inside the run, cadence | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-session-review.zip) |
| [`running-intervals`](https://pietropavesi.github.io/athlete-skills/running/running-intervals/) | Did I hit my reps? Finds work and recovery blocks, rep pace and consistency, fade, heart-rate recovery, and checks each step against your planned workout ("6x(800m @3:45/km, 90s jog)") | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-intervals.zip) |
| [`running-training-load`](https://pietropavesi.github.io/athlete-skills/running/running-training-load/) | How is my training going? Weekly distance, time and load, 7-day vs 4-week load ratio, monotony, pace and efficiency trends over weeks | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-training-load.zip) |
| [`running-threshold`](https://pietropavesi.github.io/athlete-skills/running/running-threshold/) | What is my threshold pace right now? Critical speed from your best efforts in files, or from two or more race results, plus VDOT | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-threshold.zip) |
| [`running-race-review`](https://pietropavesi.github.io/athlete-skills/running/running-race-review/) | What happened in my race? Result vs goal, time ahead or behind even goal pace at every split, halves, pace and heart rate by quarter, fade, stops | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-race-review.zip) |
| [`running-calculators`](https://pietropavesi.github.io/athlete-skills/running/running-calculators/) | Quick what-ifs: pace and speed conversion, finish times, race prediction (Riegel), critical speed, VDOT, heart-rate zones, pace-based training stress, sweat rate | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-calculators.zip) |

## What you can give it

| Input | Examples | How it is used |
|---|---|---|
| Activity files | `.fit`, `.gpx`, `.tcx`, `.csv` exported from Garmin, Coros, Polar, Suunto, Apple Health tools, Strava | Parsed and cleaned by the scripts |
| Strava | Through the Strava connector in your assistant | Activity streams and laps are saved to a file, then parsed |
| Screenshots and photos | Watch summary screens, Strava or Garmin Connect lap tables, treadmill displays, a race results page | The assistant reads the values into a table and asks you to confirm them. Unreadable values are left blank, never guessed |
| Text | "6 x 800 m in 3:02, 3:00, 3:05, 2:58, 3:04, 3:01 with 90 s jog", or a pasted split list | Turned into the same table format |

Screenshots and text give fewer details than a file. The assistant tells you which metrics it can't compute from them (for example heart-rate drift needs second-by-second data).

## Install

**Claude Code:**
```
/plugin marketplace add PietroPavesi/athlete-skills
/plugin install running@athlete-skills
```
This installs only the running skills. From a terminal: `claude plugin marketplace add PietroPavesi/athlete-skills`, then `claude plugin install running@athlete-skills`.

**Claude apps (claude.ai, desktop):** download one skill's zip (links in the table above, or the [latest release](https://github.com/PietroPavesi/athlete-skills/releases/latest); [running-skills.zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/running-skills.zip) holds them all, but the app takes one skill zip at a time) and upload it under Settings > Capabilities > Skills. Code execution must be on. Or add `PietroPavesi/athlete-skills` as a plugin marketplace under Customize > Plugins.

**Other coding agents** (through the open-source [skills CLI](https://github.com/vercel-labs/skills) from Vercel Labs, Node.js 22 or later):
```
npx skills add PietroPavesi/athlete-skills --skill running-intervals
```
Repeat `--skill` for more, or use `--list` to see every skill in the library.

**Any assistant that runs Python:** upload a skill folder and ask it to follow `SKILL.md`.

## Try it

- "Here's this morning's FIT file. How even were my intervals?"
- "Using my Strava runs from the last 8 weeks, is my load building too fast?"
- "This is a photo of my treadmill screen after the tempo run. What was my average pace per km?"
- "My splits were 4:45, 4:41, 4:50, 4:58, 5:06. Did I go out too fast?"
- "Here's my half marathon from Sunday. I wanted 1:45. Where did it go wrong?"
- "I ran 5k in 20:10 and 10k in 42:30 this autumn. What could I run for a half?"

## Methods

| Metric | Method |
|---|---|
| Interval detection | Device laps when they alternate fast and slow, otherwise a two-group split of smoothed speed (Otsu's method). Boundaries are accurate to about 10 seconds |
| Pacing score | 100 minus 10 x the coefficient of variation of split pace (%). Our own heuristic, not a published standard |
| Grade-adjusted pace | Energy cost of running on slopes from Minetti et al. (2002). Strava uses its own model, so numbers differ |
| Aerobic decoupling | Speed per heartbeat in the first vs second half of the steady part, after a 10-minute warm-up. "Under 5%" is a common rule of thumb |
| Threshold estimate | Critical speed from your best 3-minute and 12-minute efforts. Only as good as how hard those efforts were |
| Training load | Strava relative effort if available, otherwise Edwards TRIMP (needs your max heart rate), otherwise moving minutes |
| Load ratio | Last 7 days vs the 4-week weekly average. Shows sudden changes in load; it does not predict injury |
| Plan vs actual | Device laps when their count matches the plan; otherwise the plan is laid over the data and each work/rest boundary snaps to the sharpest nearby change in speed. Single-value targets allow +/-3% |
| Race review | Splits scaled to the race distance (GPS reads long), compared with an even run at goal pace |
| Race prediction | Riegel (1977): T2 = T1 x (D2/D1)^1.06, or your own exponent fitted to two or more results |
| Critical speed from races | Linear distance-time model (distance = CS x time + D') fitted to your results |
| VDOT | Daniels and Gilbert (1979) oxygen-cost and time-to-exhaustion equations |
| Heart-rate zones | Five zones at 50 to 100% of max heart rate, or of heart-rate reserve (Karvonen) |
| Pace-based training stress | Hours x (threshold pace / pace)^2 x 100 |
| Sweat rate | (weight before - weight after + fluid drunk - urine) / hours |

## Privacy

Activity files show where you live and train. The scripts never print coordinates, and every skill can blank GPS near your start, finish or home before you share anything. Your data stays in your assistant's sandbox; the skills don't send it anywhere.

## Strava

Using the Strava connector to analyse your own data is fine. Strava's [API Agreement](https://www.strava.com/legal/api) does not allow using Strava data to train AI or machine-learning models. These skills don't do that, and you shouldn't use them to build training datasets from Strava data.

## Limits

- Training insight only. Not medical advice, not injury diagnosis. If something hurts or your heart rate behaves strangely, ask a doctor or physio.
- GPS is noisy on tracks, under trees and between tall buildings. Treadmill distance depends on calibration.
- Estimates (threshold, decoupling, load) are labelled as estimates.

## Part of Athlete Skills

This folder is one sport in the [Athlete Skills](https://github.com/PietroPavesi/athlete-skills) library. All sports share the same file parser in `src/common/`. See the main README for how the repository is organised.

## Contributing

Issues and pull requests are welcome, especially sample files from devices we haven't tested (remove GPS first) and corrections to the methods.

## Licence

[MIT](../../LICENSE). Use it, change it, share it; keep the copyright notice.
