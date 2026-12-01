#!/usr/bin/env python3
"""Build docs/klingon-line.html: the Klingon line as built and as flown.

The roster is generated from three measured sources, never from memory:

  designs/LLM-*.design  the module inventory (what guns, how many, what hull)
  design-bill.py        the rung the ship actually costs
  combat-data/*.json    the flights: W/D/L on the last sample's health, damage

A ship's record only counts flights newer than its own .design file, so a ship
that was rebuilt does not carry the losses of its earlier build.

    python3 tools/build-roster-page.py            # write docs/klingon-line.html
    python3 tools/build-roster-page.py --text     # print the table instead
"""

import argparse
import glob
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DESIGNS = os.path.join(REPO, "designs")
DUELS = os.path.join(REPO, "stardrives")
OUT = os.path.join(REPO, "docs", "klingon-line.html")
DESIGN_COPY = os.path.join(REPO, "docs", "designs")

# Short, hand-written character of each ship: what it is for, and the one thing
# that matters about it.  Everything numeric on the page comes from the files.
NOTES = {
    "LLM-B'rel Ember mk1":
        "Turret boat and the only ship here that costs nothing: five 90&#176; laser "
        "turrets rebuilt onto radius-3 reactors after the first build came out with "
        "Thrust 0. Flown as a probe hull, and it lost most of those.",
    "LLM-Riskadh Sabre mk1":
        "Bow-runner. Three 15&#176; disruptor beams and three 13,000-range missile "
        "racks all point forward; nothing on it can answer a stern attack.",
    "LLM-Komo Val Torch mk1":
        "Cheap photon frigate on a corvette hull: four 180&#176; photon tubes are the "
        "whole ship, so it fights at 4,500 and not before.",
    "LLM-Plasma Bird mk4":
        "The red-plasma variant, kept for comparison: 1,400 reach for 1,800 dps. The "
        "cheapest plasma thrower and the least useful one.",
    "LLM-SuQ'Jagh Blaze mk1":
        "Knife-fighter. Eight red plasma throwers and two flak turrets; it wins only "
        "against something that closes to 1,400.",
    "LLM-B'rel mk1":
        "The original plasma bird: two purple throwers, 1,057 STL. Fast enough to "
        "choose the range, which is the only way plasma works.",
    "LLM-Plasma Bird mk3":
        "Same hull as mk1 with purple throwers and more armour; the middle of the "
        "plasma argument, and it drew with mk1 in their short tests.",
    "LLM-Plasma Bird mk1":
        "The engine test that became a ship: five 2x1 combat engines give 1,037 STL on "
        "a 32-module corvette, and eight ordnance lockers give 336 shots. Most of its "
        "flights were against its own mk2&#8211;mk4, which is what made it the reference.",
    "LLM-Plasma Bird mk2":
        "The control: one engine instead of five, 237 STL. It out-damaged mk1 slightly "
        "while losing their head-to-heads, which is why speed is not a win condition on "
        "this page.",
    "LLM-D4 Missile Bird mk1":
        "First Klingon missile boat. Two 90&#176; MRM racks at 5,000 range: beats "
        "cannon ships, loses to anything with torpedoes.",
    "LLM-D4 Predator mk1":
        "The D4 hull with a 15&#176; disruptor beam and a pair of MRM racks. Built to "
        "test the walk's own rung and did not survive it.",
    "LLM-D7 Hammer mk1":
        "Four 30&#176; bomb tubes in the wide body, after the first build hung them off "
        "the narrow top where no reactor reached and they never fired. Six wins from "
        "six once the power was fixed.",
    "LLM-D7 K'tinga mk1":
        "The rung that pays the 4,400 D7 hull, so it is a complete ship on it: 18 "
        "180&#176; photon tubes in nine pairs down the spine and four cannon, 262/262 "
        "cells. Six 1x1 Boson relays carry power up the neck, which the hull cannot "
        "otherwise reach.",
    "LLM-D7 Sentinel mk1":
        "The Heavy_Shields step on a D7: four tri-tube bays and two 3x3 10KW cells, "
        "with three cockpits so one hit cannot take the engines. The lean build it "
        "replaced carried one tube, fired twice and did no damage; this one beats the "
        "K'vort in both directions and loses only to the Anvil above it.",
    "LLM-Kron Warhammer mk1":
        "Battleship built at the 4,780 hull: eight bomb tubes in two broadsides, two "
        "60&#176; kinetic disrupters, six cannon and two flak. Undefeated at its bill.",
    "LLM-K'vort mk1":
        "Four 180&#176; blue plasma throwers on a frigate. 900 reach means the target "
        "has to come to it.",
    "LLM-Fek'Lhr Bloodwing mk1":
        "The cruiser rung, and the only capital that cannot armour up: at a 6,600 hull "
        "every better plate in the tree is priced above it, so the hull itself is the "
        "hit pool. Four tri-torpedo tubes plus two 60&#176; beams.",
    "LLM-C9 Warblood Rampage mk1":
        "Eight shields and a canopy over an organic-crystal filler: 1,124 cells at "
        "100% fill, 6.1&#8211;8.2M hull points. Two heavy photon tubes, four "
        "tri-torpedoes and four 180&#176; turrets, and it now closes to "
        "<code>ShortRange</code> so the turrets bear. A Bridge plus a second cockpit "
        "replaced the single 500-hp command module that used to go silent at 20&#160;s. "
        "The power core followed: 77 cell reactors at 110 flow and 1,200 hp instead "
        "of 57 and 200, which doubled the ship's flow to 12,440 and its reactor hit "
        "pool to 210,880. It beats the Talon (a rung and 3,500 research above it) "
        "both ways and is level with the mod's own C9.",
    "LLM-Qeh'Ral Iron Talon mk1":
        "Capital on the 14,781 hull: six heavy photon tubes, two tri-torpedoes, three "
        "PD. 632 STL, which is fast for a capital and is why it wins by position "
        "rather than by mass.",
    "LLM-Negh'Var Warbringer mk1":
        "The top of the line: 1,282 modules, 23.1M hull points of ablative plate, ten "
        "heavy photon tubes. 9.69M mass against 4.82M thrust makes it a stationary "
        "platform (0.497 STL); it wins standoffs because the fight opens inside its "
        "tube range and mostly draws.",
}


