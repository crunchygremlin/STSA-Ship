#!/usr/bin/env python3
"""Scan a StarDrive install running the Star Trek: Shattered Alliance mod.

    python3 tools/stsa-scan.py \
        --repo stardrives/stardrive1 \
        --mod "Star Trek" \
        --out docs

Reuses ~/Code/era-explorer/era-scan.py for everything that needs the tech graph
(a design's bill, buildability, hull cells, weapon families), then answers the
questions era-scan does not:

  * which races share a tech lineage (clusters)
  * which designs exist per cluster per era, and which roles are missing
  * which ships are broken, and which essential ships a race references but
    does not have

Writes, into --out:

    stsa-data.json   the whole dataset
    roster.md        clusters x eras, with gaps marked
    status.md        the checks

Read-only against the install.
"""
import argparse
import glob
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ERA_SCAN = os.path.expanduser('~/Code/era-explorer/era-scan.py')
SEAM = 600.0  # the seam rule era-explorer uses to cut research-cost bands

ESSENTIAL_DEFAULTS = [
    'StartingShip', 'StartingScout', 'PrototypeShip', 'DefaultSmallTransport',
    'DefaultTroopShip', 'DefaultColonyShip', 'DefaultConstructor',
    'DefaultAssaultShuttle', 'DefaultSupplyShuttle', 'DefaultResearchStation',
    'DefaultMiningStation', 'DefaultMiningShip', 'DefaultSalvageShip',
]

# Role tags as the game writes them, grouped. 'troopShip' and 'troop' are both in use, and there is
# no 'salvage' or 'drone' tag at all — salvage hulls are tagged freighter/support.
ROLE_GROUPS = {
    'scout': ['scout'],
    'fighter': ['fighter'],
    'corvette': ['corvette'],
    'frigate': ['frigate'],
    'cruiser': ['cruiser'],
    'battleship': ['battleship'],
    'capital': ['capital'],
    'carrier': ['carrier'],
    'bomber': ['bomber'],
    'station': ['station'],
    'platform': ['platform'],
    'support': ['support'],
    'freighter': ['freighter'],
    'colony': ['colony'],
    'construction': ['construction'],
    'troop': ['troop', 'troopship'],
    'supply': ['supply'],
}
ESSENTIAL_ROLES = list(ROLE_GROUPS)
ROLE_OF = {tag: group for group, tags in ROLE_GROUPS.items() for tag in tags}


def role_group(role):
    return ROLE_OF.get((role or '').lower(), role or 'unknown')


# ---------------------------------------------------------------- helpers
def read_text(path):
    with open(path, encoding='utf-8-sig', errors='replace') as f:
        return f.read()


def xml_root(path):
    try:
        return ET.parse(path).getroot()
    except ET.ParseError:
        return None


def text(node, tag, default=''):
    if node is None:
        return default
    e = node.find(tag)
    return default if e is None or e.text is None else e.text.strip()


def bands(values):
    """Research-cost bands cut where consecutive costs are >= SEAM apart."""
    vals = sorted(set(round(float(v) / 10.0) * 10 for v in values))
    if not vals:
        return []
    out, lo, prev = [], vals[0], vals[0]
    for v in vals[1:]:
        if v - prev >= SEAM:
            out.append((lo, prev))
            lo = v
        prev = v
    out.append((lo, prev))
    return out


def band_of(value, edges):
    for i, (lo, hi) in enumerate(edges):
        if value <= hi:
            return i
    return len(edges) - 1


def jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


