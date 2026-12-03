"""Content for the extra site pages (About, FAQ, Stories, Guides, Privacy, Disclaimer, Licence).

Plain HTML snippets. Keep claims factual: no invented people, results or numbers.
Stories are labelled example scenarios, not testimonials.
"""
GH = "https://github.com/PietroPavesi"
REPO = f"{GH}/athlete-skills"
UPDATED = "2 December 2026"

# (slug, nav label, page title, meta description, label, h1, lede, body html)
PAGES = []


def page(slug, nav, title, desc, label, h1, lede, body):
    PAGES.append(dict(slug=slug, nav=nav, title=title, desc=desc, label=label, h1=h1, lede=lede, body=body))


def qa(items):
    return '<div class="fold">' + "".join(f"<details><summary>{q}</summary><div><p>{a}</p></div></details>" for q, a in items) + "</div>"


def block(label, title, html):
    return f'<section><div class="wrap two"><div><p class="label">{label}</p><h2>{title}</h2></div><div class="prose">{html}</div></div></section>'


# ---------------------------------------------------------------- About
page("about", "About", "About Athlete Skills",
     "Why Athlete Skills exists, who builds it, and why understanding your own training data matters.",
     "00 // About", "Your data should answer your questions",
     "Athlete Skills is a free, open-source library that turns an AI assistant into a careful sport analyst for one athlete: you.",
     block("01 // The idea", "The idea", """
<p>Watches and apps record more than most of us can read: pace, power, heart rate, cadence, laps, zones. The dashboards are good at showing numbers and poor at answering the question you actually have. Did I start too fast? Is my threshold going up? Which station cost me the most?</p>
<p>AI assistants are good at that kind of conversation, but they should not guess numbers. Athlete Skills splits the job. Small scripts parse your file and compute every metric the same way every time. The assistant reads the result and explains it in plain words, saying where each number came from.</p>
<p>It is built on the open <a class="u" href="https://agentskills.io">Agent Skills</a> format, so it works in Claude today and in other assistants that support Agent Skills or can run Python.</p>""")
     + block("02 // Who", "Who builds it", f"""
<p>Athlete Skills is a personal open-source project started by Pietro (<a class="u" href="{GH}">@PietroPavesi</a> on GitHub). It is independent and not part of any company or sports brand.</p>
<p>Contributions are welcome: new sports, better methods, fixes and test files. Open an issue or a pull request on <a class="u" href="{REPO}">GitHub</a>.</p>""")
     + block("03 // Athleticism", "What we mean by athleticism", """
<p>In this project, athleticism means your ability to produce, control and repeat movement under the demands of your sport. It is not one number. It combines endurance, strength, speed and power, skill and coordination, and how well you recover between efforts.</p>
<p>That makes it personal. A marathoner, a track cyclist and someone racing a fitness race need different mixes, and the same athlete changes across a season. So the useful comparison is usually you against your own past, not against someone else.</p>""")
     + block("04 // Why data", "Why understanding your data matters", """
<p>Training works by applying load and recovering from it. Your data is the record of both. Read well, it tells you three things:</p>
<ul><li><b>What you did</b>, compared with what you planned: the paces, powers and rests you actually hit.</li>
<li><b>How hard it was</b> for you: heart rate drift, fading splits, slowing reps.</li>
<li><b>Where you are heading</b>: load building too fast or too slowly, threshold and power trends, races getting more even.</li></ul>
<p>Understanding this helps you make better small decisions: when to push, when to hold back, what to practise. It does not replace a coach, and it is never medical advice. If something hurts or your body behaves unusually, talk to a doctor or physiotherapist.</p>"""))

