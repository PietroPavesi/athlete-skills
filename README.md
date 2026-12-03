# Athlete Skills

**Your training data, explained.**

Athlete Skills is a free, open-source library of sport skills for AI assistants. Share a watch file, your Strava, a screenshot or a few lines of text. Small scripts compute the numbers. Your assistant tells you what they mean.

Website: https://pietropavesi.github.io/athlete-skills

## Scripts compute. AI explains.

- **Numbers you can trust.** Every pace, split and watt comes from code that gives the same answer every time. The assistant never guesses a number it can calculate.
- **Your data, your questions.** Made for one athlete looking at their own training. Not a coaching platform.
- **Any input.** Watch files, Strava, screenshots, photos of a machine display or results page, or splits typed as text. Values read from images are shown to you to confirm first.
- **Works where you already are.** Built on the open [Agent Skills](https://agentskills.io) format. Use it in Claude today, and in other assistants that support Agent Skills or can run Python.

## Sports

One repository, one plugin per sport. Install only the sport you need, or a single skill.

| Sport | Skills | Details |
|---|---|---|
| Running | session review, intervals and plan vs actual, training load, threshold, race review, calculators | [skills/running](skills/running) |
| Cycling | ride review, climbs, power profile, training load, indoor workout check, calculators | [skills/cycling](skills/cycling) |
| Hyrox-format racing | race review, sim progress, race pacing plan, station sessions, race-day briefing | [skills/hyrox-format](skills/hyrox-format) |
| Swimming, triathlon, strength | | Planned |

## Install

**Claude Code** (one sport at a time):
```
/plugin marketplace add PietroPavesi/athlete-skills
/plugin install running@athlete-skills
```
Use `cycling@athlete-skills` or `hyrox-format@athlete-skills` for the other sports.

**Claude apps (claude.ai, desktop):** download a single skill zip from the [latest release](https://github.com/PietroPavesi/athlete-skills/releases/latest) (each sport page on the website has a download button per skill, and `<sport>-skills.zip` holds every zip of one sport) and upload it under Settings > Capabilities > Skills. Code execution must be on.

**Other coding agents** ([skills CLI](https://github.com/vercel-labs/skills) from Vercel Labs):
```
npx skills add PietroPavesi/athlete-skills --skill running-race-review
npx skills add PietroPavesi/athlete-skills --list
```

## Repository layout

```
.claude-plugin/marketplace.json   the plugin marketplace: one plugin per sport
skills/<sport>/                   a plugin: README, .claude-plugin/plugin.json and one folder per skill
skills/<sport>/<skill>/           SKILL.md, scripts/, reference/ (what gets installed or zipped)
src/common/                       shared parser, lap tables, calculators, plan checker, privacy trim, input guide
src/scripts/                      sport scripts
tools/sync.py                     copies src/ into every skill folder
tools/build_zips.py               builds dist/<skill>.zip
tools/build_pages.py              builds the sport pages of the website
tests/                            synthetic sample generator and end-to-end tests (python tests/run_all.py)
index.html, assets/, <sport>/     the website (GitHub Pages)
```

Edit `src/`, never the copies inside `skills/`. Then run `python tools/sync.py` and `python tests/run_all.py`. A release with one zip per skill is published when the version in `.claude-plugin/marketplace.json` changes.

## Notes

- Training insight only, never medical advice.
- Strava's [API Agreement](https://www.strava.com/legal/api) does not allow using Strava data to train AI models. These skills only analyse your own data on request.
- Independent project. Not affiliated with Strava, HYROX or any assistant provider. "Hyrox" only describes the race format.
- Earlier versions lived in separate repositories per sport (athlete-skills-running, -cycling, -hyrox-format). Those are archived; this repository replaces them.

## Licence

[MIT](LICENSE). Use it, change it, share it; keep the copyright notice.

Not covered by MIT: the photos (`assets/hero-*`, also used in `assets/og.jpg`) are © Pietro, all rights reserved. The fonts in `assets/fonts` (Inter, JetBrains Mono) are under the SIL Open Font License 1.1.
