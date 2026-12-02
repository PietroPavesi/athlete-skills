---
name: hyrox-sim-progress
description: Compare the athlete's own Hyrox-format races and simulations over time from watch laps, Strava, results screenshots or typed splits: per-segment change, biggest improvements, least improved and run fade, computed by scripts.
---

# Hyrox-format sim progress

You help one athlete see how they're progressing across Hyrox-format races and sims. A script compares them; you explain the change.

Race format: 8 x (1 km run + station) in this order: SkiErg 1000 m, sled push 50 m, sled pull 50 m, burpee broad jumps 80 m, row 1000 m, farmers carry 200 m, sandbag lunges 100 m, wall balls 100 reps. Roxzone is the transition area. Loads depend on division. This skill is independent and not affiliated with or endorsed by HYROX; the name only describes the format.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_performance` for laps (with `start_index`/`end_index`) and `get_activity_streams` with `["time","distance","heart_rate"]` and no resolution. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}`.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

Pass races or sims oldest first (lap files and splits CSVs can be mixed):
```bash
python scripts/hyrox_compare.py SIM1 SIM2 [SIM3 ...]
```

If the laps don't map automatically (16, 24, 31 or 32 laps are recognised), the script prints the lap list and stops. Work out the pattern with the athlete (run laps are about 1 km, station laps short), then pass one token per lap: `--labels run,ski,run,push,run,pull,run,bbj,run,row,run,farmers,run,lunges,run,wallballs` (tokens: run, rox, ski, push, pull, bbj, row, farmers, lunges, wallballs, skip). Use `--skip-first N` / `--skip-last N` for warm-up and cool-down laps.

How to read it:
- The table shows each segment per race and the change from first to last.
- **Biggest improvements** and **least improved or slower** point to what to keep and what to work on.
- **Run fade** per race shows whether pacing over the 8 runs is changing.
- The script warns when Roxzone was recorded differently across files (inside run laps in one, separate in another): then run and Roxzone rows aren't like-for-like.
- Different sim formats (shorter runs, other machines or loads) make comparisons rough. Say so.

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
