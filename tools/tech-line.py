#!/usr/bin/env python3
"""Walk the STSA ship tree the way the game actually prices and gates it.

The era-scan model answers "what does a design cost", and it reads two fields
loosely enough to flatten the tree: `<RootNode>0</RootNode>` is treated as a root
(the game's `Technology.IsRootNode` is `RootNode != 0`), and `<UnlockedMod><Type>`
- the per-race gate on a module - is dropped. Either one makes techs look free or
look available to everyone, which is why the whole tree used to read as one era.

This tool is the ladder: rungs by research reach, the best gun a race can actually
mount at each rung, and the cheap techs that buy a usable module before the next
hull is affordable.

    python3 tools/tech-line.py --switches            # what the research system is set to
    python3 tools/tech-line.py --race Klingon        # the rung ladder
    python3 tools/tech-line.py --race Klingon --fruit 900
    python3 tools/tech-line.py --race Klingon --json /tmp/line.json

`--repo` is a view directory shaped like `<repo>/game/{Content,Mods}`, with a
PRISTINE Content (never the install's, which STSA already patched).
"""
import argparse
import collections
import glob
import importlib.util
import json
import os
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
ERA_SCAN = os.path.join(os.path.dirname(PROJECT), 'era-explorer', 'era-scan.py')

COMBAT = ('Turret', 'MainGun', 'MissileLauncher', 'Bomb')
SHIP_ROLES = ('corvette', 'frigate', 'cruiser', 'battleship', 'capital', 'fighter')
# The yard's per-role fit switch: `ModuleSelectScrollList` hides a module whose flag
# for the hull's role is false. A .design can still place one by hand, but that is a
# bypass of the builder, not an option a player has.
ROLE_FLAGS = {'fighter': 'FighterModule', 'corvette': 'CorvetteModule',
              'gunboat': 'CorvetteModule', 'frigate': 'FrigateModule',
              'destroyer': 'DestroyerModule', 'cruiser': 'CruiserModule',
              'battleship': 'BattleshipModule', 'capital': 'CapitalModule',
              'freighter': 'FreighterModule', 'platform': 'PlatformModule',
              'station': 'StationModule', 'drone': 'DroneModule'}


def default_view(install=None, vanilla='/mnt/fire/StarDrive'):
    """A throwaway `<repo>/game/{Content,Mods}`: pristine Content, the install's Mods.

    The install's own Content is already patched by STSA, so reading it would count
    every mod file twice. This is the view the skill's commands assume.
    """
    install = install or os.path.join(PROJECT, 'stardrives', 'stardrive1')
    view = os.path.join(tempfile.gettempdir(), 'stsa-view')
    os.makedirs(os.path.join(view, 'game'), exist_ok=True)
    for name, target in (('Content', os.path.join(vanilla, 'game', 'Content')),
                         ('Mods', os.path.join(install, 'game', 'Mods'))):
        link = os.path.join(view, 'game', name)
        if not os.path.lexists(link):
            os.symlink(target, link)
    return view


