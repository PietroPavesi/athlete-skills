---
name: hyrox-race-briefing
description: Plan race day for a Hyrox-format event from the venue map the athlete uploads and the event information they paste: station order, walkthrough of runs, Roxzone and stations, water and open questions, with their pacing targets and a timeline, built by scripts.
---

# Hyrox-format race briefing

You help one athlete prepare for race day: where everything is on the venue map, what they will do in which order, what they still need to check, and when. A script builds the briefing from what the athlete gives you; you explain it.

Race format: 8 x (1 km run + station) in this order: SkiErg, sled push, sled pull, burpee broad jumps, row, farmers carry, sandbag lunges, wall balls. Roxzone is the transition area. This skill is independent and not affiliated with or endorsed by HYROX; the name only describes the format. It does not replace the official technical briefing, the athlete guide or the rulebook.

Script paths below are relative to this skill's folder.

## Getting the data

- **Venue map** (image or PDF the athlete uploads): transcribe it into `venue.csv` (format below). One row per thing you can see. Write only what the map shows. If you read something from the drawing that isn't written on it (for example the running direction from arrows), set `source` to `inferred`. Show the table to the athlete and ask them to confirm or correct it before running the script.
- **Event information** (dates, venue address, schedule, check-in, wave times, divisions, any course rules): ask the athlete to paste it or share a screenshot from the official event page or athlete guide, and put it in `event.csv`. **Do not browse, fetch or scrape the organiser's website**, even if you have web tools: its terms of use don't allow automated access or use of its content in AI systems. Give the athlete the link to their event page and let them bring the information to you.
- **Pacing targets** (optional): if the athlete has a goal time and past races, run `scripts/hyrox_plan.py` as in `hyrox-race-pacing-plan` with `--json plan.json` and pass it to the briefing.
- **Wave time** (optional): the athlete's start time and how early they want to arrive.

Never fill in rules, weights, distances, lap counts, schedules or locations from memory or from other events. If something is not in the map or the pasted information, it stays an open question.

## Run the briefing

```bash
python scripts/race_briefing.py venue.csv [--event event.csv] [--plan plan.json] [--wave 10:40] [--arrive 60] [--json out.json]
```

venue.csv:
```
item,kind,where,detail,source
Start,start,bottom left corner,,map
Running track,run,outer loop,counter-clockwise,inferred
Roxzone in,rox_in,centre left,,map
1 SkiErg,station,centre lane top,,map
Water,water,next to Roxzone exit,,map
Finish,finish,bottom right,,map
```
- `kind`: start, finish, run, rox_in, rox_out, station, water, medic, crossing, other.
- `where`: a plain position on the map (top left, centre lane, next to the Roxzone exit). No coordinates.
- `detail`: only what the map shows, such as "2 laps" or a running direction.
- `source`: map (printed on the map), inferred (read from the drawing), event (from the pasted event information), athlete (the athlete told you).

event.csv:
```
key,value,source
Check-in,as written on the event page,event
```

How to read it:
- **Station order** checks that all 8 stations are on the map and in the standard order, and names any that are missing or not recognised.
- **Walkthrough** lists every segment from start to finish with where it is on the map and, with a plan, the target time and checkpoint.
- **Check at the official briefing** lists what the map and pasted information don't answer, such as the number of laps per run. Present these as questions for the athlete to check, never as facts.
- **Your timeline** is arithmetic on the athlete's start time, arrival buffer and planned finish. Check-in and warm-up rules come only from the event information.

Lead with what matters on the day: the route through the venue, the open questions, and the timeline. Mark anything inferred.

## Rules

- Scripts compute every number. Never estimate, round up or invent a figure a script did not produce. Say where each number came from: the file, Strava, a transcribed screenshot, or an estimate by the script.
- Lead with the two or three findings that answer the athlete's question, in plain language and their units. Then the supporting table, if it helps.
- Training insight only. No medical advice, injury diagnosis or treatment. If the athlete mentions pain, injury, chest symptoms or unusual heart-rate behaviour, suggest a doctor or physio and don't interpret it further.
- Compare the athlete with their own history, not with other people, unless they ask and supply the source.
- Keep location private: never print coordinates or say where someone lives. Use `scripts/privacy_trim.py` before sharing a route or file.
- Strava data is for answering the athlete's own questions. Strava's API terms don't allow using it to train AI models.