# ---------------------------------------------------------------- content
class Content:
    """The mod as the game sees it: the mod folder over a PRISTINE vanilla Content.

    The install's own Content is not vanilla — STSA's patcher copied its content into it —
    so reading designs from there counts every mod file twice.
    """

    def __init__(self, repo, mod, vanilla_root=None):
        self.repo = os.path.abspath(repo)
        self.vanilla = os.path.join(os.path.abspath(vanilla_root or repo), 'game', 'Content')
        self.mod_dir = os.path.join(self.repo, 'game', 'Mods', mod, '')
        self.mod = mod
        if not os.path.isdir(self.mod_dir):
            sys.exit('no mod folder at %s' % self.mod_dir)
        if not os.path.isdir(self.vanilla):
            sys.exit('no vanilla content at %s' % self.vanilla)

    def files(self, rel, ext='*.xml'):
        """File-stem keyed, vanilla first, mod overwriting — as ResourceManager does."""
        out = {}
        for f in glob.glob(os.path.join(self.vanilla, rel, '**', ext), recursive=True):
            out[os.path.basename(f)[: -len(ext) + 1].lower()] = f
        for f in glob.glob(os.path.join(self.mod_dir, rel, '**', ext), recursive=True):
            out[os.path.basename(f)[: -len(ext) + 1].lower()] = f
        return out

    def races(self):
        out = {}
        for f in glob.glob(os.path.join(self.mod_dir, 'Races', '*.xml')):
            r = xml_root(f)
            if r is None:
                continue
            # ShipType is nested under the race's traits block, not a direct child.
            ship_type = next((e.text.strip() for e in r.iter('ShipType') if e.text), '')
            out[os.path.splitext(os.path.basename(f))[0]] = {
                'file': f,
                'name': text(r, 'Name') or os.path.splitext(os.path.basename(f))[0],
                'ship_type': ship_type,
                'defaults': {k: text(r, k) for k in ESSENTIAL_DEFAULTS},
            }
        return out

    def hulls(self):
        out = {}
        for f in glob.glob(os.path.join(self.mod_dir, 'Hulls', '**', '*.hull'), recursive=True):
            lines = read_text(f).splitlines()
            h = {}
            for line in lines:
                if '=' in line and not line.startswith(('#', ' ', '\t')):
                    k, _, v = line.partition('=')
                    h[k.strip()] = v.strip()
            name = h.get('HullName')
            if not name:
                continue
            out[name] = {
                'name': name,
                'visible': h.get('VisibleName', ''),
                'role': h.get('Role', ''),
                'style': h.get('Style', ''),
                'size': h.get('Size', ''),
                'file': os.path.relpath(f, self.repo),
            }
        return out

    def unlocked_hulls(self):
        """{hull name: tech uid that unlocks it} across the unified Technology tree."""
        out = {}
        for stem, f in self.files('Technology').items():
            r = xml_root(f)
            if r is None:
                continue
            for e in r.iter('UnlockedHull'):
                n = text(e, 'Name')
                if n:
                    out[n] = text(r, 'UID') or stem
        return out

    def module_uids(self):
        """{UID: file} over the unified ShipModules tree, mod winning by file name."""
        out = {}
        for stem, f in self.files('ShipModules').items():
            r = xml_root(f)
            if r is None:
                continue
            uid = text(r, 'UID')
            if uid:
                out[uid] = f
        return out

    def unlocked_modules(self):
        out = {}
        for stem, f in self.files('Technology').items():
            r = xml_root(f)
            if r is None:
                continue
            for e in r.iter('UnlockedMod'):
                u = text(e, 'ModuleUID')
                if u:
                    out.setdefault(u, []).append(text(r, 'UID') or stem)
        return out

    def tech_costs(self):
        out = {}
        for stem, f in self.files('Technology').items():
            r = xml_root(f)
            if r is None:
                continue
            try:
                out[text(r, 'UID') or stem] = float(text(r, 'Cost', '0') or 0)
            except ValueError:
                out[text(r, 'UID') or stem] = 0.0
        return out

    def design_folders(self):
        root = os.path.join(self.mod_dir, 'ShipDesigns')
        dirs = [os.path.basename(d) for d in glob.glob(os.path.join(root, '*')) if os.path.isdir(d)]
        # '.' first: it recurses into every subfolder, so the per-folder passes that
        # follow overwrite its entries with ones priced against the right race.
        return ['.'] + sorted(dirs)

    def all_design_names(self):
        """Every design the game could resolve, vanilla and mod, scanned or not."""
        out = set()
        for base in (self.vanilla, self.mod_dir):
            for f in glob.glob(os.path.join(base, 'ShipDesigns', '**', '*.design'), recursive=True):
                out.add(os.path.splitext(os.path.basename(f))[0])
        return out

    def design_modules(self):
        """{normalised relpath or name: set of module UIDs}, for clustering by tech use."""
        out = {}
        for f in glob.glob(os.path.join(self.mod_dir, 'ShipDesigns', '**', '*.design'), recursive=True):
            uids = set()
            mname = os.path.splitext(os.path.basename(f))[0]
            for line in read_text(f).splitlines():
                if line.startswith('ModuleUIDs='):
                    uids = {u for u in line.split('=', 1)[1].split(';') if u}
                    break
            out[mname] = uids
        return out


