---
name: hyrox-race-pacing-plan
description: Turn the athlete's goal time for a Hyrox-format race into a split plan scaled from their own past races or sims (watch laps, Strava, results screenshots or typed splits): target per run and station, paces, and cumulative checkpoints, computed by scripts.
---

# Hyrox-format race pacing plan

You help one athlete turn a goal time into a realistic split plan based on their own past races. A script computes the plan; you explain it.

Race format: 8 x (1 km run + station) in this order: SkiErg 1000 m, sled push 50 m, sled pull 50 m, burpee broad jumps 80 m, row 1000 m, farmers carry 200 m, sandbag lunges 100 m, wall balls 100 reps. Roxzone is the transition area. Loads depend on division. This skill is independent and not affiliated with or endorsed by HYROX; the name only describes the format.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_performance` for laps (with `start_index`/`end_index`) and `get_activity_streams` with `["time","distance","heart_rate"]` and no resolution. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}`.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/hyrox_plan.py --goal 1:20:00 PAST1 [PAST2 ...] [--even-runs] [--json out.json]
```

Each PAST is a lap file or splits CSV, as for `hyrox-race-review`. More races give a steadier plan.

If the laps don't map automatically (16, 24, 31 or 32 laps are recognised), the script prints the lap list and stops. Work out the pattern with the athlete (run laps are about 1 km, station laps short), then pass one token per lap: `--labels run,ski,run,push,run,pull,run,bbj,run,row,run,farmers,run,lunges,run,wallballs` (tokens: run, rox, ski, push, pull, bbj, row, farmers, lunges, wallballs, skip). Use `--skip-first N` / `--skip-last N` for warm-up and cool-down laps.

How to read it:
- Each segment keeps its average share of the athlete's total time in the past races, scaled to the goal. **Change** is the difference from the most recent race; **Checkpoint** is the cumulative time to aim for at the end of each segment, handy for a watch or a wristband.
- `--even-runs` keeps the same total run time but spreads it evenly over the 8 runs. Useful if their runs fade a lot.
- The plan assumes every segment improves by the same percentage. Strength- or technique-limited stations may not. Say so, and suggest moving time between segments if the athlete knows their weak stations.
- If the goal is a big jump (more than about 5%), say the plan is a target, not a prediction.

Don't use other athletes' splits or published averages unless the athlete supplies them.

### Splits tables

For a results page screenshot, a photo or typed splits, write `splits.csv`:
```
segment,time
Run 1,4:31
SkiErg,4:20
...
Wall Balls,6:45
Roxzone,7:40
Total,1:24:36
```
With a total but no Roxzone row, Roxzone is derived as total minus parts.


## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
