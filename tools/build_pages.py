#!/usr/bin/env python3
"""Build the website (index.html and one page per sport) from tools/site_data.py.

Run: python tools/build_pages.py
"""
import html
import re
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_data import CYC, COMMON_FAQ, DETAILS, GH, HYX, INPUTS, REL, RUN  # noqa: E402
from site_pages import PAGES  # noqa: E402
from site_skills import SKILLS  # noqa: E402
import logo_paths as LOGO  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = f"{GH}/athlete-skills"
VERSION = "v0.3"
SITE = "https://pietropavesi.github.io/athlete-skills/"
SPORTS = [RUN, CYC, HYX]
PLANNED = [("Swimming", "Pool lengths, stroke, sets and rest, critical swim speed. Open water next."),
           ("Triathlon", "Swim, T1, bike, T2 and run split automatically from one file."),
           ("Strength", "Exercises, sets, reps, rest and slowing reps, from a file or your notes.")]
CARD = {"running": "Session review, intervals vs plan, race review, training load, threshold pace and calculators.",
        "cycling": "Ride review, climbs, power profile and FTP, training load, workout check and calculators.",
        "hyrox-format": "Race review, progress across sims, a pacing plan for your goal time and station sessions."}


def esc(s):
    return html.escape(str(s), quote=True)