# ---------------------------------------------------------------- FAQ
FAQ_GENERAL = [
    ("What is Athlete Skills?", "A free, open-source set of Agent Skills for analysing your own sport data. Each skill pairs instructions for the assistant with small Python scripts that do the maths."),
    ("What is an Agent Skill?", 'A folder with a <code>SKILL.md</code> file of instructions, plus optional scripts, that an AI assistant loads when a task needs it. It is an open format: see <a class="u" href="https://agentskills.io">agentskills.io</a>.'),
    ("Is it free?", "Yes. Everything is MIT licensed. You may need a paid plan from your assistant provider to use skills or code execution, and Strava's connector may need a Strava subscription."),
    ("Which assistants does it work with?", "Claude (Claude Code, the Claude apps and claude.ai, with code execution on) today, and other assistants and coding agents that support Agent Skills or can run Python. We only list an assistant as supported once it has been tested."),
    ("Which sports are covered?", 'Running, cycling and Hyrox-format racing. Swimming, triathlon and strength are planned. See the <a class="u" href="../index.html#sports">sports</a>.'),
]
FAQ_DATA = [
    ("Do you see my data?", 'No. The project runs no servers and receives nothing. The scripts run inside your assistant, under that provider\'s terms. See <a class="u" href="../privacy/index.html">Privacy</a>.'),
    ("What can I share?", "Files exported from your watch, bike computer or app (FIT, GPX, TCX or CSV), your own Strava activities through the assistant's Strava connector, screenshots or photos of screens and results, or splits typed as text."),
    ("Can it read screenshots and photos?", "Yes. The assistant reads the values into a table and shows it to you to confirm before anything is computed. Values it cannot read stay blank rather than being guessed."),
    ("Does it use GPS?", "Only for distance and elevation when needed. The scripts never print coordinates, and can blank GPS near your home before you share a file."),
    ("Can I use Strava data?", "Yes, for analysing your own activities. Strava's API terms do not allow using its data to train AI models, which these skills don't do."),
]
FAQ_RESULTS = [
    ("How accurate are the numbers?", "As accurate as the input. Scripts compute the same result from the same file every time, and say when a value is an estimate (for example threshold from a race result, or power without a power meter)."),
    ("Is this medical advice?", "No. The skills give training insight only. If something hurts or your heart rate behaves strangely, talk to a doctor or physiotherapist."),
    ("Is it affiliated with HYROX, Strava, Garmin or Anthropic?", 'No. It is independent. "Hyrox-format" only describes the race format. See the <a class="u" href="../disclaimer/index.html">Disclaimer</a>.'),
    ("How do I update?", "In Claude Code, run <code>/plugin marketplace update athlete-skills</code>. If you uploaded zips, download the new ones from the latest release and upload them again."),
    ("Can I contribute or request a sport?", f'Yes. Open an issue or a pull request on <a class="u" href="{REPO}">GitHub</a>.'),
]
page("faq", "FAQ", "FAQ: Athlete Skills", "Common questions about Athlete Skills: what it is, which assistants it works with, data and privacy, and accuracy.",
     "00 // FAQ", "Questions and answers", "The short version: free, open source, your data stays in your own assistant, and every number comes from a script.",
     block("01 // Basics", "Basics", qa(FAQ_GENERAL)) + block("02 // Your data", "Your data", qa(FAQ_DATA))
     + block("03 // Results", "Results and the project", qa(FAQ_RESULTS)))