# ---------------------------------------------------------------- era-scan
def build_view(install_repo, vanilla_repo, workdir):
    """A throwaway repo whose game/Content is pristine and game/Mods is the install's."""
    view = os.path.join(workdir, 'view')
    os.makedirs(os.path.join(view, 'game'), exist_ok=True)
    for name, target in (('Content', os.path.join(os.path.abspath(vanilla_repo), 'game', 'Content')),
                         ('Mods', os.path.join(os.path.abspath(install_repo), 'game', 'Mods'))):
        link = os.path.join(view, 'game', name)
        if not os.path.exists(link):
            os.symlink(target, link)
    return view


def run_era_scan(repo, mod, race, folder, workdir):
    out = os.path.join(workdir, '%s.json' % re.sub(r'\W+', '_', folder))
    cmd = [sys.executable, ERA_SCAN, '--repo', repo, '--mod', mod,
           '--race', race, '--designs', folder, '--json', out]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=repo)
    if p.returncode != 0 or not os.path.exists(out):
        return None, (p.stderr.strip().splitlines() or ['failed'])[-1]
    return json.load(open(out)), None


def style_owner_map(races):
    """Design Style -> race. Matches the race name and its hull ShipType."""
    m = {}
    for name, r in races.items():
        m[name.lower()] = name
        if r['ship_type']:
            m.setdefault(r['ship_type'].lower(), name)
    return m