def head(title, desc, pre, path=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{path}">
<link rel="icon" href="{pre}assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{pre}assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{pre}assets/apple-touch-icon.png">
<meta name="theme-color" content="#0B0A09">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Athlete Skills">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}assets/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Athlete Skills: Turn Claude into your Sport Analyst">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="{pre}assets/fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{pre}assets/style.css">
<script>try{{const t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
</head>
<body>
<svg class="grain" aria-hidden="true"><filter id="grainf"><feTurbulence type="fractalNoise" baseFrequency=".82" numOctaves="3" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#grainf)"/></svg>
"""


def header(pre, current=None):
    sports = "".join(
        f'<a href="{pre}{p["slug"]}/index.html"{" aria-current=page" if p["slug"] == current else ""}>{esc(p["name"])}</a>'
        for p in SPORTS)
    on_sport = current in [p["slug"] for p in SPORTS]
    return f"""<header><div class="wrap">
  <a class="brand" href="{pre}index.html" aria-label="Athlete Skills home">{logo_mark("mark")}<span>Athlete Skills</span></a>
  <div class="right"><nav>
    <details class="menu"><summary{" class=on" if on_sport else ""}>Sports</summary><div class="drop">{sports}<a href="{pre}index.html#sports">All sports</a><a class="show-m" href="{pre}index.html#how">How it works</a><a class="show-m" href="{pre}about/index.html">About</a><a class="show-m" href="{REPO}">GitHub</a></div></details>
    <a class="hide-m" href="{pre}index.html#how">How it works</a>
    <a class="hide-m" href="{pre}about/index.html"{" aria-current=page" if current == "about" else ""}>About</a>
    <a class="nbtn hide-s" href="{REPO}">GitHub</a>
    <details class="menu dl"><summary class="nbtn solid">Download</summary><div class="drop">
      <a href="{REL}/athlete-skills-all.zip"><b>All skills</b><small>17 skills, every sport</small></a>
      {"".join(f'<a href="{REL}/{p["slug"]}-skills.zip"><b>{esc(p["name"])}</b><small>{len(DETAILS[p["slug"]])} skills</small></a>' for p in SPORTS)}
      <p>Each download holds one zip per skill. The Claude app takes one skill zip at a time: unpack, then upload each under Settings, Capabilities, Skills.</p>
    </div></details></nav><button type="button" class="mode" id="mode" aria-label="Switch light or dark mode"><i></i><span>Dark</span></button></div>
</div></header>
<main>
"""


def footer(pre):
    return f"""</main>
<footer><div class="wrap">
  <div class="fgrid">
    <div class="fbrand"><a class="brand" href="{pre}index.html">{logo_mark("mark")}<span>Athlete Skills</span></a>
      <p>Free, open-source Agent Skills that turn your AI assistant into a careful sport analyst. Scripts compute every number; the assistant explains it.</p>
      <a class="btn" href="{REPO}">Star on GitHub</a></div>
    <nav aria-label="Sports"><h4>Sports</h4><a href="{pre}running/index.html">Running</a><a href="{pre}cycling/index.html">Cycling</a><a href="{pre}hyrox-format/index.html">Hyrox-format</a><a href="{pre}index.html#sports">Planned sports</a></nav>
    <nav aria-label="Learn"><h4>Learn</h4><a href="{pre}guides/index.html">Guides</a><a href="{pre}stories/index.html">Stories</a><a href="{pre}faq/index.html">FAQ</a><a href="https://agentskills.io">Agent Skills format</a></nav>
    <nav aria-label="Project"><h4>Project</h4><a href="{pre}about/index.html">About</a><a href="{REPO}">GitHub</a><a href="{REPO}/releases/latest">Latest release</a><a href="{REPO}/issues">Report an issue</a></nav>
    <nav aria-label="Legal"><h4>Legal</h4><a href="{pre}privacy/index.html">Privacy</a><a href="{pre}disclaimer/index.html">Disclaimer</a><a href="{pre}licence/index.html">Licence</a><a href="https://www.strava.com/legal/api">Strava API terms</a></nav>
  </div>
  <div class="fbottom"><span>&copy; 2026 Athlete Skills contributors &middot; MIT licence &middot; {VERSION}</span><span>Training insight only, never medical advice. Not affiliated with Strava, HYROX or any assistant provider.</span></div>
</div></footer>
<script>
document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{{
  const t=b.parentElement.querySelector('code').textContent;
  try{{await navigator.clipboard.writeText(t);b.textContent='Copied';}}catch(e){{b.textContent='Select it';}}
  setTimeout(()=>{{b.textContent='Copy';}},1600);
}}));
(()=>{{
  const b=document.getElementById('mode'),r=document.documentElement,mq=matchMedia('(prefers-color-scheme: dark)');
  const cur=()=>r.dataset.theme||(mq.matches?'dark':'light');
  const label=()=>{{b.querySelector('span').textContent=cur()==='dark'?'Light':'Dark';}};
  b.addEventListener('click',()=>{{const n=cur()==='dark'?'light':'dark';r.dataset.theme=n;try{{localStorage.setItem('theme',n);}}catch(e){{}}label();}});
  mq.addEventListener('change',label);label();
}})();
document.addEventListener('click',e=>{{document.querySelectorAll('details.menu[open]').forEach(d=>{{if(!d.contains(e.target))d.removeAttribute('open');}});}});
document.querySelectorAll('.tabs').forEach(tl=>{{
  const tabs=[...tl.querySelectorAll('button')];
  tabs.forEach(t=>t.addEventListener('click',()=>{{
    tabs.forEach(x=>{{const on=x===t;x.setAttribute('aria-selected',on);document.getElementById(x.getAttribute('aria-controls')).hidden=!on;}});
  }}));
}});
</script>
</body>
</html>
""".replace("{{", "{").replace("}}", "}")


def logo_mark(cls):
    return (f'<svg class="{cls}" viewBox="{LOGO.VIEWBOX}" aria-hidden="true" focusable="false">'
            f'<path fill="currentColor" d="{LOGO.INK}"/><path fill="var(--accent)" d="{LOGO.ACCENT}"/></svg>')


def cmd(text):
    return f'<div class="cmd"><code>{esc(text)}</code><button type="button" data-copy>Copy</button></div>'


def install_card(sport, name, skills):
    n = len(skills)
    npx = "npx skills add PietroPavesi/athlete-skills " + " ".join(f"--skill {s[0]}" for s in skills)
    sid = sport.replace("-", "")
    tabs = [("code", "Claude Code"), ("app", "Claude app"), ("other", "Other agents")]
    btns = "".join(f'<button type="button" role="tab" id="t-{sid}-{k}" aria-controls="p-{sid}-{k}" '
                   f'aria-selected="{"true" if i == 0 else "false"}">{v}</button>' for i, (k, v) in enumerate(tabs))
    return f"""<div class="install">
  <div class="head"><h3>Install all {n} {esc(name.lower())} skills</h3><div class="tabs" role="tablist">{btns}</div></div>
  <div class="pane" id="p-{sid}-code" role="tabpanel">
    {cmd("/plugin marketplace add PietroPavesi/athlete-skills")}
    {cmd(f"/plugin install {sport}@athlete-skills")}
    <p class="note">Two commands in Claude Code. The first adds the library, the second installs this sport only. From a terminal, start each with <code>claude plugin</code> instead of the slash.</p>
  </div>
  <div class="pane" id="p-{sid}-app" role="tabpanel" hidden>
    <ol><li>In claude.ai or the desktop app, open <b>Customize, Plugins</b> and add the marketplace <code>PietroPavesi/athlete-skills</code>.</li>
    <li>Install <b>{esc(sport)}</b>.</li></ol>
    <p class="note">Or upload skills one by one: <a class="u" href="{REL}/{sport}-skills.zip"><b>download all {n} zips</b></a> in one file, unpack it, and upload each zip under Settings, Capabilities, Skills. Code execution must be on.</p>
  </div>
  <div class="pane" id="p-{sid}-other" role="tabpanel" hidden>
    {cmd(npx)}
    <p class="note">For Claude Code, Cursor, Codex and other agents that read Agent Skills, through the open-source <a class="u" href="https://github.com/vercel-labs/skills">skills CLI</a> (Node.js 22 or later). Any assistant that runs Python can also use an unpacked skill folder.</p>
  </div>
</div>"""


HERO = {"running": ("hero", "Motion-blurred runner in orange and black"),
        "cycling": ("hero-cycling", "Motion-blurred cyclist riding a road bike, in orange and black"),
        "hyrox-format": ("hero-hyrox", "Motion-blurred athlete pushing a weighted sled, in orange and black")}


def skill_grid(sport, skills, pre=""):
    out = ['<div class="sgrid">']
    for i, (code, title, what, ask, gets, ins) in enumerate(skills):
        k = SKILLS[code]
        chips = "".join(f"<li>{esc(n)}</li>" for n, _ in k["caps"])
        out.append(f"""<a class="scard" href="{pre}{code}/index.html">
  <span class="num">{i + 1:02d}</span>
  <h3>{esc(title)}</h3><p>{esc(k['tagline'])}</p>
  <ul class="caps">{chips}</ul>
  <span class="go">{len(k['caps'])} tools &middot; Open &rarr;</span>
</a>""")
    out.append("</div>")
    return "\n".join(out)


def install_skill(sport, code, title):
    sid = code.replace("-", "")
    tabs = [("app", "Claude app"), ("code", "Claude Code"), ("other", "Other agents")]
    btns = "".join(f'<button type="button" role="tab" id="t-{sid}-{k}" aria-controls="p-{sid}-{k}" '
                   f'aria-selected="{"true" if i == 0 else "false"}">{v}</button>' for i, (k, v) in enumerate(tabs))
    return f"""<div class="install">
  <div class="head"><h3>Get {esc(title.lower())}</h3><div class="tabs" role="tablist">{btns}</div></div>
  <div class="pane" id="p-{sid}-app" role="tabpanel">
    <div class="actions"><a class="btn solid" href="{REL}/{code}.zip">Download {esc(code)}.zip</a><a class="btn" href="{REPO}/blob/main/skills/{sport}/{code}/SKILL.md">Read SKILL.md</a></div>
    <p class="note">Upload the zip in claude.ai or the Claude app under Settings, Capabilities, Skills. Code execution must be on.</p>
  </div>
  <div class="pane" id="p-{sid}-code" role="tabpanel" hidden>
    {cmd("/plugin marketplace add PietroPavesi/athlete-skills")}
    {cmd(f"/plugin install {sport}@athlete-skills")}
    <p class="note">Installs this skill together with the other {esc(sport)} skills. From a terminal, start each with <code>claude plugin</code> instead of the slash.</p>
  </div>
  <div class="pane" id="p-{sid}-other" role="tabpanel" hidden>
    {cmd(f"npx skills add PietroPavesi/athlete-skills --skill {code}")}
    <p class="note">For agents that read Agent Skills, through the open-source <a class="u" href="https://github.com/vercel-labs/skills">skills CLI</a> (Node.js 22 or later).</p>
  </div>
</div>"""


def skill_page(p, idx):
    sp = p["slug"]
    skills = DETAILS[sp]
    code, title, what, ask, gets, ins = skills[idx]
    k = SKILLS[code]
    tiles = "".join(f'<div class="tile"><span class="num">{i + 1:02d}</span><h3>{esc(n)}</h3><p>{esc(t)}</p></div>'
                    for i, (n, t) in enumerate(k["caps"]))
    others = "".join(f'<a href="../{c}/index.html"><span>{esc(t)}</span><small>{esc(SKILLS[c]["tagline"])}</small></a>'
                     for c, t, *_ in skills if c != code)
    o = [head(f"{title}: {p['name']} | Athlete Skills", f"{p['name']} {title.lower()}: {what}", "../../", f"{sp}/{code}/"),
         header("../../", sp)]
    o.append(f"""<section class="first hero"><div class="grid-bg"></div>
{hero_art("../../", sp)}<div class="wrap">
  <div class="coord"><span><b>00 // <a href="../index.html">{esc(p['name'].upper())}</a></b> &nbsp;/ {esc(title)}</span><span class="hide-s">Athlete data. AI skills.</span></div>
  <h1>{esc(title)}</h1>
  <p class="lede">{esc(what)}</p>
  {install_skill(sp, code, title)}
</div></section>
<section><div class="wrap">
  <p class="label">01 // What it does</p><h2>{len(k['caps'])} tools in one skill</h2>
  <p class="how-p">{esc(k['how'])}</p>
  <div class="tiles">{tiles}</div>
</div></section>
<section><div class="wrap two">
  <div><p class="label">02 // Ask it</p><h2>Ask in plain words</h2></div>
  <div><p class="ask big">&ldquo;{esc(ask)}&rdquo;</p>
  <h4 class="mini">What you can give it</h4><div class="chips">{''.join(f'<span>{esc(i)}</span>' for i in ins)}</div>
  <h4 class="mini">Good to know</h4><ul class="notes">{''.join(f'<li>{esc(n)}</li>' for n in k['notes'])}</ul></div>
</div></section>
<section><div class="wrap">
  <p class="label">03 // More {esc(p['name'].lower())}</p><h2>Other {esc(p['name'].lower())} skills</h2>
  <div class="others">{others}</div>
</div></section>
""")
    o.append(footer("../../"))
    return "".join(o)


def hero_art(pre, sport="running"):
    name, alt = HERO[sport]
    a = pre + f"assets/{name}-"
    srcs = "".join(f'<source type="image/{t}" srcset="{a}600.{t} 600w, {a}896.{t} 896w" sizes="(max-width:820px) 100vw, 45vw">' for t in ("avif", "webp"))
    return (f'<div class="art"><picture>{srcs}<img src="{a}896.jpg" srcset="{a}600.jpg 600w, {a}896.jpg 896w" '
            'sizes="(max-width:820px) 100vw, 45vw" width="896" height="1200" fetchpriority="high" decoding="async" '
            f'alt="{alt}"></picture></div>')


def sport_page(p):
    sp = p["slug"]
    skills = DETAILS[sp]
    o = [head(p["title"], p["desc"], "../", sp + "/"), header("../", sp)]
    o.append(f"""<section class="first hero"><div class="grid-bg"></div>
{hero_art("../", sp)}<div class="wrap">
  <div class="coord"><span><b>00 // {esc(p['name'].upper())}</b> &nbsp;{len(skills)} skills &middot; {VERSION}</span><span class="hide-s">Athlete data. AI skills.</span></div>
  <h1>{esc(p['h1'])}</h1>
  <p class="lede">{esc(p['lede'])}</p>
  {install_card(sp, p['name'], skills)}
  {('<p class="note" style="margin-top:16px">' + esc(p['disclaimer']) + '</p>') if p.get('disclaimer') else ''}
</div></section>
<section id="skills"><div class="wrap">
  <p class="label">01 // Skills</p><h2>The skills</h2>
  <p class="lede">Pick a skill to see every tool inside it, an example question and a direct download.</p>
  {skill_grid(sp, skills)}
</div></section>
<section><div class="wrap">
  <p class="label">02 // Example</p><h2>What you get back</h2>
  <p class="lede">{esc(p['pic_cap'].split('. ')[0])}. Scripts computed every number; the assistant wrote the explanation.</p>
  <div class="example">{''.join(f'<div><b>{esc(a)}</b><p>{esc(b)}</p></div>' for a, b in p['findings'])}</div>
  <p class="note" style="margin-top:14px">Example output from a synthetic test file.</p>
</div></section>
<section><div class="wrap two">
  <div><p class="label">03 // Details</p><h2>Details</h2><p class="lede">Inputs, methods and common questions.</p></div>
  <div class="fold">
    <details><summary>What you can give it</summary><div><table>{''.join(f'<tr><td>{esc(h)}</td><td>{esc(t)}</td></tr>' for h, t in INPUTS)}</table><p class="note" style="margin-top:12px">{esc(p['input_note'])}</p></div></details>
    <details><summary>Methods</summary><div><table>{''.join(f'<tr><td>{esc(m)}</td><td>{esc(h)}</td></tr>' for m, h in p['methods'])}</table></div></details>
    {''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in p['faq'] + COMMON_FAQ)}
  </div>
