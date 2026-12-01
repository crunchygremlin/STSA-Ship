#!/usr/bin/env python3
"""Walk the STSA ship tree by unlocked modules, one rung at a time.

A step is a **budget**, not a node: the walk finds the next cheapest ship tech in
any category and takes every category to that research total, so what a step adds
is whatever has a reach cost at or below it.

The model is `tools/tech-line.py`'s, which is the game's: `<RootNode>0</RootNode>`
is not a root (`Technology.IsRootNode` is `RootNode != 0`), a module's
`<UnlockedMod><Type>` and a hull's `<UnlockedHull><ShipType>` name the people who
can unlock it, and `ActualCost` scales every cost by the galaxy's size switch.
Reading the root field by presence used to make 41 extra techs free at step 1 and
flatten the whole tree into one era.

    python3 tools/tech-walk.py                       # summary of every step
    python3 tools/tech-walk.py --race Klingon --steps 1-12
    python3 tools/tech-walk.py --json specs/tech-walk.json
"""
import argparse
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
LINE = os.path.join(HERE, 'tech-line.py')


def load_line():
    spec = importlib.util.spec_from_file_location('tech_line', LINE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def walk(repo, mod, race_name):
    tl = load_line()
    L = tl.Line(repo, mod, race_name)
    modules, weapons, hulls = L.modules, L.weapons, L.hulls

    ship_techs = {u for u, t in L.techs.items()
                  if t['state'] in ('tree', 'free') and L.reach.get(u) is not None
                  and (t['mods'] or t['hulls'])}

    # One step per distinct reach value: several categories usually cross the same
    # line together, and the walk is a budget, not a node.
    budgets = sorted({L.reach[u] for u in ship_techs})
    steps, seen_mod, seen_hull = [], set(), set()
    for n, budget in enumerate(budgets, 1):
        entering = sorted(u for u in ship_techs if L.reach[u] <= budget)
        new_techs = [u for u in entering if L.reach[u] == budget]
        step = dict(step=n, budget=budget, actual=L.actual(budget),
                    categories=sorted({L.techs[u]['folder'] for u in new_techs}),
                    techs=[dict(uid=u, name=L.techs[u]['name'], cost=L.techs[u]['cost'],
                                folder=L.techs[u]['folder'], state=L.techs[u]['state'])
                           for u in new_techs],
                    modules=[], hulls=[])
        for u in entering:
            t = L.techs[u]
            for m, ty in t['mods']:
                if m not in modules or m in seen_mod:
                    continue
                seen_mod.add(m)
                row = modules[m]
                w = weapons.get(row['weapon']) if row['weapon'] else None
                step['modules'].append(dict(
                    uid=m, type=row['type'], cells=row['xsize'] * row['ysize'],
                    xsize=row['xsize'], ysize=row['ysize'],
                    weapon=row['weapon'], tech=u, reach=L.reach[u],
                    gate=ty, fits=L.fits_role(m, L.race.ship_type) or ty,
                    dps=(w.get('dps', 0.0) if w else 0.0),
                    range=(w.get('range', 0.0) if w else 0.0),
                    family=(w.get('family', '') if w else ''),
                    thrust=row['thrust'], power_flow=row['power_flow'],
                    power_store=row['power_store'], power_draw=row['power_draw'],
                    shield_power=row['shield_power']))
            for name, st in t['hulls']:
                if name not in hulls or name in seen_hull:
                    continue
                seen_hull.add(name)
                hh = hulls[name]
                step['hulls'].append(dict(
                    name=name, style=hh.get('style', st),
                    role=hh.get('role', ''), cells=hh.get('cells', 0),
                    tech=u, reach=L.reach[u], ship_type=st))
        steps.append(step)

    # The guns this race can actually mount, newest rung first, so a step can be
    # built without re-deriving eligibility by hand.
    for s in steps:
        rank = []
        for m in s['modules']:
            if m['dps'] <= 0 or m['type'] not in tl.COMBAT:
                continue
            if m['gate'] and m['gate'].lower() not in ('all', L.ship_type.lower()):
                continue
            rank.append(m)
        s['best'] = sorted(rank, key=lambda m: -m['dps'] / max(m['cells'], 1))[:3]

    return dict(race=race_name, model='root-int/race-gated/actual-cost',
                settings=L.settings, budget_max=budgets[-1] if budgets else 0,
                hulls=len(L.hull_cost), modules=len(L.module_cost),
                switches=L.switches(), steps=steps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=None,
                    help='view with pristine game/Content and the install game/Mods; '
                         'built from --install when omitted')
    ap.add_argument('--install', default=None)
    ap.add_argument('--mod', default='Star Trek')
    ap.add_argument('--race', default='Klingon')
    ap.add_argument('--json')
    ap.add_argument('--steps', default='1-20')
    args = ap.parse_args()

    repo = args.repo or load_line().default_view(args.install)
    plan = walk(repo, args.mod, args.race)
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(plan, f, indent=1)
        print('wrote %s: %d steps, %d hulls, %d modules'
              % (args.json, len(plan['steps']), plan['hulls'], plan['modules']))

    lo, _, hi = args.steps.partition('-')
    lo, hi = int(lo), int(hi or lo)
    for s in plan['steps']:
        if not lo <= s['step'] <= hi:
            continue
        mine = [h['name'] for h in s['hulls'] if h.get('ship_type', '').lower() in
                ('', 'all', plan['race'].lower()) or h.get('style', '').lower() == plan['race'].lower()]
        print('%3d  reach %6.0f (%6d pts)  +%2d tech  +%2d mod  +%2d hull   %s'
              % (s['step'], s['budget'], s['actual'], len(s['techs']), len(s['modules']),
                 len(s['hulls']), ', '.join(h['name'] for h in s['hulls'][:3])))
        if mine:
            print('        %s hulls: %s' % (plan['race'], ', '.join(n.split('/')[-1] for n in mine)))
        if s['best']:
            print('        guns: %s' % ', '.join(
                '%s %dx%d %.0f dps %d rng' % (m['uid'][:22], m['xsize'], m['ysize'],
                                              m['dps'], m['range']) for m in s['best']))


if __name__ == '__main__':
    sys.exit(main())
