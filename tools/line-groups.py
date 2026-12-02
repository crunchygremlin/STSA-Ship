#!/usr/bin/env python3
"""Print a race line as research-cost groups - the format the line is reported in.

A design's group is its own module-only research closure: for every module it
mounts, walk the cheapest parent chain and price each node once.  The hull's
chain is priced separately (column `new hull`), so a refit of a hull already on
the line adds nothing there.  `new mod` / `new hull` are the nodes in this group
that are in no earlier group - the marginals, which add up to the line total.

    python3 tools/line-groups.py                 # the Klingon line
    python3 tools/line-groups.py --glob 'LLM-*.design' --race Klingon

Labels are stable: a design inserted mid-ladder takes the label of the group it
follows plus `b` (G10b), and nothing above it is renumbered.

`Ladder` is the same model `tools/aar.py` reports flights against, so a flown
ship's group and marginal are the line's, not a subset's.
"""
import argparse
import datetime
import glob
import importlib.util
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Klingon line, as labelled. Keys are module-only closure costs.  G4b ROOK (2,620)
# was cut 2026-12-01: a dead-end node and a Gilded ship on it; MissileTurret moves
# to the missile rung, which then pays it.
LABELS = {
    0: "G0 BARE", 350: "G0a SHIELD", 450: "G0b ARMOUR", 520: "G0c FLAK",
    710: "G0d STING", 1080: "G1 SABRE", 1100: "G1a TROOP", 1220: "G1b BOMBER",
    1420: "G2 TORCH", 1520: "G3 K'TINGA", 1640: "G3b BOMBER",
    1700: "G4 BIRD", 2970: "G5 BLAZE",
    3440: "G6 PURPLE", 4010: "G7 MISSILE", 4200: "G8 PREDATOR", 5630: "G8b HARRIER",
    5920: "G9 BLUE", 6320: "G10 KVORT", 8190: "G10a SENTINEL", 8350: "G10b ANVIL",
    10760: "G10c AEGIS", 11210: "G11 HAMMER", 13180: "G11a HIVE", 16360: "G11b WARDEN",
    18850: "G12 KRON", 21310: "G13 BLOODWING", 25310: "G13a BLOODWING2", 25870: "G13b IRONCLAD",
    31730: "G13c VANGUARD",     43690: "G14 TALON",
    # The Rampage's Bridge moved this key 50,110 -> 50,490 on 2026-12-01, and the
    # antimatter reactor swapped in for the 57-flow nuclear filler took it to
    # 54,440. That is 180 over the Warbringer's 54,260, so bill order now prints
    # G15 after G16: the labels are permanent, the order is the bill's.
    50110: "G15 RAMPAGE", 50490: "G15 RAMPAGE", 54440: "G15 RAMPAGE",
    54260: "G16 WARBRINGER",
    # StarFleet line (designs/fed/), added 2026-12-01. Keys are module-only, so
    # the Miranda Flak (3,210) prints after the Excelsior Halberd (3,030): the
    # Halberd's 900 cruiser hull sits in the hull column, the Flak's turrets and
    # PD do not. The plan's own table adds the hull to every key.
    210: "G0 OBERTH", 920: "G1 SABRE", 1970: "G1a BULWARK", 3210: "G1b FLAK",
    3030: "G2 HALBERD", 6630: "G2a RAMPART", 8690: "G2b AEGIS",
    11310: "G2c SENTINEL", 15910: "G2d SHIELD", 21410: "G2e PHALANX",
}

# A line's labels are keyed on a module-only closure cost, so two races collide as
# soon as they share one (Cardassia's Javelin and StarFleet's Sabre are both 920).
# `--race` picks the set; Klingon keeps the dict above so old commands and saved
# reports read the same as they always did.
FED_LABELS = {210: "G0 OBERTH", 920: "G1 SABRE", 1970: "G1a BULWARK",
              3210: "G1b FLAK", 3030: "G2 HALBERD", 6630: "G2a RAMPART",
              8690: "G2b AEGIS", 11310: "G2c SENTINEL", 15910: "G2d SHIELD",
              21410: "G2e PHALANX", 26720: "G3 AKIRA SPEAR",
              29580: "G3a AKIRA LANCE"}
CAR_LABELS = {0: "C0 DAGGER", 920: "C1 JAVELIN"}
LABEL_SETS = {"Klingon": LABELS, "StarFleet": FED_LABELS, "Cardassia": CAR_LABELS}


