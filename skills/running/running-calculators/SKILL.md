---
name: running-calculators
description: Running calculators computed by a script with published formulas: pace and speed conversion, finish times, race time prediction (Riegel), critical speed from race results, VDOT and equivalent performances (Daniels and Gilbert), heart-rate zones (max or Karvonen), pace-based training stress, sweat rate. Use for quick what-if questions about paces and race times.
---

# Running calculators

You answer quick running questions with a calculator script. The script does the maths and names the method; you explain the result and its limits.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: not needed: these calculators take numbers the athlete gives you. Use `get_athlete_best_efforts` only if they ask you to start from their Strava bests, and quote those as Strava's numbers.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Commands

```bash
python scripts/athlete_calc.py pace --pace 4:30/km            # or --speed "13 km/h", or --time 42:30 --distance 10k
python scripts/athlete_calc.py predict --result 10k=42:30 [--result 5k=20:10]
python scripts/athlete_calc.py cs --result 1600=5:40 --result 5k=19:50
python scripts/athlete_calc.py vdot --result 10k=42:30
python scripts/athlete_calc.py hrzones --hr-max 190 [--hr-rest 50]
python scripts/athlete_calc.py rtss --duration 1:00:00 --pace 5:00/km --threshold-pace 4:20/km
python scripts/athlete_calc.py sweat --pre-kg 72.4 --post-kg 71.3 --duration 1:15:00 --drink-l 0.5
```

| Calculator | Method | Say this too |
|---|---|---|
| `pace` | Unit conversion | Per 500 m is there for rowing and SkiErg |
| `predict` | Riegel, T2 = T1 x (D2/D1)^1.06. With two or more results, the exponent is fitted to the athlete | Long races need the endurance to match; without long runs, expect slower |
| `cs` | Linear distance-time model (critical speed and D') | Best with all-out efforts of about 2 to 30 minutes |
| `vdot` | Daniels and Gilbert (1979) equations | Equivalent times assume equal training for each distance |
| `hrzones` | % of max HR, or Karvonen with resting HR | Needs a measured max HR, never 220 minus age |
| `rtss` | Hours x (threshold pace / pace)^2 x 100 | Raw pace understates hill effort |
| `sweat` | (weight before - after + drink - urine) / hours | A measurement, not a drinking prescription; conditions change it |

Ask for any missing input once (distance unit, which result). Never fill in a value the athlete didn't give.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