def pick_race(folder, designs, races):
    """The race that owns most of the folder's designs; else a folder-name match."""
    owners = style_owner_map(races)
    votes = {}
    for f in designs:
        owner = owners.get((f.get('Style') or '').lower())
        if owner:
            votes[owner] = votes.get(owner, 0) + 1
    if votes:
        return max(votes, key=votes.get)
    for rname in races:
        key = re.sub(r'\W+', '', rname.lower())
        if key in re.sub(r'\W+', '', folder.lower()):
            return rname
    return 'Human'


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True, help='install root, holds game/Content and game/Mods')
    ap.add_argument('--mod', default='Star Trek')
    ap.add_argument('--out', default='docs', help='where to write the reports')
    ap.add_argument('--vanilla-repo', default='/mnt/fire/StarDrive',
                    help='checkout holding the PRISTINE game/Content to merge the mod over')
    a = ap.parse_args()

    content = Content(a.repo, a.mod, a.vanilla_repo)
    races = content.races()
    hulls = content.hulls()
    unlocked_hulls = content.unlocked_hulls()
    unlocked_modules = content.unlocked_modules()
    tech_costs = content.tech_costs()
    folders = content.design_folders()

    os.makedirs(a.out, exist_ok=True)
    work = tempfile.mkdtemp(prefix='stsa-scan-')
    view = build_view(a.repo, a.vanilla_repo, work)

    designs, race_data, scan_errors = {}, {}, []
    for folder in folders:
        # first pass with a guess so we can read styles, then the real race
        raw, err = run_era_scan(view, a.mod, 'Human', folder, work)
        if raw is None:
            scan_errors.append({'folder': folder, 'error': err})
            continue
        race = pick_race(folder, raw['designs'], races)
        if race != 'Human':
            raw2, err2 = run_era_scan(view, a.mod, race, folder, work)
            if raw2 is not None:
                raw = raw2
            else:
                scan_errors.append({'folder': folder, 'race': race, 'error': err2})
        for d in raw['designs']:
            d['folder'] = folder
            d['race'] = race
            designs[os.path.normpath(d['file'])] = d
        rd = race_data.setdefault(race, {'race': race, 'folders': [], 'techs': set(),
                                         'modules': set(), 'designs': 0})
        rd['folders'].append(folder)
        rd['techs'] |= set(raw['reach'].keys())
        rd['designs'] += len(raw['designs'])

    all_designs = list(designs.values())
    for d in all_designs:
        d['origin'] = 'mod' if os.sep + 'Mods' + os.sep in d['file'] else 'vanilla'

    # A design's Style is spelled like the race ("Corsairs", "Draugar", "Terran"), while a race's
    # ShipType is the hull line ("Corsair", "Draug", "Terran"). Match against both, or folders
    # whose names disagree (Cordazine vs Cordrazine, terren vs Terran) fall back to the wrong race.
    style_race = {}
    for name, r in races.items():
        style_race[name.lower()] = name
        if r['ship_type']:
            style_race.setdefault(r['ship_type'].lower(), name)
    for d in all_designs:
        owner = style_race.get((d.get('style') or '').lower())
        if owner:
            d['race'] = owner
    # The roster and the checks are about what STSA designs. Vanilla designs stay in the dataset
    # (they are still loadable) but they are not part of a race's ladder here.
    mod_designs = [d for d in all_designs if d['origin'] == 'mod']

    # Clustering is on the module lines a race's designs actually use. The tech *tree* is shared
    # almost whole by every race (312 techs, only 5 hidden), so Jaccard over it merges everything.
    modsets = content.design_modules()
    for d in all_designs:
        stem = os.path.splitext(os.path.basename(d['file']))[0]
        rd = race_data.setdefault(d['race'], {'race': d['race'], 'folders': [], 'techs': set(),
                                             'modules': set(), 'designs': 0})
        rd['modules'] |= modsets.get(stem, set())

    # ---- eras: the 600-point seam over the unified tech costs
    era_edges = bands(list(tech_costs.values()))
    if not era_edges:
        era_edges = [(0.0, 0.0)]
    for d in all_designs:
        d['era'] = band_of(d.get('last') or 0, era_edges)

    # ---- clusters: single-linkage on reachable-tech Jaccard
    names = sorted(race_data)
    parent = {n: n for n in names}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for x, y in itertools.combinations(names, 2):
        if jaccard(race_data[x]['modules'], race_data[y]['modules']) >= 0.5:
            parent[find(x)] = find(y)
    clusters = {}
    for n in names:
        clusters.setdefault(find(n), []).append(n)
    cluster_of = {}
    cluster_list = []
    for i, (_, members) in enumerate(sorted(clusters.items(), key=lambda kv: -len(kv[1]))):
        cid = 'C%d' % (i + 1)
        styles = {}
        for m in members:
            st = races[m]['ship_type']
            styles[st] = styles.get(st, 0) + 1
        label = max(styles, key=styles.get) if styles else 'mixed'
        cluster_list.append({'id': cid, 'label': label, 'races': sorted(members)})
        for m in members:
            cluster_of[m] = cid

    # ---- the roster: clusters x eras x roles
    roster = {}
    for c in cluster_list:
        for era in range(len(era_edges)):
            roster[(c['id'], era)] = {}
    for d in mod_designs:
        cid = cluster_of.get(d['race'])
        if cid is None:
            continue
        roster[(cid, d['era'])].setdefault(role_group(d['role']), []).append(d['name'])

    # ---- checks
    broken, foreign = [], []
    for d in mod_designs:
        problems = []
        if not d.get('buildable', True):
            problems.append('unbuildable' + (': missing ' + ', '.join(d.get('missing') or []) if d.get('missing') else ''))
        # era-scan's own foreign flag is relative to the race it priced with, which is the folder's
        # owner; recompute from the hull so a reassigned design is judged against its own race.
        hull_style = (hulls.get(d['hull']) or {}).get('style', '')
        race_type = (races.get(d['race']) or {}).get('ship_type', '')
        if hull_style and race_type and hull_style.lower() != race_type.lower():
            foreign.append({'name': d['name'], 'hull': d['hull'], 'race': d['race'], 'folder': d['folder']})
        if d.get('cells_used', 0) > d.get('hull_cells', 0):
            problems.append('modules overflow hull (%s > %s cells)' % (d['cells_used'], d['hull_cells']))
        if d['hull'] not in hulls:
            problems.append('hull file missing: %s' % d['hull'])
        if problems:
            broken.append({'name': d['name'], 'hull': d['hull'], 'race': d['race'],
                           'folder': d['folder'], 'problems': problems})

    dupes = {}
    for d in mod_designs:
        dupes.setdefault(d['name'], []).append(d['file'])
    dupes = {k: v for k, v in dupes.items() if len(v) > 1}

    design_names = {d['name'] for d in all_designs} | content.all_design_names()
    missing_defaults = []
    for rname, r in sorted(races.items()):
        for field, value in r['defaults'].items():
            if value and value not in design_names:
                missing_defaults.append({'race': rname, 'field': field, 'design': value})

    # ---- tech check: modules a design needs that nothing in this content root can unlock
    defined_uids = content.module_uids()
    known_techs = set(tech_costs)
    undefined, dead = {}, {}
    for d in mod_designs:
        stem = os.path.splitext(os.path.basename(d['file']))[0]
        for uid in modsets.get(stem, set()):
            if uid not in defined_uids:
                undefined.setdefault(uid, []).append(d['name'])
            elif not (set(unlocked_modules.get(uid, [])) & known_techs):
                dead.setdefault(uid, []).append(d['name'])

    unroutable_hulls = []
    for hname, h in sorted(hulls.items()):
        if hname not in unlocked_hulls:
            unroutable_hulls.append({'hull': hname, 'role': h['role'], 'style': h['style']})

    # roles with no design anywhere, and roles empty in the top era of a cluster
    role_totals = {}
    for d in mod_designs:
        g = role_group(d['role'])
        role_totals[g] = role_totals.get(g, 0) + 1
    absent_roles = [r for r in ESSENTIAL_ROLES if r not in role_totals]
    top = len(era_edges) - 1
    cluster_roles_absent, cluster_stops, era_totals = [], [], {}
    for c in cluster_list:
        present, total = set(), {}
        for era in range(len(era_edges)):
            roles = roster.get((c['id'], era), {})
            total[era] = sum(len(v) for v in roles.values())
            present |= set(roles)
        era_totals[c['id']] = total
        missing = [r for r in ESSENTIAL_ROLES if r not in present]
        if missing:
            cluster_roles_absent.append({'cluster': c['id'], 'missing': missing})
        if total.get(top, 0) == 0:
            last = max((e for e in range(len(era_edges)) if total.get(e)), default=None)
            cluster_stops.append({'cluster': c['id'], 'last_era': last, 'top_era': top})

    data = {
        'content': {'repo': content.repo, 'mod': content.mod,
                    'vanilla': content.vanilla, 'mod_dir': content.mod_dir},
        'counts': {'races': len(races), 'hulls': len(hulls), 'designs': len(mod_designs),
                   'vanilla_designs': len(all_designs) - len(mod_designs),
                   'folders': len(folders), 'techs': len(tech_costs)},
        'era_edges': era_edges,
        'clusters': cluster_list,
        'races': {r: {'ship_type': races[r]['ship_type'], 'cluster': cluster_of.get(r),
                      'folders': race_data.get(r, {}).get('folders', []),
                      'designs': sum(1 for d in mod_designs if d['race'] == r),
                      'techs': len(race_data.get(r, {}).get('techs', [])),
                      'modules': len(race_data.get(r, {}).get('modules', []))} for r in races},
        'roster': {'%s|%d' % k: v for k, v in roster.items()},
        'role_totals': role_totals,
        'checks': {
            'broken': broken,
            'foreign': foreign,
            'duplicate_names': dupes,
            'missing_race_defaults': missing_defaults,
            'hulls_without_tech': unroutable_hulls,
            'undefined_modules': {k: sorted(v) for k, v in sorted(undefined.items())},
            'dead_modules': {k: sorted(v) for k, v in sorted(dead.items())},
            'absent_roles': absent_roles,
            'cluster_roles_absent': cluster_roles_absent,
            'cluster_stops': cluster_stops,
            'era_totals': era_totals,
            'scan_errors': scan_errors,
        },
        'designs': sorted(all_designs, key=lambda d: (d['race'], d['era'], d['name'])),
    }

    with open(os.path.join(a.out, 'stsa-data.json'), 'w') as f:
        json.dump(data, f, indent=1, default=list)

    write_roster(data, os.path.join(a.out, 'roster.md'))
    write_status(data, os.path.join(a.out, 'status.md'))
    print('races=%d hulls=%d designs=%d (+%d vanilla) folders=%d techs=%d eras=%s'
          % (len(races), len(hulls), len(mod_designs), len(all_designs) - len(mod_designs),
             len(folders), len(tech_costs), [int(e[1]) for e in era_edges]))
    print('clusters=%d eras=%d broken=%d foreign=%d missing_defaults=%d hulls_without_tech=%d'
          % (len(cluster_list), len(era_edges), len(broken), len(foreign),
             len(missing_defaults), len(unroutable_hulls)))
    for c in cluster_list:
        print('  %s %-10s %s' % (c['id'], c['label'], ', '.join(c['races'])))
    for e in scan_errors:
        print('  scan error:', e)