def fmt(v):
    """1,240 -> 1K; 1,240,000 -> 1.2M; small numbers as themselves."""
    if v >= 1e6:
        return f"{v / 1e6:.1f}M"
    if v >= 1e3:
        return f"{v / 1e3:.0f}K"
    return f"{v:.0f}"

# Which basket a research node's cost lands in, from the modules it unlocks.  A gun
# or a torpedo is `off`; a shield, an armour plate or an interceptor is `def`; a
# hangar, a troop bay, an engine, a reactor or a sensor is `sup` (the ship's
# supporting plant).  A node that unlocks several sorts goes to the basket with the
# most modules, ties going to the earlier one in this order.
BASKETS = ("off", "def", "sup")
BASKET_TITLES = {"off": "offense", "def": "defense", "sup": "support"}
OFFENSE_TYPES = ("Turret", "MainGun", "MissileLauncher", "Bomb", "Drone")
DEFENSE_TYPES = ("Shield", "Armor")
SUPPORT_TYPES = ("Hangar", "Troop")

CODE = {"Kling_D12Brel": "PC", "Kling_D10Riskadh": "PF", "Kling_L24KomoVal": "TB",
        "Kling_SuQJagh": "CL", "Kling_Kvort": "FF", "Kling_D4Predator": "DD",
        "Kling_D7Ktinga": "CA", "Kling_Kron": "BC", "Kling_FekLhr": "CC",
        "Kling_C9Warblood": "CB", "Kling_QehRal": "BB", "Kling_NeghVar": "DN",
        "Fed_Oberth": "PC", "Fed_Miranda": "FF", "Fed_Excelsior": "CA",
        "Fed_Akira": "BC", "Fed_Sovereign": "BB", "Galaxy Class": "DN",
        "Car_Rasilak": "PC", "Car_Kimal": "PC", "Car_Makur": "CL",
        "Car_Loknar": "CA", "Car_Hutet": "CB", "Car_Brinok": "BB",
        "Car_Tonga": "DN"}


def fleet_records(prefixes=("LLM-", "LLM ", "KL ")):
    """Design name -> "3W 1D 0L" from the arena logs (last sample, +-5% = draw)."""
    aar = _load("aar", os.path.join(REPO, "tools", "aar.py"))
    pattern = os.path.join(REPO, "stardrives", "stardrive*", "combat-data", "duel-*.json")
    tally = {}
    for duel in aar.load_logs(pattern, [], None):
        sides = aar.pick_side(duel, prefixes)
        if not sides:
            continue
        side, other = sides
        result = aar.score(duel, side, other)[0]
        name = aar.norm(duel["Ship" + side]["Design"])
        tally.setdefault(name, {"W": 0, "D": 0, "L": 0})[result] += 1
    return {k: f"{v['W']}W {v['D']}D {v['L']}L" for k, v in tally.items()}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["x"]
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.argv = argv
    return mod


