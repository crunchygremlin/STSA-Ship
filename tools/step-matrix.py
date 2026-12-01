#!/usr/bin/env python3
"""Turn one tech-walk step into a matrix of ships and an arena spec.

Per step the attacker is Klingon. The matrix is the cross product of
  hull      - the Klingon hulls this step unlocks, else the best one available
  signature - this step's strongest new weapon (plus the runner-up, one per family)
  stance    - `Artillery` and `ShortRange`
and the defender is the step's race in the rotation, built the same way from its
own new module. Designs are packed with `stsa-pack.py`, written into every
install's mod tree so all four can fly them, and the pairs land in
`specs/matrix/step-NNN.txt`.

A weapon that does not fit the hull is skipped by the packer and leaves an unarmed
ship, so every design is checked for "the primary weapon actually landed" and the
generator walks down the available guns until one does.

    python3 tools/step-matrix.py --walk specs/tech-walk.json --steps 1-9
    python3 tools/step-matrix.py --walk specs/tech-walk.json --steps 9 --dry-run
"""
import argparse
import glob
import importlib.util
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PACK = os.path.join(HERE, 'stsa-pack.py')
VANILLA = '/mnt/fire/StarDrive'
MOD = 'Star Trek'

COMBAT = ('Turret', 'MainGun', 'MissileLauncher', 'Bomb')
SHIP_ROLES = ('corvette', 'frigate', 'cruiser', 'battleship', 'capital', 'fighter')
STANCES = ('Artillery', 'ShortRange')
PREFIX = {'Klingon': ('kling',), 'Cardassia': ('car_',), 'Romulan': ('romulan',),
          'StarFleet': ('fed_',), 'vulcan': ('vul_',), 'dominion': ('dom_',),
          'FreeBorg': ('borg',), 'Cordrazine': ('cord',), 'Draylok': ('dray',)}