</div></section>
""")
    o.append(footer("../"))
    return "".join(o)


def extra_page(pg):
    o = [head(pg["title"], pg["desc"], "../", pg["slug"] + "/"), header("../", pg["slug"])]
    o.append(f"""<section class="first page-hero"><div class="grid-bg"></div><div class="wrap">
  <div class="coord"><span><b>{pg['label']}</b></span><span class="hide-s">Athlete data. AI skills.</span></div>
  <h1>{pg['h1']}</h1>
  <p class="lede">{pg['lede']}</p>
</div></section>
{pg['body']}
""")
    o.append(footer("../"))
    return "".join(o)


def home():
    o = [head("Athlete Skills", "Open-source sport skills that help AI assistants analyse your own training data: scripts compute the numbers, the assistant explains them.", ""),
         header("")]
    cards = "".join(f"""<a class="sport" href="{p['slug']}/index.html"><div class="top"><span>{esc(p['name'])}</span><span class="pill live">{len(DETAILS[p['slug']])} skills</span></div>
  <h3>{esc(p['h1'])}</h3><p>{esc(CARD[p['slug']])}</p><span class="go">Open &rarr;</span></a>""" for p in SPORTS)
    cards += "".join(f"""<div class="sport planned"><div class="top"><span>{esc(n)}</span><span class="pill">Planned</span></div><h3>{esc(n)}</h3><p>{esc(t)}</p></div>""" for n, t in PLANNED)
    o.append(f"""<section class="first hero"><div class="grid-bg"></div>
{hero_art("")}<div class="wrap">
  <div class="coord"><span><b>00 // Telemetry</b> &nbsp;Free &amp; open source Agent Skills</span><span class="hide-s">Athlete data. AI skills.</span></div>
  <h1>Turn Claude into your Sport Analyst</h1>
  <p class="lede">Free add-ons for Claude and other AI assistants. Share a workout, Strava activity, notes or screenshot. The skills handle the math; your AI explains what it means.</p>
  <div class="ctas"><a class="btn solid" href="#sports">Pick your sport</a><a class="btn" href="{REPO}">GitHub</a></div>