# ---------------------------------------------------------------- reports
def era_label(i, edges):
    lo, hi = edges[i]
    return 'E%d %d-%d' % (i + 1, lo, hi) if lo != hi else 'E%d %d' % (i + 1, lo)


def write_roster(d, path):
    edges = d['era_edges']
    L = ['# STSA ship roster', '',
         'Generated by `tools/stsa-scan.py` from the installed mod. Eras are research-cost bands '
         'cut with era-explorer\'s 600-point seam; a design sits in the era of its most advanced '
         'required tech. `bill` is its full build gate (hull tech + every module\'s tech).', '']
    L += ['- races: **%d** · hulls: **%d** · designs: **%d** · techs: **%d**'
          % (d['counts']['races'], d['counts']['hulls'], d['counts']['designs'], d['counts']['techs']), '']
    L += ['## Eras', '']
    for i, _ in enumerate(edges):
        L.append('- **%s**' % era_label(i, edges))
    L += ['', '## Tech clusters', '',
          'Single-linkage on each race\'s reachable-tech set (Jaccard >= 0.85). A cluster is races '
          'that research the same tree, not races that share a hull style.', '']
    L += ['| cluster | label | races | designs |', '|---|---|---|---:|']
    for c in d['clusters']:
        n = sum(d['races'][r]['designs'] for r in c['races'])
        L.append('| %s | %s | %s | %d |' % (c['id'], c['label'], ', '.join(c['races']), n))
    L += ['', '## Roster', '',
          'Cells are design counts per role; `-` means the role has no design in that era for any '
          'race in the cluster.', '']
    roles = [r for r in ESSENTIAL_ROLES if any(r in v for v in d['roster'].values())]
    for c in d['clusters']:
        L += ['### %s — %s' % (c['id'], ', '.join(c['races'])), '']
        head = '| role | ' + ' | '.join(era_label(i, edges) for i in range(len(edges))) + ' |'
        L += [head, '|---' * (len(edges) + 1) + '|']
        for role in roles:
            cells = []
            for i in range(len(edges)):
                n = len(d['roster'].get('%s|%d' % (c['id'], i), {}).get(role, []))
                cells.append(str(n) if n else '-')
            L.append('| %s | %s |' % (role, ' | '.join(cells)))
        L += ['']
    L += ['## Where ships are thin', '', 'Designs per cluster per era:', '',
          '| cluster | ' + ' | '.join(era_label(i, edges) for i in range(len(edges))) + ' | total |',
          '|---' * (len(edges) + 2) + '|']
    for c in d['clusters']:
        t = d['checks']['era_totals'].get(c['id'], {})
        cells = [str(t.get(i, 0)) if t.get(i, 0) else '-' for i in range(len(edges))]
        L.append('| %s | %s | %d |' % (c['id'], ' | '.join(cells), sum(t.values())))
    L += ['', 'Roles a cluster has **no design for at any era**:', '']
    if d['checks']['cluster_roles_absent']:
        L += ['| cluster | never-built roles |', '|---|---|']
        for g in d['checks']['cluster_roles_absent']:
            L.append('| %s | %s |' % (g['cluster'], ', '.join(g['missing'])))
    else:
        L.append('None: every cluster builds every essential role somewhere.')
    L += ['', 'Clusters whose line stops before the top era — these are the ones where the '
          'tech line has no clear continuation:', '']
    if d['checks']['cluster_stops']:
        L += ['| cluster | last era with a design | top era |', '|---|---|---|']
        for s in d['checks']['cluster_stops']:
            last = era_label(s['last_era'], edges) if s['last_era'] is not None else 'none'
            L.append('| %s | %s | %s |' % (s['cluster'], last, era_label(s['top_era'], edges)))
    else:
        L.append('None: every cluster reaches the top era.')
    if d['checks']['absent_roles']:
        L += ['', 'Roles with no design anywhere in the mod: **%s**.' % ', '.join(d['checks']['absent_roles'])]
    counts = sorted(((c['id'], len(c['races'])) for c in d['clusters']), key=lambda kv: -kv[1])
    L += ['', 'Cluster spread: %d clusters for %d races; the largest holds %d races (%s).'
          % (len(counts), d['counts']['races'], counts[0][1], counts[0][0]) if counts else '']
    L += ['']
    open(path, 'w').write('\n'.join(L))


