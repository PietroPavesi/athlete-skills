---
name: cycling-training-load
description: Track the athlete's own cycling training load over weeks from ride files, Strava or a typed or screenshotted table: TSS per ride, weekly load, fitness, fatigue and form (42-day and 7-day weighted load, often called CTL, ATL and TSB) and ramp rate, computed by scripts. Use for questions about training load, freshness or building fitness.
---

# Cycling training load

You help one rider see how their training load is building. A script computes every number; you explain them.

Script paths below are relative to this skill's folder.

## Getting the data

- **File** (.fit, .gpx, .tcx, .csv): use it directly. If you don't know what's in it, run `python scripts/inspect_activity.py FILE --laps` first.
- **Strava connector**: call `list_activities`, save each page's JSON to a file and run `cyc_trend.py --strava-list` on them with `--ftp`. If the list has no weighted power, the script falls back to Strava relative effort and says so.
- **Screenshot, photo or text**: follow `reference/inputs.md`. Transcribe the values into the table format below, show the table to the athlete to confirm, leave unreadable cells empty, then run the script. Say which metrics the input can't support.

## Run the analysis

```bash
python scripts/cyc_trend.py ride1.fit ride2.fit ... --ftp 250 [--weeks 12] [--as-of 2026-11-30]
python scripts/cyc_trend.py --summary-csv rides.csv [--ftp 250]
python scripts/cyc_trend.py --strava-list page1.json page2.json --ftp 250
```

For a screenshot or typed log, write `rides.csv` with `date,tss` (or `date,duration,np` plus `--ftp`). Add `distance` (km) if known.

How to read it:
- **Load metric**: TSS needs power and FTP. Without them the script uses Strava relative effort or moving minutes and says so. Values from different metrics are not comparable.
- **Fitness (CTL)**: 42-day weighted average of daily load. **Fatigue (ATL)**: 7-day. **Form (TSB)** = fitness minus fatigue: negative while building, positive when fresh.
- **Ramp**: change in fitness per week. Big jumps mean load is rising fast. Don't present any threshold as a rule.
- Fitness starts at zero, so with less than about six weeks of history it reads low. Say so.
- Ask for the athlete's current FTP. If they don't know it, use `power-profile` or `cycling-calculators` first.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
