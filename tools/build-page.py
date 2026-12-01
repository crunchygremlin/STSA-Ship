#!/usr/bin/env python3
"""Render docs/index.html (the GitHub Pages status page) from docs/stsa-data.json.

No templating library and no external assets: the page has to sit in the repo and
work as-is from Pages, so everything is inline. Run after tools/stsa-scan.py.
"""

import datetime
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "docs" / "stsa-data.json").read_text())
OUT = ROOT / "docs" / "index.html"

COUNTS = DATA["counts"]
CHECKS = DATA["checks"]
CLUSTERS = DATA["clusters"]
ROSTER = DATA["roster"]
ROLE_TOTALS = DATA["role_totals"]
EDGES = DATA["era_edges"]

ROLE_ORDER = [
    "scout", "fighter", "corvette", "frigate", "cruiser", "battleship", "capital",
    "carrier", "bomber", "station", "platform", "support", "freighter", "colony",
    "construction", "troop", "supply", "prototype", "ssp",
]
ROLES = [r for r in ROLE_ORDER if r in ROLE_TOTALS]
ERA_LABELS = [f"E{i + 1}" for i in range(len(EDGES))]


def esc(value):
    return html.escape(str(value), quote=True)


def num(value):
    return f"{value:,}"


def era_range(index):
    lo, hi = EDGES[index]
    return f"{lo:,}" if lo == hi else f"{lo:,}–{hi:,}"


def era_cost(index):
    """Short form for the column headers: 0-9k, 9.6-10.6k, 13k."""
    def short(value):
        if value == 0:
            return "0"
        if value % 1000 == 0:
            return f"{value // 1000}k"
        return f"{value / 1000:.1f}k"

    lo, hi = EDGES[index]
    return short(lo) if lo == hi else f"{short(lo)}–{short(hi)}"


def cell_counts(cluster_id, era_index):
    bucket = ROSTER.get(f"{cluster_id}|{era_index}", {})
    return {role: len(bucket.get(role, [])) for role in ROLES}


def cluster_total(cluster_id):
    return sum(sum(cell_counts(cluster_id, e).values()) for e in range(len(EDGES)))


def last_era(cluster_id):
    for e in reversed(range(len(EDGES))):
        if sum(cell_counts(cluster_id, e).values()):
            return e
    return None


def heat_cells(cluster_id, peak):
    out = []
    for e in range(len(EDGES)):
        counts = cell_counts(cluster_id, e)
        total = sum(counts.values())
        if not total:
            out.append('<td class="heat-empty" title="nothing in this era">·</td>')
            continue
        weight = (total / peak) ** 0.5
        alpha = 0.10 + 0.60 * weight
        top = ", ".join(
            f"{role} {n}" for role, n in sorted(counts.items(), key=lambda kv: -kv[1])[:3] if n
        )
        out.append(
            f'<td class="heat" style="--a:{alpha:.3f}" title="{esc(top)}">'
            f'<span>{num(total)}</span></td>'
        )
    return "".join(out)


def bar(value, peak, tone="cool"):
    width = 0 if not peak else max(1.5, 100 * value / peak)
    return (
        f'<span class="bar {tone}"><span style="width:{width:.1f}%"></span></span>'
    )


def stat_card(label, value, note):
    return (
        '<div class="card stat">'
        f'<div class="stat-value">{value}</div>'
        f'<div class="stat-label">{label}</div>'
        f'<div class="stat-note">{note}</div>'
        "</div>"
    )


