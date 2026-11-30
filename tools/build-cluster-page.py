#!/usr/bin/env python3
"""Render docs/klingon.html from specs/klingon-clusters.json.

One page, no external assets: it has to work as-is from GitHub Pages. The CSS is
the status page's, imported rather than copied, so the two pages stay one design.

    python3 tools/klingon-clusters.py --out specs/klingon-clusters.json [...]
    python3 tools/build-cluster-page.py
"""

import html
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / 'specs' / 'klingon-clusters.json').read_text())
OUT = ROOT / 'docs' / 'klingon.html'


def _css():
    spec = importlib.util.spec_from_file_location('build_page', ROOT / 'tools' / 'build-page.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CSS


def esc(value):
    return html.escape(str(value), quote=True)


def short(n):
    n = float(n)
    if n >= 1_000_000:
        return f'{n / 1_000_000:.1f}M'
    if n >= 1_000:
        return f'{n / 1_000:.0f}k'
    return f'{n:.0f}'


def per_hit(school):
    top = school.get('top_weapon')
    if not top or not top['hits']:
        return None
    return top['damage'] / top['hits']


SCHOOL_ORDER = ['beams', 'torpedoes', 'cannons', 'plasma', 'missiles']
SCHOOL_NOTE = {
    'beams': 'A steady stream of energy that is held on the target.',
    'torpedoes': 'A warhead that is launched and flies to the target.',
    'cannons': 'Short bursts of energy fired from a barrel.',
    'plasma': 'A ball of plasma, only usable very close.',
    'missiles': 'Many small guided warheads, fired from far away.',
}


def school_cards():
    by_key = {c['key']: c for c in DATA['clusters']}
    champion = by_key[DATA['champion']]
    torpedoes = by_key['torpedoes']
    cards = [
        ('Winner', champion['name'],
         f"{champion['wins']} matches won, {champion['losses']} lost. "
         f"{short(champion['damage_for'])} damage dealt, {champion['deaths']} ships lost. "
         f"Its best ship is {champion['best']['name']}."),
        ('Most kills', torpedoes['name'],
         f"{torpedoes['kills']} ships destroyed, more than every other group together. "
         f"Cheapest ship that wins: D12Brel mk2, 1,120 research."),
        ('Even', by_key['cannons']['name'],
         f"{by_key['cannons']['wins']} match won, {by_key['cannons']['losses']} lost, "
         f"{by_key['cannons']['draws']} drawn. Only corvette-sized hulls carry these guns."),
        ('No damage', by_key['plasma']['name'],
         f"0 damage in {by_key['plasma']['played'] // 2} fights, "
         f"{by_key['plasma']['deaths']} ships lost. The gun reaches 900; every other reaches 4,000+."),
    ]
    out = []
    for label, name, body in cards:
        out.append(
            '<div class="card need">'
            f'<div class="need-tag">{esc(label)}</div>'
            f'<h3>{esc(name)}</h3>'
            f'<p>{esc(body)}</p>'
            '</div>'
        )
    return ''.join(out)


def school_table():
    by_key = {c['key']: c for c in DATA['clusters']}
    rows = []
    for key in SCHOOL_ORDER:
        c = by_key[key]
        first = (f"{c['first_own']:,}" if c.get('first_own') is not None else '—')
        roles = ', '.join(c['roles']) if c['roles'] else 'no ship'
        best = c['best']['name'] if c.get('best') else '—'
        record = f"{c['wins']}–{c['losses']}–{c['draws']}" if c['played'] else '—'
        damage = short(c['damage_for']) if c['damage_for'] else '—'
        rows.append(
            '<tr>'
            f'<td><strong>{esc(c["name"])}</strong><br><span class="muted">{esc(SCHOOL_NOTE[key])}</span></td>'
            f'<td class="num">{first}</td>'
            f'<td class="num">{c["ships"]}</td>'
            f'<td>{esc(roles)}</td>'
            f'<td>{esc(best)}</td>'
            f'<td class="num">{record}</td>'
            f'<td class="num">{damage}</td>'
            '</tr>'
        )
    return (
        '<div class="scroll"><table>'
        '<thead><tr><th>group</th><th class="num">research</th><th class="num">ships</th>'
        '<th>hull sizes used</th><th>best ship</th><th class="num">matches w–l–d</th>'
        '<th class="num">damage dealt</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
        '<p class="muted">Research is the cheapest Klingon gun of that type. Fights and damage '
        'are the six matches below; ships that never fought are not counted.</p>'
    )


def fight_table():
    rows = []
    for m in DATA['matchups']:
        r = m['record']
        verdict = {'a': ('won by ' + m['a']['school']), 'b': ('won by ' + m['b']['school']),
                   'draw': 'even'}[r['verdict']]
        rows.append(
            '<tr>'
            f'<td>{esc(m["hull"].replace("Kling_", ""))}</td>'
            f'<td>{esc(m["a"]["name"])}<br><span class="muted">{esc(m["a"]["school"])}, '
            f'{m["a"]["dps"]:,} damage/s</span></td>'
            f'<td>{esc(m["b"]["name"])}<br><span class="muted">{esc(m["b"]["school"])}, '
            f'{m["b"]["dps"]:,} damage/s</span></td>'
            f'<td>{esc(verdict)}</td>'
            f'<td class="num">{short(r["a_damage"])} / {short(r["b_damage"])}</td>'
            f'<td class="num">{r["a_kills"]} / {r["b_kills"]}</td>'
            '</tr>'
        )
    return (
        '<div class="scroll"><table>'
        '<thead><tr><th>hull</th><th>ship A</th><th>ship B</th><th>result</th>'
        '<th class="num">damage A / B</th><th class="num">kills A / B</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
        '<p class="muted">Each pair flew four times, twice from each side, 90 seconds per '
        'flight. Same hull means the ships carry the same amount of armour, so the difference '
        'is the weapons.</p>'
    )


FINDINGS = [
    ('Most Klingon ships are torpedo ships',
     '37 of the 49 fighting designs do most of their damage with torpedoes. Beams appear only '
     'on battleship, capital and one fighter hull; cannons only on corvettes. No Klingon ship '
     'mounts a missile at all.'),
    ('On the same hull, beams do about three times the damage',
     'BirdOfDeath: 2.08M with beams against 0.74M with torpedoes. C9Warblood: 7.20M against '
     '2.29M. Neither ship was destroyed in 90 seconds, so this is damage done, not a win by kill.'),
    ('Why: many small hits beat a few big ones',
     'The main beam lands 68,324 hits of about 120 damage. Torpedoes land 34–208 hits of about '
     '11,500 and 3,300. So one torpedo hit is 27 to 94 times heavier, and arrives 300 to 2,000 '
     'times less often.'),
    ('Plasma cannot reach',
     'The plasma gun fires at 900 and does 3,600 damage a second on paper. The guns it meets '
     'fire from 4,000 to 13,500. It fired zero times in four fights and was destroyed in all four.'),
    ('Cannons stop at the small end',
     'Every cannon ship is a corvette. The best one does 361 damage a second; the torpedo '
     'corvette on the same 70-cell hull does 2,638. That match was an exact draw, 46k damage each.'),
    ('The torpedo ship is the better buy',
     'D12Brel mk2 needs 1,120 research and destroys another corvette in about 21 seconds. The '
     'beam winner needs 81,540 research and cannot finish a capital ship inside 90 seconds.'),
    ('Even the torpedo ships lean on a beam',
     'The torpedo group dealt 3.16M damage in total. 1.90M of it came from a beam the same ships '
     'carry, not from their torpedoes.'),
]


def findings():
    items = ''.join(
        f'<div class="card need"><h3>{esc(title)}</h3><p>{esc(body)}</p></div>'
        for title, body in FINDINGS
    )
    return f'<div class="cards needs">{items}</div>'


def main():
    champion = {c['key']: c for c in DATA['clusters']}[DATA['champion']]
    body = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Klingon ship design — four weapon types</title>
<meta name="description" content="Every Klingon ship in the Star Trek: Shattered Alliance mod, sorted by weapon type, then fought against each other on the same hulls.">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🛰️</text></svg>">
<style>{_css()}</style>
</head>
<body>

<header class="hero">
  <div class="wrap hero-inner">
    <p class="eyebrow">StarDrive · Klingon ship design</p>
    <h1>Four ways to <span class="accent">do damage</span></h1>
    <p class="lede">
      Every Klingon ship in the mod, sorted by which weapon does most of its damage.
      Then the four groups fought each other, four times each, on hulls they share —
      so the only thing that changed was the guns.
    </p>
    <div class="chips">
      <span class="chip">{DATA['designs']} Klingon designs</span>
      <span class="chip">{sum(c['ships'] for c in DATA['clusters'])} with a weapon</span>
      <span class="chip">{len(DATA['matchups'])} matches · {DATA['fought']} fights</span>
      <span class="chip">winner: {esc(champion['name'])}</span>
    </div>
    <div class="cta">
      <a class="btn primary" href="#fights">The fights</a>
      <a class="btn" href="#findings">What it means</a>
      <a class="btn" href="index.html">Status page</a>
    </div>
  </div>
</header>

<main class="wrap">

<section id="groups">
  <h2>The four groups</h2>
  <p class="sec-note">One ship belongs to the group that does most of its damage. One group
    has no ship at all: no Klingon design mounts a missile.</p>
  <div class="cards needs">{school_cards()}</div>
</section>

<section id="table">
  <h2>Every weapon type, side by side</h2>
  {school_table()}
</section>

<section id="fights">
  <h2>The fights</h2>
  {fight_table()}
</section>

<section id="findings">
  <h2>What it means</h2>
  <div class="cards needs">{findings()}</div>
</section>

<section id="method">
  <h2>How this was measured</h2>
  <p class="sec-note">
    <code>tools/klingon-clusters.py</code> reads the mod the game reads, prices every tech,
    sorts each design by the damage its weapons do, and writes
    <code>specs/klingon-clusters.json</code> plus the arena spec. The fights ran on four
    separate game installs at 90 seconds each; the per-weapon numbers come from the hit
    logs, not from the paper stat line.
  </p>
  <div class="pager">
    <a class="btn" href="https://github.com/crunchygremlin/STSA-Ship/blob/main/specs/klingon-clusters.json">Raw data</a>
    <a class="btn" href="https://github.com/crunchygremlin/STSA-Ship/blob/main/specs/arena-clusters.txt">Arena spec</a>
    <a class="btn" href="index.html">Status page</a>
    <a class="btn" href="roster.html">Roster</a>
  </div>
</section>

</main>

<footer>
  <div class="wrap">
    <span>Rendered from <code>specs/klingon-clusters.json</code> by
      <code>tools/build-cluster-page.py</code></span>
    <span><a href="index.html">status page</a></span>
  </div>
</footer>

</body>
</html>
"""
    OUT.write_text(body)
    print(f'wrote {OUT.relative_to(ROOT)} ({len(body) / 1024:.0f} KB)')


if __name__ == '__main__':
    sys.exit(main())