</div></section>
<section id="sports"><div class="wrap">
  <p class="label">01 // Sports</p><h2>Sports</h2>
  <p class="lede">One plugin per sport. Install a whole sport in two commands, or download a single skill.</p>
  <div class="sports">{cards}</div>
</div></section>
<section id="why"><div class="wrap">
  <p class="label">02 // Principle</p><p class="principle">Athlete data.<br><span>AI skills.</span></p>
  <div class="grid4">
    <div><h3>Numbers you can trust</h3><p>Every pace, split and watt comes from code that gives the same answer every time. The assistant never guesses a number it can calculate.</p></div>
    <div><h3>Your data, your questions</h3><p>Made for one athlete looking at their own training. Not a coaching platform, not a leaderboard.</p></div>
    <div><h3>Any input</h3><p>Watch files, Strava, screenshots, photos of a treadmill screen or results page, or splits typed as text.</p></div>
    <div><h3>Works where you are</h3><p>Built on the open Agent Skills format. Claude today, and other assistants that support Agent Skills or run Python.</p></div>
  </div>
</div></section>
<section id="how"><div class="wrap">
  <p class="label">03 // How it works</p><h2>How it works</h2>
  <div class="grid4 steps">
    <div><h3>Install</h3><p>Pick a sport and install all its skills at once. In the Claude app, upload the zips under Settings, Capabilities, Skills. In Claude Code, run two commands. Other agents use <code>npx skills add</code>. Each sport page shows the exact steps.</p></div>
    <div><h3>Share</h3><p>A watch file, your Strava, a screenshot or plain text. Add context too: what you're training for, your goal race, how the session felt, your threshold pace or FTP. Values read from images are confirmed with you first.</p></div>
    <div><h3>Call</h3><p>Ask in plain words, like &ldquo;Review my last run&rdquo;. Your assistant picks the right skill, or name it yourself: &ldquo;Use the race review skill&rdquo;. The skill runs its own tools on your data and returns the numbers.</p></div>
    <div><h3>Ask</h3><p>&ldquo;Did I start too fast?&rdquo; &ldquo;Which station cost me most?&rdquo; You get a plain answer, where each number came from, and you can keep asking follow-up questions.</p></div>
  </div>