def build_stats():
    broken = len(CHECKS["broken"])
    unbuildable = sum(
        1 for d in CHECKS["broken"] if any("unbuildable" in p for p in d["problems"])
    )
    cards = [
        ("Races", num(COUNTS["races"]), "designing here"),
        ("Hulls", num(COUNTS["hulls"]), "mod + usable vanilla"),
        ("Mod designs", num(COUNTS["designs"]), f'+{num(COUNTS["vanilla_designs"])} vanilla loadable'),
        ("Techs", num(COUNTS["techs"]), "priced by era-explorer"),
        ("Clusters", num(len(CLUSTERS)), "shared module lineages"),
        ("Eras", num(len(EDGES)), "600-point seam"),
        ("Broken designs", num(broken), f"{num(unbuildable)} unbuildable, {num(broken - unbuildable)} overflow"),
        ("Dead modules", num(len(CHECKS["dead_modules"])), "mounted, never unlockable"),
    ]
    return "".join(stat_card(*c) for c in cards)


def build_coverage():
    peak = max(
        sum(cell_counts(c["id"], e).values())
        for c in CLUSTERS
        for e in range(len(EDGES))
    )
    head = "".join(
        f'<th class="era-col"><span class="era-id">{era}</span>'
        f'<span class="era-cost">{era_cost(i)}</span></th>'
        for i, era in enumerate(ERA_LABELS)
    )
    rows = []
    for cluster in CLUSTERS:
        cid = cluster["id"]
        stop = last_era(cid)
        short = len(cluster["races"]) > 1
        races = ", ".join(esc(r) for r in cluster["races"])
        marker = ""
        if stop is not None and stop < len(EDGES) - 1:
            marker = (
                f'<span class="flag" title="no design past {ERA_LABELS[stop]}">'
                f'stops at {ERA_LABELS[stop]}</span>'
            )
        rows.append(
            "<tr>"
            f'<th class="c-name"><span class="cid">{cid}</span>'
            f'<span class="c-label">{esc(cluster["label"])}</span>{marker}'
            f'<span class="c-races">{races}</span></th>'
            f"{heat_cells(cid, peak)}"
            f'<td class="c-total{" dim" if short else ""}">{num(cluster_total(cid))}</td>'
            "</tr>"
        )
    return (
        '<table class="heat-table">'
        f'<thead><tr><th class="corner">cluster</th>{head}<th class="era-col">total</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
        f'<p class="legend">Cells are designs in that cluster and era; hover for the role split. '
        f'· means nothing at all. {num(peak)} is the fullest cell.</p>'
    )


def build_roles():
    peak = max(ROLE_TOTALS.values())
    order = sorted(ROLES, key=lambda r: -ROLE_TOTALS[r])
    items = []
    for role in order:
        value = ROLE_TOTALS[role]
        tone = "warn" if value <= 30 else "cool"
        items.append(
            '<div class="role">'
            f'<span class="role-name">{esc(role)}</span>'
            f"{bar(value, peak, tone)}"
            f'<span class="role-value">{value}</span>'
            "</div>"
        )
    return "".join(items)


