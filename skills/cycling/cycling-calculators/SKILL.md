---
name: cycling-calculators
description: Cycling calculators computed by a script with published formulas: FTP from a 20-minute, 8-minute, 60-minute or ramp test, power zones (Coggan) with W/kg, TSS from Normalized Power, speed and pace conversion, sweat rate. Use for quick questions about FTP, zones or training stress.
---

# Cycling calculators

You answer quick cycling questions with a calculator script. The script does the maths and names the method; you explain the result and its limits.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: not needed: these calculators take numbers the athlete gives you. Use `get_athlete_zones` only if they ask you to start from their Strava settings, and quote those as Strava's numbers.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Commands

```bash
python scripts/athlete_calc.py ftp --test 20min=270 [--weight 72]      # also 8min=..., 60min=..., ramp=...
python scripts/athlete_calc.py powerzones --ftp 250 [--weight 72]
python scripts/athlete_calc.py tss --duration 1:30:00 --np 220 --ftp 250
python scripts/athlete_calc.py pace --speed "32 km/h"
python scripts/athlete_calc.py sweat --pre-kg 72.4 --post-kg 71.3 --duration 2:00:00 --drink-l 1.0
```

| Calculator | Method | Say this too |
|---|---|---|
| `ftp` | 95% of 20-min power; 90% of 8-min; 75% of the best minute in a 1-minute-step ramp | The factor is a population average; a long steady effort is the better check |
| `powerzones` | Coggan's 7 zones as % of FTP | Zones are only as good as the FTP |
| `tss` | seconds x NP x IF / (FTP x 3600) x 100 | Use Normalized Power for variable rides |
| `sweat` | (weight before - after + drink - urine) / hours | A measurement, not a drinking prescription |

To get FTP from a ride file instead, use `power-profile`. Ask once for any missing input; never fill in a value the athlete didn't give.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
