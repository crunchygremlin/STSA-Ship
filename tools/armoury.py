#!/usr/bin/env python3
"""Price a race's weapons: dps, dps per cell, arc, reach, draw, ordnance.

The lab keeps re-deriving this by hand.  The numbers that decide a layout are not
in the module XML - the module points at a `WeaponType`, and the weapon file holds
`DamageAmount`, `SalvoCount`, `FireDelay` and `FireArc`.  dps is
DamageAmount x SalvoCount / FireDelay, which is the same figure the arena shows.

    python3 tools/armoury.py                      # every weapon module
    python3 tools/armoury.py --grep Kling         # Klingon guns only
    python3 tools/armoury.py --grep Kling --max-arc 360 --sort dpc
    python3 tools/armoury.py --grep Torpedo --rng 8000
"""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
INSTALL = os.path.join(REPO, "stardrives", "stardrive1", "game")
MODS = os.path.join(INSTALL, "Mods", "Star Trek")
PRISTINE = "/mnt/fire/StarDrive/game/Content"


def tag(text, name, default=None):
    m = re.search(r"<%s>([^<]*)</%s>" % (name, name), text)
    return m.group(1).strip() if m else default


def weapons():
    out = {}
    for base in (os.path.join(MODS, "Weapons"), os.path.join(PRISTINE, "Weapons")):
        for dp, _, fns in os.walk(base):
            for fn in fns:
                if not fn.endswith(".xml"):
                    continue
                t = open(os.path.join(dp, fn), encoding="utf-8-sig",
                         errors="replace").read()
                uid = tag(t, "UID")
                if not uid or uid in out:
                    continue
                dmg = float(tag(t, "DamageAmount", 0) or 0)
                salvo = float(tag(t, "SalvoCount", 1) or 1)
                delay = float(tag(t, "FireDelay", 1) or 1) or 1
                out[uid] = dict(
                    dps=dmg * salvo / delay, dmg=dmg, salvo=int(salvo),
                    delay=delay, rng=float(tag(t, "Range", 0) or 0),
                    arc=int(float(tag(t, "FireArc", 0) or 0)),
                    speed=tag(t, "ProjectileSpeed", "-"),
                    ordr=float(tag(t, "OrdinanceRequiredToFire", 0) or 0),
                    beam=tag(t, "Tag_Beam", "false"),
                    guided=tag(t, "Tag_Guided", "false"),
                    torp=tag(t, "Tag_Torpedo", "false"),
                    tagtype=tag(t, "WeaponType", ""))
    return out


def modules():
    rows = []
    seen = set()
    for base in (os.path.join(MODS, "ShipModules"), os.path.join(PRISTINE, "ShipModules")):
        for dp, _, fns in os.walk(base):
            for fn in fns:
                if not fn.endswith(".xml"):
                    continue
                t = open(os.path.join(dp, fn), encoding="utf-8-sig",
                         errors="replace").read()
                uid = tag(t, "UID")
                wt = tag(t, "WeaponType")
                if not uid or not wt or uid in seen:
                    continue
                seen.add(uid)
                xs, ys = int(tag(t, "XSize", 0) or 0), int(tag(t, "YSize", 0) or 0)
                if not xs or not ys:
                    continue
                rows.append(dict(uid=uid, wt=wt, xs=xs, ys=ys,
                                 rest=tag(t, "Restrictions", ""),
                                 fof=int(float(tag(t, "FieldOfFire", 0) or 0)),
                                 draw=int(float(tag(t, "PowerDraw", 0) or 0)),
                                 ordc=int(float(tag(t, "OrdinanceCapacity", 0) or 0)),
                                 mass=int(float(tag(t, "Mass", 0) or 0)),
                                 cost=int(float(tag(t, "Cost", 0) or 0)),
                                 name=tag(t, "Name", "")))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grep", default="", help="substring on module UID or name")
    ap.add_argument("--max-arc", type=int)
    ap.add_argument("--min-arc", type=int)
    ap.add_argument("--rng", type=float, help="minimum range")
    ap.add_argument("--sort", default="dps", choices=["dps", "dpc", "arc", "rng"])
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--rest", help="only this restriction tag")
    a = ap.parse_args()

    w = weapons()
    out = []
    for m in modules():
        wd = w.get(m["wt"])
        if not wd:
            continue
        hay = (m["uid"] + " " + m["name"]).lower()
        if a.grep and a.grep.lower() not in hay:
            continue
        if a.max_arc is not None and m["fof"] > a.max_arc:
            continue
        if a.min_arc is not None and m["fof"] < a.min_arc:
            continue
        if a.rng is not None and wd["rng"] < a.rng:
            continue
        if a.rest and m["rest"] != a.rest:
            continue
        cells = m["xs"] * m["ys"]
        out.append((m, wd, cells))
    key = {"dps": lambda r: -r[1]["dps"], "dpc": lambda r: -r[1]["dps"] / r[2],
           "arc": lambda r: -r[0]["fof"], "rng": lambda r: -r[1]["rng"]}[a.sort]
    out.sort(key=key)
    print(f"{'UID':32}{'sz':>5}{'r':>2}{'arc':>5}{'dps':>9}{'dps/cell':>9}"
          f"{'rng':>7}{'draw':>5}{'ord':>6}{'ordf':>6} kind")
    for m, wd, cells in out[:a.top]:
        kind = ("beam" if wd["beam"] == "true" else
                "torp" if wd["torp"] == "true" else
                "guided" if wd["guided"] == "true" else "proj")
        print(f"{m['uid']:32}{m['xs']}x{m['ys']:<3}{m['rest']:>2}{m['fof']:>5}"
              f"{wd['dps']:>9.0f}{wd['dps'] / cells:>9.0f}{wd['rng']:>7.0f}"
              f"{m['draw']:>5}{m['ordc']:>6}{wd['ordr']:>6.0f} {kind}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
