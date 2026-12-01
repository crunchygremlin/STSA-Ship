#!/usr/bin/env python3
"""Price .design files with tech-line's model: what rung does this ship need?

`tech-line.py` answers what a hull or a module costs; nothing priced a *design*,
which is the number that matters - a design's rung is the deepest tech in its hull
closure plus every module it mounts, each node paid once.  This does that across a
directory, so a new design can be checked against the rung it was built for and an
opponent can be picked at the same bill instead of by guesswork.

    python3 tools/design-bill.py designs/*.design
    python3 tools/design-bill.py --tree 'stardrives/stardrive1/game/Mods/Star Trek/ShipDesigns' --near 11280
"""

import argparse
import glob
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def load_techline():
    spec = importlib.util.spec_from_file_location(
        "techline", os.path.join(HERE, "tech-line.py"))
    mod = importlib.util.module_from_spec(spec)
    saved = sys.argv
    sys.argv = ["tech-line"]
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.argv = saved
    return mod


def read_design(path):
    head, uids = {}, []
    for line in open(path, encoding="utf-8-sig"):
        s = line.strip()
        if not s:
            continue
        if s.lower().startswith("moduleuids="):
            uids = [u for u in s.split("=", 1)[1].split(";") if u]
        elif "=" in s and not re.match(r"^\d+\s*,", s):
            k, v = s.split("=", 1)
            head[k.strip()] = v.strip()
    return head, uids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("designs", nargs="*")
    ap.add_argument("--tree", help="price every .design under this directory")
    ap.add_argument("--race", default="Klingon")
    ap.add_argument("--mod", default="Star Trek")
    ap.add_argument("--install", default=os.path.join(
        REPO, "stardrives", "stardrive1", "game"))
    ap.add_argument("--near", type=float, help="only designs within this rung")
    ap.add_argument("--sort", default="rung", choices=["rung", "name", "cells"])
    ap.add_argument("--cost", nargs="+", metavar="UID",
                    help="print the rung of each hull or module UID")
    a = ap.parse_args()

    tl = load_techline()
    view = tl.default_view(a.install)
    L = tl.Line(view, a.mod, a.race)
    if a.cost:
        for u in a.cost:
            if u in L.hull_cost:
                c, t, kind = L.hull_cost[u], L.hull_tech.get(u), "hull"
            else:
                c, t, kind = L.module_cost.get(u), L.module_tech.get(u), "module"
            print(f"{u:34}{kind:>7}"
                  + ("   unknown" if c is None else f"{c:>8.0f}  {t}"))
        return 0
    files = list(a.designs)
    if a.tree:
        files += glob.glob(os.path.join(a.tree, "**", "*.design"), recursive=True)
    if not files:
        ap.error("give designs or --tree")

    rows = []
    for path in files:
        head, uids = read_design(path)
        hull = head.get("Hull", "")
        hull_cost = L.hull_cost.get(hull)
        dead = []
        worst, worst_uid = 0.0, "-"
        for u in uids:
            c = L.module_cost.get(u)
            if c is None:
                dead.append(u)
                continue
            if c > worst:
                worst, worst_uid = c, u
        rung = max(hull_cost or 0, worst)
        rows.append(dict(name=head.get("Name", os.path.basename(path)[:-7]),
                         path=path, hull=hull, rung=rung, hull_cost=hull_cost,
                         top=worst_uid, dead=dead,
                         modules=len(uids), placements=head.get("Modules", "?"),
                         role=head.get("Role", "")))
    if a.near is not None:
        rows = [r for r in rows if abs(r["rung"] - a.near) <= a.near * 0.45]
    if a.sort == "rung":
        rows.sort(key=lambda r: r["rung"])
    elif a.sort == "cells":
        rows.sort(key=lambda r: -int(r["placements"] or 0))
    else:
        rows.sort(key=lambda r: r["name"].lower())

    print(f"{'design':34}{'rung':>7}{'hull':>7}{'mods':>6}  deepest module")
    for r in rows:
        dead = f"  DEAD: {','.join(r['dead'])}" if r["dead"] else ""
        print(f"{r['name'][:33]:34}{r['rung']:>7.0f}"
              f"{(r['hull_cost'] or 0):>7.0f}{r['modules']:>6}  {r['top']}{dead}")
        if dead and not r["rung"]:
            print(f"    hull {r['hull']}")
    print(f"\n{len(rows)} designs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