</div></section>
<section><div class="wrap two">
  <div><p class="label">04 // Install</p><h2>Install everything</h2><p class="lede">All three sports in Claude Code.</p></div>
  <div>{cmd("/plugin marketplace add PietroPavesi/athlete-skills")}{''.join(cmd(f"/plugin install {p['slug']}@athlete-skills") for p in SPORTS)}
  <p class="note" style="margin-top:12px">Each sport page has the Claude app and other-agent options, and a download for every skill.</p></div>
</div></section>
""")
    o.append(footer(""))
    return "".join(o)


GH_LINK = re.compile(r'(<a\b[^>]*?href="https://github\.com[^"]*")(?![^>]*target=)')


def write(path, html_text):
    """Write a page; every GitHub link opens in a new tab."""
    with open(path, "w") as f:
        f.write(GH_LINK.sub(r'\1 target="_blank" rel="noopener"', html_text))


if __name__ == "__main__":
    write(os.path.join(ROOT, "index.html"), home())
    print("wrote index.html")
    for pg in PAGES:
        os.makedirs(os.path.join(ROOT, pg["slug"]), exist_ok=True)
        write(os.path.join(ROOT, pg["slug"], "index.html"), extra_page(pg))
        print("wrote", pg["slug"] + "/index.html")
    for p in SPORTS:
        os.makedirs(os.path.join(ROOT, p["slug"]), exist_ok=True)
        write(os.path.join(ROOT, p["slug"], "index.html"), sport_page(p))
        print("wrote", p["slug"] + "/index.html")
        for i, sk in enumerate(DETAILS[p["slug"]]):
            d = os.path.join(ROOT, p["slug"], sk[0])
            os.makedirs(d, exist_ok=True)
            write(os.path.join(d, "index.html"), skill_page(p, i))