class Ladder:
    """Prices a race's designs by their own module-only research closure."""

    def __init__(self, repo, race="Klingon"):
        self.bill = _load("bill", os.path.join(REPO, "tools", "design-bill.py"))
        tl = _load("tl", os.path.join(REPO, "tools", "tech-line.py"))
        self.line = tl.Line(tl.default_view(repo), "Star Trek", race)
        self._memo = {}

    def chain(self, uid):
        """The cheapest parent chain to `uid`, priced once (free/secret = nothing)."""
        if uid in self._memo:
            return self._memo[uid]
        tech = self.line.techs.get(uid)
        if tech is None:
            return frozenset()
        if tech["state"] in ("free", "secret"):
            self._memo[uid] = frozenset()
            return self._memo[uid]
        out = {uid}
        parents = [p for p in self.line.parents.get(uid, [])
                   if self.line.reach.get(p) is not None]
        if parents:
            out |= self.chain(min(parents, key=lambda p: (self.line.reach[p], p)))
        self._memo[uid] = frozenset(out)
        return self._memo[uid]

    def cost(self, nodes):
        return sum(self.line.techs[n]["cost"] for n in nodes if n in self.line.techs)

    def placements(self, path, uids):
        """(module UID, cells) per placed module, from the `.design` placement lines."""
        out = []
        with open(path, encoding="utf-8-sig") as fh:
            for line in fh:
                s = line.strip()
                if not s or not s[0].isdigit() or ";" not in s:
                    continue
                parts = s.split(";")
                try:
                    idx = int(parts[1])
                except (ValueError, IndexError):
                    continue
                cells = 1
                if len(parts) > 2 and parts[2]:
                    # the .design writes the footprint as `w,h`
                    try:
                        w, h = parts[2].replace("x", ",").split(",")
                        cells = int(w) * int(h)
                    except ValueError:
                        pass
                if 0 <= idx < len(uids):
                    out.append((uids[idx], cells))
        return out

    def gear(self, path, uids):
        """Defensive and support loadout, counted from the placed modules.

        sh/hp are shield power and armour hit points, pd is mounts that fire
        interceptor rounds (weapon tag `PD`), cv is hangar cells, sup supply
        bays and trp troop bays or barracks.
        """
        g = dict(sh=0.0, hp=0.0, pd=0, cv=0, sup=0, trp=0)
        for uid, cells in self.placements(path, uids):
            m = self.line.modules.get(uid)
            if not m:
                continue
            kind = m["type"]
            if kind == "Shield":
                g["sh"] += m["shield_power"] * cells
            elif kind == "Armor":
                g["hp"] += m["health"] * cells
            if kind == "Hangar":
                g["cv"] += cells
                if m["supply_bay"]:
                    g["sup"] += 1
                if m["troop_bay"]:
                    g["trp"] += 1
            elif kind == "Troop":
                g["trp"] += 1
            w = self.line.weapons.get(m["weapon"]) if m["weapon"] else None
            if w and "PD" in (w.get("tags") or []):
                g["pd"] += 1
        return g

    def module_kind(self, row):
        """off / def / sup for one module, from its type and its weapon's tags."""
        kind = row["type"]
        if kind in DEFENSE_TYPES:
            return "def"
        if kind in SUPPORT_TYPES:
            return "sup"
        if kind in OFFENSE_TYPES:
            w = self.line.weapons.get(row["weapon"]) if row["weapon"] else None
            if w and "PD" in (w.get("tags") or []):
                return "def"          # an interceptor is a shield that shoots
            return "off" if w and w.get("dps", 0) > 0 else "sup"
        return "sup"

    def basket(self, uid):
        """Which of off/def/sup a research node's cost belongs to.

        A node that unlocks no module (a prerequisite such as WarpTheory, or a hull
        gate) is filed by its technology type; the hull chain is priced separately
        anyway, so this only decides the module column's split.
        """
        tech = self.line.techs.get(uid)
        if tech is None:
            return "sup"
        votes = {}
        for m, _ in tech["mods"]:
            row = self.line.modules.get(m)
            if not row:
                continue
            k = self.module_kind(row)
            # Weight by footprint: a fighter bay is 12 cells against an ion cannon's
            # 2, so the node that buys both reads as the hangar it actually is.
            votes[k] = votes.get(k, 0) + max(row["xsize"] * row["ysize"], 1)
        if votes:
            return max(votes, key=lambda k: (votes[k], -BASKETS.index(k)))
        t = (tech["type"] or "").lower()
        if "weapon" in t:
            return "off"
        if "defense" in t:
            return "def"
        return "sup"

    def row(self, path):
        head, uids = self.bill.read_design(path)
        hull = self.line.hull_tech.get(head["Hull"])
        mod = frozenset()
        for uid in uids:
            tech = self.line.module_tech.get(uid)
            if tech is None:
                continue
            mod |= self.chain(tech)
        return dict(name=head["Name"], path=path,
                    code=CODE.get(head["Hull"].split("/")[-1], "??"),
                    hull_name=head["Hull"], mod=mod, uids=uids,
                    techs=frozenset(t for t in (self.line.module_tech.get(u) for u in uids)
                                    if t),
                    hull_tech=hull,
                    hull=self.chain(hull) if hull else frozenset(),
                    key=self.cost(mod), gear=self.gear(path, uids))

    def rows(self, pattern="LLM-*.design", root=None):
        root = root or os.path.join(REPO, "designs")
        return [self.row(p) for p in sorted(glob.glob(os.path.join(root, pattern)))]

    def groups(self, rows):
        groups, key = [], None
        for row in sorted(rows, key=lambda r: (r["key"], r["code"], r["name"])):
            if key != row["key"]:
                groups.append(dict(key=row["key"], rows=[], mod=set(), hull=set()))
                key = row["key"]
            g = groups[-1]
            g["rows"].append(row)
            g.setdefault("used", set()).update(row["techs"])
            g.setdefault("used_hull", set()).update(
                t for t in (row["hull_tech"],) if t)
            g["mod"] |= row["mod"]
            g["hull"] |= row["hull"]
            for k, v in row["gear"].items():
                g[k] = g.get(k, 0) + v
        return groups

    def marginals(self, groups):
        """Per group: nodes in no earlier group, what they cost, and the node list.

        `dead` is the part of the marginal no *later* group needs: research this
        group buys and only this group's designs ever mount.
        """
        seen_m, seen_h, out = set(), set(), []
        for i, g in enumerate(groups):
            nm, nh = g["mod"] - seen_m, g["hull"] - seen_h
            # "needed later" means a later design actually mounts the module or the
            # hull, not that the node sits in its prerequisite closure.
            later_m = set().union(*(x.get("used", set()) for x in groups[i + 1:])) \
                if i + 1 < len(groups) else set()
            later_h = set().union(*(x.get("used_hull", set()) for x in groups[i + 1:])) \
                if i + 1 < len(groups) else set()
            dm = [n for n in nm if n not in later_m]
            dh = [n for n in nh if n not in later_h]
            nodes = sorted(nm, key=lambda n: (self.line.techs[n]["cost"], n))
            baskets = {k: [] for k in BASKETS}
            for n in nodes:
                baskets[self.basket(n)].append(n)
            out.append(dict(key=g["key"], rows=g["rows"],
                            sh=g.get("sh", 0), hp=g.get("hp", 0), pd=g.get("pd", 0),
                            cv=g.get("cv", 0), sup=g.get("sup", 0), trp=g.get("trp", 0),
                            mod=self.cost(nm), hull=self.cost(nh), nodes=nodes,
                            mounts=set(g.get("used", ())),
                            hmounts=set(g.get("used_hull", ())),
                            baskets=baskets,
                            buys={k: self.cost(v) for k, v in baskets.items()},
                            hnodes=sorted(nh, key=lambda n: (self.line.techs[n]["cost"], n)),
                            dead=self.cost(dm) + self.cost(dh),
                            dead_nodes=sorted(dm + dh,
                                              key=lambda n: (self.line.techs[n]["cost"], n))))
            seen_m |= g["mod"]
            seen_h |= g["hull"]
        return out


