#!/usr/bin/env python3
"""After-action report for flown STSA designs, in the line's ladder format.

A flight log answers "who won"; it does not answer "was this a fair fight".
This reads the arena's duel JSONs and prints the flown designs as the research
groups the line is reported in (`tools/line-groups.py`):

    ┌────────────────┬─────┬────────────────────────────────┬──────────┬──────────┬──────────┬────────────┬──────┬────────┐
    │ group          │ ships │ designs                        │ new mod  │ new hull │ new all  │ record     │ PD   │ hangar │
    ├────────────────┼─────┼────────────────────────────────┼──────────┼──────────┼──────────┼────────────┼──────┼────────┤
    │ G13 BLOODWING  │ 1   │ LLM Fek'Lhr Bloodwing mk1 [CC] │ 6,480    │ 4,000    │ 10,480   │ 6W 2D 6L   │ 42   │ -/-/0  │
    └────────────────┴─────┴────────────────────────────────┴──────────┴──────────┴──────────┴────────────┴──────┴────────┘

- **group** is the design's own module-only research closure, labelled G0..G16
  exactly as the line is labelled, so a report reads against the line.
- **new mod / new hull / new all** are that group's marginals on the line: the
  nodes in no earlier group, each priced once. They are the line's numbers, not
  the flown subset's, so a four-ship report still quotes what the ladder pays at
  that step.
- **record** is scored on the last sample's `HealthPercent`, +-5% = draw, because
  the duel's `Winner`/`EndReason` contradict the samples.
- **PD** is the sum of `MissileKills` on our side - projectiles and fighters
  intercepted.
- **hangar** is kills/captures/launches. The harness logs launches and fighter
  damage, but no kill or capture count, so k and c print `-` rather than a
  made-up zero.

Under the table each design keeps its matchup detail: the opponent, the role the
duel derived for it, the opponent's rung, `excl` (node costs for techs this
design needs that the opponent does not), flights, W-D-L, PD kills and mean final
health for both sides.

Every design an agent builds is named `LLM ...`. Logs written before that rule
say `KL ...`; both prefixes count as ours, and the report prints the LLM name.

    python3 tools/aar.py                                  # every duel found
    python3 tools/aar.py --tag fek-,c9-,qeh-,neg-         # one batch
    python3 tools/aar.py --tag c9- --json
"""

import argparse
import datetime as dt
import glob
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DRAW = 0.05
OURS = ("LLM-", "LLM ", "KL ")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    saved = sys.argv
    sys.argv = [name]
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.argv = saved
    return mod


def norm(name):
    """The LLM- name for a design, whichever tag its log was written under."""
    if name.startswith("KL "):
        return "LLM-" + name[3:]
    return "LLM-" + name[4:] if name.startswith("LLM ") else name


def pick_side(d, prefixes):
    """Which side of the duel is ours, by design-name prefix."""
    a, b = d["ShipA"]["Design"], d["ShipB"]["Design"]
    hit = lambda n: any(n.startswith(p) for p in prefixes)
    side = "A" if hit(a) else "B" if hit(b) else None
    if side is None:
        return None
    other = "B" if side == "A" else "A"
    return side, other


def score(d, side, other):
    s = d["Samples"][-1]
    hp, hpo = s[side]["HealthPercent"], s[other]["HealthPercent"]
    if hp - hpo > DRAW:
        return "W", hp, hpo
    if hpo - hp > DRAW:
        return "L", hp, hpo
    return "D", hp, hpo


def pd_kills(d, side):
    return sum(int(r.get("MissileKills") or 0) for r in d.get("Weapons") or []
               if str(r.get("Attacker", ""))[:1] == side)


def hangar(d, side, design):
    launches = 0
    for c in d.get("Carriers") or []:
        if c.get("Side") != side or c.get("Design") != design:
            continue
        for h in c.get("Hangars") or []:
            for l in h.get("Launched") or []:
                launches += int(l.get("Launches") or 0)
    return launches


class Prices:
    """One tech-line view, used for every ship in the log."""

    def __init__(self, install, mod, race):
        tl = _load("techline", "tech-line.py")
        self.view = tl.default_view(install)
        self.L = tl.Line(self.view, mod, race)
        self._cache = {}

    def tech(self, name):
        if name not in self._cache:
            t = self.L.techs.get(name)
            if not t:
                self._cache[name] = (None, None)
            else:
                r = self.L.reach.get(name)
                price = 0 if t["state"] != "tree" else self.L.actual(t["cost"])
                self._cache[name] = (r, price)
        return self._cache[name]

    def ship(self, block):
        """Rung, hull rung, closure bill and tech set for one duel Ship block."""
        hull = block.get("Hull", "")
        techs = list(block.get("TechsNeeded") or [])
        rung = max((self.tech(t)[0] or 0 for t in techs), default=None)
        bill = sum(self.tech(t)[1] or 0 for t in techs)
        hull_cost = None
        for t in techs:
            row = self.L.techs.get(t)
            if not row:
                continue
            if any(name == hull for name, _ in row["hulls"]):
                r = self.L.reach.get(t)
                if r is not None and (hull_cost is None or r < hull_cost):
                    hull_cost = r
        return dict(rung=rung, hull_cost=hull_cost, bill=bill,
                    techs=set(techs), hull=hull,
                    role=block.get("Role", ""), design=block.get("Design", ""))

    def exclusive(self, mine, theirs):
        return sum(self.tech(t)[1] or 0 for t in mine - theirs)


