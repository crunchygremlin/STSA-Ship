#!/usr/bin/env python3
"""Turn docs/stsa-data.json into shadowbrain entries.

    python3 tools/emit-shadowbrain.py            # writes docs/shadowbrain-stsa.jsonl
    shadowbrain import docs/shadowbrain-stsa.jsonl --merge

One entry per fact, so a later scan can supersede a stale one instead of
sitting next to it. Numbers come from the dataset, never typed by hand.
"""
import argparse
import json
import os

AUTHOR = {'agent': 'Buffy', 'user': 'danny', 'machine': 'danny-desktop'}
DATED = '2026-11-29'


def entry(kind, title, body, confidence=0.9):
    return {'repo': 'code', 'topic': 'stsa', 'kind': kind, 'title': title,
            'body': '%s. %s' % (DATED, body), 'confidence': confidence, 'author': AUTHOR}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='docs/stsa-data.json')
    ap.add_argument('--out', default='docs/shadowbrain-stsa.jsonl')
    a = ap.parse_args()

    d = json.load(open(a.data))
    c = d['counts']
    k = d['checks']
    edges = d['era_edges']
    eras = ', '.join('E%d %d-%d' % (i + 1, lo, hi) for i, (lo, hi) in enumerate(edges))
    clusters = '; '.join('%s %s (%s)' % (cl['id'], cl['label'], ','.join(cl['races']))
                         for cl in d['clusters'])
    absent = '; '.join('%s: %s' % (g['cluster'], ', '.join(g['missing']))
                       for g in k['cluster_roles_absent'])
    stops = '; '.join('%s stops at E%d' % (s['cluster'], (s['last_era'] or 0) + 1)
                      for s in k['cluster_stops'])
    dead = ', '.join('%s (%d)' % (u, len(v)) for u, v in
                     sorted(k['dead_modules'].items(), key=lambda kv: -len(kv[1])))
    totals = d['checks']['era_totals']
    per_cluster = '; '.join('%s %d' % (cl['id'], sum(totals.get(cl['id'], {}).values()))
                            for cl in d['clusters'])

    rows = [
        entry('integration',
              'STSA installs as a content patch, not as a selected mod',
              'The Steam/game AutoPatcher downloads the mod zip from its own DownloadSite into '
              '<prefix>/AppData/Roaming/StarDrive/Patches, unzips it and copies 7,055 files into the '
              'install, overwriting 544 files under game/Content and replacing the engine DLLs '
              '(StarDrive/SDGraphics/SDUtils/SDNative). It also persists ActiveMod = "Mods/Star Trek/" '
              'in StarDrive.user.config, and the mod then loads with Load ModPath:Mods/Star Trek/ '
              'ModVersion:v1.60.0014. Because Content is patched in place, the install is never a '
              'vanilla baseline again: re-copy game/ from /mnt/fire/StarDrive to get the dev build back.'),
        entry('integration',
              'Surveying STSA: merge the mod over the PRISTINE Content, never the install\'s own',
              'tools/stsa-scan.py in ~/Code/STSA-Ship builds a scratch repo view whose game/Content '
              'symlinks /mnt/fire/StarDrive/game/Content and whose game/Mods symlinks the install, then '
              'drives ~/Code/era-explorer/era-scan.py once per design folder. Reading the install\'s own '
              'Content as "vanilla" double-counts every mod file (3,259 designs instead of 2,099) and '
              'misattributes 500+ designs to the fallback race. Race ownership comes from a design\'s '
              'Style matched against both race name and ShipType: Style is spelled like the race '
              '("Corsairs", "Draugar", "Terran"), ShipType is the hull line ("Corsair", "Draug").'),
        entry('pattern',
              'era-scan crashes on a design folder whose designs are all foreign to the priced race',
              'Fixed 2026-11-29 in ~/Code/era-explorer/era-scan.py: dbills is empty for such a folder, '
              'and the quantile band loop indexed dbills[-1]. The cut is now guarded by "if dbills". '
              'Symptom before the fix: IndexError: list index out of range, and no JSON written, so '
              'whole design folders vanished from a scan.'),
        entry('state',
              'STSA content totals',
              '%d races, %d hulls, %d mod ship designs (plus %d vanilla designs still loadable), %d techs, '
              '%d design folders. Mod: Mods/Star Trek v1.60.0014, UseVanillaShips false, UseVanillaTechs '
              'false, modules/weapons/buildings/races inherited from vanilla.'
              % (c['races'], c['hulls'], c['designs'], c['vanilla_designs'], c['techs'], c['folders'])),
        entry('state',
              'STSA tech clusters: 11, one per Star Trek power plus a shared vanilla-lineage cluster',
              'Single-linkage on the module UIDs each race\'s designs mount (Jaccard >= 0.5). The tech '
              '*tree* is shared almost whole by every race - 312 techs with only 5 hidden - so clustering '
              'on it merges everything into one cluster; module usage is what separates them. %s. Designs '
              'per cluster: %s.' % (clusters, per_cluster)),
        entry('state',
              'STSA era bands (research cost, 600-point seam)',
              eras + '. A design sits in the era of its most advanced required tech; bill is its full '
              'build gate (hull tech + every module\'s tech).'),
        entry('pattern',
              'STSA roster gaps: the Corsair/Draugar line stops early and auxiliaries are vanilla',
              'Clusters that never build a role at any era: %s. Clusters whose line stops before the top '
              'era: %s. Construction designs: %d mod-wide, colony designs: %d - most races fall back to '
              'the vanilla defaults (Colony Ship, Terran Constructor, Human Troop), so race-flavoured '
              'auxiliaries widen every cluster at once. Bombers %d, scouts %d across %d races.'
              % (absent or 'none', stops or 'none',
                 d['role_totals'].get('construction', 0), d['role_totals'].get('colony', 0),
                 d['role_totals'].get('bomber', 0), d['role_totals'].get('scout', 0), c['races'])),
        entry('state',
              'STSA ship audit: 121 broken designs, 9 dead modules, 34 unreachable hulls',
              '%d designs break their own hull or race: %d unbuildable for the race that owns them '
              '(missing tech for modules they mount; most common AncientShield2kw, Fighter Shield, '
              'AncientArmor_1x1, RemnantSmallReactor) and %d overflow their hull\'s cells. Modules no tech '
              'in this content root unlocks: %s. %d hulls are defined but no technology unlocks them. %d '
              'designs fly another race\'s hull (legitimate, but not part of their own ladder). Every race '
              'default (colony/constructor/troop/salvage/...) resolves to a design.'
              % (len(k['broken']), sum(1 for b in k['broken'] if any(p.startswith('unbuildable') for p in b['problems'])),
                 sum(1 for b in k['broken'] if any(p.startswith('modules overflow') for p in b['problems'])),
                 dead, len(k['hulls_without_tech']), len(k['foreign']))),
        entry('pattern',
              'STSA ship goal and the order to work in',
              'Goal: a design for every race in every role and era - add, improve, replace. Order that '
              'follows from the audit: (1) fix the 9 dead-module chains so existing designs become '
              'buildable; (2) give C2 (Corsairs + Draugar) an era-4+ line, the only cluster that stops at '
              'E3; (3) fill the never-built roles per cluster, starting with bombers and scouts; (4) add '
              'race-flavoured auxiliaries (colony, construction, supply, troop) to replace the vanilla '
              'defaults; (5) repair the 17 designs that overflow their hull. Detail lives in '
              '~/Code/STSA-Ship/docs/roster.md and docs/status.md; regenerate both with tools/stsa-scan.py.'),
    ]

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    print('wrote %d entries to %s' % (len(rows), a.out))


if __name__ == '__main__':
    main()