def build_checks():
    dead = CHECKS["dead_modules"]
    dead_rows = "".join(
        f"<tr><td><code>{esc(module)}</code></td><td>{len(names)}</td>"
        f"<td class=\"muted\">{esc(', '.join(names[:6]))}"
        f"{' …' if len(names) > 6 else ''}</td></tr>"
        for module, names in sorted(dead.items(), key=lambda kv: -len(kv[1]))
    )
    broken_rows = "".join(
        f"<tr><td>{esc(d['name'])}</td><td><code>{esc(d['hull'])}</code></td>"
        f"<td>{esc(d['race'])}</td>"
        f"<td class=\"muted\">{esc('; '.join(d['problems']))}</td></tr>"
        for d in sorted(CHECKS["broken"], key=lambda d: (d["race"], d["name"]))
    )
    hulls = CHECKS["hulls_without_tech"]  # hull names, one per chip
    hull_chips = "".join(f'<span class="chip mono">{esc(h)}</span>' for h in hulls)
    foreign = len(CHECKS["foreign"])
    defaults = len(CHECKS["missing_race_defaults"])
    undefined = len(CHECKS["undefined_modules"])
    defaults_tone = "bad" if defaults else "ok"
    undefined_tone = "bad" if undefined else "ok"
    return f"""
<section id="checks">
  <h2>Checks</h2>
  <div class="cards checks-grid">
    <div class="card"><div class="k">broken designs</div><div class="v bad">{num(len(CHECKS['broken']))}</div>
      <p>break their own hull or race</p></div>
    <div class="card"><div class="k">dead modules</div><div class="v bad">{num(len(dead))}</div>
      <p>mounted, and no tech unlocks them</p></div>
    <div class="card"><div class="k">unreachable hulls</div><div class="v warn">{num(len(hulls))}</div>
      <p>no tech unlocks the hull itself</p></div>
    <div class="card"><div class="k">foreign hulls</div><div class="v">{num(foreign)}</div>
      <p>designs on another race's hull — usually deliberate</p></div>
    <div class="card"><div class="k">undefined modules</div><div class="v {undefined_tone}">{num(undefined)}</div>
      <p>every mounted UID exists</p></div>
    <div class="card"><div class="k">missing race defaults</div><div class="v {defaults_tone}">{num(defaults)}</div>
      <p>every race has its essential ships</p></div>
  </div>

  <h3>Modules nothing unlocks</h3>
  <table class="plain">
    <thead><tr><th>module</th><th>designs</th><th>mounted by</th></tr></thead>
    <tbody>{dead_rows}</tbody>
  </table>

  <details>
    <summary>All {num(len(CHECKS['broken']))} broken designs</summary>
    <table class="plain">
      <thead><tr><th>design</th><th>hull</th><th>race</th><th>problem</th></tr></thead>
      <tbody>{broken_rows}</tbody>
    </table>
  </details>

  <details>
    <summary>{num(len(hulls))} hulls with no unlocking tech</summary>
    <div class="chips">{hull_chips}</div>
  </details>
</section>"""


NEEDS_WORK = [
    (
        "The Corsair / Draugar line stops at era 3",
        "C2",
        "Every other cluster reaches the top era at 21,000 research. C2 has nothing past "
        "13,000, and never builds a scout, corvette, battleship, carrier, bomber, platform, "
        "freighter, colony, construction or supply design at any era.",
    ),
    (
        "Auxiliaries are almost all vanilla",
        "9 construction · 21 colony",
        "Mod-wide that is it, and most races fall back to Colony Ship, Terran Constructor and "
        "Human Troop. Race-flavoured auxiliaries widen every cluster at once for little work.",
    ),
    (
        "Bombers and scouts are thin",
        "15 bombers · 28 scouts",
        "Across 21 races, and 6 clusters field no bomber at all. Both roles are cheap to add "
        "because they do not need a new hull line.",
    ),
    (
        "Nine modules are dead tech",
        "Raider Bay, MeteorPart, Pirate Inhibitor",
        "Designs mount them and nothing can unlock them, so those designs can never be built. "
        "Fixing the tech chain is cheaper than replacing the ships.",
    ),
    (
        "104 designs mount another race's modules",
        "AncientShield2kw, Fighter Shield",
        "The race that owns the design cannot research what it mounts. Most are a single shared "
        "module — AncientShield2kw appears in dozens of designs.",
    ),
    (
        "34 hulls have no unlocking tech",
        "unreachable",
        "The hull exists, but no tech grants it, so nothing on it can be built in play.",
    ),
]


def build_needs_work():
    cards = []
    for title, tag, body in NEEDS_WORK:
        cards.append(
            '<div class="card need">'
            f'<div class="need-tag">{esc(tag)}</div>'
            f"<h3>{esc(title)}</h3>"
            f"<p>{esc(body)}</p>"
            "</div>"
        )
    return "".join(cards)


SUBPAGES = [
    ("roster", "Full roster",
     "Every cluster by era and role, with the counts behind the heat grid."),
    ("status", "The checks",
     "Broken designs, dead modules, unreachable hulls and the rest, with names."),
]

HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
SEPARATOR = re.compile(r"^\|?[\s:-]*-[\s:-]*$")
INLINE_CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def inline_md(text):
    """The subset of markdown the generated docs use: code, bold, links."""
    out = html.escape(text, quote=False)
    out = INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", out)
    out = BOLD.sub(lambda m: f"<strong>{m.group(1)}</strong>", out)
    return LINK.sub(
        lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>', out
    )


def md_table(lines, start):
    """Parse one pipe table; returns (html, next line index)."""
    rows = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
        i += 1
    header, body = rows[0], rows[1:]
    if body and all(re.fullmatch(r":?-{2,}:?", c) for c in body[0]):
        aligns = ["num" if c.endswith(":") else "" for c in body[0]]
        body = body[1:]
    else:
        aligns = [""] * len(header)

    def cells(row, tag):
        return "".join(
            f'<{tag} class="{aligns[j] if j < len(aligns) else ""}">{inline_md(c)}</{tag}>'
            for j, c in enumerate(row)
        )

    head = f"<thead><tr>{cells(header, 'th')}</tr></thead>" if header else ""
    rows_html = "".join(f"<tr>{cells(r, 'td')}</tr>" for r in body)
    return (
        f'<div class="scroll"><table>{head}<tbody>{rows_html}</tbody></table></div>',
        i,
    )