def block_key(L, block):
    """Module and hull closure cost of a duel Ship block (no design file needed)."""
    nodes, best = set(), None
    for t in block.get("TechsNeeded") or []:
        row = L.line.techs.get(t)
        if not row:
            continue
        nodes |= L.chain(t)
        if any(n == block.get("Hull") for n, _ in row["hulls"]):
            r = L.line.reach.get(t)
            if r is not None and (best is None or r < best[0]):
                best = (r, t)
    hull_nodes = set(L.chain(best[1])) if best else set()
    return L.cost(nodes - hull_nodes), L.cost(hull_nodes)


def load_logs(pattern, tags, since):
    keep = {}
    for path in sorted(glob.glob(pattern)):
        try:
            d = json.load(open(path, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        tag = d.get("Tag") or ""
        if tags and not any(tag.startswith(p) for p in tags):
            continue
        if since:
            stamp = d.get("GeneratedAt") or ""
            try:
                when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            except ValueError:
                continue
            if when < since:
                continue
        # A tag is one flight; repeated batches reuse it. Keep the newest run.
        prev = keep.get(tag)
        if prev is None or (d.get("GeneratedAt") or "") > (prev.get("GeneratedAt") or ""):
            keep[tag] = d
    return sorted(keep.values(), key=lambda d: d.get("GeneratedAt") or "")


def fmt_reach(v):
    return "-" if v is None else f"{v:,.0f}"


def box(headers, rows, aligns):
    widths = [max([len(str(headers[i]))] + [len(str(r[i])) for r in rows])
              for i in range(len(headers))]

    def rule(left, mid, right):
        return left + mid.join("─" * (w + 2) for w in widths) + right

    def line(cells):
        out = []
        for cell, w, a in zip(cells, widths, aligns):
            cell = str(cell)
            out.append(cell.rjust(w) if a == "r" else cell.ljust(w))
        return "│ " + " │ ".join(out) + " │"

    lines = [rule("┌", "┬", "┐"), line(headers), rule("├", "┼", "┤")]
    lines += [line(r) for r in rows]
    lines.append(rule("└", "┴", "┘"))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default=os.path.join(
        REPO, "stardrives", "stardrive*", "combat-data", "duel-*.json"))
    ap.add_argument("--tag", default="", help="comma-separated tag prefixes")
    ap.add_argument("--since", help="only duels at/after this ISO time")
    ap.add_argument("--ours", default="LLM-,LLM,KL",
                    help="comma-separated design-name prefixes that are ours "
                         "(default LLM,KL - KL is the pre-rename tag)")
    ap.add_argument("--install", default=os.path.join(
        REPO, "stardrives", "stardrive1", "game"))
    ap.add_argument("--race", default="Klingon")
    ap.add_argument("--mod", default="Star Trek")
    ap.add_argument("--designs", default="LLM-*.design",
                    help="line files to price groups against (default LLM *.design)")
    ap.add_argument("--json", action="store_true", help="machine-readable rows")
    a = ap.parse_args()

    tags = [t.strip() for t in a.tag.split(",") if t.strip()]
    since = None
    if a.since:
        since = dt.datetime.fromisoformat(a.since).replace(tzinfo=dt.timezone.utc)
    duels = load_logs(a.glob, tags, since)
    prefixes = tuple(x for x in a.ours.split(",") if x.strip())

    P = Prices(a.install, a.mod, a.race)
    lg = _load("linegroups", "line-groups.py")
    L = lg.Ladder(a.install, a.race)
    line = L.marginals(L.groups(L.rows(a.designs)))
    marg_by_key = {round(g["key"]): g for g in line}
    line_by_name = {r["name"]: r for g in line for r in g["rows"]}

    rows, skipped = [], 0
    for d in duels:
        sides = pick_side(d, prefixes)
        if not sides:
            skipped += 1
            continue
        side, other = sides
        mine = P.ship(d["Ship" + side])
        theirs = P.ship(d["Ship" + other])
        res, hp, hpo = score(d, side, other)
        own_mod, own_hull = block_key(L, d["Ship" + side])
        row = line_by_name.get(norm(mine["design"]))
        rows.append(dict(
            tag=d.get("Tag", ""), at=d.get("GeneratedAt", ""),
            design=mine["design"], role=mine["role"], hull=mine["hull"],
            rung=mine["rung"], hull_cost=mine["hull_cost"], bill=mine["bill"],
            opponent=theirs["design"], opp_role=theirs["role"],
            opp_hull=theirs["hull"], opp_rung=theirs["rung"],
            opp_bill=theirs["bill"],
            excl=P.exclusive(mine["techs"], theirs["techs"]),
            opp_excl=P.exclusive(theirs["techs"], mine["techs"]),
            result=res, hp=hp, opp_hp=hpo,
            pd=pd_kills(d, side), launches=hangar(d, side, mine["design"]),
            duration=d.get("Duration"),
            key=row["key"] if row else own_mod,
            code=row["code"] if row else lg.CODE.get(mine["hull"].split("/")[-1], "??"),
            own_mod=own_mod, own_hull=own_hull))
    if not rows:
        print(f"no duels for {'/'.join(prefixes).strip()}"
              + (f" with tag {','.join(tags)}" if tags else ""))
        return 1

    if a.json:
        print(json.dumps(rows, indent=1))
        return 0

    # One ship record per design, then the line's groups, then the matchups.
    by_design = {}
    for r in rows:
        by_design.setdefault(r["design"], []).append(r)
    ships = []
    for name, rs in by_design.items():
        s = dict(rs[0])
        s["w"] = sum(r["result"] == "W" for r in rs)
        s["l"] = sum(r["result"] == "L" for r in rs)
        s["d"] = sum(r["result"] == "D" for r in rs)
        s["pd"] = sum(r["pd"] for r in rs)
        s["launches"] = sum(r["launches"] for r in rs)
        s["flights"] = len(rs)
        ships.append(s)

    print(f"{len(rows)} flights, {len(ships)} of ours"
          + (f" ({skipped} duel(s) without one of ours)" if skipped else "")
          + f", scored on the last sample (draw within +-{DRAW:.0%})\n")

    groups = {}
    for s in ships:
        groups.setdefault(round(s["key"]), []).append(s)

    table = []
    for key in sorted(groups):
        g = groups[key]
        marg = marg_by_key.get(key)
        gm = marg["mod"] if marg else sum(s["own_mod"] for s in g)
        gh = marg["hull"] if marg else sum(s["own_hull"] for s in g)
        label = lg.LABELS.get(key, f"G? {key:,}")
        designs = " | ".join(f"{norm(s['design'])} [{s['code']}]" for s in g)
        w = sum(s["w"] for s in g)
        d = sum(s["d"] for s in g)
        l = sum(s["l"] for s in g)
        dead = f"{marg['dead']:,.0f}" if marg else "-"
        table.append([label, len(g), designs, f"{gm:,.0f}", f"{gh:,.0f}",
                      f"{gm + gh:,.0f}", dead, f"{w}W {d}D {l}L",
                      sum(s["pd"] for s in g), f"-/-/{sum(s['launches'] for s in g)}"])

    print(box(["group", "ships", "designs", "new mod", "new hull", "new all",
               "dead-end", "record", "PD", "hangar"],
              table, "lrlrrrrlrl"))
    print(f"\n{len(ships)} design(s) in {len(table)} of the line's {len(line)} groups; "
          "marginals are the line's, not the flown subset's.")

    for key in sorted(groups):
        for s in sorted(groups[key], key=lambda x: (x["role"], x["hull"])):
            mods = ("-" if s["rung"] is None or s["hull_cost"] is None
                    else fmt_reach(s["rung"] - s["hull_cost"]))
            print(f"\n{norm(s['design'])} - {s['role'] or '?'}, {s['hull'] or '?'}")
            print(f"  {lg.LABELS.get(key, f'G? {key:,}')}"
                  f"  rung {fmt_reach(s['rung'])}"
                  f"  hull {fmt_reach(s['hull_cost'])}  modules +{mods}"
                  f"  bill {fmt_reach(s['bill'])}")
            print(f"  {s['w']}W {s['d']}D {s['l']}L"
                  f"  PD {s['pd']}"
                  f"  hangar -/-/{s['launches']}")
            print(f"  {'vs':34}{'role':>11}{'rung':>7}{'excl':>8}{'n':>3}"
                  f"{'W-D-L':>8}{'PD':>5}  {'hp%':>6}{'opp%':>6}")
            by_opp = {}
            for r in rows:
                if r["design"] == s["design"]:
                    by_opp.setdefault(r["opponent"], []).append(r)
            for opp, rs in sorted(by_opp.items(),
                                  key=lambda kv: (kv[1][0]["opp_rung"] or 0, kv[0])):
                wins = sum(x["result"] == "W" for x in rs)
                loss = sum(x["result"] == "L" for x in rs)
                draw = sum(x["result"] == "D" for x in rs)
                hp = sum(x["hp"] for x in rs) / len(rs)
                ohp = sum(x["opp_hp"] for x in rs) / len(rs)
                opp = norm(opp)
                print(f"  {opp[:34]:34}{(rs[0]['opp_role'] or '?')[:11]:>11}"
                      f"{fmt_reach(rs[0]['opp_rung']):>7}"
                      f"{fmt_reach(rs[0]['excl']):>8}"
                      f"{len(rs):>3}{f'{wins}-{draw}-{loss}':>8}"
                      f"{sum(x['pd'] for x in rs):>5}  {hp*100:6.1f}{ohp*100:6.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