def print_markdown(L, groups, records, race):
    """The same list as a markdown table plus one buys block per group.

    Written to be appended to: a new rung adds one table row and one `###` block,
    and no existing row is renumbered.
    """
    tm = sum(g["mod"] for g in groups)
    th = sum(g["hull"] for g in groups)
    baskets = {k: sum(g["buys"][k] for g in groups) for k in BASKETS}
    print(f"# {race} line - {len(groups)} research groups\n")
    print(f"Snapshot of `tools/line-groups.py --md`, {datetime.date.today().isoformat()}. "
          f"{sum(len(g['rows']) for g in groups)} designs, "
          f"total {tm + th:,.0f} (module {tm:,.0f} + hull {th:,.0f}).\n")
    print("`off` / `def` / `sup` split a group's module marginal by what each node "
          "unlocks; `hull` is its own column; `dead` is research no later design mounts. "
          "A node printed `>G8b` is mounted again by G8b; a node with no arrow is that "
          "group's dead end.\n")
    print("| group | off | def | sup | hull | all | dead | designs (win-draw-loss) |")
    print("|:--|--:|--:|--:|--:|--:|--:|:--|")
    for g in groups:
        label = LABELS.get(round(g["key"]), f"G? {round(g['key'])}")
        ships = ", ".join(f"{r['name']} [{r['code']}] {records.get(r['name'], 'unflown')}"
                          for r in g["rows"])
        print(f"| {label} | {g['buys']['off']:,.0f} | {g['buys']['def']:,.0f} | "
              f"{g['buys']['sup']:,.0f} | {g['hull']:,.0f} | {g['mod'] + g['hull']:,.0f} | "
              f"{g['dead']:,.0f} | {ships} |")
    print(f"| **total** | {baskets['off']:,.0f} | {baskets['def']:,.0f} | "
          f"{baskets['sup']:,.0f} | {th:,.0f} | {tm + th:,.0f} | "
          f"| {sum(len(g['rows']) for g in groups)} designs |\n")
    def short(j):
        return LABELS.get(round(groups[j]["key"]), "G?").split()[0]

    print("## What each group buys\n")
    for i, g in enumerate(groups):
        label = LABELS.get(round(g["key"]), f"G? {round(g['key'])}")
        print(f"### {label}\n")
        for k in BASKETS:
            parts = []
            for n in g["baskets"][k]:
                nxt = next((j for j in range(i + 1, len(groups))
                            if n in (groups[j]["mounts"] | groups[j]["hmounts"])), None)
                parts.append(f"{n}:{L.line.techs[n]['cost']:.0f}"
                             + (f">{short(nxt)}" if nxt is not None else ""))
            if parts:
                print(f"- **{k}** " + ", ".join(parts))
        dead = ", ".join(f"{n}:{L.line.techs[n]['cost']:.0f}" for n in g["dead_nodes"])
        print(f"- **dead** {dead or '-'}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default="LLM-*.design")
    ap.add_argument("--race", default="Klingon")
    ap.add_argument("--repo", default=os.path.join(REPO, "stardrives", "stardrive1", "game"))
    ap.add_argument("--no-flights", action="store_true",
                    help="skip the win-loss lookup (it reads every duel log)")
    ap.add_argument("--md", action="store_true",
                    help="emit the group list as markdown (for a saved snapshot)")
    args = ap.parse_args()
    # Labels collide across races once two lines share a module-only key, so the
    # report reads the set that belongs to --race (Klingon is the default and the
    # historical table).
    global LABELS
    LABELS = LABEL_SETS.get(args.race, LABELS)

    L = Ladder(args.repo, args.race)
    groups = L.marginals(L.groups(L.rows(args.glob)))
    records = {} if args.no_flights else fleet_records()

    if args.md:
        print_markdown(L, groups, records, args.race)
        return

    pad = " " * 52
    print(f"{'group':<16}{'ships':>5}{'buy off':>9}{'buy def':>9}{'buy sup':>9}{'new mod':>9}"
          f"{'new hull':>9}{'new all':>9}{'dead-end':>9}{'def sh/hp/pd':>19}"
          f"{'supp cv/sup/trp':>17}  designs (win-draw-loss)")
    print(f"{'':<16}{'':>5}{'(module buys split by what the node unlocks; hull is its own column)':<94}")
    # `>G8b` after a node means the next group that mounts it - a buy that pays
    # twice.  A node with no such mark is this group's dead end, listed below.
    next_use = {}
    for i, g in enumerate(groups):
        for j in range(i + 1, len(groups)):
            for n in g["baskets"]["off"] + g["baskets"]["def"] + g["baskets"]["sup"]:
                if (i, n) in next_use:
                    continue
                later = groups[j]["mounts"] | groups[j]["hmounts"]
                if n in later:
                    next_use[(i, n)] = LABELS.get(round(groups[j]["key"]),
                                                  f"G?{round(groups[j]['key'])}").split()[0]
    tm = th = 0
    totals = {k: 0 for k in BASKETS}
    for i, g in enumerate(groups):
        tm, th = tm + g["mod"], th + g["hull"]
        for k in BASKETS:
            totals[k] += g["buys"][k]
        label = LABELS.get(round(g["key"]), f"G? {round(g['key'])}")
        ships = " | ".join(f"{r['name']} [{r['code']}] {records.get(r['name'], 'unflown')}"
                           for r in g["rows"])
        defense = f"{fmt(g['sh'])}/{fmt(g['hp'])}/{g['pd']:.0f}"
        support = ("-" if not (g["cv"] or g["sup"] or g["trp"])
                   else f"{g['cv']:.0f}/{g['sup']:.0f}/{g['trp']:.0f}")
        dead = ", ".join(f"{n}:{L.line.techs[n]['cost']:.0f}" for n in g["dead_nodes"])
        print(f"{label:<16}{len(g['rows']):>5}{g['buys']['off']:>9.0f}{g['buys']['def']:>9.0f}"
              f"{g['buys']['sup']:>9.0f}{g['mod']:>9.0f}{g['hull']:>9.0f}"
              f"{g['mod'] + g['hull']:>9.0f}{g['dead']:>9.0f}{defense:>19}{support:>17}  {ships}")
        for k in BASKETS:
            parts = []
            for n in g["baskets"][k]:
                nxt = next_use.get((i, n))
                parts.append(f"{n}:{L.line.techs[n]['cost']:.0f}" + (f">{nxt}" if nxt else ""))
            if parts:
                print(f"{pad}{k:<4}" + ", ".join(parts))
        if not g["nodes"]:
            print(f"{pad}buys - (every node already on the line)")
        print(f"{pad}dead {dead or '-'}")
    nmod = len(set().union(*(set(g["nodes"]) for g in groups))) if groups else 0
    nhull = len(set().union(*(set(g["hnodes"]) for g in groups))) if groups else 0
    print(f"\n{sum(len(g['rows']) for g in groups)} designs, {len(groups)} groups; "
          f"total {tm + th:.0f} (module {tm:.0f} + hull {th:.0f}); "
          f"{nmod} module nodes, {nhull} hull nodes")
    print(f"module buys by basket: " + "  ".join(
        f"{BASKET_TITLES[k]} {totals[k]:.0f}" for k in BASKETS)
        + f"  (sum {sum(totals.values()):.0f})")


if __name__ == "__main__":
    main()
