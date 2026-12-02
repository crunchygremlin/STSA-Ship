#!/usr/bin/env python3
"""Compile a laid-out ship into a .design file.

Designing a capital by hand means holding every module's x/y in mind, and one slip
gives a silent overlap, an off-hull cell or a gun with no power.  This tool takes
the design in the form it is actually thought out in - blocks with column spans -
and does the mechanical work:

  * verifies each block against the module's native size (a 3x7 tube declared
    21-24 is a compile error, not a silent overlap),
  * checks hull fit and the module's Restrictions against the hull's cell map,
  * fills every untouched hull cell: armour on outer, a reactor on inner, a small
    engine on engine mounts - so completion is 100% by construction,
  * simulates Ship_PowerCalc's radius strips, adds the reactors / PowerSolars a
    mount needs to light up, and reports what it added,
  * reports dps by bearing, so arc coverage is a number, not a hope.

Layout file
-----------
    Name: LLM C9 Warblood Rampage mk1
    Hull: Klingon/Kling_C9Warblood
    Role: battleship
    Combat: Artillery
    legend:
    T Kling_HeavyPhotonTorpedoMk2
    A auto_turets_mk4
    blocks:
    T 21-23 1-7            # <letter> <x0>-<x1> <y0>-<y1>, y = 0 at the bow
    A 6-8 36-40

A span that is a multiple of the module's size is tiled with copies, so one line
fills a nacelle (`E 3-4 25-42`).  A 1x1 module expands to one placement per cell.
`Fill: armour inner engine` overrides the filler UIDs.
"""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INSTALL = os.path.join(REPO, "stardrives", "stardrive1", "game")
PRISTINE = "/mnt/fire/StarDrive/game/Content"

DEFAULTS = dict(ModName="Star Trek", Role="battleship", Style="Klingon",
                DefaultAIState="DoNothing", DefaultCombatState="ShortRange",
                ShipCategory="Unclassified", HangarDesignation="General",
                IsShipyard="false", IsOrbitalDefense="false",
                IsCarrierOnly="false")
ORDER = ["Name", "Hull", "Role", "Style", "ModName", "Size", "GridCenter",
         "DefaultAIState", "DefaultCombatState", "ShipCategory",
         "HangarDesignation", "IsShipyard", "IsOrbitalDefense", "IsCarrierOnly"]


def tag(text, name, default=None):
    m = re.search(r"<%s>([^<]*)</%s>" % (name, name), text)
    return m.group(1).strip() if m else default


def num(text, name, default=0):
    v = tag(text, name)
    try:
        return float(v) if v is not None else default
    except ValueError:
        return default


def mod_dir():
    return os.path.join(INSTALL, "Mods", "Star Trek")


def weapon_table():
    """Weapon UID -> dps, range, arc.  dps = DamageAmount x Salvo / FireDelay."""
    out = {}
    for base in (os.path.join(mod_dir(), "Weapons"), os.path.join(PRISTINE, "Weapons")):
        for dp, _, fns in os.walk(base):
            for fn in fns:
                if not fn.endswith(".xml"):
                    continue
                t = open(os.path.join(dp, fn), encoding="utf-8-sig",
                         errors="replace").read()
                uid = tag(t, "UID")
                if not uid or uid in out:
                    continue
                out[uid] = (num(t, "DamageAmount") * max(num(t, "SalvoCount", 1), 1)
                            / max(num(t, "FireDelay", 1), 1),
                            num(t, "Range"), int(num(t, "FireArc")))
    return out


def modules():
    """UID -> dict with size, restriction, power, thrust, arc, dps."""
    weps = weapon_table()
    out = {}
    for base in (os.path.join(mod_dir(), "ShipModules"),
                 os.path.join(PRISTINE, "ShipModules")):
        if not os.path.isdir(base):
            continue
        for dp, _, fns in os.walk(base):
            for fn in fns:
                if not fn.endswith(".xml"):
                    continue
                t = open(os.path.join(dp, fn), encoding="utf-8-sig",
                         errors="replace").read()
                uid = tag(t, "UID")
                if not uid or uid in out:
                    continue
                dps, rng, warc = weps.get(tag(t, "WeaponType") or "", (0.0, 0.0, 0))
                out[uid] = dict(
                    x=max(int(num(t, "XSize", 1)), 1),
                    y=max(int(num(t, "YSize", 1)), 1),
                    rad=int(num(t, "PowerRadius")),
                    draw=int(num(t, "PowerDraw")),
                    rest=tag(t, "Restrictions", "") or "",
                    thrust=int(num(t, "Thrust")),
                    arc=int(num(t, "FieldOfFire")) or warc,
                    dps=dps, rng=rng, name=tag(t, "Name", uid))
    return out