# ---------------------------------------------------------------- Stories
STORIES = [
    ("Running", "Pacing a first half marathon", "running-race-review",
     "A runner finished their first half marathon but faded in the last few kilometres.",
     "Their watch file from the race.", "Did I start too fast, and where did I lose the most time?",
     "Splits per kilometre, how much slower the second half was, heart rate drift, and the point where pace started to drop."),
    ("Running", "Checking intervals against the coach's plan", "running-intervals",
     "A club runner's coach set 6 x 800 m with 2 minutes rest.",
     "The watch file and the plan, typed as text.", "Did I hit the targets, and did I fade?",
     "Each rep found automatically and matched to the plan, pace and rest compared with target, and how consistent the reps were."),
    ("Running", "Building back after a break", "running-training-load",
     "A runner is returning after a few weeks off and wants to avoid doing too much too soon.",
     "Their Strava activities for the last few months, through the Strava connector.", "Am I building up too fast?",
     "Weekly load, the change week to week, and fitness, fatigue and form, with a note when there isn't enough history for the numbers to settle."),
    ("Cycling", "Setting training zones from real rides", "power-profile",
     "A cyclist with a new power meter wants zones without doing a lab test.",
     "Several hard rides as FIT files.", "What is my FTP estimate and what are my zones?",
     "Best efforts across durations, an FTP estimate with the method named, and power zones, with a caveat that it is an estimate."),
    ("Cycling", "Comparing the same climb over a season", "climb-analysis",
     "A rider climbs the same local hill every few weeks.",
     "Rides from different months.", "Am I getting faster on this climb, and why?",
     "The climb found in each ride, time, power, watts per kilo and pacing compared side by side."),
    ("Hyrox-format", "Reviewing a first fitness race", "hyrox-race-review",
     "An athlete did their first Hyrox-format race and has the results page.",
     "A screenshot of the results splits.", "Which stations cost me the most, and did my runs fall apart?",
     "Time per run and station, transition time, run fade across the race, and which stations slowed the following run. Values from the screenshot are confirmed first."),
    ("Hyrox-format", "Training stations from a whiteboard", "hyrox-station-session",
     "An athlete trains wall balls and sled pushes in a gym that writes sessions on a whiteboard.",
     "A photo of the whiteboard with their times.", "Am I slowing down across sets?",
     "Time per set, slowdown from first to last set, consistency, and work to rest ratio."),
]
_sp = {"Running": "running", "Cycling": "cycling", "Hyrox-format": "hyrox-format"}
# photo per sport, and a crop position so cards from the same sport don't look identical
_photo = {"Running": "hero", "Cycling": "hero-cycling", "Hyrox-format": "hero-hyrox"}
_pos = ["50% 30%", "30% 70%", "70% 50%", "50% 40%", "40% 75%", "50% 45%", "60% 70%"]
_chips = [["Watch file", "Race review", "Pacing"], ["Watch file", "Plan as text", "Intervals"], ["Strava", "Weekly load", "Ramp"],
          ["FIT files", "FTP", "Zones"], ["Several rides", "Climbs", "Trend"], ["Screenshot", "Stations", "Run fade"],
          ["Whiteboard photo", "Sets", "Slowdown"]]


def _story(i, sport, title, skill, who, shares, asks, gets):
    img = f"../assets/{_photo[sport]}-600"
    chips = "".join(f"<span>{c}</span>" for c in _chips[i])
    return f"""<article class="story">
  <picture><source type="image/avif" srcset="{img}.avif"><source type="image/webp" srcset="{img}.webp"><img src="{img}.jpg" alt="" loading="lazy" decoding="async" style="object-position:{_pos[i]}"></picture>
  <div class="story-in">
    <span class="tag"><i></i>{sport} &middot; Example scenario</span>
    <h3>{title}</h3>
    <p class="sub">{who}</p>
    <div class="pills">{chips}</div>
    <dl><dt>Shares</dt><dd>{shares}</dd><dt>Asks</dt><dd>&ldquo;{asks}&rdquo;</dd><dt>Gets</dt><dd>{gets}</dd></dl>
    <a class="go" href="../{_sp[sport]}/{skill}/index.html">Open <code>{skill}</code> &rarr;</a>
  </div>
</article>"""


stories_html = '<div class="stories">' + "".join(_story(i, *st) for i, st in enumerate(STORIES)) + "</div>"
page("stories", "Stories", "Stories: Athlete Skills", "Example scenarios showing how athletes can use Athlete Skills for common training goals.",
     "00 // Stories", "Training goals, worked through",
     "Common goals and how the skills help with each. These are example scenarios written to show what the skills do, not real athletes or real results.",
     f'<section><div class="wrap">{stories_html}</div></section>')