def md_to_html(markdown):
    """Render the generated docs (headings, tables, lists, paragraphs)."""
    lines = markdown.splitlines()
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("|"):
            table, i = md_table(lines, i)
            out.append(table)
            continue
        heading = HEADING.match(stripped)
        if heading:
            level = 2 if len(heading.group(1)) <= 2 else 3
            if level == 2 and not out:
                i += 1  # the doc title, already in the page header
                continue
            out.append(f"<h{level}>{inline_md(heading.group(2))}</h{level}>")
            i += 1
            continue
        if stripped.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(f"<li>{inline_md(lines[i].strip()[2:])}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
            continue
        para = []
        while i < len(lines):
            candidate = lines[i].strip()
            if not candidate or candidate.startswith(("|", "#", "- ")):
                break
            para.append(candidate)
            i += 1
        out.append(f"<p>{inline_md(' '.join(para))}</p>")
    return "\n".join(out)


def render_doc(stem, title, lede):
    markdown = (ROOT / "docs" / f"{stem}.md").read_text()
    body = md_to_html(markdown)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — STSA Ship Programme</title>
<style>{CSS}</style>
</head>
<body>

<header class="subhero">
  <div class="wrap">
    <a class="back" href="index.html">← status page</a>
    <h1>{esc(title)}</h1>
    <p class="lede">{esc(lede)}</p>
  </div>
</header>

<main class="wrap prose">
{body}
<nav class="pager">
  <a class="btn" href="index.html">Status page</a>
  <a class="btn" href="roster.html">Roster</a>
  <a class="btn" href="status.html">Checks</a>
  <a class="btn" href="stsa-data.json">Raw dataset</a>
</nav>
</main>

<footer>
  <div class="wrap">
    <span>Rendered from <code>docs/{esc(stem)}.md</code> by <code>tools/build-page.py</code></span>
    <span><a href="index.html">status page</a></span>
  </div>
</footer>

</body>
</html>
"""
    out = ROOT / "docs" / f"{stem}.html"
    out.write_text(page)
    print(f"wrote {out.relative_to(ROOT)} ({len(page) / 1024:.0f} KB)")


CSS = """
:root{
  --bg:#05080f; --panel:#0b1220; --panel-2:#0e1728; --line:#1b2a42; --line-soft:#152236;
  --ink:#dce8f7; --muted:#7f93ad; --cyan:#6ee7ff; --cyan-dim:#2a7f96;
  --amber:#fbbf24; --red:#fb7185; --green:#4ade80; --mono:ui-monospace,SFMono-Regular,Menlo,monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0; background:var(--bg); color:var(--ink);
  font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif;
  -webkit-font-smoothing:antialiased;
}
a{color:var(--cyan); text-decoration:none}
a:hover{text-decoration:underline}
code{font-family:var(--mono); font-size:.86em; color:#b9d5ef; background:#0c1728;
  border:1px solid var(--line-soft); border-radius:5px; padding:.08em .4em}
.wrap{max-width:1120px; margin:0 auto; padding:0 24px}

header.hero{
  position:relative; overflow:hidden; border-bottom:1px solid var(--line);
  background:
    radial-gradient(900px 380px at 12% -10%, rgba(110,231,255,.16), transparent 70%),
    radial-gradient(700px 320px at 92% 0%, rgba(157,110,255,.14), transparent 70%),
    linear-gradient(180deg,#070d18,#05080f);
}
header.hero::before{
  content:""; position:absolute; inset:0; opacity:.55; pointer-events:none;
  background-image:
    radial-gradient(1.4px 1.4px at 18% 28%, #cfe8ff, transparent),
    radial-gradient(1.1px 1.1px at 44% 62%, #9fd0ff, transparent),
    radial-gradient(1.6px 1.6px at 71% 22%, #e8f4ff, transparent),
    radial-gradient(1px 1px at 86% 55%, #a9c8ff, transparent),
    radial-gradient(1.2px 1.2px at 33% 84%, #cfe8ff, transparent),
    radial-gradient(1px 1px at 60% 38%, #ffffff, transparent),
    radial-gradient(1.3px 1.3px at 8% 68%, #bcd7ff, transparent),
    radial-gradient(1px 1px at 95% 88%, #cfe8ff, transparent);
  background-size:340px 260px, 260px 200px, 420px 300px, 300px 240px, 380px 280px, 220px 180px, 340px 260px, 400px 320px;
}
.hero-inner{position:relative; padding:64px 0 40px}
.eyebrow{font-family:var(--mono); font-size:12px; letter-spacing:.22em; text-transform:uppercase;
  color:var(--cyan); opacity:.85; margin:0 0 14px}
h1{font-size:clamp(34px,5.4vw,58px); line-height:1.05; margin:0; letter-spacing:-.02em; font-weight:750}
h1 .accent{background:linear-gradient(100deg,#6ee7ff,#9d7bff 60%,#f0abfc);
  -webkit-background-clip:text; background-clip:text; color:transparent}
.lede{max-width:62ch; color:#a9bdd6; font-size:17px; margin:18px 0 22px}
.chips{display:flex; flex-wrap:wrap; gap:8px; margin:0 0 26px}
.chip{font-family:var(--mono); font-size:12px; color:#a9c6e2; background:#0a1422;
  border:1px solid var(--line); border-radius:999px; padding:5px 11px; white-space:nowrap}
.chip.mono{font-size:11px}
.cta{display:flex; flex-wrap:wrap; gap:10px}
.btn{display:inline-flex; align-items:center; gap:8px; padding:10px 16px; border-radius:10px;
  border:1px solid var(--line); color:var(--ink); background:#0c1626; font-size:14px; font-weight:560}
.btn:hover{border-color:var(--cyan-dim); text-decoration:none; background:#0f1c30}
.btn.primary{background:linear-gradient(135deg,#124a5c,#135a6d); border-color:#1d7f96; color:#e8fbff}

main{padding:46px 0 20px}
section{margin:0 0 58px}
h2{font-size:24px; letter-spacing:-.01em; margin:0 0 6px; font-weight:680}
h3{font-size:17px; margin:28px 0 12px; font-weight:640}
.sec-note{color:var(--muted); font-size:14px; margin:0 0 20px}

.cards{display:grid; gap:14px}
.stats{grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); margin-bottom:8px}
.card{background:linear-gradient(180deg,var(--panel-2),var(--panel)); border:1px solid var(--line);
  border-radius:14px; padding:16px 18px}
.stat-value{font-size:30px; font-weight:700; letter-spacing:-.02em; line-height:1.1;
  font-variant-numeric:tabular-nums}
.stat-label{font-size:12px; text-transform:uppercase; letter-spacing:.12em; color:var(--cyan);
  margin-top:8px}
.stat-note{font-size:12.5px; color:var(--muted); margin-top:3px}

.heat-table{width:100%; border-collapse:separate; border-spacing:6px 5px; font-variant-numeric:tabular-nums}
.heat-table thead th{font-size:11px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted);
  font-weight:600; text-align:center; padding:0 0 6px}
.heat-table thead th.corner{text-align:left}
.era-col .era-id{display:block; color:#9fb6d0; font-size:11px}
.era-col .era-cost{display:block; font-family:var(--mono); font-size:11px; color:#5d7490;
  text-transform:none; letter-spacing:0}
.heat-table tbody th{text-align:left; padding:7px 8px; font-weight:600; vertical-align:middle;
  background:#0a1422; border:1px solid var(--line); border-radius:10px; min-width:190px}
.cid{font-family:var(--mono); font-size:11px; color:var(--cyan); margin-right:7px}
.c-label{font-size:14px}
.c-races{display:block; font-size:11.5px; color:var(--muted); font-weight:400; margin-top:2px;
  max-width:230px}
.flag{display:inline-block; margin-left:8px; font-size:10.5px; letter-spacing:.06em;
  text-transform:uppercase; color:#1a1206; background:var(--amber); border-radius:5px;
  padding:1px 6px; font-weight:700; vertical-align:1px}
td.heat{text-align:center; border-radius:9px; border:1px solid rgba(110,231,255,.22);
  background:rgba(110,231,255,var(--a)); color:#eaf9ff; font-weight:600; font-size:13.5px;
  padding:9px 4px; min-width:52px}
td.heat-empty{text-align:center; color:#33465e; border:1px dashed #1a2740; border-radius:9px;
  padding:9px 4px; font-size:14px}
td.c-total{text-align:right; padding:0 10px; font-weight:700; color:#cfe4f7; font-size:13.5px}
td.c-total.dim{color:var(--amber)}
.legend{color:var(--muted); font-size:12.5px; margin:10px 2px 0}

.roles{display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:6px 26px}
.role{display:grid; grid-template-columns:104px 1fr 46px; align-items:center; gap:10px;
  font-size:13px; padding:3px 0}
.role-name{color:#a9c6e2; font-family:var(--mono); font-size:12px}
.role-value{text-align:right; font-variant-numeric:tabular-nums; color:#cfe4f7; font-weight:600}
.bar{height:7px; background:#0d1a2b; border-radius:99px; overflow:hidden; display:block}
.bar>span{display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,#2a7f96,#6ee7ff)}
.bar.warn>span{background:linear-gradient(90deg,#8a5a12,#fbbf24)}

.needs{grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.card.need{padding:18px 20px}
.card.need h3{margin:10px 0 8px; font-size:16px; line-height:1.35}
.card.need p{margin:0; color:#9db2cb; font-size:13.5px}
.need-tag{font-family:var(--mono); font-size:11px; color:var(--amber); letter-spacing:.04em;
  text-transform:uppercase}

.checks-grid{grid-template-columns:repeat(3,minmax(0,1fr)); margin-bottom:8px}
.checks-grid .card p{margin:4px 0 0; color:var(--muted); font-size:12.5px}
.checks-grid .k{font-size:11.5px; letter-spacing:.1em; text-transform:uppercase; color:#8ea6c0}
.checks-grid .v{font-size:26px; font-weight:700; font-variant-numeric:tabular-nums; margin-top:4px}
.v.bad{color:var(--red)} .v.warn{color:var(--amber)} .v.ok{color:var(--green)}

table.plain{width:100%; border-collapse:collapse; font-size:13px; margin:6px 0 4px}
table.plain th{text-align:left; font-size:11px; letter-spacing:.09em; text-transform:uppercase;
  color:#7f93ad; font-weight:600; padding:8px 10px; border-bottom:1px solid var(--line)}
table.plain td{padding:7px 10px; border-bottom:1px solid var(--line-soft); vertical-align:top}
table.plain tbody tr:hover td{background:#0a1524}
.muted{color:var(--muted)}
details{margin-top:16px; border:1px solid var(--line); border-radius:12px; background:#080f1b;
  padding:0 16px}
details summary{cursor:pointer; padding:13px 0; font-size:14px; color:#bcd3ea; font-weight:560;
  list-style:none}
details summary::-webkit-details-marker{display:none}
details summary::before{content:"▸"; color:var(--cyan); margin-right:9px; display:inline-block;
  transition:transform .15s ease}
details[open] summary::before{transform:rotate(90deg)}
details[open]{padding-bottom:14px}
.chips{padding-bottom:6px}

footer{border-top:1px solid var(--line); padding:28px 0 54px; color:var(--muted); font-size:13px}
footer .wrap{display:flex; flex-wrap:wrap; gap:18px; justify-content:space-between}
footer a{color:#9db2cb}
footer code{font-size:11.5px}

@media (max-width:860px){
  .checks-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .heat-table{font-size:12px; border-spacing:4px 4px}
  .heat-table tbody th{min-width:150px}
  .c-races{display:none}
  td.heat,td.heat-empty{min-width:38px; padding:7px 2px; font-size:12px}
  .hero-inner{padding:44px 0 30px}
}
@media (max-width:560px){
  .checks-grid{grid-template-columns:1fr}
  .heat-table thead th.era-col:nth-child(n+5){display:none}
}

/* --- roster / status sub-pages --- */
.subhero{border-bottom:1px solid var(--line);
  background:radial-gradient(800px 320px at 18% -30%, rgba(110,231,255,.15), transparent 70%),
    linear-gradient(180deg,#070d18,#05080f)}
.subhero .wrap{padding:34px 24px 28px}
.back{font-family:var(--mono); font-size:11.5px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--muted)}
.back:hover{color:var(--cyan); text-decoration:none}
.subhero h1{font-size:clamp(28px,4vw,42px); margin:14px 0 8px}
.subhero .lede{margin:0; font-size:15px}
.prose{padding:34px 0 30px}
.prose h2{font-size:21px; margin:36px 0 10px}
.prose h2:first-of-type{margin-top:2px}
.prose h3{font-size:15.5px; margin:26px 0 8px; color:#c9dbee; font-weight:640}
.prose p{color:#a9bdd6; font-size:14.5px; max-width:78ch}
.prose ul{color:#a9bdd6; font-size:14px; padding-left:20px; max-width:78ch}
.prose li{margin:2px 0}
.prose strong{color:#e2eefa}
.scroll{overflow-x:auto; border:1px solid var(--line); border-radius:12px; background:#080f1b;
  padding:2px 12px; margin:14px 0}
.prose table{width:100%; border-collapse:collapse; font-size:13px; font-variant-numeric:tabular-nums}
.prose th{text-align:left; font-size:10.5px; letter-spacing:.09em; text-transform:uppercase;
  color:#7f93ad; font-weight:600; padding:9px 10px; border-bottom:1px solid var(--line);
  white-space:nowrap}
.prose td{padding:6px 10px; border-bottom:1px solid var(--line-soft); color:#cddff1}
.prose tbody tr:last-child td{border-bottom:none}
.prose tbody tr:hover td{background:#0b1626}
.prose .num{text-align:right; display:table-cell}
.pager{display:flex; flex-wrap:wrap; gap:10px; margin:38px 0 0}
"""

TODAY = datetime.date.today().isoformat()


def main():
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>STSA Ship Programme — status</title>
<meta name="description" content="Ship roster status for Star Trek: Shattered Alliance, a StarDrive mod: designs per tech cluster and era, gaps, and the checks.">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🛰️</text></svg>">
<style>{CSS}</style>
</head>
<body>

<header class="hero">
  <div class="wrap hero-inner">
    <p class="eyebrow">StarDrive · mod survey</p>
    <h1>STSA <span class="accent">Ship Programme</span></h1>
    <p class="lede">
      Every Star Trek: Shattered Alliance hull, design and tech, surveyed and sorted by
      shared module lineage and research era — so the gaps are visible instead of guessed at.
      The goal is a flyable design for every race, in every role, at every era.
    </p>
    <div class="chips">
      <span class="chip">Mods/Star Trek v1.60.0014</span>
      <span class="chip">{num(COUNTS['races'])} races</span>
      <span class="chip">{num(COUNTS['designs'])} designs</span>
      <span class="chip">{num(len(CLUSTERS))} clusters · {num(len(EDGES))} eras</span>
      <span class="chip">surveyed {TODAY}</span>
    </div>
    <div class="cta">
      <a class="btn primary" href="roster.html">Full roster</a>
      <a class="btn" href="klingon.html">Klingon weapon types</a>
      <a class="btn" href="lines.html">Lines &amp; plans</a>
      <a class="btn" href="status.html">The checks</a>
      <a class="btn" href="stsa-data.json">Raw dataset</a>
    </div>
  </div>
</header>

<main class="wrap">

<section id="numbers">
  <h2>At a glance</h2>
  <p class="sec-note">Read from the installed mod merged over the pristine vanilla content.</p>
  <div class="cards stats">{build_stats()}</div>
</section>

<section id="coverage">
  <h2>Coverage by cluster and era</h2>
  <p class="sec-note">
    Clusters are races whose designs mount the same modules — the tech tree itself is shared
    almost whole, so it cannot tell the races apart. Eras cut research cost at era-explorer's
    600-point seam: {esc(', '.join(f'{ERA_LABELS[i]} {era_range(i)}' for i in range(len(EDGES))))}.
  </p>
  {build_coverage()}
</section>

<section id="roles">
  <h2>Designs per role</h2>
  <p class="sec-note">All {num(COUNTS['designs'])} mod designs. Amber bars are roles with 30 or fewer designs mod-wide.</p>
  <div class="roles">{build_roles()}</div>
</section>

<section id="needs">
  <h2>What needs work</h2>
  <p class="sec-note">In the order it is cheapest to fix.</p>
  <div class="cards needs">{build_needs_work()}</div>
</section>

{build_checks()}

<section id="method">
  <h2>How this was measured</h2>
  <p class="sec-note">
    <code>tools/stsa-scan.py</code> builds a scratch repo view whose <code>game/Content</code>
    symlinks the <em>pristine</em> vanilla content and whose <code>game/Mods</code> points at the
    installed mod, then prices every design with <code>~/Code/era-explorer/era-scan.py</code>.
    Reading the install's own Content instead would count every mod file twice.
  </p>
  <div class="cards stats">
    <div class="card stat"><div class="stat-value">{num(COUNTS['folders'])}</div><div class="stat-label">design folders</div><div class="stat-note">scanned and priced</div></div>
    <div class="card stat"><div class="stat-value">{num(COUNTS['vanilla_designs'])}</div><div class="stat-label">vanilla designs</div><div class="stat-note">still loadable alongside</div></div>
    <div class="card stat"><div class="stat-value">{num(len(CHECKS['scan_errors']))}</div><div class="stat-label">scan errors</div><div class="stat-note">folders that failed to price</div></div>
  </div>
</section>

</main>

<footer>
  <div class="wrap">
    <span>Generated from <code>docs/stsa-data.json</code> by <code>tools/build-page.py</code> · {TODAY}</span>
    <span><a href="roster.html">roster</a> · <a href="status.html">checks</a> ·
      <a href="klingon.html">klingon</a> · <a href="lines.html">lines</a> ·
      <a href="https://github.com/crunchygremlin/STSA-Ship">source</a></span>
  </div>
</footer>

</body>
</html>
"""
    OUT.write_text(page)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(page) / 1024:.0f} KB)")
    for stem, title, lede in SUBPAGES:
        render_doc(stem, title, lede)


if __name__ == "__main__":
    main()