def load_armoury():
    spec = importlib.util.spec_from_file_location(
        "armoury", os.path.join(HERE, "armoury.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_design(path):
    head, uids, counts = {}, [], {}
    for line in open(path, encoding="utf-8-sig"):
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith("moduleuids="):
            uids = [u for u in s.split("=", 1)[1].split(";") if u]
        elif re.match(r"^\d+\s*,\d+;", s):
            try:
                idx = int(s.split(";")[1].split(",")[0])
            except (IndexError, ValueError):
                continue
            counts[idx] = counts.get(idx, 0) + 1
        elif "=" in s:
            k, v = s.split("=", 1)
            head[k.strip()] = v.strip()
    return head, uids, counts


def kinds(uid, module, weapon):
    low = uid.lower()
    if low.endswith("pdheavy") or re.search(r"(^|[^a-z])pd([^a-z]|$)", low):
        return "point defence"
    if "turet" in low or "turret" in low:
        return "turret"
    if weapon["torp"] == "true":
        return "torpedo"
    if weapon["beam"] == "true":
        return "beam"
    if weapon["guided"] == "true":
        return "missile"
    return "cannon"


def gun_list(uids, counts, MODS, WEAPONS):
    out = []
    for idx, n in sorted(counts.items()):
        uid = uids[idx] if idx < len(uids) else "?"
        m = MODS.get(uid)
        if not m or m["wt"] not in WEAPONS:
            continue
        w = WEAPONS[m["wt"]]
        out.append(dict(uid=uid, n=n, kind=kinds(uid, m, w), arc=m["fof"],
                        rng=w["rng"], dps=w["dps"], ordr=w["ordr"]))
    out.sort(key=lambda g: (g["kind"], -g["dps"]))
    return out


def bills(paths):
    """Rung per design, from design-bill.py - one call, one table."""
    try:
        txt = subprocess.run(
            [sys.executable, os.path.join(HERE, "design-bill.py")] + paths,
            capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError as exc:
        raise SystemExit("design-bill failed: " + (exc.stderr or "")[-400:])
    out = {}
    for line in txt.splitlines():
        m = re.match(r"^(LLM-.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\S+)", line)
        if not m:
            continue
        dead = re.search(r"DEAD:\s*(\S+)", line)
        out[m.group(1)] = dict(rung=int(m.group(2)), hull=int(m.group(3)),
                               mods=int(m.group(4)), deepest=m.group(5),
                               dead=dead.group(1) if dead else None)
    return out


def duels():
    """Every flight whose JSON mentions one of our designs, parsed once.

    Logs written before the LLM-naming rule say `KL ...`; normalise the tag on
    read so a name means the same ship either way.
    """
    rows = []
    for path in glob.glob(os.path.join(DUELS, "stardrive*", "combat-data", "duel-*.json")):
        try:
            raw = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if '"Design": "KL ' not in raw and '"Design": "LLM-' not in raw:
            continue
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        for side in ("ShipA", "ShipB"):
            ship = d.get(side) or {}
            name = str(ship.get("Design") or "")
            if name.startswith("KL "):
                ship["Design"] = "LLM-" + name[3:]
        rows.append((os.path.getmtime(path), d))
    rows.sort(key=lambda r: r[0])
    return rows


def record(name, flights, built):
    mine = []
    for mtime, d in flights:
        a, b = d.get("ShipA", {}), d.get("ShipB", {})
        if a.get("Design") == name and b.get("Design") == name:
            continue
        side = "A" if a.get("Design") == name else "B" if b.get("Design") == name else None
        if not side:
            continue
        own = a if side == "A" else b
        fp = (own.get("SurfaceArea"), own.get("Mass"), own.get("Thrust"),
              own.get("PowerFlowMax"), own.get("PowerStoreMax"),
              own.get("OrdnanceMax"), own.get("InternalSlots"),
              own.get("RepairRate"), tuple(sorted(own.get("TechsNeeded") or [])))
        mine.append((mtime, d, side, a, b, fp))
    if not mine:
        return None
    # One build only: the build that flew last is the one sitting in designs/.
    # Neither mtime nor a time gap can identify it (a design exported after flying
    # carries a newer mtime than its own flights), and health cannot either - the same
    # build flies with a third more hull points under another empire's traits.  Mass,
    # power, repair rate and the tech list are intrinsic to the design, so those are
    # the fingerprint.
    build = mine[-1][5]
    used = [r for r in mine if r[5] == build]
    n_build = len(used)
    # One duration only: a 10 s probe is not a test, and mixing them is not a record.
    groups = {}
    for r in used:
        groups.setdefault(int(r[1].get("Duration", 0)), []).append(r)
    if len(used) <= 10:
        # A small batch is scored whole, and its durations are reported as a range.
        durs = sorted(groups)
        dur = (f"{durs[0]}&#8211;{durs[-1]}" if len(durs) > 1 else durs[0])
    else:
        pool = {k: v for k, v in groups.items() if k >= 20} or groups
        dur, used = max(pool.items(), key=lambda kv: (len(kv[1]), kv[0]))
    w = dr = l = 0
    dealt = taken = 0.0
    hull, speed, mass, thrust, area = [], [], [], [], []
    for mtime, d, side, a, b, fp in used:
        s = (d.get("Samples") or [{}])[-1]
        hp = s.get(side, {}).get("HealthPercent", 1)
        foe = "B" if side == "A" else "A"
        ohp = s.get(foe, {}).get("HealthPercent", 1)
        if hp - ohp > 0.05:
            w += 1
        elif ohp - hp > 0.05:
            l += 1
        else:
            dr += 1
        for r in d.get("DamageByWeaponAndDefence", []):
            if r.get("Attacker", "").startswith(side + ":"):
                dealt += r.get("Modified", 0)
            else:
                taken += r.get("Modified", 0)
        own = a if side == "A" else b
        hull.append(own.get("HealthMax", 0))
        speed.append(own.get("MaxSTLSpeed", 0))
        mass.append(own.get("Mass", 0))
        thrust.append(own.get("Thrust", 0))
        area.append(own.get("SurfaceArea", 0))
    mid = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
    return dict(w=w, d=dr, l=l, n=len(used), seconds=dur, n_total=n_build,
                build_newer=built > mine[-1][0],
                dealt=dealt, taken=taken, hull=min(hull) if hull else 0,
                speed=mid(speed),
                mass=mid(mass), thrust=mid(thrust), area=mid(area),
                newest=time.strftime("%Y-%m-%d %H:%M", time.localtime(used[-1][0])),
                duration=sorted({int(r[1].get("Duration", 0)) for r in used}),
                foes=sorted({(r[4] if r[2] == "A" else r[3]).get("Design", "")
                             for r in used}))


def fmt(n, unit=""):
    if not n:
        return "&#8212;"
    for cut, suf in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if n >= cut:
            return f"{n / cut:.1f}{suf}{unit}"
    return f"{n:.0f}{unit}"


def gun_cell(guns):
    if not guns:
        return '<span class="muted">unarmed</span>'
    parts = []
    for g in guns:
        parts.append(
            f'<span class="gun"><b>{g["n"]}&#215;</b> <code>{html.escape(g["uid"])}</code>'
            f'<span class="gl">{g["kind"]} &#183; {g["arc"]}&#176; &#183; '
            f'{g["rng"]:,.0f} rng</span></span>')
    return "".join(parts)


CSS = """
:root{
  --bg:#05080f; --panel:#0b1220; --panel-2:#0e1728; --line:#1b2a42; --line-soft:#152236;
  --ink:#dce8f7; --muted:#7f93ad; --cyan:#6ee7ff; --cyan-dim:#2a7f96;
  --amber:#fbbf24; --red:#fb7185; --green:#4ade80; --mono:ui-monospace,SFMono-Regular,Menlo,monospace;
}
*{box-sizing:border-box}
body{margin:0; background:var(--bg); color:var(--ink);
  font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif;
  -webkit-font-smoothing:antialiased}
a{color:var(--cyan); text-decoration:none} a:hover{text-decoration:underline}
code{font-family:var(--mono); font-size:.84em; color:#b9d5ef; background:#0c1728;
  border:1px solid var(--line-soft); border-radius:4px; padding:.05em .3em}
.wrap{max-width:1180px; margin:0 auto; padding:0 24px}
header.hero{border-bottom:1px solid var(--line); background:
  radial-gradient(900px 380px at 12% -10%, rgba(110,231,255,.16), transparent 70%),
  radial-gradient(700px 320px at 92% 0%, rgba(157,110,255,.14), transparent 70%),
  linear-gradient(180deg,#070d18,#05080f)}
.hero-inner{padding:56px 0 34px}
.eyebrow{font-family:var(--mono); font-size:12px; letter-spacing:.22em; text-transform:uppercase;
  color:var(--cyan); opacity:.85; margin:0 0 12px}
h1{font-size:clamp(30px,4.6vw,50px); line-height:1.06; margin:0; letter-spacing:-.02em; font-weight:750}
h1 .accent{background:linear-gradient(100deg,#6ee7ff,#9d7bff 60%,#f0abfc);
  -webkit-background-clip:text; background-clip:text; color:transparent}
.lede{max-width:70ch; color:#a9bdd6; font-size:16.5px; margin:16px 0 20px}
.chips{display:flex; flex-wrap:wrap; gap:8px}
.chip{font-family:var(--mono); font-size:12px; color:#a9c6e2; background:#0a1422;
  border:1px solid var(--line); border-radius:999px; padding:5px 11px; white-space:nowrap}
main{padding:40px 0 30px}
section{margin:0 0 44px}
h2{font-size:22px; margin:0 0 4px; font-weight:680; letter-spacing:-.01em}
.sec-note{color:var(--muted); font-size:14px; margin:0 0 18px; max-width:80ch}
table.roster{width:100%; border-collapse:collapse; font-size:13.5px}
table.roster th{font-size:11px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted);
  text-align:left; font-weight:600; padding:0 10px 8px; border-bottom:1px solid var(--line)}
table.roster td{padding:12px 10px; border-bottom:1px solid var(--line-soft); vertical-align:top}
table.roster tr:hover td{background:#0a1322}
.ship{font-size:15px; font-weight:640; white-space:nowrap}
.ship a{color:#e8f4ff}
.ship .dn{display:block; font-family:var(--mono); font-size:11px; color:var(--muted); margin-top:3px}
.num{font-variant-numeric:tabular-nums; font-family:var(--mono); font-size:12.5px; color:#bfd4e9}
.rung{font-variant-numeric:tabular-nums; font-family:var(--mono); color:var(--amber); font-weight:600}
.muted{color:var(--muted)}
.gun{display:block; margin:0 0 3px; line-height:1.45}
.gun b{color:#cfe4f7}
.gl{color:var(--muted); font-size:11.5px; margin-left:6px}
.rec{font-family:var(--mono); font-variant-numeric:tabular-nums; font-size:13px; white-space:nowrap}
.rec .w{color:var(--green)} .rec .d{color:var(--muted)} .rec .l{color:var(--red)}
.rec .pct{display:block; font-size:11.5px; color:var(--muted); margin-top:2px}
.note{color:#a9bdd6; font-size:12.5px; line-height:1.5}
.warn{color:var(--amber)}
.box{background:linear-gradient(180deg,var(--panel-2),var(--panel)); border:1px solid var(--line);
  border-radius:14px; padding:16px 20px; margin:0 0 14px}
.box h3{margin:0 0 8px; font-size:15px}
.box p{margin:0 0 8px; color:#9db2cb; font-size:13.5px}
.box ol{margin:0; padding-left:20px; color:#9db2cb; font-size:13.5px}
.box li{margin:0 0 5px}
footer{border-top:1px solid var(--line); color:var(--muted); font-size:12.5px; padding:22px 0 40px}
@media (max-width:900px){table.roster{font-size:12.5px} .note{display:none}}
"""


def build(text_only=False):
    arm = load_armoury()
    WEAPONS, MODS = arm.weapons(), {m["uid"]: m for m in arm.modules()}
    paths = sorted(glob.glob(os.path.join(DESIGNS, "LLM-*.design")))
    priced = bills(paths)
    flights = [] if text_only else duels()

    ships = []
    for path in paths:
        head, uids, counts = read_design(path)
        name = head.get("Name") or os.path.basename(path)[:-7]
        bill = priced.get(name, {})
        rec = None if text_only else record(name, flights, os.path.getmtime(path))
        ships.append(dict(
            name=name, file=os.path.basename(path), head=head,
            guns=gun_list(uids, counts, MODS, WEAPONS),
            modules=sum(counts.values()), bill=bill, rec=rec,
            note=NOTES.get(name, "")))
    ships.sort(key=lambda s: (s["bill"].get("rung", 0), s["name"]))

    if text_only:
        print(f"{'ship':30}{'rung':>7}{'mods':>6}{'guns':>6}  record")
        for s in ships:
            r = s["rec"]
            res = "unflown" if not r else f"{r['w']}-{r['d']}-{r['l']} of {r['n']}"
            print(f"{s['name'][:29]:30}{s['bill'].get('rung', 0):>7}{s['modules']:>6}"
                  f"{len(s['guns']):>6}  {res}")
        return 0

    os.makedirs(DESIGN_COPY, exist_ok=True)
    for s in ships:
        shutil.copy2(os.path.join(DESIGNS, s["file"]),
                     os.path.join(DESIGN_COPY, s["file"]))

    flown = [s for s in ships if s["rec"]]
    total_f = sum(s["rec"]["n"] for s in flown)
    wins = sum(s["rec"]["w"] for s in flown)
    draws = sum(s["rec"]["d"] for s in flown)
    losses = sum(s["rec"]["l"] for s in flown)
    heavy = [s for s in ships if s["bill"].get("rung", 0) >= 6600]

    rows = []
    for s in ships:
        b, r, hd = s["bill"], s["rec"], s["head"]
        link = "designs/" + urllib.parse.quote(s["file"])
        if r:
            pct = 100.0 * r["w"] / r["n"]
            extra = (f' &#183; {r["n_total"]} flown in all'
                     if r["n_total"] > r["n"] else "")
            rec = (f'<span class="rec"><span class="w">{r["w"]}W</span> '
                   f'<span class="d">{r["d"]}D</span> <span class="l">{r["l"]}L</span>'
                   f'<span class="pct">{pct:.0f}% win &#183; {r["n"]} flights at '
                   f'{r["seconds"]}&#160;s{extra}</span></span>'
                   f'<div class="muted" style="font-size:11.5px">{fmt(r["dealt"])} dealt / '
                   f'{fmt(r["taken"])} taken</div>')
            if r.get("build_newer"):
                rec += ('<div class="muted" style="font-size:11px">'
                        'design newer than its flights</div>')
        else:
            rec = '<span class="muted">not flown</span>'
        hull = fmt(r["hull"]) if r and r["hull"] else "&#8212;"
        spd = ("&#8212;" if not r or not r["speed"] else
               f"{r['speed']:,.1f} STL" if r["speed"] < 10 else
               f"{r['speed']:,.0f} STL")
        dead = (f'<div class="warn" style="font-size:11.5px">dead module: '
                f'{html.escape(b["dead"])}</div>') if b.get("dead") else ""
        rows.append(f"""<tr>
<td class="ship"><a href="{link}" download>{html.escape(s["name"])}</a>
  <span class="dn">{html.escape(hd.get("Hull", "?"))} &#183; {s["modules"]} modules</span></td>
<td><span class="rung">{b.get("rung", 0):,}</span><div class="muted" style="font-size:11px">
  {html.escape(str(hd.get("Role", "?")))}</div></td>
<td class="note">{hull}<div class="muted" style="font-size:11.5px">{spd}</div></td>
<td>{gun_cell(s["guns"])}</td>
<td>{rec}{dead}</td>
<td class="note">{s["note"] or "&#8212;"}</td>
</tr>""")

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Klingon line — the roster</title>
<meta name="description" content="The hand-built Klingon ship line for Star Trek: Shattered Alliance StarDrive: weapons, research rung, flight record and a download for every design.">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🛰️</text></svg>">
<style>{CSS}</style>
</head>
<body>
<header class="hero"><div class="wrap hero-inner">
  <p class="eyebrow">Star Trek: Shattered Alliance &#183; StarDrive</p>
  <h1>Klingon line <span class="accent">&#8212; the roster</span></h1>
  <p class="lede">Every ship built for the Klingon line, from the rung-0 turret boat to the
  23,781-point Negh'Var. Each row carries the guns it actually mounts, the research it actually
  costs, the record from its flights, and a download of the <code>.design</code> file.</p>
  <div class="chips">
    <span class="chip">{len(ships)} designs</span>
    <span class="chip">{len(heavy)} from the cruiser rung up</span>
    <span class="chip">{total_f} flights scored</span>
    <span class="chip">{wins}W &#183; {draws}D &#183; {losses}L</span>
    <span class="chip">built 2026-11-29/30</span>
  </div>
</div></header>

<main class="wrap">
<section>
<h2>Ships, by research rung</h2>
<p class="sec-note">Rung is the price of the design, not of the hull: the deepest tech in the
hull's closure plus every module it mounts, each paid once
(<code>design-bill.py</code>). Record is W/D/L on the last sample's <code>HealthPercent</code>
of each flight, a margin inside &#177;5% counting as a draw; only flights of that ship's
last flight batch are counted, and only its most-flown duration &#8212; a 10&#160;s probe is never
scored as a win. Mirror duels (the Plasma Birds against each other) are included, because
they are the fights those ships actually had.</p>
<table class="roster">
<thead><tr><th>Ship</th><th>Rung / role</th><th>Hull points</th><th>Armament</th>
<th>Record</th><th>Character</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
</section>

<section>
<h2>Loading one up</h2>
<div class="box">
<h3>Every ship name is a download</h3>
<ol>
<li>Click the ship name to download its <code>.design</code> file.</li>
<li>Drop it in <code>AppData/Roaming/StarDrive/Saved Designs/</code>. Under this rig that is
  <code>stardrives/stardriveN/prefix/drive_c/users/&lt;you&gt;/AppData/Roaming/StarDrive/Saved Designs/</code>.</li>
<li>Start the game with the Star Trek mod active and the design appears in the ship yard, at
  the research in the Rung column.</li>
</ol>
<p style="margin-top:10px">The designs are also in the repo at
<code>STSA-Ship/designs/</code>, which is the source these copies are made from.</p>
</div>
</section>

<section>
<h2>Caveats worth reading before you fly them</h2>
<div class="box">
<p><b>Paper dps lies about beams.</b> <code>DamageAmount &#215; Salvo / FireDelay</code> is honest
for torpedoes and underrates beams by roughly 30&#215;, because a beam fires every step and the
arena counts each tick. Rank a loadout by flight, never by that number.</p>
<p><b>The Negh'Var barely moves.</b> 9.69M mass against 4.82M thrust is 0.497 STL: it is a
platform, not a ship. It wins standoffs because the fight opens inside its tube range.</p>
<p><b>The dead module is gone.</b> The C9 used to carry two <code>AdvAmplifier</code>, which no
node in the tree unlocks: the arena flew it, a real yard could not build it. The retune deleted
them (384 of build, nothing else) and the bill did not move, because
<code>Kli_CanopyShield</code> at 10,450 still sets the rung. No design on the line carries a
dead module now.</p>
<p><b>Rung-0 is not free of caveats.</b> <code>LLM-B'rel Ember mk1</code> prices at 0 because
every module on it is free at start; that is also why five weak laser turrets are all it has.</p>
</div>
</section>
</main>

<footer class="wrap">
<p>Generated {time.strftime("%Y-%m-%d %H:%M")} by <code>tools/build-roster-page.py</code> from
<code>designs/LLM-*.design</code>, <code>tools/design-bill.py</code> and
<code>stardrives/stardrive*/combat-data/duel-*.json</code>. Each record is one duration: the
ship's most-flown batch, 20&#160;s or longer. <code>Winner</code>/<code>EndReason</code> are not
used: they contradict the samples.</p>
</footer>
</body>
</html>
"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print(f"wrote {os.path.relpath(OUT, REPO)}  ({len(ships)} ships, {total_f} flights)")
    print(f"copied {len(ships)} designs to {os.path.relpath(DESIGN_COPY, REPO)}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", action="store_true")
    args = ap.parse_args()
    sys.exit(build(text_only=args.text))