# ---------------------------------------------------------------- Guides
GUIDES = [
    ("install", "Install the skills", f"""
<p>Pick your sport page for the exact commands and a download for every skill. In short:</p>
<ul><li><b>Claude Code:</b> run <code>/plugin marketplace add PietroPavesi/athlete-skills</code>, then <code>/plugin install running@athlete-skills</code> (or <code>cycling</code>, <code>hyrox-format</code>).</li>
<li><b>Claude app or claude.ai:</b> add the marketplace <code>PietroPavesi/athlete-skills</code> under Customize, Plugins, or upload skill zips under Settings, Capabilities, Skills. Code execution must be on.</li>
<li><b>Other agents:</b> <code>npx skills add PietroPavesi/athlete-skills --skill &lt;name&gt;</code> with the open-source skills CLI.</li></ul>
<p>Menu names in assistant apps change from time to time. If a step looks different, check your assistant's help pages for "skills" or "plugins".</p>"""),
    ("export", "Export a file from your watch or app", """
<p>A FIT file is the most complete: it keeps every second of pace, heart rate, power and laps. GPX and TCX also work.</p>
<ul><li><b>Garmin Connect (web):</b> open the activity, use the gear icon at the top right and choose <b>Export Original</b>. You get a zip with a <code>.fit</code> file inside; you can share the zip or the FIT file.</li>
<li><b>Strava (web):</b> open your own activity, open the <b>&hellip;</b> menu and choose <b>Export Original</b> (the file your device uploaded) or <b>Export GPX</b>.</li>
<li><b>Other watches and apps</b> (Coros, Polar, Suunto, Wahoo and others): look for Export in the activity's menu on the web or desktop app. If there is none, sync to Strava and export from there.</li></ul>
<p>Only share your own activities. If the file starts or ends at home, ask the assistant to blank GPS near the start and finish before sharing it anywhere else.</p>"""),
    ("strava", "Use your Strava activities", """
<p>If your assistant offers a Strava connector, connect it and ask in plain words, for example "Review my last long run" or "Show my weekly load for the last 12 weeks". The skill fetches only your own activities and computes from them.</p>
<p>Strava may require a subscription for its connector. Strava's API terms do not allow using its data to train AI models; these skills only analyse it for you.</p>"""),
    ("screenshots", "Share a screenshot or photo", """
<ul><li>Capture the whole table: every lap or station, with headers.</li>
<li>Make sure the numbers are sharp and not cut off. One screenshot per page is fine.</li>
<li>The assistant reads the values into a table and asks you to confirm or correct them before computing anything. Anything it cannot read stays blank.</li></ul>"""),
    ("questions", "Ask good questions", """
<ul><li><b>Be specific.</b> "Did I fade in the last 5 km?" gets a sharper answer than "How was my run?".</li>
<li><b>Give context.</b> Your goal, the plan for the session, your threshold pace or FTP if you know it.</li>
<li><b>Say the time frame.</b> One session, the last month, or this race against the last one.</li>
<li><b>Ask where numbers came from</b> if anything looks off. Every number should trace back to your file, Strava, a confirmed screenshot or a named estimate.</li></ul>"""),
]
guides_toc = '<nav class="toc">' + "".join(f'<a href="#{g}">{t}</a>' for g, t, _ in GUIDES) + "</nav>"
guides_html = "".join(f'<section id="{g}"><div class="wrap two"><div><p class="label">{i + 1:02d} // Guide</p><h2>{t}</h2></div><div class="prose">{h}</div></div></section>'
                      for i, (g, t, h) in enumerate(GUIDES))
page("guides", "Guides", "Guides: Athlete Skills", "How to install Athlete Skills, export a file from your watch, use Strava, share screenshots and ask good questions.",
     "00 // Guides", "Guides", "Short how-tos for getting your data in and good answers out.",
     f'<section class="tight"><div class="wrap">{guides_toc}</div></section>' + guides_html)