_HULL_INDEX = None


def hull_index():
    """HullName and file path -> file, read once.

    A hull is addressed by its `HullName` tag, not by its file name: the game sets
    `ShipDesign.Hull = hull.HullName` (Ships/ShipDesign.cs) and indexes hulls by that
    key, and 71 of the mod's 352 hulls are filed under a different name (the Negh'Var
    is `Negh'Var Class revised.hull`, `HullName=Klingon/Kling_NeghVar`).

    The tag wins when the two disagree: `Hulls/Remnant/Remnant Custom Carrier.hull`
    carries `HullName=Remnant/Remnant Mothership`, which is also the path of another
    hull, and the game spawns the Custom Carrier for a design that names it.
    """
    global _HULL_INDEX
    if _HULL_INDEX is None:
        root = os.path.join(mod_dir(), "Hulls")
        by_tag, by_path, by_stem = {}, {}, {}
        for dp, _, fns in os.walk(root):
            for fn in fns:
                if not fn.endswith(".hull"):
                    continue
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, root)[:-5].replace(os.sep, "/")
                by_path[rel.lower()] = p
                by_stem[fn[:-5].lower()] = p
                with open(p, encoding="utf-8-sig", errors="replace") as f:
                    for line in f:
                        if line.startswith("HullName=") and line[9:].strip():
                            by_tag[line[9:].strip().lower()] = p
                            break
        _HULL_INDEX = (by_tag, by_path, by_stem)
    return _HULL_INDEX


def hull_file(hull):
    by_tag, by_path, by_stem = hull_index()
    key = hull.strip().lower()
    p = by_tag.get(key) or by_path.get(key) or by_stem.get(key.split("/")[-1])
    if not p:
        sys.exit(f"no such hull: {hull}")
    return p


def slots(hull):
    path = hull_file(hull)
    rows, started = [], False
    for line in open(path, encoding="utf-8-sig"):
        if line.strip() == "Slots":
            started = True
            continue
        if started:
            cells = [c.strip() for c in line.rstrip("\n").split("|")]
            if len(cells) > 1:
                rows.append(cells)
    return rows


def kind_of(cell):
    if cell == "___" or set(cell) <= {"_"}:
        return "_"
    o, i, e = "O" in cell, "I" in cell, "E" in cell
    if e and not o and not i:
        return "E"
    if o and i:
        return "B"
    if o or i:
        return "O" if o else "I"
    return "E" if e else "_"


def rest_ok(rest, kind):
    """`O` outer, `I` inner, `E` engine mount; `IO` is either (vanilla wording)."""
    if not rest:
        return True
    want = {"O": kind in "OB", "I": kind in "IB", "E": kind == "E"}
    return any(want.get(c, False) for c in rest)


def span(tok):
    if tok.startswith("-"):
        sys.exit(f"block span {tok!r} is negative")
    a, _, b = tok.partition("-")
    try:
        lo, hi = int(a), int(b or a)
    except ValueError:
        sys.exit(f"block span {tok!r} is not a number or lo-hi")
    if lo < 0 or hi < lo:
        sys.exit(f"block span {tok!r} is negative or reversed")
    return lo, hi


