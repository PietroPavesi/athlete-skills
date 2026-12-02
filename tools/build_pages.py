#!/usr/bin/env python3
"""Build the website (index.html and one page per sport) from tools/site_data.py.

Run: python tools/build_pages.py
"""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_data import CYC, COMMON_FAQ, DETAILS, GH, HYX, INPUTS, REL, RUN  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = f"{GH}/athlete-skills"
VERSION = "v0.3"
SPORTS = [RUN, CYC, HYX]
PLANNED = [("Swimming", "Pool lengths, stroke, sets and rest, critical swim speed. Open water next."),
           ("Triathlon", "Swim, T1, bike, T2 and run split automatically from one file."),
           ("Strength", "Exercises, sets, reps, rest and slowing reps, from a file or your notes.")]
CARD = {"running": "Session review, intervals vs plan, race review, training load, threshold pace and calculators.",
        "cycling": "Ride review, climbs, power profile and FTP, training load, workout check and calculators.",
        "hyrox-format": "Race review, progress across sims, a pacing plan for your goal time and station sessions."}


def esc(s):
    return html.escape(str(s), quote=True)


def head(title, desc, pre):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}assets/style.css">
<script>try{{const t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
</head>
<body>
<svg class="grain" aria-hidden="true"><filter id="grainf"><feTurbulence type="fractalNoise" baseFrequency=".82" numOctaves="3" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#grainf)"/></svg>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<filter id="blurHeavy" x="-30%" y="-20%" width="160%" height="140%"><feGaussianBlur stdDeviation="32 1.5"/></filter>
<filter id="blurMid" x="-25%" y="-15%" width="150%" height="130%"><feGaussianBlur stdDeviation="14 1.1"/></filter>
<filter id="ember" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="48 26"/></filter></defs></svg>
"""


def header(pre, current=None):
    links = "".join(
        f'<a href="{pre}{p["slug"]}/index.html"{" aria-current=page" if p["slug"] == current else ""}>{esc(p["name"])}</a>'
        for p in SPORTS)
    return f"""<header><div class="wrap">
  <a class="brand" href="{pre}index.html"><i></i>Athlete Skills</a>
  <div class="right"><nav>{links}<a class="hide-s" href="{REPO}">GitHub</a></nav><button type="button" class="mode" id="mode" aria-label="Switch light or dark mode"><i></i><span>Dark</span></button></div>
</div></header>
<main>
"""


def footer(pre):
    return f"""</main>
<footer><div class="wrap">
  <p>Athlete Skills. Independent, open source, MIT licence. Not affiliated with Strava, HYROX or any assistant provider. Training insight only, never medical advice.</p>
  <nav><a href="{REPO}">GitHub</a><a href="{REPO}/releases/latest">Latest release</a><a href="{REPO}/blob/main/LICENSE">Licence</a><a href="https://agentskills.io">Agent Skills format</a><a href="https://www.strava.com/legal/api">Strava API terms</a></nav>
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


def skill_rows(sport, skills):
    out = ['<div class="list">']
    for code, title, what, ask, gets, ins in skills:
        out.append(f"""<details id="{code}">
  <summary><div class="t"><h3>{esc(title)}</h3><code>{esc(code)}</code></div><p class="d">{esc(what)}</p><span class="plus" aria-hidden="true">+</span></summary>
  <div class="body">
    <div><h4>Ask it</h4><p class="ask">&ldquo;{esc(ask)}&rdquo;</p><div class="chips">{''.join(f'<span>{esc(i)}</span>' for i in ins)}</div></div>
    <div><h4>What you get</h4><ul>{''.join(f'<li>{esc(g)}</li>' for g in gets)}</ul></div>
    <div class="actions"><a class="btn solid" href="{REL}/{code}.zip">Download zip</a><a class="btn" href="{REPO}/blob/main/skills/{sport}/{code}/SKILL.md">SKILL.md</a>{cmd(f"npx skills add PietroPavesi/athlete-skills --skill {code}")}</div>
  </div>
</details>""")
    out.append("</div>")
    return "\n".join(out)


def sport_page(p):
    sp = p["slug"]
    skills = DETAILS[sp]
    o = [head(p["title"], p["desc"], "../"), header("../", sp)]
    o.append(f"""<section class="first hero"><div class="grid-bg"></div>
<div class="art" aria-hidden="true"><svg viewBox="0 0 960 680" preserveAspectRatio="xMidYMid slice">
  <g filter="url(#ember)"><ellipse cx="590" cy="310" rx="260" ry="165" fill="#FF4D00" opacity=".62"/><ellipse cx="460" cy="370" rx="220" ry="110" fill="#FF6A1A" opacity=".42"/><ellipse cx="700" cy="240" rx="150" ry="95" fill="#FF3B00" opacity=".4"/></g>
  <g filter="url(#blurHeavy)" opacity=".75"><rect x="180" y="195" width="540" height="16" fill="#FF4D00" opacity=".7"/><rect x="140" y="295" width="590" height="24" fill="#FF6A1A" opacity=".55"/><rect x="220" y="420" width="460" height="14" fill="#FF4D00" opacity=".6"/>
    <path fill="var(--sil)" d="M585,115 C612,115 632,135 630,162 C628,186 607,202 582,202 L548,225 L645,258 L705,212 L724,230 L650,295 L538,272 L495,355 L605,425 L562,555 L532,548 L562,442 L456,385 L382,475 L270,522 L258,495 L356,448 L432,340 L488,220 L405,242 L348,305 L326,288 L390,212 L525,186 Z"/></g>
  <g filter="url(#blurMid)" opacity=".88"><path fill="var(--sil)" d="M610,112 C635,112 652,132 650,158 C648,182 628,198 604,198 L572,222 L668,255 L728,210 L744,226 L672,290 L562,268 L518,352 L628,422 L585,552 L556,545 L585,438 L480,382 L406,472 L295,518 L284,492 L380,445 L455,338 L512,218 L430,238 L372,300 L352,284 L415,210 L548,184 Z"/><rect x="595" y="136" width="95" height="9" rx="4" fill="#FF6A1A"/></g>
  <g stroke="currentColor" stroke-opacity=".2"><line x1="80" y1="142" x2="960" y2="142"/><line x1="140" y1="298" x2="960" y2="298"/><line x1="60" y1="468" x2="960" y2="468"/></g>
</svg></div><div class="wrap">
  <div class="coord"><span><b>00 // {esc(p['name'].upper())}</b> &nbsp;{len(skills)} skills &middot; {VERSION}</span><span class="hide-s">Scripts compute. AI explains.</span></div>
  <h1>{esc(p['h1'])}</h1>
  <p class="lede">{esc(p['lede'])}</p>
  {install_card(sp, p['name'], skills)}
  {('<p class="note" style="margin-top:16px">' + esc(p['disclaimer']) + '</p>') if p.get('disclaimer') else ''}
</div></section>
<section id="skills"><div class="wrap">
  <p class="label">01 // Skills</p><h2>The skills</h2>
  <p class="lede">Open a skill for an example question, what it gives you and a direct download.</p>
  {skill_rows(sp, skills)}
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


def home():
    o = [head("Athlete Skills", "Open-source sport skills that help AI assistants analyse your own training data: scripts compute the numbers, the assistant explains them.", ""),
         header("")]
    cards = "".join(f"""<a class="sport" href="{p['slug']}/index.html"><div class="top"><span>{esc(p['name'])}</span><span class="pill live">{len(DETAILS[p['slug']])} skills</span></div>
  <h3>{esc(p['h1'])}</h3><p>{esc(CARD[p['slug']])}</p><span class="go">Open &rarr;</span></a>""" for p in SPORTS)
    cards += "".join(f"""<div class="sport planned"><div class="top"><span>{esc(n)}</span><span class="pill">Planned</span></div><h3>{esc(n)}</h3><p>{esc(t)}</p></div>""" for n, t in PLANNED)
    o.append(f"""<section class="first hero"><div class="grid-bg"></div>
<div class="art" aria-hidden="true"><svg viewBox="0 0 960 680" preserveAspectRatio="xMidYMid slice">
  <g filter="url(#ember)"><ellipse cx="590" cy="310" rx="260" ry="165" fill="#FF4D00" opacity=".62"/><ellipse cx="460" cy="370" rx="220" ry="110" fill="#FF6A1A" opacity=".42"/><ellipse cx="700" cy="240" rx="150" ry="95" fill="#FF3B00" opacity=".4"/></g>
  <g filter="url(#blurHeavy)" opacity=".75"><rect x="180" y="195" width="540" height="16" fill="#FF4D00" opacity=".7"/><rect x="140" y="295" width="590" height="24" fill="#FF6A1A" opacity=".55"/><rect x="220" y="420" width="460" height="14" fill="#FF4D00" opacity=".6"/>
    <path fill="var(--sil)" d="M585,115 C612,115 632,135 630,162 C628,186 607,202 582,202 L548,225 L645,258 L705,212 L724,230 L650,295 L538,272 L495,355 L605,425 L562,555 L532,548 L562,442 L456,385 L382,475 L270,522 L258,495 L356,448 L432,340 L488,220 L405,242 L348,305 L326,288 L390,212 L525,186 Z"/></g>
  <g filter="url(#blurMid)" opacity=".88"><path fill="var(--sil)" d="M610,112 C635,112 652,132 650,158 C648,182 628,198 604,198 L572,222 L668,255 L728,210 L744,226 L672,290 L562,268 L518,352 L628,422 L585,552 L556,545 L585,438 L480,382 L406,472 L295,518 L284,492 L380,445 L455,338 L512,218 L430,238 L372,300 L352,284 L415,210 L548,184 Z"/><rect x="595" y="136" width="95" height="9" rx="4" fill="#FF6A1A"/></g>
  <g stroke="currentColor" stroke-opacity=".2"><line x1="80" y1="142" x2="960" y2="142"/><line x1="140" y1="298" x2="960" y2="298"/><line x1="60" y1="468" x2="960" y2="468"/></g>
</svg></div><div class="wrap">
  <div class="coord"><span><b>00 // Telemetry</b> &nbsp;Open-source Agent Skills &middot; {VERSION} &middot; MIT</span><span class="hide-s">Scripts compute. AI explains.</span></div>
  <h1>Your training data,<br>explained.</h1>
  <p class="lede">Sport skills for AI assistants. Share a watch file, your Strava, a screenshot or a few lines of text. Small scripts compute the numbers; your assistant tells you what they mean.</p>
  <div class="ctas"><a class="btn solid" href="#sports">Pick your sport</a><a class="btn" href="{REPO}">GitHub</a></div>
</div></section>
<section id="sports"><div class="wrap">
  <p class="label">01 // Sports</p><h2>Sports</h2>
  <p class="lede">One plugin per sport. Install a whole sport in two commands, or download a single skill.</p>
  <div class="sports">{cards}</div>
</div></section>
<section id="why"><div class="wrap">
  <p class="label">02 // Principle</p><p class="principle">Scripts compute.<br><span>AI explains.</span></p>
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
    <div><h3>Install</h3><p>Two commands in Claude Code, a plugin marketplace in the Claude app, or <code>npx skills add</code> for other agents.</p></div>
    <div><h3>Share</h3><p>A file, your Strava, a screenshot or plain text. Values read from images are shown to you to confirm first.</p></div>
    <div><h3>Compute</h3><p>Parsing and every metric run as Python in the assistant's sandbox. Nothing is sent anywhere else.</p></div>
    <div><h3>Ask</h3><p>&ldquo;Did I start too fast?&rdquo; &ldquo;Which station cost me most?&rdquo; You get the answer and where each number came from.</p></div>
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


if __name__ == "__main__":
    with open(os.path.join(ROOT, "index.html"), "w") as f:
        f.write(home())
    print("wrote index.html")
    for p in SPORTS:
        os.makedirs(os.path.join(ROOT, p["slug"]), exist_ok=True)
        with open(os.path.join(ROOT, p["slug"], "index.html"), "w") as f:
            f.write(sport_page(p))
        print("wrote", p["slug"] + "/index.html")
