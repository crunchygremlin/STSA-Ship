#!/usr/bin/env python3
"""Cluster the Klingon tech tree by weapon school, then fight the schools.

The Klingon tree branches into delivery types, not into one gun ladder: beams,
cannons, torpedoes, missiles and plasma all sit on their own tech folders. This
tool groups the Klingon-reachable weapon techs by the family its weapon belongs
to (`era-scan.family`), sorts every buildable Klingon design into the school that
does most of its damage, and pairs the schools against each other **on the same
hull** so the fight compares weapons and not ship sizes.

    python3 tools/klingon-clusters.py --out specs/klingon-clusters.json
    bash tools/arena-parallel.sh specs/arena-clusters.txt 18 90 4
    python3 tools/klingon-clusters.py --results stardrives/stardrive1/combat-data/<arena>.json

`--results` folds an arena index back into the JSON and prints the scoreboard;
the page generator reads only the JSON.
"""

import argparse
import collections
import csv
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
ERA_SCAN = os.path.join(os.path.dirname(PROJECT), 'era-explorer', 'era-scan.py')
VANILLA = '/mnt/fire/StarDrive'

# school key, display name, era-scan weapon family, one plain sentence for the page
SCHOOLS = [
    ('beams', 'Beams', 'beam',
     'Ships that hold a target in a steady stream of energy.'),
    ('cannons', 'Cannons', 'energy',
     'Ships that fire bursts of energy from a barrel.'),
    ('torpedoes', 'Torpedoes', 'torpedo',
     'Ships that launch a warhead that flies to the target and explodes.'),
    ('missiles', 'Missiles', 'missile',
     'Ships that launch many small guided warheads at long range.'),
    ('plasma', 'Plasma', 'plasma',
     'Ships that throw a short-range ball of plasma.'),
]
COMBAT_ROLES = ('corvette', 'frigate', 'cruiser', 'battleship', 'capital', 'fighter')
REPS = 2          # each direction, so four flights per matchup