def parse(path):
    head, legend, grid, blocks = {}, {}, [], []
    mode = "head"
    for raw in open(path, encoding="utf-8-sig"):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        low = s.lower()
        if low in ("legend:", "blocks:", "grid:"):
            mode = low.rstrip(":")
            continue
        if mode == "head":
            if ":" not in s:
                sys.exit(f"{path}: header line needs 'Key: value': {s!r}")
            k, v = s.split(":", 1)
            head[k.strip()] = v.strip()
        elif mode == "legend":
            parts = s.split()
            if len(parts) < 2:
                sys.exit(f"{path}: legend line needs a letter and a UID: {s!r}")
            legend[parts[0]] = parts[1]
        elif mode == "blocks":
            parts = re.split(r"[\s,]+", s)
            if len(parts) != 3:
                sys.exit(f"{path}: block needs '<char> <x0>-<x1> <y0>-<y1>': {s!r}")
            blocks.append((parts[0], *span(parts[1]), *span(parts[2])))
        else:
            grid.append(raw.rstrip("\n"))
    if not blocks and not grid:
        if "blocks:" in [s.strip().lower() for s in
                          open(path, encoding="utf-8-sig").read().splitlines()]:
            sys.exit(f"{path}: no blocks yet - add '<letter> <x0>-<x1> <y0>-<y1>' "
                     "under 'blocks:'")
        sys.exit(f"{path}: no blocks and no grid")
    return head, legend, grid, blocks


def regions(grid, ch):
    H, W = len(grid), len(grid[0])
    seen, out = set(), []
    for y in range(H):
        for x in range(W):
            if grid[y][x] != ch or (x, y) in seen:
                continue
            stack, cells = [(x, y)], []
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                cells.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen \
                            and grid[ny][nx] == ch:
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            xs, ys = [c[0] for c in cells], [c[1] for c in cells]
            out.append((min(xs), min(ys), max(xs), max(ys), cells))
    return out


def lit_by(plants, W, H):
    """Ship_PowerCalc.Recalculate: strips out to `rad` on four sides, rounded corners.

    The +0.25 on the corner test is why a radius-3 reactor reaches a cell three
    across and one down but not three across and three down.
    """
    lit = set()
    for (x0, y0, w, h, rad) in plants:
        x1, y1 = x0 + w - 1, y0 + h - 1
        lit.add((x0, y0))
        for xx in range(x0 - rad, x1 + rad + 1):
            for yy in range(y0 - rad, y1 + rad + 1):
                if not (0 <= xx < W and 0 <= yy < H):
                    continue
                if x0 <= xx <= x1 and (y0 - rad <= yy < y0 or y1 < yy <= y1 + rad):
                    lit.add((xx, yy))
                elif y0 <= yy <= y1 and (x0 - rad <= xx < x0 or x1 < xx <= x1 + rad):
                    lit.add((xx, yy))
                else:
                    ax = x0 if xx < x0 else (x1 if xx > x1 else None)
                    ay = y0 if yy < y0 else (y1 if yy > y1 else None)
                    if ax is None or ay is None:
                        continue
                    if (xx - ax) ** 2 + (yy - ay) ** 2 <= (rad + 0.25) ** 2:
                        lit.add((xx, yy))
    return lit


RELAY_UID = "BosonTransmiter"


def power_lit(place, mods, W, H):
    """The cells this ship can power, relay chains included.

    A plant lights its radius; a `BosonTransmiter` is a radius-4 relay whose
    `Restrictions` are `IOE`, so it may stand on an engine cell and carry power
    into a nacelle that empty hull cells cut off from the saucer.  Relays light
    each other, so the lit set is a fixed point rather than one pass.  Checked in
    the arena: a chain of four relays spaced four cells apart reports every
    module `Powered=True`, and the thrust the model sums is the thrust the game
    reports to the decimal.
    """
    plants = [(x, y, w, h, mods[u]["rad"]) for (x, y, u, w, h) in place
              if u in mods and mods[u]["rad"] > 0 and u != RELAY_UID]
    lit = lit_by(plants, W, H)
    todo = [(x, y, w, h, mods[u]["rad"]) for (x, y, u, w, h) in place
            if u == RELAY_UID and mods[u]["rad"] > 0]
    while todo:
        more = [r for r in todo if (r[0], r[1]) in lit]
        if not more:
            break
        plants += more
        todo = [r for r in todo if r not in more]
        lit = lit_by(plants, W, H)
    return lit


def dark_modules(place, mods, W, H):
    lit = power_lit(place, mods, W, H)
    return [(u, x, y) for (x, y, u, w, h) in place
            if mods.get(u, {}).get("draw", 0) > 0 and (x, y) not in lit]