def load_pack():
    spec = importlib.util.spec_from_file_location('stsa_pack', PACK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def races(install):
    """{race name: ShipType} from the mod's race files, Klingon excluded."""
    out = {}
    for f in glob.glob(os.path.join(install, 'game', 'Mods', MOD, 'Races', '*.xml')):
        name = os.path.splitext(os.path.basename(f))[0]
        data = open(f, encoding='utf-8-sig', errors='replace').read()
        ship = (data.split('<ShipType>')[1].split('</ShipType>')[0].strip()
                if '<ShipType>' in data else name)
        if name != 'Klingon':
            out[name] = ship
    return out


def new_weapons(step, race, limit=2):
    """The step's strongest new weapon modules, preferring the race's own line."""
    rows = [m for m in step['modules'] if m['type'] in COMBAT and m['dps'] > 0]
    own = PREFIX.get(race, ())
    if own:
        mine = [m for m in rows if any(p in m['uid'].lower() for p in own)]
        rows = mine or rows
    rows.sort(key=lambda m: (m['dps'], m['cells']), reverse=True)
    picked, fams = [], set()
    for m in rows:
        if m['family'] in fams:
            continue
        picked.append(m)
        fams.add(m['family'])
        if len(picked) == limit:
            break
    return picked or rows[:limit]


def weapon_candidates(plan, step, race):
    """New guns first, then every gun already available, strongest first."""
    mods, _ = unlocked(plan, step['step'])
    fresh = {m['uid'] for m in new_weapons(step, race, limit=4)}
    rows = [m for m in mods.values() if m['type'] in COMBAT and m['dps'] > 0]
    own = PREFIX.get(race, ())
    if own:
        mine = [m for m in rows if any(p in m['uid'].lower() for p in own)]
        rows = mine + [m for m in rows if m not in mine]
    rows.sort(key=lambda m: (m['uid'] not in fresh, -m['dps'], m['cells']))
    return rows


def unlocked(plan, step_no):
    """Everything available at a step: cumulative modules and hulls."""
    mods, hulls = {}, {}
    for s in plan['steps']:
        if s['step'] > step_no:
            break
        for m in s['modules']:
            mods.setdefault(m['uid'], m)
        for h in s['hulls']:
            hulls.setdefault(h['name'], h)
    return mods, hulls


def best_of(mods, kind, key=None):
    rows = [m for m in mods.values() if m['type'] == kind]
    if not rows:
        return None
    return (max(rows, key=key) if key else max(rows, key=lambda m: m['reach']))['uid']


def command(mods):
    return next((uid for uid in ('CIC', 'Bridge', 'Cockpit') if uid in mods), None)


def targets(plan, step, style, max_hulls=2):
    """Hulls to build on: the ones this step unlocks, else the biggest available."""
    _, hulls = unlocked(plan, step['step'])
    armed = [h for h in hulls.values()
             if str(h.get('style', '')).lower() == style.lower()
             and h.get('role') in SHIP_ROLES]
    fresh = [h for h in step['hulls']
             if str(h.get('style', '')).lower() == style.lower()
             and h.get('role') in SHIP_ROLES]
    if fresh:
        return sorted(fresh, key=lambda h: h.get('cells', 0), reverse=True)[:max_hulls]
    return [max(armed, key=lambda h: h.get('cells', 0))] if armed else []


def make_spec(plan, step, hull, weapon, stance, style, folder, prefix, engines=None):
    """A full loadout: gun, a real engine, a reactor with a store, plating to the brim.

    The stock D12 B'rel carries ~101,600 thrust and a 300-unit power store; a ship
    built with one 1x1 `Engine` and a `PowerSolar` instead does 60 speed and has no
    battery at all, so it never closes and never fires. Thrust and store are what
    make a design able to fight, so they are budgeted from the hull's cell count.
    """
    mods, _ = unlocked(plan, step['step'])
    cells = hull.get('cells') or 1
    modules = [[weapon['uid'], max(1, int(cells * 0.32 / max(weapon['cells'], 1)))]]

    eng = [m for m in mods.values() if m['type'] == 'Engine' and m.get('thrust', 0) > 0]
    if eng:
        best = max(eng, key=lambda m: m['thrust'])
        # The packer lights an engine with a 1x1 plant in a neighbouring hull cell, and
        # the E block has only a few of those, so a big engine count just leaves most
        # of them dark. Four is what a small hull can actually power without conduits.
        n = engines if engines is not None else max(1, min(4, round(2000 * cells / best['thrust'])))
        modules.append([best['uid'], n])
    plants = [m for m in mods.values() if m['type'] == 'PowerPlant']
    if plants:
        best = max(plants, key=lambda m: (m.get('power_store', 0), m.get('power_flow', 0)))
        modules.append([best['uid'], max(1, cells // 20)])
        modules.append(['PowerSolar', max(2, cells // 8)])
    for uid in (best_of(mods, 'Shield'), command(mods), 'Sensor1x2', 'WarpEngine_1x1'):
        if uid:
            modules.append([uid, 1])
    armour = best_of(mods, 'Armor', key=lambda m: (m['cells'] == 1, m['reach']))
    if armour:
        modules.append([armour, cells])      # packer fills what fits, skips the rest
    name = '%s %03d %s %s %s' % (prefix, step['step'], hull['name'].split('/')[-1],
                                 weapon['uid'][:14], stance[:3])
    return dict(name=name, hull=hull['name'], role=hull.get('role', 'frigate'),
                style=style, folder=folder, combatState=stance, modules=modules,
                out_dir=None, verbose=False)


def build(pack, sp, modules, hulls, candidates):
    """Pack until the primary weapon lands; returns the written spec or None.

    Engines are the other thing that can crowd a gun out of the grid, so a failed
    fit halves them before the next weapon is tried.
    """
    hull = hulls[sp['hull']]
    eng_i = next((i for i, row in enumerate(sp['modules'])
                  if modules.get(row[0], {}).get('type') == 'Engine'), None)
    nominal = sp['modules'][eng_i][1] if eng_i is not None else None
    tries = [nominal, max(1, (nominal or 1) // 2), 1] if nominal else [None]
    for cand in candidates:
        if cand['cells'] > hull['cells'] // 2:
            continue
        for n in tries:
            if eng_i is not None:
                sp['modules'][eng_i][1] = n
            sp['modules'][0] = [cand['uid'],
                                max(1, int(hull['cells'] * 0.32 / max(cand['cells'], 1)))]
            slots, _ = pack.pack(sp, modules, hull)
            if any(m['uid'] == cand['uid'] for _, _, m in slots):
                pack.write(sp, slots, hull)
                return sp
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--walk', required=True)
    ap.add_argument('--steps', default='1')
    ap.add_argument('--installs', default=os.path.join(PROJECT, 'stardrives'))
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    plan = json.load(open(args.walk))
    pack = load_pack()
    install = os.path.join(args.installs, 'stardrive1')
    vanilla = os.path.join(VANILLA, 'game', 'Content')
    mod_dir = os.path.join(install, 'game', 'Mods', MOD)
    weapons = pack.read_weapons(vanilla, mod_dir)
    modules = pack.read_modules(vanilla, mod_dir, weapons)
    hulls = pack.read_hulls(vanilla, mod_dir)
    rotation = sorted(races(install))
    os.makedirs(os.path.join(PROJECT, 'specs', 'matrix'), exist_ok=True)

    lo, _, hi = args.steps.partition('-')
    lo, hi = int(lo), int(hi or lo)
    built = 0
    for step in plan['steps']:
        if not lo <= step['step'] <= hi:
            continue
        defender = rotation[(step['step'] - 1) % len(rotation)]
        dstyle = races(install)[defender]
        crews = []       # (kind, race, style, folder, hull, weapon, stance, prefix)
        for h in targets(plan, step, 'Klingon'):
            for w in new_weapons(step, 'Klingon'):
                for stance in STANCES:
                    crews.append(('A', 'Klingon', 'Klingon', 'klingons', h, w, stance, 'KL'))
        for h in targets(plan, step, dstyle):
            for w in new_weapons(step, defender):
                crews.append(('D', defender, dstyle, defender.lower(), h, w, 'Artillery',
                              'DF %s' % defender[:6]))
        if not crews:
            print('step %d: nothing to build' % step['step'])
            continue
        made = {'A': [], 'D': []}
        for kind, race, style, folder, hull, weapon, stance, prefix in crews:
            if hull['name'] not in hulls:
                print('  skip %s: hull %s unknown to the packer' % (hull['name'], hull['name']))
                continue
            if args.dry_run:
                print('  step %d %s %s on %s x%d %s'
                      % (step['step'], kind, os.path.basename(folder), hull['name'],
                         max(1, int(hull.get('cells', 1) * 0.32 / max(weapon['cells'], 1))), stance))
                built += 1
                made[kind].append('%s %03d %s %s %s' % (prefix, step['step'],
                                  hull['name'].split('/')[-1], weapon['uid'][:14], stance[:3]))
                continue
            sp = make_spec(plan, step, hull, weapon, stance, style, folder, prefix)
            sp['out_dir'] = os.path.join(mod_dir, 'ShipDesigns', folder)
            sp = build(pack, sp, modules, hulls, weapon_candidates(plan, step, race))
            if sp is None:
                print('  skip %s on %s: no weapon fits' % (weapon['uid'], hull['name']))
                continue
            built += 1
            made[kind].append(sp['name'])
        if args.dry_run:
            continue
        lines = []
        for a in made['A']:
            for d in made['D']:
                lines += ['%s|%s|s%03d' % (a, d, step['step'])] * 2
        if lines:
            path = os.path.join(PROJECT, 'specs', 'matrix', 'step-%03d.txt' % step['step'])
            open(path, 'w').write('# step %d: budget %.0f, defender %s\n'
                                  % (step['step'], step['budget'], defender)
                                  + '\n'.join(lines) + '\n')
            print('step %d: %d attackers, %d defenders, %d flights -> %s'
                  % (step['step'], len(made['A']), len(made['D']), len(lines),
                     os.path.relpath(path, PROJECT)))

    if built and not args.dry_run:
        src = os.path.join(mod_dir, 'ShipDesigns')
        for n in (2, 3, 4):
            dst = os.path.join(args.installs, 'stardrive%d' % n, 'game', 'Mods', MOD, 'ShipDesigns')
            for folder in os.listdir(src):
                here = os.path.join(src, folder)
                if not os.path.isdir(here):
                    continue
                if folder != 'klingons' and folder not in [r.lower() for r in rotation]:
                    continue
                os.makedirs(os.path.join(dst, folder), exist_ok=True)
                for f in glob.glob(os.path.join(here, 'LLM *.design')) + \
                    glob.glob(os.path.join(here, 'KL *.design')) + \
                         glob.glob(os.path.join(here, 'DF *.design')):
                    shutil.copy2(f, os.path.join(dst, folder))
    print('%s %d designs' % ('would build' if args.dry_run else 'built', built))


if __name__ == '__main__':
    sys.exit(main())