def write_status(d, path):
    c = d['checks']
    L = ['# STSA ship status', '',
         'Generated by `tools/stsa-scan.py`. %d designs across %d races, %d hulls.'
         % (d['counts']['designs'], d['counts']['races'], d['counts']['hulls']), '',
         '## Broken ships', '']
    if c['broken']:
        L += ['| design | hull | race | problem |', '|---|---|---|---|']
        for b in c['broken']:
            L.append('| %s | %s | %s | %s |' % (b['name'], b['hull'], b['race'], '; '.join(b['problems'])))
    else:
        L.append('None: every design resolves its hull, its modules and fits its hull.')
    L += ['', '## Designs flying another race\'s hull', '',
          'Not broken — a shared hull is legitimate — but it means the design is not part of its '
          'own race\'s ladder. %d of %d designs.' % (len(c['foreign']), d['counts']['designs']), '']
    if c['foreign']:
        L += ['| design | hull | race |', '|---|---|---|']
        for f in c['foreign'][:40]:
            L.append('| %s | %s | %s |' % (f['name'], f['hull'], f['race']))
        if len(c['foreign']) > 40:
            L += ['', '…and %d more.' % (len(c['foreign']) - 40)]
    L += ['', '## Essential ships a race references but does not have', '']
    if c['missing_race_defaults']:
        L += ['| race | field | design |', '|---|---|---|']
        for m in c['missing_race_defaults']:
            L.append('| %s | %s | %s |' % (m['race'], m['field'], m['design']))
    else:
        L.append('None: every race default resolves to a design.')
    L += ['', '## Modules no tech in this content root unlocks', '',
          'The module file exists but nothing on the research tree leads to it, so every design '
          'that mounts it is unbuildable for every race. %d modules, across %d designs.'
          % (len(c['dead_modules']), len({n for v in c['dead_modules'].values() for n in v})), '']
    if c['dead_modules']:
        L += ['| module UID | designs mounting it |', '|---|---:|']
        for uid, names in sorted(c['dead_modules'].items(), key=lambda kv: -len(kv[1]))[:30]:
            L.append('| %s | %d |' % (uid, len(names)))
        if len(c['dead_modules']) > 30:
            L += ['', '…and %d more.' % (len(c['dead_modules']) - 30)]
    L += ['', '## Module UIDs that do not exist at all', '']
    if c['undefined_modules']:
        L += ['| module UID | designs referencing it |', '|---|---:|']
        for uid, names in sorted(c['undefined_modules'].items(), key=lambda kv: -len(kv[1])):
            L.append('| %s | %d |' % (uid, len(names)))
    else:
        L.append('None: every module UID a design references is defined.')
    L += ['', '## Hulls with no tech unlocking them', '']
    if c['hulls_without_tech']:
        L.append('%d hulls are defined but no technology in the tree unlocks them:' % len(c['hulls_without_tech']))
        L.append('')
        L += ['| hull | role | style |', '|---|---|---|']
        for h in c['hulls_without_tech']:
            L.append('| %s | %s | %s |' % (h['hull'], h['role'], h['style']))
    else:
        L.append('None: every hull has an unlocking tech.')
    L += ['', '## Duplicate design names', '']
    if c['duplicate_names']:
        for n, files in sorted(c['duplicate_names'].items()):
            L.append('- **%s**: %s' % (n, ', '.join(files)))
    else:
        L.append('None.')
    L += ['', '## Role coverage', '', '| role | designs |', '|---|---:|']
    for r, n in sorted(d['role_totals'].items(), key=lambda kv: -kv[1]):
        L.append('| %s | %d |' % (r, n))
    if c['scan_errors']:
        L += ['', '## Scan errors', '']
        for e in c['scan_errors']:
            L.append('- `%s`: %s' % (e.get('folder'), e.get('error')))
    L += ['']
    open(path, 'w').write('\n'.join(L))


if __name__ == '__main__':
    main()