# ---------------------------------------------------------------- Privacy
page("privacy", "Privacy", "Privacy: Athlete Skills", "Athlete Skills collects no personal data. How the website and the skills handle your information.",
     "00 // Privacy", "Privacy", f"Short version: this project collects nothing about you. Last updated {UPDATED}.",
     block("01 // Website", "This website", """
<ul><li>The site is static pages hosted on GitHub Pages. It has no accounts, forms, cookies, analytics or trackers.</li>
<li>Fonts and images are served from the same site, so your browser does not contact font or analytics services.</li>
<li>If you use the light/dark switch, your choice is saved in your own browser (local storage) and never sent anywhere.</li>
<li>GitHub, as the host, may process technical data such as IP addresses to deliver and secure the site. See the <a class="u" href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">GitHub privacy statement</a>.</li></ul>""")
     + block("02 // Skills", "The skills", """
<ul><li>The skills run inside the AI assistant you choose. The project runs no servers and never receives your files, Strava data or conversations.</li>
<li>What you share with your assistant is handled under that provider's terms and privacy policy, and Strava data under Strava's terms.</li>
<li>The scripts send nothing over the network. They never print GPS coordinates and can blank GPS near your home.</li>
<li>Downloads come from GitHub releases, under GitHub's terms.</li></ul>""")
     + block("03 // Contact", "Questions", f'<p>Open an issue on <a class="u" href="{REPO}/issues">GitHub</a>. If this page changes, the date at the top changes too.</p>'))

# ---------------------------------------------------------------- Disclaimer
page("disclaimer", "Disclaimer", "Disclaimer: Athlete Skills", "Athlete Skills gives training insight only, not medical advice, and is not affiliated with any brand it mentions.",
     "00 // Disclaimer", "Disclaimer", f"Please read before relying on any result. Last updated {UPDATED}.",
     block("01 // Not medical advice", "Training insight, not medical advice", """
<p>The skills describe your training data. They do not diagnose, treat or prevent any condition, and they are not a substitute for a doctor, physiotherapist or qualified coach. If you have pain, an injury, a health condition, or unusual heart rate or breathing, stop and get professional advice.</p>""")
     + block("02 // Estimates", "Estimates have limits", """
<p>Results depend on the data you provide. Devices drift, GPS jumps and screenshots can be misread, which is why values from images are confirmed with you first. Estimates such as threshold pace, FTP, VO2max-style scores and race predictions come from published formulas and are approximations.</p>""")
     + block("03 // No warranty", "No warranty", """
<p>The software is provided "as is", without warranty of any kind, as set out in the MIT licence. Use it at your own risk.</p>""")
     + block("04 // Brands", "Not affiliated", """
<p>Athlete Skills is independent. It is not affiliated with, endorsed or sponsored by HYROX, Strava, Garmin, Anthropic or any other company or event named on this site. "Hyrox-format" describes the race format only. All trademarks belong to their owners.</p>"""))

# ---------------------------------------------------------------- Licence
page("licence", "Licence", "Licence: Athlete Skills", "Athlete Skills is open source under the MIT licence.",
     "00 // Licence", "Licence", "Free to use, change and share.",
     block("01 // Code", "MIT licence", f"""
<p>The skills, scripts and website code are released under the <a class="u" href="{REPO}/blob/main/LICENSE">MIT licence</a>: you can use, copy, modify and share them, including commercially, as long as you keep the copyright and licence notice. There is no warranty.</p>""")
     + block("02 // Exceptions", "What MIT does not cover", """
<ul><li><b>Photos</b> (the runner, cyclist and sled photos in <code>assets/hero-*</code>, also used on the Stories page and in <code>assets/og.jpg</code>): &copy; Pietro, all rights reserved. Please don't reuse them.</li>
<li><b>Fonts:</b> Inter and JetBrains Mono, under the SIL Open Font License 1.1 (copies in <code>assets/fonts</code>).</li>
<li><b>Brand names</b> mentioned on the site belong to their owners.</li></ul>"""))