def build(path, out=None, dry=False, force=False):
    head, legend, grid, blocks = parse(path)
    if not head.get("Hull") or not head.get("Name"):
        sys.exit(f"{path}: needs `Name:` and `Hull:`")
    rows = slots(head["Hull"])
    H, W = len(rows), max(len(r) for r in rows)
    kinds = [[kind_of(rows[y][x] if x < len(rows[y]) else "___") for x in range(W)]
             for y in range(H)]
    total = sum(1 for r in kinds for k in r if k != "_")
    mods = modules()
    errors, place = [], []
    covered = [[False] * W for _ in range(H)]

    owner = {}
    if blocks:
        for (ch, x0, x1, y0, y1) in blocks:
            uid = legend.get(ch)
            if not uid:
                errors.append(f"block {ch!r}: no legend entry")
                continue
            if uid not in mods:
                errors.append(f"block {ch!r}: unknown module {uid!r}")
                continue
            m = mods[uid]
            nx, ny, w, h = m["x"], m["y"], x1 - x0 + 1, y1 - y0 + 1
            if w <= 0 or h <= 0:
                errors.append(f"block {ch!r} {x0}-{x1} {y0}-{y1}: empty span")
                continue
            if x0 < 0 or y0 < 0 or x1 >= W or y1 >= H:
                errors.append(f"block {ch!r} {x0}-{x1} {y0}-{y1} outside the "
                              f"{W}x{H} hull")
                continue
            clash = next(((xx, yy) for yy in range(y0, y1 + 1)
                          for xx in range(x0, x1 + 1) if (xx, yy) in owner), None)
            if clash:
                errors.append(f"block {ch!r} {x0}-{x1} {y0}-{y1} overlaps "
                              f"{owner[clash]} at {clash[0]},{clash[1]}")
                continue
            for yy in range(y0, y1 + 1):
                for xx in range(x0, x1 + 1):
                    owner[(xx, yy)] = f"block {ch!r} {x0}-{x1} {y0}-{y1}"
            if nx == 1 and ny == 1:
                place += [(xx, yy, uid, 1, 1) for yy in range(y0, y1 + 1)
                          for xx in range(x0, x1 + 1)]
                continue
            if w % nx or h % ny:
                errors.append(f"block {ch!r} ({uid}) span {w}x{h} at {x0},{y0} is "
                              f"not a multiple of {nx}x{ny}")
                continue
            place += [(tx, ty, uid, nx, ny) for ty in range(y0, y1 + 1, ny)
                      for tx in range(x0, x1 + 1, nx)]
    else:
        if len(grid) != H:
            sys.exit(f"{path}: {len(grid)} rows, hull is {H}")
        for i, row in enumerate(grid):
            if len(row) < W:
                grid[i] = row.ljust(W, ".")
            elif len(row) > W:
                sys.exit(f"{path}: row {i} is {len(row)} wide, hull is {W}")
        for ch in [c for c in legend if c not in "._ "]:
            uid = legend[ch]
            if uid not in mods:
                errors.append(f"legend {ch!r}: unknown module {uid!r}")
                continue
            nx, ny = mods[uid]["x"], mods[uid]["y"]
            for (x0, y0, x1, y1, cells) in regions(grid, ch):
                w, h = x1 - x0 + 1, y1 - y0 + 1
                if nx == 1 and ny == 1:
                    place += [(cx, cy, uid, 1, 1) for (cx, cy) in cells]
                elif len(cells) != w * h:
                    errors.append(f"{ch!r} ({uid}) at {x0},{y0} is not a solid "
                                  f"rectangle ({len(cells)} in a {w}x{h} box)")
                elif (w, h) != (nx, ny):
                    errors.append(f"{ch!r} ({uid}) drawn {w}x{h} at {x0},{y0}, "
                                  f"module is {nx}x{ny}")
                else:
                    place.append((x0, y0, uid, w, h))

    # fit, restriction, overlap
    for (x, y, uid, w, h) in place:
        rest = mods[uid]["rest"]
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if yy < 0 or xx < 0 or yy >= H or xx >= W:
                    errors.append(f"{uid} cell {xx},{yy} outside the {W}x{H} hull")
                    continue
                if kinds[yy][xx] == "_":
                    errors.append(f"{uid} cell {xx},{yy} is an empty hull cell")
                    continue
                if not rest_ok(rest, kinds[yy][xx]):
                    errors.append(f"{uid} needs {rest} at {xx},{yy}="
                                  f"{kinds[yy][xx]}")
                covered[yy][xx] = True

    seen_cell = {}
    for (x, y, uid, w, h) in place:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if (xx, yy) in seen_cell and seen_cell[(xx, yy)] != uid:
                    errors.append(f"{uid} overlaps {seen_cell[(xx, yy)]} "
                                  f"at {xx},{yy}")
                seen_cell[(xx, yy)] = uid

    # filler
    fill = head.get("Fill", "").split()
    f_o = fill[0] if len(fill) > 0 else "Kli_PlaSteelArmorSmall"
    f_i = fill[1] if len(fill) > 1 else "NuclearReactorSmall"
    f_e = fill[2] if len(fill) > 2 else "Engine"
    counts = {}
    for uid in (f_o, f_i, f_e):
        if uid not in mods:
            errors.append(f"filler module {uid!r} not found")
    # Plumbing runs before the filler: the filler occupies every remaining hull
    # cell, so a plant added after it has nowhere left to go and every mount that
    # stayed dark was silently dropped instead of powered.
    #
    # A plant lights 3.25 cells and cannot stand on an engine mount, so a nacelle
    # cut off from the saucer by empty cells has no way to power its engines.  The
    # mod's own designs solve that with `BosonTransmiter`, a 1x1 relay with radius
    # 4 whose Restrictions are `IOE` - it may stand on an engine cell and radiate
    # power onward.  So a dark mount that no plant can reach gets a relay instead,
    # and the next pass feeds the relay from a plant beside it.
    RELAY = "BosonTransmiter"
    relay = mods.get(RELAY)
    relays = set()
    plumb = {}

    def plant_lit():
        return power_lit(place, mods, W, H)

    def plant_here(px, py):
        """The 1x1 plant that may legally stand at px,py, and its reach."""
        if not (0 <= px < W and 0 <= py < H) or covered[py][px]:
            return None
        k = kinds[py][px]
        if k == "_":
            return None
        plant, reach = (f_i, 3.25) if k in "IB" else ("PowerSolar", 1.25)
        if plant not in mods or not rest_ok(mods[plant]["rest"], k):
            return None
        return plant, reach

    for _ in range(80):
        dark = dark_modules(place, mods, W, H)
        if not dark:
            break
        progress = False
        for (uid, x, y) in dark:
            best = None
            for yy in range(max(0, y - 3), min(H, y + 4)):
                for xx in range(max(0, x - 3), min(W, x + 4)):
                    k = kinds[yy][xx]
                    if covered[yy][xx] or k in ("_", "E"):
                        continue
                    d = ((xx - x) ** 2 + (yy - y) ** 2) ** 0.5
                    plant, reach = (f_i, 3.25) if k in "IB" else ("PowerSolar", 1.25)
                    if plant not in mods or d > reach:
                        continue
                    key = (d, 0 if k in "IB" else 1)
                    if best is None or key < best[0]:
                        best = (key, plant, xx, yy)
            if best:
                _, plant, px, py = best
                place.append((px, py, plant, 1, 1))
                covered[py][px] = True
                plumb[plant] = plumb.get(plant, 0) + 1
                progress = True
                continue
            if not relay or not relay["rad"]:
                continue
            lit = plant_lit()
            rad = relay["rad"]
            hops = []
            for yy in range(max(0, y - rad), min(H, y + rad + 1)):
                for xx in range(max(0, x - rad), min(W, x + rad + 1)):
                    if covered[yy][xx] or kinds[yy][xx] == "_" \
                            or not rest_ok(relay["rest"], kinds[yy][xx]):
                        continue
                    if (x, y) not in lit_by([(xx, yy, 1, 1, rad)], W, H):
                        continue
                    # the relay has to be fed: by a plant already on the ship, or by
                    # one that could stand on a free cell beside it
                    fed = (xx, yy) in lit
                    if not fed:
                        fed = any(plant_here(xx + dx, yy + dy)
                                  for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                    if not fed:
                        continue
                    d = ((xx - x) ** 2 + (yy - y) ** 2) ** 0.5
                    hops.append(((0 if (xx, yy) in lit else 1, d), xx, yy))
            if hops:
                _, px, py = min(hops)
                place.append((px, py, RELAY, 1, 1))
                covered[py][px] = True
                relays.add((px, py))
                plumb[RELAY] = plumb.get(RELAY, 0) + 1
                progress = True
        if not progress:
            for (uid, x, y) in dark:
                print(f"  no free cell within reach for {uid} at {x},{y}")
            break

    # filler, now that the plants have their cells
    for y in range(H):
        for x in range(W):
            k = kinds[y][x]
            if k == "_" or covered[y][x]:
                continue
            uid = f_e if k == "E" else (f_i if k == "I" else f_o)
            if uid in mods:
                place.append((x, y, uid, 1, 1))
                counts[uid] = counts.get(uid, 0) + 1
                covered[y][x] = True

    # an unlit 1x1 filler engine on an isolated E stub adds draw and no thrust
    dropped = 0
    for (uid, x, y) in dark_modules(place, mods, W, H):
        if uid == f_e:
            place = [p for p in place if not (p[0] == x and p[1] == y)]
            covered[y][x] = False
            dropped += 1

    if dropped:
        print(f"  dropped {dropped} unlit engine stub(s)")
    for (uid, x, y) in dark_modules(place, mods, W, H):
        errors.append(f"unpowered: {uid} at {x},{y}")

    thrust = sum(mods.get(u, {}).get("thrust", 0) for (_, _, u, _, _) in place)
    cells = len({(x + a, y + b) for (x, y, _, w, h) in place
                 for a in range(w) for b in range(h)
                 if 0 <= x + a < W and 0 <= y + b < H
                 and kinds[y + b][x + a] != "_"})

    counts2 = {}
    for (_, _, uid, _, _) in place:
        counts2[uid] = counts2.get(uid, 0) + 1
    dmg = sorted(((mods[u]["dps"] * n, u, n, mods[u]) for u, n in counts2.items()
                  if mods.get(u, {}).get("dps", 0) > 0), reverse=True)
    bearings = {}
    for b in range(0, 360, 15):
        delta = min(b, 360 - b)
        bearings[b] = sum(m["dps"] for (_, _, u, _, _) in place
                          for m in [mods.get(u, {})]
                          if m.get("dps", 0) > 0 and delta * 2 <= (m["arc"] or 360))

    uids = []
    for (_, _, uid, _, _) in place:
        if uid not in uids:
            uids.append(uid)
    for k, v in DEFAULTS.items():
        head.setdefault(k, v)
    if head.get("Combat"):
        head["DefaultCombatState"] = head["Combat"]
    lines = ["Version=1"]
    for k in ORDER:
        if k == "Size":
            lines.append(f"Size={W},{H}")
        elif k == "GridCenter":
            lines.append(f"GridCenter={W // 2},{H // 2}")
        elif head.get(k) is not None:
            lines.append(f"{k}={head[k]}")
    lines.append("ModuleUIDs=" + ";".join(uids))
    lines.append(f"Modules={len(place)}")
    for (x, y, uid, w, h) in place:
        i = uids.index(uid)
        lines.append(f"{x},{y};{i}" if (w == 1 and h == 1)
                     else f"{x},{y};{i};{w},{h}")

    print(f"{os.path.basename(path)} -> {head['Name']}")
    print(f"  {head['Hull']}: {W}x{H}, {total} hull cells")
    print(f"  {len(place)} placements, {cells}/{total} = "
          f"{100.0 * cells / total:.0f}% fill, thrust {thrust:,}")
    print("  filler: " + ", ".join(f"{k} x{v}" for k, v in counts.items()))
    print("  plumbing: " + (", ".join(f"{k} x{v}" for k, v in plumb.items()) or "none"))
    print(f"  errors: {len(errors)}")
    for e in errors[:30]:
        print("   ", e)
    if dmg:
        print("  weapons:")
        for tot, uid, n, m in dmg:
            print(f"    {uid:30}{tot:>10,.0f} dps  x{n:<3} arc {m['arc'] or 360:>3}"
                  f"  rng {m['rng']:.0f}")
        print(f"    total {sum(d[0] for d in dmg):,.0f} dps")
        print("    coverage: " + "  ".join(
            f"{nm} {bearings[b] / 1000:.1f}k"
            for nm, b in (("bow", 0), ("fwd45", 45), ("beam", 90),
                          ("aft135", 135), ("stern", 180))))
    if dry:
        return errors
    out = out or os.path.join(REPO, "designs", head["Name"] + ".design")
    if errors and not force:
        # A design that failed its own compile must not land on disk and look
        # finished (or replace the good design already at that path).
        print(f"  not written: {len(errors)} error(s) - fix them, or --force to write")
        return errors
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"  wrote {out}")
    return errors