def load_era(path=ERA_SCAN):
    spec = importlib.util.spec_from_file_location('era_scan', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _text(node, tag, default=''):
    e = node.find(tag) if node is not None else None
    return default if e is None or e.text is None else e.text.strip()


def read_globals(mod_dir):
    """The feature switches in `Globals.yaml`, as the game deserializes them."""
    path = os.path.join(mod_dir, 'Globals.yaml')
    out = {}
    if not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8-sig', errors='replace'):
        s = line.split('#', 1)[0].rstrip()
        if ':' not in s or s.lstrip().startswith('-'):
            continue
        k, _, v = s.strip().partition(':')
        v = v.strip()
        if v in ('true', 'false'):
            out[k] = v == 'true'
        elif v and (v.replace('.', '', 1).isdigit()):
            out[k] = float(v)
    return out


class Line:
    """The ship tree as one race sees it: gates applied, cheapest path priced."""

    def __init__(self, repo, mod, race_name, settings=1.0):
        era = load_era()
        content, race, _, weapons, modules, hulls = era.load(repo, mod, race_name, [])
        self.era, self.content, self.race = era, content, race
        self.mod, self.weapons, self.modules, self.hulls = mod, weapons, modules, hulls
        self.repo_dir = repo
        self.ship_type = race.ship_type
        self.flags = read_globals(content.mod_dir)
        self.threshold = float(self.flags.get('CostBasedOnSizeThreshold', 3000) or 3000)
        self.size_scaling = bool(self.flags.get('ChangeResearchCostBasedOnSize', True))
        self.settings = settings

        self.techs = {}
        for stem, f in content.files('Technology', 'tech').items():
            r = ET.parse(f).getroot()
            uid = os.path.basename(f)[:-4]
            self.techs[uid] = dict(
                uid=uid, file=f, folder=os.path.basename(os.path.dirname(f)),
                name=_text(r, 'Name') or uid,
                type=_text(r, 'TechnologyType', '?'),
                cost=float(_text(r, 'Cost', '0') or 0),
                root=int(_text(r, 'RootNode', '0') or 0) != 0,
                root_written=r.find('RootNode') is not None,
                secret=_text(r, 'Secret', 'false').lower() == 'true',
                maxlevel=int(_text(r, 'MaxLevel', '1') or 1),
                mult_level=float(_text(r, 'MultiLevelCostMultiplier', '1.4') or 1.4),
                low_priority=float(_text(r, 'LowPriorityCostMultiplier', '1') or 1),
                leads=[_text(e, 'UID') for e in r.findall('LeadsTo/LeadsToTech')],
                mods=[(_text(e, 'ModuleUID'), _text(e, 'Type'))
                      for e in r.findall('ModulesUnlocked/UnlockedMod')],
                hulls=[(_text(e, 'Name'), _text(e, 'ShipType'))
                       for e in r.findall('HullsUnlocked/UnlockedHull')],
                free_for=era.requirements(r, 'UnlockedAtGameStart'),
                hidden_from=era.requirements(r, 'HiddenFrom'),
                only_for=era.requirements(r, 'HiddenFromAllExcept'),
                needs=('research stations' if _text(r, 'RequiresResearchStations', 'false') == 'true' else '')
                      or ('mining ops' if _text(r, 'RequiresMiningOps', 'false') == 'true' else '')
                      or ('salvage ops' if _text(r, 'RequiresSalvageOps', 'false') == 'true' else ''),
            )

        for t in self.techs.values():
            if t['secret']:
                t['state'], t['why'] = 'secret', 'not on the tree; exploration, derelict, conquest or spy'
            elif t['free_for'] and any(race.matches(r) for r in t['free_for']):
                t['state'], t['why'] = 'free', 'unlocked at game start for this race'
            elif t['hidden_from'] and any(race.matches(r) for r in t['hidden_from']):
                t['state'], t['why'] = 'hidden', 'hidden from this race'
            elif t['only_for'] and not any(race.matches(r) for r in t['only_for']):
                t['state'], t['why'] = 'hidden', 'hidden from everyone but another people'
            elif t['root']:
                t['state'], t['why'] = 'free', 'root: force-researched at game start'
            else:
                t['state'], t['why'] = 'tree', ''
                if t['needs']:
                    t['why'] = 'needs %s enabled in this galaxy' % t['needs']

        self.reach, self.parents = self._reach()

        # A module or hull is only an option if the unlocking entry names this race.
        self.module_roles = {}
        for stem, f in content.files('ShipModules', 'module').items():
            try:
                r = ET.parse(f).getroot()
            except ET.ParseError:
                continue
            uid = _text(r, 'UID') or os.path.basename(f)[:-len('.module')]
            self.module_roles[uid] = frozenset(role for role, tag in ROLE_FLAGS.items()
                                               if _text(r, tag, 'true').lower() == 'true')

        self.module_cost, self.module_tech = {}, {}
        self.hull_cost, self.hull_tech = {}, {}
        for u, t in self.techs.items():
            if t['state'] not in ('tree', 'free') or self.reach.get(u) is None:
                continue
            for m, ty in t['mods']:
                if m not in modules or not self._type_ok(ty):
                    continue
                if m not in self.module_cost or self.reach[u] < self.module_cost[m]:
                    self.module_cost[m], self.module_tech[m] = self.reach[u], u
            for name, st in t['hulls']:
                if name not in hulls or not self._type_ok(st):
                    continue
                if name not in self.hull_cost or self.reach[u] < self.hull_cost[name]:
                    self.hull_cost[name], self.hull_tech[name] = self.reach[u], u

    # -- gates
    def _type_ok(self, unlock_type):
        """`Technology.IsTypeUnlockableBy`: empty, ALL, or this empire's ShipType."""
        return not unlock_type or unlock_type.lower() in ('all', self.ship_type.lower())

    def actual(self, cost, level=0, mult=1.4, root=False):
        """`Technology.ActualCost` + `TechEntry.TechCost`, at this galaxy's settings."""
        if self.size_scaling and self.settings > 0:
            ratio = 1.0 if cost > self.threshold else cost / self.threshold
            base = cost * min(max(1 + self.settings * ratio, 1), 25)
        else:
            base = cost
        if root:                     # TechEntry: a root node is charged x101
            base *= 101
        if level:
            base *= max(1, mult) ** min(level, max(0, self.techs_max_level - 1))
        return int(base // 10 * 10)

    techs_max_level = 1

    # -- cheapest path
    def _reach(self):
        node = {u: (0.0 if t['state'] in ('free', 'secret') else t['cost'])
                for u, t in self.techs.items()}
        parents = collections.defaultdict(list)
        for u, t in self.techs.items():
            for l in t['leads']:
                if l in self.techs:
                    parents[l].append(u)
        usable = {u for u, t in self.techs.items() if t['state'] in ('free', 'tree')}
        dist = {u: 0.0 for u in usable if self.techs[u]['state'] == 'free'}
        # Bellman-Ford over a DAG that can carry several parents per node; the game
        # charges each node once, so a path total is the sum of its own nodes.
        for _ in range(len(self.techs) + 2):
            changed = False
            for u in usable:
                opts = [dist[p] + node[u] for p in parents[u] if p in dist]
                if opts:
                    best = min(opts)
                    if u not in dist or best < dist[u] - 1e-9:
                        dist[u] = best
                        changed = True
            if not changed:
                break
        return ({u: (round(dist[u], 1) if u in dist else None) for u in self.techs}, parents)

    # -- views
    def gun(self, module_uid):
        row = self.modules.get(module_uid) or {}
        return self.weapons.get(row.get('weapon')) if row.get('weapon') else None

    def fits_role(self, module_uid, role):
        roles = self.module_roles.get(module_uid)
        return True if roles is None or not role else role in roles

    def best_gun(self, budget, role=None):
        """The strongest combat module the yard would offer this role at `budget`."""
        rows = []
        for m, r in self.module_cost.items():
            row = self.modules[m]
            w = self.gun(m)
            if not w or w['dps'] <= 0 or row['type'] not in COMBAT or r > budget:
                continue
            if not self.fits_role(m, role):
                continue
            cells = max(row['xsize'] * row['ysize'], 1)
            rows.append((w['dps'] / cells, m, r, w, cells))
        return max(rows, default=None)

    def rungs(self, roles=SHIP_ROLES):
        """Combat hulls in reach order, with the best gun affordable at each rung."""
        seen, out = set(), []
        for name, cost in self.hull_cost.items():
            h = self.hulls.get(name) or {}
            if h.get('role') not in roles or name in seen:
                continue
            seen.add(name)
            g = self.best_gun(cost, h.get('role'))
            row = self.modules[g[1]] if g else {}
            out.append(dict(hull=name, reach=cost, actual=self.actual(cost),
                            role=h.get('role'), cells=h.get('cells'),
                            gun=(dict(uid=g[1], dps=g[3]['dps'], range=g[3]['range'],
                                      cells=g[4], reach=g[2], xsize=row.get('xsize', 1),
                                      ysize=row.get('ysize', 1)) if g else None)))
        out.sort(key=lambda r: (r['reach'], -r['cells']))
        prev = 0.0
        for r in out:
            r['delta'] = r['reach'] - prev
            prev = r['reach']
        return out

    def fruit(self, cap, role=None):
        """Combat modules a role can mount under `cap`, best damage per cell per point.

        A reach of 0 is a module the race already has at game start, so it has no
        price to divide by; those are listed with `free=True` and sorted after the
        priced ones, because "already yours" is not a research decision.
        """
        rows = []
        for m, r in self.module_cost.items():
            row, w = self.modules[m], self.gun(m)
            if not w or w['dps'] <= 0 or row['type'] not in COMBAT or r > cap:
                continue
            if not self.fits_role(m, role):
                continue
            cells = max(row['xsize'] * row['ysize'], 1)
            rows.append(dict(uid=m, reach=r, actual=self.actual(r), cells=cells,
                             xsize=row['xsize'], ysize=row['ysize'], dps=w['dps'],
                             range=w['range'], tech=self.module_tech[m], free=(r == 0),
                             value=(0.0 if r == 0 else w['dps'] / cells / r * 1000)))
        return sorted(rows, key=lambda r: (r['free'], -r['value']))

    def by_race(self, races, roles=SHIP_ROLES):
        """Each race's first rung per combat role and its top combat rung."""
        out = []
        for name in races:
            L = Line(self.repo_dir, self.mod, name, self.settings)
            rungs = L.rungs(roles)
            first = {}
            for r in rungs:
                first.setdefault(r['role'], r['reach'])
            out.append(dict(race=name, hulls=len(rungs), first=first,
                            top=(rungs[-1]['reach'] if rungs else None),
                            top_actual=(L.actual(rungs[-1]['reach']) if rungs else None)))
        return out

    def switches(self):
        t = self.techs
        return dict(
            race=self.race.name, ship_type=self.ship_type,
            flags={k: v for k, v in sorted(self.flags.items())
                   if isinstance(v, bool) or k in ('TraitPoints', 'ResearchStationProductionPerResearch',
                                                   'CostBasedOnSizeThreshold', 'ShipDestroyThreshold')},
            techs=len(t),
            states=dict(collections.Counter(x['state'] for x in t.values())),
            root_written=sum(1 for x in t.values() if x['root_written']),
            root_zero=sum(1 for x in t.values() if x['root_written'] and not x['root']),
            roots=sum(1 for x in t.values() if x['root']),
            multilevel=[x['uid'] for x in t.values() if x['maxlevel'] > 1],
            low_priority=sum(1 for x in t.values() if x['low_priority'] != 1),
            race_gated_mods=sum(1 for x in t.values() for _, ty in x['mods'] if ty),
            mods=sum(len(x['mods']) for x in t.values()),
            free=[x['uid'] for x in t.values() if x['state'] == 'free'],
            hidden=[x['uid'] for x in t.values()
                    if x['hidden_from'] and any(self.race.matches(r) for r in x['hidden_from'])],
            secret_content=[x['uid'] for x in t.values() if x['state'] == 'secret' and (x['mods'] or x['hulls'])],
            galaxy_switches=[(x['uid'], x['needs']) for x in t.values() if x['needs']],
        )


def print_switches(L):
    s = L.switches()
    print('# research switches: %s (%s)\n' % (s['race'], s['ship_type']))
    print('## Globals.yaml feature flags')
    for k, v in s['flags'].items():
        print('  %-38s %s' % (k, v))
    print('\n## the tree')
    print('  techs %d  states %s' % (s['techs'], s['states']))
    print('  <RootNode> written in %d files, of which 0-valued %d, real roots %d'
          % (s['root_written'], s['root_zero'], s['roots']))
    print('  UnlockedMod entries %d, race-gated %d' % (s['mods'], s['race_gated_mods']))
    print('  multi-level techs %d' % len(s['multilevel']))
    print('  LowPriorityCostMultiplier != 1: %d' % s['low_priority'])
    print('  free at start (%d): %s' % (len(s['free']), ', '.join(sorted(s['free']))))
    print('  hidden from this race: %s' % (', '.join(s['hidden']) or 'none'))
    print('  galaxy switches needed: %s' % (s['galaxy_switches'] or 'none'))
    print('  secret techs carrying hulls/modules: %d' % len(s['secret_content']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=None,
                    help='view with pristine game/Content and the install game/Mods; '
                         'built from --install when omitted')
    ap.add_argument('--install', default=None)
    ap.add_argument('--mod', default='Star Trek')
    ap.add_argument('--race', default='Klingon')
    ap.add_argument('--settings', type=float, default=1.0,
                    help='the galaxy ResearchModifier; ActualCost scales every cost by it')
    ap.add_argument('--switches', action='store_true')
    ap.add_argument('--fruit', type=float, default=0, metavar='REACH',
                    help='list combat modules up to this reach')
    ap.add_argument('--role', default='frigate',
                    help='hull role the --fruit table must fit (default frigate)')
    ap.add_argument('--races', action='store_true', help='first rung per role, every race')
    ap.add_argument('--json')
    a = ap.parse_args()

    repo = a.repo or default_view(a.install)
    L = Line(repo, a.mod, a.race, a.settings)
    if a.switches:
        print_switches(L)
        return 0
    if a.races:
        names = sorted(os.path.splitext(os.path.basename(f))[0] for f in
                       glob.glob(os.path.join(L.content.mod_dir, 'Races', '*.xml')))
        rows = L.by_race(names)
        cols = [r for r in ('corvette', 'frigate', 'cruiser', 'battleship', 'capital')]
        print('%-16s %5s ' % ('race', 'hulls') + ' '.join('%9s' % c[:9] for c in cols) + '  top')
        for r in rows:
            print('%-16s %5d ' % (r['race'], r['hulls'])
                  + ' '.join('%9s' % ('%.0f' % r['first'][c] if c in r['first'] else '-')
                             for c in cols)
                  + '  %s' % ('%.0f' % r['top'] if r['top'] is not None else '-'))
        return 0

    rungs = L.rungs()
    print('# %s rungs: %d combat hulls, top reach %s\n'
          % (a.race, len(rungs), ('%.0f' % rungs[-1]['reach']) if rungs else '-'))
    print('%-26s %6s %7s %6s %-10s %4s  %s'
          % ('hull', 'reach', 'real pts', '+reach', 'role', 'cell', 'best gun at that rung'))
    for r in rungs:
        g = r['gun']
        print('%-26s %6.0f %7d %6.0f %-10s %4s  %s'
              % (r['hull'].split('/')[-1], r['reach'], r['actual'], r['delta'], r['role'],
                 r['cells'], ('%s %dx%d %.0f dps %5d rng (reach %+.0f)'
                              % (g['uid'][:24], g['xsize'], g['ysize'], g['dps'], g['range'],
                                 g['reach'] - r['reach'])) if g else '-'))
    if rungs:
        print('\nfull line to the top: %.0f reach, %d research points at settings %.2g'
              % (rungs[-1]['reach'], L.actual(rungs[-1]['reach']), a.settings))

    if a.fruit:
        print('\n## cheap modules (reach <= %.0f), damage per cell per point' % a.fruit)
        for f in L.fruit(a.fruit, a.role)[:24]:
            print('%7.1f  %-26s %-6s (%5d)  %dx%d %6.0f dps %5d rng  %s'
                  % (f['value'], f['uid'][:26], ('free' if f['free'] else '%5.0f' % f['reach']),
                     f['actual'], f['xsize'], f['ysize'], f['dps'], f['range'], f['tech']))

    if a.json:
        json.dump(dict(race=a.race, model='root-int/race-gated', settings=a.settings,
                       switches=L.switches(), rungs=rungs,
                       fruit=L.fruit(a.fruit, a.role) if a.fruit else []),
                  open(a.json, 'w'), indent=1)
        print('\nwrote %s' % a.json)
    return 0


if __name__ == '__main__':
    sys.exit(main())
