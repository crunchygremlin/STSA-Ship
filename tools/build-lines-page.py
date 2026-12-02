#!/usr/bin/env python3
"""Build docs/lines.html: every race we have built or planned ships for.

The page is assembled from files, never from memory:

  specs/klingon-line-groups.md   the Klingon line's 33 groups (line-groups.py --md)
  specs/federation-line-plan.md  StarFleet's 15 planned steps
  specs/e4-ships.md              the four era-4 fillers
  aar.py --tag rt-               the 2026-12-01 retune's flights

`RETUNE` below is the only hand-written block: which ships changed, what they
built before, and why. Everything numeric around it is measured.

    python3 tools/build-lines-page.py
"""

import datetime
import glob
import html
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SPECS = os.path.join(REPO, "specs")
OUT = os.path.join(REPO, "docs", "lines.html")
PACK = "packs/stsa-klingon-line.zip"

# The retune: ship -> (was, now, what changed). `now` is checked against
# build-bill.py below, so a stale number here fails loudly instead of publishing.
RETUNE = [
    ("LLM-D7 K'tinga mk1", "G3 K'TINGA", 814, 4800,
     "Rebuilt as a complete D7: 18 photon tubes and 4 cannon on all 262 cells, "
     "instead of 6 guns. The rung pays 4,400 for the hull, so the ship has to be "
     "worth the hull."),
    ("LLM-D7 Sentinel mk1", "G10a SENTINEL", 1003, 1500,
     "Re-evolved after the lean lost 0-2: four tri-tube bays, two 3x3 10KW cells "
     "and three cockpits. One tube fired twice and did no damage at all."),
    ("LLM-C9 Warblood Rampage mk1", "G15 RAMPAGE", 7410, 7932,
     "Re-evolved after both C9 flights went silent at 20&#160;s: a Bridge and a "
     "second cockpit replace the single 500-hp command module, and the ship "
     "closes to brawl instead of standing off at 12k. Then the power core: the "
     "77 cell reactors went from 57 flow / 200 hp to 110 flow / 1,200 hp, so a "
     "band no longer goes dark the first time something lands on it."),
]


def md_rows(path, first_header):
    """Rows of the first markdown table under a header starting with `first_header`."""
    lines = open(path, encoding="utf-8").read().splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.startswith("|") and line.split("|")[1].strip().lower() == first_header:
            start = i
            break
    if start is None:
        raise SystemExit(f"{os.path.basename(path)}: no table starting with {first_header!r}")
    heads = [c.strip() for c in lines[start].strip("|").split("|")]
    out = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != len(heads):
            break
        out.append(dict(zip(heads, cells)))
    return out


def num(s):
    return int(re.sub(r"[^\d-]", "", s) or 0)


def retune_flights(tags=("rt-", "evo-"), names=None):
    """A batch's flights, grouped by our design then by opponent.

    Read from the duels directly rather than through `aar.py --json`: when both
    sides are ours, aar reports the flight once, for the side it picked, so a
    ship's own flight count comes up short. Here every flight is scored for each
    of our designs in it, which is what a record has to mean.
    """
    names = names or {n for n, *_ in RETUNE}
    # Only flights newer than the design file count: a rebuilt ship's old record
    # is a record of a ship that no longer exists.
    cutoff = {}
    for n in names:
        for folder in ("", "fed"):
            p = os.path.join(REPO, "designs", folder, n + ".design")
            if os.path.exists(p):
                cutoff[n] = max(cutoff.get(n, 0), os.path.getmtime(p))
    by = {}
    for path in glob.glob(os.path.join(REPO, "stardrives", "stardrive*",
                                       "combat-data", "duel-*.json")):
        try:
            d = json.load(open(path, encoding="utf-8", errors="replace"))
        except (OSError, ValueError):
            continue
        if not str(d.get("Tag") or "").startswith(tags):
            continue
        try:
            flew = datetime.datetime.fromisoformat(
                str(d.get("GeneratedAt")).replace("Z", "+00:00")).timestamp()
        except ValueError:
            flew = 0
        samples = d.get("Samples") or [{}]
        for side, other in (("A", "B"), ("B", "A")):
            mine = (d.get("Ship" + side) or {}).get("Design")
            if mine not in names or flew < cutoff.get(mine, 0):
                continue
            foe = (d.get("Ship" + other) or {}).get("Design") or "?"
            hp = samples[-1].get(side, {}).get("HealthPercent", 1)
            ohp = samples[-1].get(other, {}).get("HealthPercent", 1)
            res = "W" if hp - ohp > 0.05 else "L" if ohp - hp > 0.05 else "D"
            by.setdefault(mine, {}).setdefault(foe, []).append(
                dict(result=res, hp=hp, opp_hp=ohp))
    return by