ROLES = ("corvette", "frigate", "cruiser", "battleship", "carrier", "fighter",
         "station", "platform", "freighter", "colony", "supply", "construction",
         "scout", "troop", "bomber")


def hull_rel(hull):
    """Where the hull's `.hull` lives, relative to `Hulls/` - for the scaffold comment."""
    path = hull_file(hull)
    rel = os.path.relpath(path, os.path.join(mod_dir(), "Hulls"))
    return rel[:-5].replace(os.sep, "/")


def hull_id(hull):
    """The value a `.design`'s `Hull=` needs: the `HullName` tag (ShipDesign.Hull)."""
    head = hull_header(hull)
    return head.get("HullName") or hull_rel(hull)


def hull_header(hull):
    path = hull_file(hull)
    head = {}
    for line in open(path, encoding="utf-8-sig"):
        if line.strip() == "Slots":
            break
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            head[k.strip()] = v.strip()
    return head


def new_layout(hull, out=None):
    """Write a starter .layout: the hull's header, fillers, and its cell map.

    Authoring a capital starts with the hull's own grid, and transcribing that grid
    by hand is where a build loses its hour.  This prints it as the compiler reads it
    - one character per cell - beside the header and the filler legend, so the next
    step is putting blocks on it.
    """
    head = hull_header(hull)
    rows = slots(hull)
    H, W = len(rows), max(len(r) for r in rows)
    kinds = [[kind_of(rows[y][x] if x < len(rows[y]) else "___") for x in range(W)]
             for y in range(H)]
    total = sum(1 for r in kinds for k in r if k != "_")
    role = head.get("Role", "")
    if role not in ROLES:
        role = "battleship"
    # One hull's VisibleName carries a slash (`Orion Syndicate/Torotha`), which
    # would make a directory in `--out`'s default path and a `.design` name the
    # game cannot match to a file.
    name = re.sub(r'[/\\:*?"<>|]', "-", (head.get("VisibleName")
                                        or os.path.basename(hull)) + " mk1")
    lines = [
        f"# {name} - {head.get('Style', '?')} {head.get('Role', '?')}: "
        f"{W}x{H}, {total} cells",
        f"# Scaffold from `tools/shiplayout.py --new {hull_rel(hull)}`.",
        "#",
        "# One block per line: <letter> <x0>-<x1> <y0>-<y1>, y=0 at the bow.",
        "# Command first: `c <x> <y>` cockpit, `s <x0>-<x1> <y0>-<y1>` sensor.",
        "# A span that is a multiple of the module's size is tiled with copies,",
        "# so `E 3-4 25-54` is fifteen 2x1 engines; a 1x1 module fills cell by cell.",
        "# Compile with: python3 tools/shiplayout.py <this file> --dry",
        f"Name: {name}",
        f"Hull: {hull_id(hull)}",
        f"# file: Hulls/{hull_rel(hull)}.hull",
        f"Role: {role}",
        f"Style: {head.get('Style', 'Klingon')}",
        "Combat: ShortRange",
        "",
        "legend:",
        "c Cockpit",
        "s Sensor1x2",
        "a Kli_PlaSteelArmorSmall",
        "r NuclearReactorSmall",
        "E CombatEngine_2x1",
        "",
        "blocks:",
        "",
        "# The hull's cell map as the compiler reads it: O outer, I inner,",
        "# B either, E engine mount, . empty.",
        "#      " + "".join(str(x // 10 % 10) for x in range(W)),
        "#      " + "".join(str(x % 10) for x in range(W)),
    ]
    for y in range(H):
        lines.append(f"# y{y:<2}  " + "".join(kinds[y]))
    out = out or os.path.join(REPO, "specs", "layouts", name + ".layout")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{hull}: {W}x{H}, {total} cells -> {out}")
    print("  add blocks under `blocks:`, then compile with --dry")


def show_map(hull):
    rows = slots(hull)
    H, W = len(rows), max(len(r) for r in rows)
    kinds = [[kind_of(rows[y][x] if x < len(rows[y]) else "___") for x in range(W)]
             for y in range(H)]
    print(f"{hull}: {W}x{H}, {sum(1 for r in kinds for k in r if k != '_')} cells")
    print("     " + "".join(str(x // 10 % 10) for x in range(W)))
    print("     " + "".join(str(x % 10) for x in range(W)))
    for y in range(H):
        print(f"y{y:2}  " + "".join(kinds[y]))


def show_runs(hull):
    """Each row as x runs, which is the form a layout is actually written in."""
    rows = slots(hull)
    H, W = len(rows), max(len(r) for r in rows)
    kinds = [[kind_of(rows[y][x] if x < len(rows[y]) else "___") for x in range(W)]
             for y in range(H)]
    print(f"{hull}: {W}x{H}, {sum(1 for r in kinds for k in r if k != '_')} cells")
    for y in range(H):
        runs, x = [], 0
        while x < W:
            k = kinds[y][x]
            if k == "_":
                x += 1
                continue
            x0 = x
            while x + 1 < W and kinds[y][x + 1] == k:
                x += 1
            runs.append(f"{x0}-{x} {k}" if x > x0 else f"{x0} {k}")
            x += 1
        if runs:
            print(f"y{y:<2} " + ", ".join(runs))


def show_fits(hull, uid):
    mods = modules()
    if uid not in mods:
        sys.exit(f"unknown module {uid!r}")
    m = mods[uid]
    rows = slots(hull)
    H, W = len(rows), max(len(r) for r in rows)
    kinds = [[kind_of(rows[y][x] if x < len(rows[y]) else "___") for x in range(W)]
             for y in range(H)]
    fits = [(x, y) for y in range(H - m["y"] + 1) for x in range(W - m["x"] + 1)
            if all(rest_ok(m["rest"], kinds[y + b][x + a])
                   for a in range(m["x"]) for b in range(m["y"]))]
    print(f"{uid}: {m['x']}x{m['y']} rest={m['rest'] or '-'} arc={m['arc'] or 360} "
          f"dps={m['dps']:.0f} rng={m['rng']:.0f} -> {len(fits)} legal origins")
    marks = set(fits)
    print("     " + "".join(str(x // 10 % 10) for x in range(W)))
    print("     " + "".join(str(x % 10) for x in range(W)))
    for y in range(H):
        print(f"y{y:2}  " + "".join("%" if (x, y) in marks else kinds[y][x]
                                    for x in range(W)))
    byrow = {}
    for (x, y) in fits:
        byrow.setdefault(y, []).append(x)
    print("  by row: " + "; ".join(f"y{y}:" + ",".join(map(str, sorted(xs)))
                                   for y, xs in sorted(byrow.items())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("layouts", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="write the design even when it has compile errors")
    ap.add_argument("--map")
    ap.add_argument("--runs")
    ap.add_argument("--fits", nargs=2, metavar=("HULL", "UID"))
    ap.add_argument("--new", metavar="HULL",
                    help="write a starter .layout for this hull (--out for the path)")
    a = ap.parse_args()
    if a.new:
        new_layout(a.new, a.out)
        return 0
    if a.map:
        show_map(a.map)
        return 0
    if a.runs:
        show_runs(a.runs)
        return 0
    if a.fits:
        show_fits(*a.fits)
        return 0
    bad = 0
    for p in a.layouts:
        if build(p, a.out, a.dry, a.force):
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
