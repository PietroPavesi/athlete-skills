---
name: hyrox-station-session
description: Analyse the athlete's own station or strength-endurance training session from a typed log, a whiteboard photo, an app screenshot or watch laps: per exercise, sets, time per rep or per distance, slowdown across sets, consistency and work-to-rest ratio, computed by scripts. Use for wall ball, sled, SkiErg, row, lunge or carry sessions.
---

# Station session

You help one athlete see how a station or strength-endurance session went. A script computes every number; you explain them.

Race format: 8 x (1 km run + station) in this order: SkiErg 1000 m, sled push 50 m, sled pull 50 m, burpee broad jumps 80 m, row 1000 m, farmers carry 200 m, sandbag lunges 100 m, wall balls 100 reps. Roxzone is the transition area. Loads depend on division. This skill is independent and not affiliated with or endorsed by HYROX; the name only describes the format.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `get_activity_performance` for the laps and `get_activity_streams` with `["time","heart_rate"]`. Save as `{"sport_type": "...", "streams": {...}, "laps": [...]}` and use the watch-file route below.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

From a log (typed, or transcribed from a photo or screenshot), write `session.csv`:
```
set,exercise,reps,distance,time,rest,load,avg_hr
1,Wall balls,25,,1:05,0:45,6 kg,
1,SkiErg,,500,1:52,1:00,,
2,Wall balls,25,,1:09,0:45,6 kg,
```
Only exercise and time are required; reps or distance make rates possible. `rest` is the rest after that set.
```bash
python scripts/station_session.py session.csv [--json out.json]
```
From a watch file with one lap per set and rest, label the laps in order:
```bash
python scripts/station_session.py FILE --labels "wallballs:25,rest,ski:500m,rest,wallballs:25"
```
If the label count doesn't match, the script lists the laps; work out the pattern with the athlete.

How to read it:
- **Rate**: seconds per rep, per 10 m for carries, sleds and lunges, per 500 m for SkiErg and row.
- **Last set vs first** and **trend** show slowdown across sets. **CV** shows how even the sets were.
- **Work to rest** shows session density. Compare it with what the athlete planned if they say.
- Photos of whiteboards: confirm every number before running anything.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