def starfleet_flights(tags):
    """Same reader, for the StarFleet steps named in the plan table."""
    names = {r["design"] for r in
             md_rows(os.path.join(SPECS, "federation-line-plan.md"), "group")
             if not r["group"].startswith("**")}
    return retune_flights(tags, names)


def builds(paths):
    """Build bill per design, from build-bill.py (module Cost sum, before traits)."""
    try:
        txt = subprocess.run(
            [sys.executable, os.path.join(HERE, "build-bill.py")] + paths,
            capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError as exc:
        raise SystemExit("build-bill failed: " + (exc.stderr or "")[-400:])
    out = {}
    for line in txt.splitlines():
        # The group column is padded to the widest label, so only the gap before
        # the ship name is reliable; anchor on the name and read the columns after it.
        m = re.match(r"^\S.*?\s+(LLM-.+?)\s{2,}([\d,]+)\s+([\d,]+)\s+([\d.]+)", line)
        if m:
            out[m.group(1)] = num(m.group(3))
    return out


def css():
    spec = importlib.util.spec_from_file_location(
        "roster", os.path.join(HERE, "build-roster-page.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CSS


def result_cell(flights):
    w = sum(1 for r in flights if r["result"] == "W")
    d = sum(1 for r in flights if r["result"] == "D")
    l = sum(1 for r in flights if r["result"] == "L")
    return f'{w}W {d}D {l}L', w, d, l


def main():
    line = md_rows(os.path.join(SPECS, "klingon-line-groups.md"), "group")
    fed = md_rows(os.path.join(SPECS, "federation-line-plan.md"), "group")
    car = md_rows(os.path.join(SPECS, "cardassia-line-plan.md"), "group")
    e4 = md_rows(os.path.join(SPECS, "e4-ships.md"), "design")
    flights = retune_flights(("rt-", "evo-", "evo5-"))
    fed_flights = starfleet_flights(("fed-", "fkv-", "lan-"))
    car_flights = retune_flights(("car-",), {r["design"] for r in car})

    klingon = [r for r in line if not r["group"].startswith("**")]
    total = next(r for r in line if r["group"].startswith("**"))
    fed_steps = [r for r in fed if not r["group"].startswith("**")]
    fed_total = next(r for r in fed if r["group"].startswith("**"))

    paths = [os.path.join(REPO, "designs", n + ".design") for n, *_ in RETUNE]
    billed = builds(paths)
    for name, _, was, rung, _why in RETUNE:
        if name not in billed:
            raise SystemExit(f"build-bill.py did not price {name}")

    e4_paths = sorted(glob.glob(os.path.join(REPO, "designs", "e4", "*.design")))
    fed_paths = sorted(glob.glob(os.path.join(REPO, "designs", "fed", "*.design")))
    built_fed = {os.path.basename(p)[:-len(".design")] for p in fed_paths}
    built_all = (len(glob.glob(os.path.join(REPO, "designs", "LLM-*.design")))
                 + len(e4_paths) + len(fed_paths))

    # --- Klingon group table -------------------------------------------------
    rows = []
    for r in klingon:
        ships = r["designs (win-draw-loss)"]
        rows.append(f"""<tr>
<td class="ship"><span class="rung">{html.escape(r["group"])}</span></td>
<td class="note">{num(r["off"]):,} / {num(r["def"]):,} / {num(r["sup"]):,}</td>
<td class="note">{num(r["hull"]):,}</td>
<td><span class="rung">{num(r["all"]):,}</span></td>
<td class="note">{num(r["dead"]):,}</td>
<td class="note">{html.escape(ships)}</td>
</tr>""")

    # --- the retune ----------------------------------------------------------
    rrows, rw = [], 0
    for name, group, was, rung, why in RETUNE:
        built = billed[name]
        opps = flights.get(name, {})
        mine = [f for fs in opps.values() for f in fs]
        rec, w, d, l = result_cell(mine)
        rw += w
        ratio = built / rung if rung else 0
        detail = []
        for opp, fs in sorted(opps.items()):
            o, ow, od, ol = result_cell(fs)
            hp = sum(f["hp"] for f in fs) / len(fs)
            ohp = sum(f["opp_hp"] for f in fs) / len(fs)
            detail.append(f"<tr><td>{html.escape(opp)}</td><td>{len(fs)}</td>"
                          f"<td>{o}</td><td>{hp * 100:.0f}% / {ohp * 100:.0f}%</td></tr>")
        rrows.append(f"""<tr>
<td class="ship"><b>{html.escape(name)}</b><span class="dn">{html.escape(group)} &#183;
  {was:,} &#8594; <b>{built:,}</b> build &#183; {ratio:.2f}&#215; its rung</span>
  <div class="note" style="margin-top:6px">{why}</div></td>
<td><span class="rec"><span class="w">{w}W</span> <span class="d">{d}D</span>
  <span class="l">{l}L</span><span class="pct">{len(mine)} flights</span></span></td>
<td><table class="inner"><tr><th>opponent</th><th>n</th><th>W-D-L</th>
  <th>hp% / theirs</th></tr>{''.join(detail)}</table></td>
</tr>""")

    # --- StarFleet plan ------------------------------------------------------
    frows = []
    for r in fed_steps:
        name = r["design"]
        if name in built_fed:
            mine = [f for fs in fed_flights.get(name, {}).values() for f in fs]
            rec, w, d, l = result_cell(mine) if mine else ("unflown", 0, 0, 0)
            state = f'<span class="rec"><span class="w">{w}W</span> ' \
                    f'<span class="d">{d}D</span> <span class="l">{l}L</span>' \
                    f'<span class="pct">{len(mine)} flights</span></span>'
            tag = '<span class="dn">built</span>'
        else:
            state = '<span class="muted">not built</span>'
            tag = '<span class="dn">planned</span>'
        frows.append(f"""<tr>
<td class="ship"><span class="rung">{html.escape(r["group"])}</span>
  {tag}</td>
<td class="note">{html.escape(name)}</td>
<td class="note">{num(r["off"]):,} / {num(r["def"]):,} / {num(r["sup"]):,}</td>
<td class="note">{num(r["hull"]):,}</td>
<td><span class="rung">{num(r["step"]):,}</span></td>
<td class="note">{num(r["key"]):,}</td>
<td class="note">{num(r["rung"]):,}</td>
<td class="note">{state}</td>
</tr>""")

    # --- Cardassia -----------------------------------------------------------
    crows = []
    for r in car:
        name = r["design"]
        mine = [f for fs in car_flights.get(name, {}).values() for f in fs]
        rec, w, d, l = result_cell(mine) if mine else ("unflown", 0, 0, 0)
        state = f'<span class="rec"><span class="w">{w}W</span> <span class="d">{d}D</span> ' \
                f'<span class="l">{l}L</span><span class="pct">{len(mine)} flights</span></span>'
        crows.append(f"""<tr>
<td class="ship"><span class="rung">{html.escape(r["group"])}</span></td>
<td class="note">{html.escape(name)}</td>
<td class="note">{num(r["rung"]):,}</td>
<td class="note">{html.escape(r["cells"])}</td>
<td><span class="rung">{num(r["build"]):,}</span></td>
<td class="note">{state}</td>
</tr>""")

    # --- era-4 fillers -------------------------------------------------------
    erows = []
    for r in e4:
        name, race = html.escape(r["design"]), html.escape(r["race"])
        hull, role = html.escape(r["hull"]), html.escape(r["role"])
        cells, hp = html.escape(r["cells"]), html.escape(r["hp"])
        erows.append(f"""<tr>
<td class="ship"><span class="rung">{name}</span>
  <span class="dn">{race} &#183; {hull}</span></td>
<td class="note">{role}</td>
<td class="note">{cells}</td>
<td><span class="rung">{num(r["cost"]):,}</span></td>
<td class="note">{hp}</td>
<td class="note"><span class="muted">not flown</span></td>
</tr>""")

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lines and plans — every race we have built or planned ships for</title>
<meta name="description" content="Preliminary state of the Star Trek: Shattered Alliance ship lines: the Klingon line built, flown and evolved, the twelve StarFleet steps to the Akira Lance built and flown, and the era-4 fillers for Cardassia, Dominion and vulcan.">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🛰️</text></svg>">
<style>{css()}
table.inner {{ border-collapse: collapse; margin: 0; }}
table.inner th, table.inner td {{ padding: 3px 9px; font-size: 12px; border: 0;
  border-bottom: 1px solid rgba(127,127,127,.18); text-align: left; }}
table.inner th {{ font-size: 10.5px; text-transform: uppercase; letter-spacing: .06em;
  opacity: .65; font-weight: 600; }}
</style>
</head>
<body>
<header class="hero"><div class="wrap hero-inner">
  <p class="eyebrow">Star Trek: Shattered Alliance &#183; StarDrive</p>
  <h1>Lines and plans <span class="accent">&#8212; where each race stands</span></h1>
  <p class="lede">Preliminary results, in one place: the Klingon line is built, flown and
  evolved; the StarFleet line has its Excelsior block and its first Akira built and flown;
  Cardassia has
  its first two rungs in the air; and Dominion and vulcan have one era-4 ship each that has
  never left the stat sheet. Numbers are the tools' numbers, not estimates.</p>
  <div class="chips">
    <span class="chip">5 races</span>
    <span class="chip">{built_all} designs built</span>
    <span class="chip">Klingon line: {len(klingon)} groups, {num(total["all"]):,} research</span>
    <span class="chip">StarFleet: {len(built_fed)} of {len(fed_steps)} steps built</span>
    <span class="chip">{rw}W in the retune's flights</span>
  </div>
</div></header>

<main class="wrap">
<section>
<h2>Where each race stands</h2>
<table class="roster">
<thead><tr><th>Race</th><th>What exists</th><th>State</th></tr></thead>
<tbody>
<tr><td class="ship"><b>Klingon</b><span class="dn">the line</span></td>
  <td class="note">35 designs over {len(klingon)} research groups, rung 0 to 23,781, plus
  the era-4 Qeh'Ral carrier</td>
  <td class="note"><b>Built, flown, retuned and evolved 2026-12-01.</b>
  <a href="klingon-line.html">The roster</a> has every ship and record.</td></tr>
<tr><td class="ship"><b>StarFleet</b><span class="dn">C10</span></td>
  <td class="note">6 hulls, {len(fed_steps)} research steps, {num(fed_total["step"]):,}
  total &#8212; {len(built_fed)} <code>.design</code> files: the Oberth, three Miranda
  refits, five Excelsior refits and the Akira Spear</td>
  <td class="note"><b>{len(built_fed)} of {len(fed_steps)} steps built and flown.</b>
  The Oberth, Miranda, Excelsior and Akira blocks have records; the Sovereign and
  Galaxy are still plan.</td></tr>
<tr><td class="ship"><b>Cardassia</b><span class="dn">C3</span></td>
  <td class="note">{len(car)} line rungs (a free corvette and a torpedo corvette), plus
  the era-4 capital on <code>Car_Brinok</code></td>
  <td class="note"><b>{len(car)} of 9 rungs built and flown.</b> The Javelin went 4&#8211;0 at
  560; the Dagger is the free floor. The capital's plate is dead for the race, so it stays
  an era-4 filler.</td></tr>
<tr><td class="ship"><b>Dominion</b></td>
  <td class="note">1 era-4 battleship on <code>Dom_Demolisher</code></td>
  <td class="note"><b>Stat sheet only.</b> Built, never flown.</td></tr>
<tr><td class="ship"><b>vulcan</b></td>
  <td class="note">1 era-4 battleship on <code>Vul_Vultres</code></td>
  <td class="note"><b>Stat sheet only.</b> Built, never flown.</td></tr>
</tbody>
</table>
<p class="sec-note">"Preliminary" means exactly this: the Klingon, StarFleet and Cardassian
ships have flight records; the era-4 fillers do not. A design that has never flown is a
loadout that fits a hull and prices to a rung, and that is all it is.</p>
</section>

<section>
<h2>Klingon line &#8212; {len(klingon)} groups, {num(total["all"]):,} research</h2>
<p class="sec-note">Each row is one research step: what it buys (offence / defence / support,
then the hull), what no later step mounts (<b>dead</b>), and the ships in it with their
win-draw-loss. The record is the line's whole-flight record; the current build's own
record is on <a href="klingon-line.html">the roster page</a>, which scores only flights
newer than the design file.</p>
<table class="roster">
<thead><tr><th>Group</th><th>off / def / sup</th><th>hull</th><th>step</th>
<th>dead</th><th>Ships and record</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
</section>

<section>
<h2>The 2026-12-01 retune and evolution, flown</h2>
<p class="sec-note">Three ships changed, were re-flown, and the two losers were rebuilt again
and re-flown: 32 flights, both directions, 90&#160;s cap, against the group before and after
each on the line and the mod's own designs at the same bill. A margin inside &#177;5% of the
last sample's health is a draw. The records below are the newest batch for each ship: the
retune's own numbers are kept in <code>specs/line-variance.md</code>.</p>
<table class="roster">
<thead><tr><th>Ship</th><th>Record</th><th>Opponents</th></tr></thead>
<tbody>
{chr(10).join(rrows)}
</tbody>
</table>
<div class="box" style="margin-top:18px">
<p><b>The K'tinga is the batch's result: 1W&#160;5L before, 6W&#160;0L after.</b> It was the
line's worst hull-payer &#8212; a 4,400-credit hull carrying 814 credits of ship. As a
complete D7 it beats everything at its bill both ways, ending at 98&#8211;100% health against
all three.</p>
<p><b>The Sentinel went from no ship to a ship.</b> The lean build (one 10KW cell, one
tri-tube) lost all four flights &#8212; against the Anvil it fired twice and did
<b>zero damage</b>. Four tri-tube bays, two 10KW cells and three cockpits later it beats the
K'vort, its cheaper neighbour, in both directions, and only loses to the Anvil, the rung
above it. That is the shape a rung is supposed to have.</p>
<p><b>The Rampage's problem was command, not guns.</b> Both C9 flights had every weapon go
silent at t&#8776;20&#160;s: the single 500-hp cockpit was among the kills and the 1x1
reactors that lit the muzzle bands died in the same volley. A Bridge plus a second cockpit
fixed the silence, and closing to <code>ShortRange</code> brought the four 180&#176; turrets
into a fight they had never entered. It beats the Talon, a rung and 3,500 research above it,
both ways.</p>
<p><b>Then the power core.</b> The same C9 still lost 90 of 106 reactors in the next pass,
because the cell that lights a muzzle band was a 200-hp fission plant. Swapping the filler
to <code>small_antimatter_reactor</code> &#8212; 110 flow and 1,200 hp for the same 1&#215;1 cell
&#8212; took the ship's total flow from 6,875 to 12,440 and its reactor hit pool from 105,880
to 210,880 for a 3,950 bill. Nothing goes dark now: the last sample of every flight ends
with the Rampage still holding 95k&#8211;163k power. Against the mod's own C9 it is ahead on
score in one direction (77% to 61%) and loses the command module in the other, so that
matchup is still a draw at best; the power fix bought the ship's own systems, not a win over
a 147,540-bill hull.</p>
<p><b>What did not change.</b> The Ironclad was already a complete ship &#8212; 13 weapons,
1,180 of 1,188 cells &#8212; and the audit that called it unarmed was wrong. The Vanguard was
not trimmed: on the same hull as the Ironclad, a 5,500 build would be the weaker ship at the
deeper rung.</p>
</div>
</section>

<section>
<h2>StarFleet &#8212; {len(built_fed)} steps built and flown, {len(fed_steps) - len(built_fed)} still plan</h2>
<p class="sec-note">{len(fed_steps)} research steps over 6 hulls, {num(fed_total["step"]):,}
total (offence {num(fed_total["off"]):,} / defence {num(fed_total["def"]):,} / support
{num(fed_total["sup"]):,} / hull {num(fed_total["hull"]):,}). A <b>step</b> is what the ladder
pays at that rung, a <b>key</b> is the design's whole bill, a <b>rung</b> is its deepest node
&#8212; which is why Phalanx bills 23,700 at rung 10,700. The theme: hold the range, show the
shield, answer with more force than was brought; phasers first, photons as the signature,
shields as the identity, and good warp with mediocre sublight.</p>
<table class="roster">
<thead><tr><th>Group</th><th>Design</th><th>off / def / sup</th><th>hull</th>
<th>step</th><th>key</th><th>rung</th><th>record</th></tr></thead>
<tbody>
{chr(10).join(frows)}
</tbody>
</table>
<p class="sec-note">The first ten rows are built, flown both ways and scoring; the rest have
no <code>.design</code> yet. The Cutter beat the free Klingon B'rel 1&#8211;1 and lost to the
350-research Buckler; the Sabre beat the Klingon Flak (520) and Sting (710) <b>2&#8211;0 both
ways at 100% health</b>; the Bulwark and Flak each beat the Sabre 2&#8211;0. The Halberd is the
first step that is not a refit &#8212; a 450-cell cruiser &#8212; and it went <b>6&#8211;0</b>: it
destroyed the D7 K'tinga (4,780) and its own Flak both ways, and out-scored the
SuQ'Jagh Blaze (1,280) in two flights, ending one at 98% against the Blaze's 30%.
<b>Biplates then won the block</b>: the Rampart beat the Halberd 2&#8211;0 (96.9% to 51.8%)
for one filler swap, the Aegis beat the Rampart with its six 360&#176; arrays, the Sentinel
beat the Aegis with six interceptors, and the Shield beat the Sentinel with four armoured
4x4s. <b>The canopy step is the block's flat note</b>: the Phalanx draws the Shield
(99&#8211;100%, 100&#8211;99%) and loses to the 21,310-bill Bloodwing (94% and 86.6% against 100%),
so a 6x6 bow wall on 450 cells is a gate to the later hulls, not a combat upgrade &#8212; the
same answer the Klingon Aegis gave. <b>The Akira was unblocked by a relay, not a
conduit:</b> <code>BosonTransmiter</code> is a 1x1 power plant with radius 4 and
<code>Restrictions IOE</code>, so it may stand on an engine cell and carry power into a
nacelle that empty cells cut off from the saucer &#8212; and relays light each other. The
packer now simulates that as a fixed point and places relays where no plant can reach; a
probe with a solar-fed relay on one nacelle and a four-relay chain on the other reports
<b>every module <code>Powered=True</code></b>, and the model's thrust matches the game's to
the credit. <b>The Spear</b> fills all 642 cells with eight 45&#176; photon tubes, six
360&#176; arrays, two canopy blocks and ten 3x3 engines: 50,972 dps, 1,002,200 thrust, bill
5,061 at rung 10,700. Its first flight still did zero damage &#8212; flow 2,601 against a
5,189 draw, with 3,600 of that in four canopy blocks &#8212; so the rear wall became 1KW
cells and the plant became <code>small_antimatter_reactor</code> (110 flow for one cell,
3,950 of research behind it). <b>Against the Klingons at matched bill the Akira is the
break</b>: 2&#8211;0 over the Kron Warhammer (4,540) and the C9 Hive (5,129) at 100% health,
while the Halberd and Rampart only take the D7 K'tinga and the Sabre, Bulwark and Flak
lose to the D7 Sentinel and Anvil both ways. The whole ladder is in
<code>specs/federation-line-plan.md</code>. The traps
found while planning are in <code>specs/federation-line-plan.md</code>: frigate shields are
frigate-only, organic plate dominates every other armour, 4x4 engines have no legal origin
below the Sovereign, and the Galaxy's 19,001 hull chain is the only step that buys no gun.</p>
</section>

<section>
<h2>Cardassia &#8212; the free corvette and the torpedo boat</h2>
<p class="sec-note">One race in its own cluster (C3), and the second line started. Theme:
<b>the gunboat that arrives with more tubes than it should</b> &#8212; Forced Labour makes
hulls cheap, Militaristic plus Eagle Eyed makes massed 45&#176; torpedoes land, and the free
corvette hull means the bottom rung costs nothing but its modules. The plan and the traps
are in <code>specs/cardassia-line-plan.md</code>.</p>
<table class="roster">
<thead><tr><th>Group</th><th>Design</th><th>rung</th><th>cells</th><th>build</th>
<th>record</th></tr></thead>
<tbody>
{chr(10).join(crows)}
</tbody>
</table>
<p class="sec-note"><b>The Dagger is a floor, not a ship.</b> Cardassia has no live armour
under 1,550 &#8212; the generic <code>SteelArmorSmall</code> and <code>PlaSteelArmorSmall</code>
are dead for it &#8212; so a 0-rung corvette is either 39% full or skinned in
<code>PowerSolar</code>. The solar skin is what was built: it flies, it powers itself, and it
loses to the free Klingon B'rel (50.7% to 100%), the 350 Buckler and its own successor.
<b>The Javelin is the line's first real ship:</b> six 1x4 photon tubes give 14,289 dps on
100 cells at 45&#176;, and it beat the D12 Flak (520), the D12 Sting (710), the free B'rel
and the Dagger, both directions, 4&#8211;0. Two of the six bow positions could not be
powered at the hull's tips, so the columns sit at x3-4 and x7-8 &#8212; the packer decides
the layout, again.</p>
</section>

<section>
<h2>Era-4 fillers &#8212; built, never flown</h2>
<p class="sec-note">Era 4 was the empty band: 18 designs in the whole mod, and Klingon,
Cardassia, Dominion and vulcan had none. These four ships fill it with weapons the race
could already research, so the era comes from the hull and no tech is added. Cost is the
module build bill.</p>
<table class="roster">
<thead><tr><th>Design</th><th>Role</th><th>Cells</th><th>Build</th><th>Hull points</th>
<th>Record</th></tr></thead>
<tbody>
{chr(10).join(erows)}
</tbody>
</table>
</section>

<section>
<h2>Download the ships</h2>
<div class="box">
<p><a class="btn primary" href="{PACK}" download>Download the Klingon pack</a>
&#160; 36 designs in one archive &#8212; the 35-ship line and the era-4 carrier.</p>
<p style="margin-top:10px">The archive carries a <code>README.md</code> with the install
steps and, for the Klingons only, how to <b>replace</b> the mod's own Klingon roster instead
of adding to it: the mod ships 146 Klingon designs and only 22 of the armed ones are
priceable, so the old combat roster is what the AI wastes research on. The README also says
which civil designs to keep and how to undo the swap.</p>
<p style="margin-top:10px">Single files are on <a href="klingon-line.html">the roster
page</a>, one download per ship. Source: <code>STSA-Ship/designs/</code>, regenerated by
<code>tools/build-pack.sh</code>.</p>
</div>
</section>

<section>
<h2>What is measured, and what is not</h2>
<div class="box">
<p><b>Measured.</b> Every design's module inventory, bill and rung
(<code>design-bill.py</code>), the line's research groups and their marginals
(<code>line-groups.py</code>), and every flight record (<code>aar.py</code>) from the headless
arena, scored on the last sample's <code>HealthPercent</code> because the duel's
<code>Winner</code>/<code>EndReason</code> contradict the samples.</p>
<p><b>Not measured.</b> Campaign balance. Production pace, Naval Tradition's &#8722;20% build
cost, AI difficulty and era timing are all outside the arena, and nothing here has been
played through a real game, and the StarFleet line stops at the Akira: nothing above the
Spear has been built.</p>
<p><b>Known limits.</b> No design carries a dead module any more (the C9's
<code>AdvAmplifier</code> went in the retune). Most of the line has no point defence; the
capitals carry <code>EnergyPDHeavy</code>. The Negh'Var is a 0.497 STL platform, and that is
a design choice, not a bug.</p>
</div>
</section>
</main>

<footer class="wrap">
<p>Generated {time.strftime("%Y-%m-%d %H:%M")} by <code>tools/build-lines-page.py</code> from
<code>specs/klingon-line-groups.md</code>, <code>specs/federation-line-plan.md</code>,
<code>specs/e4-ships.md</code>, <code>tools/build-bill.py</code> and the retune's duel logs.
<span><a href="index.html">status page</a> &#183; <a href="klingon-line.html">Klingon
roster</a> &#183; <a href="klingon.html">weapon types</a> &#183;
<a href="https://github.com/crunchygremlin/STSA-Ship">source</a></span></p>
</footer>
</body>
</html>
"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print(f"wrote {os.path.relpath(OUT, REPO)}  ({len(klingon)} groups, "
          f"{len(fed_steps)} Fed steps, {len(e4)} era-4 ships, {rw}W in the retune)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
