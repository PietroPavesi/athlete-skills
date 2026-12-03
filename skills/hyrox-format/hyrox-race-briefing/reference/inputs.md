# Reading screenshots, photos and text

Athlete Skills compute every number with scripts. When the data arrives as a picture or as words, your job is to turn it into a table the scripts can read, without adding anything.

## Steps

1. **Transcribe** what you can read into a CSV. Use the format the skill asks for:
   - Lap or split tables (running, cycling): `lap,type,distance,time,avg_hr,avg_power,elev_gain`, then run `scripts/laps_analyze.py`.
   - Hyrox-format results: `segment,time` (plus `Roxzone` and `Total` rows if shown), then run `scripts/hyrox_analyze.py`.
   - Weekly summaries (training load): `date,sport,distance,moving_time` rows.
2. **Leave a cell empty** if you can't read it with confidence. Never fill a gap from context, an average or a guess.
3. **Show the table to the athlete** and ask them to confirm or correct it before running anything. Mention anything you weren't sure about (a blurred digit, a cropped row).
4. **Run the script** on the confirmed table and explain the results as usual.
5. **Say what the input can't support.** A summary screen or lap table has no second-by-second data, so heart-rate drift, Normalized Power, climb detection and best efforts aren't available. Offer the file or Strava route if they want those.

## What to look for

| Source | Usually has | Watch out for |
|---|---|---|
| Watch summary screen | Total time, distance, average pace or speed, average HR | Moving vs elapsed time; pace vs speed units |
| Lap table (Strava, Garmin Connect, Coros, Polar apps) | Per-lap distance, time, pace, HR, sometimes power and elevation | Auto-laps vs manual laps; cropped rows at the bottom |
| Treadmill, erg or bike display | Time, distance, pace per km or per 500 m, watts | Treadmill distance depends on calibration; erg pace is per 500 m |
| Trainer app summary (Zwift, TrainerRoad and similar) | Interval targets and actuals, power, HR | Target vs actual columns |
| Race results page | Segment times, total, rank | Rank and age-group data aren't needed; don't repeat other athletes' names |
| Whiteboard or notebook photo | Sets, reps, times | Handwriting: confirm every number |
| Text typed by the athlete | Whatever they wrote | Ask once if a unit is ambiguous (km or miles, per km or per 500 m) |

## Units

Keep the athlete's units. Distances in the CSV can be written with units ("800", "0.8 km", "1 mi"); bare numbers under 50 are read as kilometres, larger ones as metres. Times as `m:ss` or `h:mm:ss`.

## Privacy

Screenshots can show names, maps and locations. Don't repeat other people's names, home areas or map details. Only use what's needed for the analysis.
