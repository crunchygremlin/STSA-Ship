#!/usr/bin/env python3
"""Price the yard side of a design: what the empire pays to *field* it.

`design-bill.py` answers what a rung costs to research; nothing answered what the
ship costs to build.  `ShipDesign.GetCost` is `BaseCost` x `ProductionPace` x
(1 + Traits.ShipCostMod), and `ShipStats.GetBaseCost` is the sum of the mounted
modules' `Cost`, one term per placement - hulls carry no cost tag, so the build
bill is pure module choice.  This prints that sum beside the rung's research
marginal, which is the pair the Lean / House / Gilded dial is read from.

    python3 tools/build-bill.py                     # the line, as a table
    python3 tools/build-bill.py --md                # markdown for the spec
    python3 tools/build-bill.py 'designs/LLM-*.design'

The bill here is the raw module sum, *before* the race trait: Naval Tradition
-20% (Klingon, Dominion, Vulfen, Kulrathi, Draylok), Starfleet Standards +25%,
Forced Labour -25%, Drone Shipyards -30%.  Platforms get a x0.7 in the game and
are not priced here.
"""
import argparse
import glob
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load(name, path, argv=None):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    saved, sys.argv = sys.argv, argv or ["x"]
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.argv = saved
    return mod


def tag(text, name):
    m = re.search(r"<%s>([^<]*)</%s>" % (name, name), text)
    return m.group(1).strip() if m else None


def module_costs(dirs):
    """UID -> build `Cost`, first file wins (the mod overrides the base content)."""
    out = {}
    for base in dirs:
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
                try:
                    out[uid] = float(tag(t, "Cost") or 0)
                except ValueError:
                    out[uid] = 0.0
    return out


def posture(build, research):
    """Lean under 0.5x its rung's research bill, House 0.5-1.0, Gilded over 1.0."""
    if not research:
        return "Lean"
    ratio = build / research
    return "Lean" if ratio < 0.5 else ("House" if ratio <= 1.0 else "Gilded")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("designs", nargs="*", help="default: the LLM- line")
    ap.add_argument("--glob", default="LLM-*.design", help="pattern under designs/")
    ap.add_argument("--race", default="Klingon")
    ap.add_argument("--install", default=os.path.join(
        REPO, "stardrives", "stardrive1", "game"))
    ap.add_argument("--pristine", default="/mnt/fire/StarDrive/game/Content")
    ap.add_argument("--md", action="store_true", help="markdown table for the docs")
    a = ap.parse_args()

    lg = _load("lg", os.path.join(HERE, "line-groups.py"), ["line-groups"])
    L = lg.Ladder(a.install, a.race)
    costs = module_costs([os.path.join(a.install, "Mods", "Star Trek", "ShipModules"),
                          os.path.join(a.pristine, "ShipModules")])

    files = list(a.designs) or sorted(
        glob.glob(os.path.join(REPO, "designs", a.glob)))
    if not files:
        ap.error("no designs")

    rows = L.rows(a.glob) if not a.designs else [L.row(p) for p in files]
    groups = L.marginals(L.groups(rows))
    # design name -> its group's marginal bill (research the rung adds)
    group_of = {}
    for g in groups:
        label = lg.LABELS.get(round(g["key"]), "G? %d" % round(g["key"]))
        for r in g["rows"]:
            group_of[r["name"]] = (label, g["mod"] + g["hull"])

    out = []
    for r in rows:
        head, uids = L.bill.read_design(r["path"])
        if head.get("FixedCost"):
            build = float(head["FixedCost"])
        else:
            build = sum(costs.get(uid, 0.0) for uid, _ in L.placements(r["path"], uids))
        label, research = group_of[r["name"]]
        out.append((label, r["name"], r["code"], research, build,
                    posture(build, research)))

    out.sort(key=lambda t: (t[3], t[0], t[1]))

    if a.md:
        print("| group | ship | research | build | build/research | posture |")
        print("|:--|:--|--:|--:|--:|:--|")
    else:
        print(f"{'group':<14}{'ship':<32}{'research':>9}{'build':>8}"
              f"{'b/r':>7}  posture")
    total_b = total_r = 0.0
    for label, name, code, research, build, post in out:
        total_b += build
        total_r += research
        ratio = f"{build / research:.2f}" if research else "-"
        if a.md:
            print(f"| {label} | {name} | {research:,.0f} | {build:,.0f} "
                  f"| {ratio} | **{post}** |")
        else:
            print(f"{label:<14}{name[:31]:<32}{research:>9,.0f}{build:>8,.0f}"
                  f"{ratio:>7}  {post}")
    if a.md:
        print(f"| **total** | {len(out)} ships | {total_r:,.0f} | {total_b:,.0f} "
              f"| {total_b / total_r:.2f} | |")
    else:
        print(f"{'total':<14}{len(out):<32}{total_r:>9,.0f}{total_b:>8,.0f}"
              f"{total_b / total_r:>7.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
