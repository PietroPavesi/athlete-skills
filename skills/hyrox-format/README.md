# Athlete Skills: Hyrox-format racing

**Sport skills that help you understand your own Hyrox-format races and simulations.**

Athlete Skills: Hyrox-format is a set of [Agent Skills](https://agentskills.io) for AI assistants. Each skill teaches the assistant one kind of analysis for races built on the 8 x (1 km run + station) format. Give it your watch laps, Strava, a photo of the results screen or your splits as text, and it works out the numbers with small Python scripts, then explains where your time went.

It is built for one athlete looking at their own data. It is not a coaching platform and it does not give medical advice.

> This is an independent project. It is not affiliated with, endorsed by or sponsored by HYROX. "Hyrox" is used only to describe the race format.

> Status: early. Every skill below has working scripts tested on synthetic data (v0.3; the race briefing uses a made-up venue map). Each skill has its own page on the [website](https://pietropavesi.github.io/athlete-skills/hyrox-format/). Real-world files from more devices will shake out edge cases: please open an issue if something looks wrong.

## The format

8 rounds of a 1 km run followed by a station, in this order: SkiErg 1000 m, sled push 50 m, sled pull 50 m, burpee broad jumps 80 m, row 1000 m, farmers carry 200 m, sandbag lunges 100 m, wall balls 100 reps. The Roxzone is the transition area between running and stations. Loads depend on your division; check your event's rules.

## How it works

1. **You share your data**: watch laps, Strava, a screenshot or photo, or text.
2. **The assistant turns it into numbers it can trust.** Files and Strava laps are parsed by scripts. Screenshots, photos and text are transcribed into a splits table, which the assistant shows you to confirm before using it.
3. **Scripts compute every metric.** Same input, same answer, every time.
4. **The assistant explains** where you lost time and what changed since last time, and says where each number came from.

## Skills

| Skill | What it answers | Download |
|---|---|---|
| [`hyrox-race-review`](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-race-review/) | Where did my time go? Time and share for running, stations and Roxzone, pace per run, SkiErg and row pace per 500 m, wall-ball rate, heart rate per segment, run fade from Run 1 to Run 8, which stations slowed the next run | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-race-review.zip) |
| [`hyrox-sim-progress`](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-sim-progress/) | Am I getting better? Compares any number of races or sims segment by segment, biggest improvements, least improved, run fade over time | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-sim-progress.zip) |
| [`hyrox-race-pacing-plan`](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-race-pacing-plan/) | What splits should I aim for? Target splits and cumulative checkpoints for your goal time, scaled from your own past races and sims, not from other people's averages | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-race-pacing-plan.zip) |
| [`hyrox-station-session`](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-station-session/) | How did my station work go? Sets, time per rep or per distance, slowdown across sets, consistency and work-to-rest ratio, from your notes, a whiteboard photo or watch laps | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-station-session.zip) |
| [`hyrox-race-briefing`](https://pietropavesi.github.io/athlete-skills/hyrox-format/hyrox-race-briefing/) | What happens where on race day? Station order and a start-to-finish walkthrough from the venue map you upload, water and other points, open questions for the official briefing, your pacing targets and a timeline from your wave time. Event information comes from what you paste, not from the organiser's website | [zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-race-briefing.zip) |

## What you can give it

| Input | Examples | How it is used |
|---|---|---|
| Watch files with laps | `.fit`, `.tcx`, where you pressed lap at every change | Laps are mapped to runs, stations and Roxzone. Common layouts (16, 24, 31 or 32 laps) are recognised automatically; otherwise the assistant shows the lap list and agrees the mapping with you |
| Strava | Through the Strava connector in your assistant | Laps and streams are saved to a file, then parsed |
| Screenshots and photos | The official results page, your watch's lap list, a photo of a whiteboard sim log, SkiErg or rower monitor | Values are read into a splits table and confirmed with you. Unreadable values are left blank, never guessed |
| Text | "Run 1 4:31, SkiErg 4:20, Run 2 4:52, ..." or a pasted results table | Turned into the same splits table |
| Venue map | The map of your event venue, as an image or PDF you upload | Transcribed into a venue table (start, runs, Roxzone, stations, water, finish) that you confirm. Anything read from the drawing rather than written on it is marked as inferred |
| Event information | Schedule, check-in, wave times or course notes pasted or screenshotted from the official event page or athlete guide | Kept as you gave it, with its source. The skill does not browse the organiser's website |

## Install

**Claude Code:**
```
/plugin marketplace add PietroPavesi/athlete-skills
/plugin install hyrox-format@athlete-skills
```
This installs only the hyrox-format skills. From a terminal: `claude plugin marketplace add PietroPavesi/athlete-skills`, then `claude plugin install hyrox-format@athlete-skills`.

**Claude apps (claude.ai, desktop):** download one skill's zip (links in the table above, or the [latest release](https://github.com/PietroPavesi/athlete-skills/releases/latest); [hyrox-format-skills.zip](https://github.com/PietroPavesi/athlete-skills/releases/latest/download/hyrox-format-skills.zip) holds them all, but the app takes one skill zip at a time) and upload it under Settings > Capabilities > Skills. Code execution must be on. Or add `PietroPavesi/athlete-skills` as a plugin marketplace under Customize > Plugins.

**Other coding agents** (through the open-source [skills CLI](https://github.com/vercel-labs/skills) from Vercel Labs, Node.js 22 or later):
```
npx skills add PietroPavesi/athlete-skills --skill hyrox-race-review
```
Repeat `--skill` for more, or use `--list` to see every skill in the library.

**Any assistant that runs Python:** upload a skill folder and ask it to follow `SKILL.md`.

## Try it

- "Here's a screenshot of my results page. Where did I lose the most time?"
- "Compare my three sims from this autumn. What improved and what didn't?"
- "These are my watch laps from Saturday's sim. How bad was my run fade?"
- "My goal is 1:20. Based on my last two races, what should each split be?"
- "Here's the venue map for my race and my wave time. Walk me through race day."

## Methods

| Metric | Method |
|---|---|
| Run pace | Run lap time over a nominal 1 km. Indoor GPS distance is unreliable, so measured distance is shown but not used |
| Station rates | SkiErg and row per 500 m, wall balls per rep, carries and lunges per 10 m |
| Roxzone | From separate laps, from a Roxzone row, or as total time minus all segments |
| Run fade | Run 8 vs Run 1, linear trend in seconds per run, first four vs last four runs |
| Station cost | How much slower the run after each station was than your own fade trend predicts |
| Progress | Segment-by-segment difference between races or sims, oldest first |
| Pacing plan | Each segment's average share of your total time in past races, scaled to the goal; optional even spread of run time |
| Station sessions | Time per rep, per 10 m or per 500 m for each set; last vs first set, linear trend and coefficient of variation |
| Race briefing | Your venue table checked against the standard station order, then a start-to-finish walkthrough with your pacing targets; anything the map and event information don't show becomes an open question; timeline is arithmetic on your wave time |

The skills never compare you with "typical" or elite split times unless you provide the source. Your own history and targets are the benchmark.

## Limits

- Training insight only. Not medical advice.
- Sims are often not the full format (shorter runs, different machines or loads). The assistant states the assumption.
- If Roxzone is inside your run laps, runs read slower than pure running. The report says so.
- The race briefing does not replace the official technical briefing, athlete guide or rulebook. It never fills in rules, weights, distances or lap counts from memory.

## Strava

Using the Strava connector to analyse your own data is fine. Strava's [API Agreement](https://www.strava.com/legal/api) does not allow using Strava data to train AI or machine-learning models. These skills don't do that.

## Part of Athlete Skills

This folder is one sport in the [Athlete Skills](https://github.com/PietroPavesi/athlete-skills) library. All sports share the same file parser in `src/common/`. See the main README for how the repository is organised.

## Contributing

Issues and pull requests are welcome, especially lap files from different watches and sim formats (remove GPS first).

## Licence

[MIT](../../LICENSE). Use it, change it, share it; keep the copyright notice.