def load_era():
    spec = importlib.util.spec_from_file_location('era_scan', ERA_SCAN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def analyse(repo, mod_name):
    era = load_era()
    C, race, techs, weapons, modules, hulls = era.load(repo, mod_name, 'Klingon', [])
    tech_weapons = {u: sorted({modules[m]['weapon'] for m in t['modules']
                               if m in modules and modules[m]['weapon']})
                    for u, t in techs.items()}
    era.classify(techs, race)
    reach, parents = era.reach_costs(techs, tech_weapons)
    for w in weapons.values():
        w['family'] = era.family(w)

    # School summary: which tech folders carry it, and the cheapest way in.
    school_family = {key: fam for key, _, fam, _ in SCHOOLS}
    school_tech = collections.defaultdict(lambda: dict(folders=collections.Counter(),
                                                       first=None, first_own=None,
                                                       own=None, entries=0))
    for u, t in techs.items():
        if t['state'] not in ('tree', 'free') or reach.get(u) is None:
            continue
        for uid in tech_weapons[u]:
            w = weapons.get(uid)
            if w is None:
                continue
            for key, fam in school_family.items():
                if w['family'] != fam:
                    continue
                s = school_tech[key]
                s['folders'][t['folder']] += 1
                s['entries'] += 1
                if s['first'] is None or reach[u] < s['first']:
                    s['first'] = reach[u]
                if 'kling' in uid.lower() and (s['first_own'] is None or reach[u] < s['first_own']):
                    s['first_own'] = reach[u]
                    s['own'] = uid

    designs = era.design_layer(techs, weapons, modules, hulls, reach, parents,
                               era.load_designs(C, repo, 'klingons'), race)

    ships = []
    for d in designs:
        fam = {k: round(v) for k, v in d['families'].items() if v > 0}
        total = sum(fam.values())
        if not d['buildable'] or d['foreign'] or total <= 0:
            continue
        top = max(fam, key=fam.get)
        school = next((k for k, f in school_family.items() if f == top), None)
        if school is None:
            continue
        ships.append(dict(
            name=d['name'], hull=d['hull'].split('/')[-1], role=d['role'],
            school=school, dps=round(total), families=fam,
            share=round(fam[top] / total, 2), cells_used=round(d['cells_used']),
            hull_cells=round(d['hull_cells']), research=round(d['bill']),
            deepest=round(d['last']), combat=d['role'] in COMBAT_ROLES,
            ours=d['name'].startswith(('LLM ', 'KL ')),
        ))

    # Same-hull matchups: the mod already ships two schools on one hull, so the
    # fight compares the guns and nothing else.
    by_hull = collections.defaultdict(lambda: collections.defaultdict(list))
    for s in ships:
        if s['combat']:
            by_hull[s['hull']][s['school']].append(s)
    matchups = []
    for hull in sorted(by_hull):
        pick = {}
        for school, rows in by_hull[hull].items():
            pick[school] = max(rows, key=lambda r: (r['dps'], -r['research']))
        if len(pick) < 2:
            continue
        for a, b in _pairs(sorted(pick)):
            matchups.append(dict(hull=hull, a=pick[a], b=pick[b]))

    clusters = []
    for key, name, fam, plain in SCHOOLS:
        rows = [s for s in ships if s['school'] == key]
        combat = [s for s in rows if s['combat']]
        best = max(combat or rows, key=lambda r: r['dps'] * max(r['hull_cells'], 1)) if rows else None
        st = school_tech[key]
        clusters.append(dict(
            key=key, name=name, plain=plain,
            folders=[f for f, _ in st['folders'].most_common(3)],
            first=round(st['first']) if st['first'] is not None else None,
            first_own=round(st['first_own']) if st['first_own'] is not None else None,
            own_weapon=st['own'],
            tech_entries=st['entries'], ships=len(rows), combat=len(combat),
            roles=sorted({r['role'] for r in combat}),
            best=(dict(name=best['name'], hull=best['hull'], role=best['role'],
                       dps=best['dps'], research=best['research']) if best else None),
        ))

    return dict(race=race.name, hulls=len(hulls), designs=len(designs),
                clusters=clusters, ships=ships, matchups=matchups)


def _pairs(keys):
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            yield a, b


def read_arena(paths):
    """Pair rows and per-hit rows from arena index files, which name their own csvs."""
    fights, hits = [], []
    for path in paths:
        index = json.load(open(path))
        fights += index['pairs']
        for pair in index['pairs']:
            rel = pair.get('hits')
            if not rel:
                continue
            with open(os.path.join(os.path.dirname(path), rel)) as f:
                for row in csv.DictReader(f):
                    hits.append((row['attacker'], row['weapon'],
                                 float(row['absorbed'] or 0)))
    return fights, hits


def spec_lines(plan):
    """Arena spec: both directions, so the spawn side cannot decide the winner."""
    lines = ['# klingon schools, same hull, both directions, %d reps' % REPS]
    for m in plan['matchups']:
        tag = '%s-%s' % (m['a']['school'], m['b']['school'])
        for _ in range(REPS):
            lines.append('%s|%s|%s-a' % (m['a']['name'], m['b']['name'], tag))
            lines.append('%s|%s|%s-b' % (m['b']['name'], m['a']['name'], tag))
    return lines


def scoreboard(plan, fights, hit_rows=()):
    """Fold arena index pair rows into per-school and per-matchup records.

    The arena only names a winner when one side did 10x the damage or a ship died,
    so a 90-second standoff usually comes back `none`. Here a fight is scored on
    kills first, then on damage dealt: 20% more damage is a win, anything closer is
    a draw. That keeps the under-armed races from being counted as losers by default.
    """
    for m in plan['matchups']:
        m['flights'] = []
        m['record'] = dict(a_kills=0, b_kills=0, a_damage=0, b_damage=0,
                           flights=0, verdict='draw')

    index = {}
    for m in plan['matchups']:
        index[(m['a']['name'], m['b']['name'])] = m
        index[(m['b']['name'], m['a']['name'])] = m

    for f in fights:
        a, b = f['attackerDesign'], f['defenderDesign']
        m = index.get((a, b))
        if m is None:
            continue
        attack_side = 'a' if a == m['a']['name'] else 'b'
        other = 'b' if attack_side == 'a' else 'a'
        winner = f.get('winner', '')
        rec = m['record']
        rec['flights'] += 1
        dealt, taken = f.get('dealt', 0), f.get('taken', 0)
        if attack_side == 'a':
            rec['a_damage'] += round(dealt)
            rec['b_damage'] += round(taken)
        else:
            rec['a_damage'] += round(taken)
            rec['b_damage'] += round(dealt)
        if winner.startswith('A:'):
            rec['%s_kills' % attack_side] += 1
        elif winner.startswith('B:'):
            rec['%s_kills' % other] += 1
        m['flights'].append(dict(attacker=a, defender=b, winner=winner,
                                 reason=f.get('endReason', ''),
                                 dealt=round(f.get('dealt', 0)),
                                 taken=round(f.get('taken', 0)),
                                 seconds=round(f.get('duration', 0), 1)))

    for m in plan['matchups']:
        r = m['record']
        if r['a_kills'] != r['b_kills']:
            r['verdict'] = 'a' if r['a_kills'] > r['b_kills'] else 'b'
        elif r['a_damage'] >= 1.2 * max(r['b_damage'], 1):
            r['verdict'] = 'a'
        elif r['b_damage'] >= 1.2 * max(r['a_damage'], 1):
            r['verdict'] = 'b'
        else:
            r['verdict'] = 'draw'
        r['a_damage'] = round(r['a_damage'])
        r['b_damage'] = round(r['b_damage'])

    for c in plan['clusters']:
        c['wins'] = c['losses'] = c['draws'] = 0
        c['kills'] = c['deaths'] = 0
        c['damage_for'] = c['damage_against'] = 0
        c['played'] = 0
    by_key = {c['key']: c for c in plan['clusters']}
    for m in plan['matchups']:
        r = m['record']
        for side, other in (('a', 'b'), ('b', 'a')):
            c, o = by_key[m[side]['school']], by_key[m[other]['school']]
            c['damage_for'] += r['%s_damage' % side]
            c['damage_against'] += r['%s_damage' % other]
            c['kills'] += r['%s_kills' % side]
            c['deaths'] += r['%s_kills' % other]
            c['played'] += r['flights']
            if r['verdict'] == side:
                c['wins'] += 1
                o['losses'] += 1
            elif r['verdict'] == 'draw':
                c['draws'] += 1

    # Which gun actually did the work, per school: the hits csv names the firing ship.
    school_of = {s['name']: s['school'] for s in plan['ships']}
    spent = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0]))
    for attacker, weapon, absorbed in hit_rows:
        name = attacker.split(':', 1)[-1].strip()
        school = school_of.get(name)
        if school is None or not weapon or weapon == '<none>':
            continue
        row = spent[school][weapon]
        row[0] += absorbed
        row[1] += 1
    for c in plan['clusters']:
        weapons = sorted((dict(weapon=w, damage=round(v[0]), hits=v[1])
                          for w, v in spent.get(c['key'], {}).items()),
                         key=lambda r: -r['damage'])[:3]
        c['weapons'] = weapons
        c['top_weapon'] = weapons[0] if weapons else None

    plan['fought'] = sum(m['record']['flights'] for m in plan['matchups'])
    plan['champion'] = max(plan['clusters'],
                           key=lambda c: (c['wins'] - c['losses'], c['damage_for']))['key']
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.path.join(PROJECT, 'stardrives', 'stardrive1'))
    ap.add_argument('--mod', default='Star Trek')
    ap.add_argument('--out', default=os.path.join(PROJECT, 'specs', 'klingon-clusters.json'))
    ap.add_argument('--spec', default=os.path.join(PROJECT, 'specs', 'arena-clusters.txt'))
    ap.add_argument('--results', nargs='+')
    args = ap.parse_args()

    if args.results:
        plan = json.load(open(args.out))
        fights, hits = read_arena(args.results)
        plan = scoreboard(plan, fights, hits)
        plan['sources'] = [os.path.relpath(p, PROJECT) for p in args.results]
        json.dump(plan, open(args.out, 'w'), indent=1)
        print('%d fights merged into %s' % (len(fights), args.out))
        for c in plan['clusters']:
            print('  %-10s %dW %dL %dD  kills %d/%d  damage %s  %s'
                  % (c['name'], c['wins'], c['losses'], c['draws'], c['kills'],
                     c['deaths'], '{:,}'.format(c['damage_for']),
                     (c['best'] or {}).get('name', '-')))
        for m in plan['matchups']:
            r = m['record']
            print('  %-14s %-32s vs %-32s  %s  kills %d-%d  damage %s-%s'
                  % (m['hull'], m['a']['name'][:32], m['b']['name'][:32], r['verdict'],
                     r['a_kills'], r['b_kills'],
                     '{:,}'.format(r['a_damage']), '{:,}'.format(r['b_damage'])))
        print('champion:', plan['champion'])
        return 0

    plan = analyse(args.repo, args.mod)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    # Re-analysing drops nothing: the last run's arena files are re-scored onto the
    # fresh matchups, so the JSON is always analysis plus every fight so far.
    if os.path.exists(args.out):
        old = json.load(open(args.out))
        if old.get('sources'):
            paths = [os.path.join(PROJECT, p) for p in old['sources']]
            if all(os.path.exists(p) for p in paths):
                fights, hits = read_arena(paths)
                plan = scoreboard(plan, fights, hits)
                plan['sources'] = old['sources']
    json.dump(plan, open(args.out, 'w'), indent=1)
    lines = spec_lines(plan)
    open(args.spec, 'w').write('\n'.join(lines) + '\n')

    for c in plan['clusters']:
        first = '%d' % c['first'] if c['first'] is not None else 'none'
        print('%-10s %2d ships (%2d combat)  first research %-6s  %s'
              % (c['name'], c['ships'], c['combat'], first, ', '.join(c['folders'])))
    for m in plan['matchups']:
        print('  %-12s %s vs %s' % (m['hull'], m['a']['name'], m['b']['name']))
    print('wrote %s and %s (%d flights)' % (args.out, args.spec, len(lines) - 1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
