#!/usr/bin/env python3
"""Lay out a .design for the Star Trek: Shattered Alliance mod, or inspect its content.

    python3 tools/stsa-pack.py --list hulls --style Klingon
    python3 tools/stsa-pack.py --list modules --grep Torpedo
    python3 tools/stsa-pack.py spec.json

Why this exists: `combat-data/tools/mkdesign.py` hardcodes `/mnt/fire/StarDrive` and
reads a catalogue dumped from vanilla content, so it cannot see STSA modules or hulls.
This reads the same XML the game loads — vanilla `Content` first, the mod's
`ShipModules`/`Hulls` over it — and writes a design the mod can load.

Order, which is what makes a ship work:

  1. power plants, inside
  2. engines, aft
  3. weapons, shields, hangars and command, biggest first
  4. a conduit network from the plants to everything that draws power, laid while
     there are still free cells to thread (armour comes after, so it cannot block it)
  5. armour into whatever is left, and a second power pass that may pull 1x1 plating
     if some mount ended up with no line

A spec is JSON:

    {
      "name": "Qeh'Ral Class carrier mk1",
      "hull": "Klingon/Kling_QehRal",
      "role": "carrier",
      "style": "Klingon",
      "folder": "klingons",
      "modules": [["Kling_DisruptorBeamMk3", 6], ["PowerSolar", 6]]
    }
"""
import argparse
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET

DEFAULT_REPO = 'stardrives/stardrive1'
DEFAULT_MOD = 'Star Trek'
DEFAULT_VANILLA = '/mnt/fire/StarDrive'


def text(node, tag, default=''):
    e = node.find(tag)
    return default if e is None or e.text is None else e.text.strip()


def num(node, tag, default=0.0):
    try:
        return float(text(node, tag) or default)
    except ValueError:
        return float(default)


def merged(vanilla, mod_dir, rel):
    out = {}
    for f in glob.glob(os.path.join(vanilla, rel, '**', '*.xml'), recursive=True):
        out[os.path.splitext(os.path.basename(f))[0].lower()] = f
    for f in glob.glob(os.path.join(mod_dir, rel, '**', '*.xml'), recursive=True):
        out[os.path.splitext(os.path.basename(f))[0].lower()] = f
    return out


def read_weapons(vanilla, mod_dir):
    out = {}
    for f in merged(vanilla, mod_dir, 'Weapons').values():
        try:
            r = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        uid = text(r, 'UID')
        if uid:
            out[uid] = {'powerfire': num(r, 'PowerRequiredToFire'),
                        'ordfire': num(r, 'OrdinanceRequiredToFire')}
    return out


def read_modules(vanilla, mod_dir, weapons):
    out = {}
    for f in merged(vanilla, mod_dir, 'ShipModules').values():
        try:
            r = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        uid = text(r, 'UID')
        if not uid:
            continue
        wuid = text(r, 'WeaponType')
        w = weapons.get(wuid, {})
        out[uid] = {
            'uid': uid,
            'type': text(r, 'ModuleType', 'Other'),
            'restrict': text(r, 'Restrictions') or 'IOE',
            'w': int(num(r, 'XSize', 1) or 1),
            'h': int(num(r, 'YSize', 1) or 1),
            'cost': num(r, 'Cost'),
            'mass': num(r, 'Mass'),
            'hp': num(r, 'HealthMax'),
            'power': num(r, 'PowerDraw'),
            'weapon': wuid if w else '',
            'powerfire': w.get('powerfire', 0.0),
            'ordfire': w.get('ordfire', 0.0),
        }
    return out


def read_hulls(vanilla, mod_dir):
    out = {}
    for base in (os.path.join(vanilla, 'Hulls'), os.path.join(mod_dir, 'Hulls')):
        for f in glob.glob(os.path.join(base, '**', '*.hull'), recursive=True):
            head, grid, in_slots = {}, [], False
            for line in open(f, encoding='utf-8-sig', errors='replace'):
                if not in_slots:
                    if '=' in line and not line.startswith(('#', ' ', '\t')):
                        k, _, v = line.partition('=')
                        head[k.strip()] = v.strip()
                    elif line.strip() == 'Slots':
                        in_slots = True
                    continue
                if line.strip():
                    grid.append([c.strip() for c in line.rstrip('\n').split('|')])
            name = head.get('HullName')
            if not name or not grid:
                continue
            w, h = (int(v) for v in head.get('Size', '0,0').split(','))
            out[name] = {
                'name': name, 'role': head.get('Role', ''), 'style': head.get('Style', ''),
                'size': (w, h), 'grid': grid,
                'cells': sum(1 for row in grid for c in row if c.strip('_ ')),
            }
    return out


# ---------------------------------------------------------------- geometry
def letters(cell):
    return {c for c in cell if c in 'IOE'}


def accepts(cell, need):
    ls = letters(cell)
    if not ls:
        return False
    if need >= {'I', 'O', 'E'}:
        return True
    return bool(ls & need)


def rect(x, y, w, h):
    return [(yy, xx) for yy in range(y, y + h) for xx in range(x, x + w)]


def disc(x, y, w, h, radius):
    x0, x1, y0, y1 = x, x + w - 1, y, y + h - 1
    out = set()
    for yy in range(y0 - radius, y1 + radius + 1):
        for xx in range(x0 - radius, x1 + radius + 1):
            dx = max(x0 - xx, 0, xx - x1)
            dy = max(y0 - yy, 0, yy - y1)
            if dx * dx + dy * dy <= (radius + 0.25) ** 2:
                out.add((yy, xx))
    return out


def placement_cost(mtype, grid, x, y, w, h):
    rows = len(grid)
    ynorm = (y + h / 2.0) / rows
    outer = inner = 0
    for yy, xx in rect(x, y, w, h):
        ls = letters(grid[yy][xx])
        outer += 'O' in ls
        inner += 'I' in ls
    area = float(w * h)
    out_frac, in_frac = outer / area, inner / area
    if mtype == 'Armor':
        return 1.6 * (1 - out_frac) + 1.2 * ynorm
    if mtype == 'Engine':
        # An engine cell takes nothing but an engine, so a plant can only be fitted in a
        # neighbouring hull cell. Engines that sit in a solid block of `E` cells can never
        # be powered; this pulls them to the inner edge, where plating is next door.
        near = set()
        for yy, xx in rect(x, y, w, h):
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    cy, cx = yy + dy, xx + dx
                    if 0 <= cy < len(grid) and 0 <= cx < len(grid[0]) \
                            and 'O' in letters(grid[cy][cx]):
                        near.add((cy, cx))
        o_frac = min(1.0, len(near) / float(w + h + 2))
        return 1.5 * (1 - out_frac) + 1.4 * (1 - ynorm) + 1.5 * (1 - o_frac)
    if mtype == 'PowerPlant':
        return 1.0 * (1 - in_frac)
    if mtype == 'PowerConduit':
        return 1.0 * (1 - in_frac) + 3.0 * out_frac
    if mtype in ('Turret', 'Weapon'):
        return 1.2 * (1 - out_frac) + 0.7 * abs(ynorm - 0.38)
    return 0.8 * (1 - in_frac)


def pack(spec, modules, hull):
    grid = hull['grid']
    rows, cols = len(grid), len(grid[0])
    occupied = [[False] * cols for _ in range(rows)]
    slots, unplaced = [], []

    order = []
    for uid, count in spec['modules']:
        if uid not in modules:
            raise SystemExit('unknown module %r' % uid)
        if uid == 'PowerConduit':
            continue
        order += [modules[uid]] * int(count)

    def free(x, y, w, h, need):
        if x < 0 or y < 0 or x + w > cols or y + h > rows:
            return False
        return all(accepts(grid[yy][xx], need) and not occupied[yy][xx]
                   for yy, xx in rect(x, y, w, h))

    def best(m):
        need = set(m['restrict']) & set('IOE')
        bestc, bestpos = None, None
        for y in range(rows):
            for x in range(cols):
                if not free(x, y, m['w'], m['h'], need):
                    continue
                c = placement_cost(m['type'], grid, x, y, m['w'], m['h'])
                if bestc is None or c < bestc:
                    bestc, bestpos = c, (x, y)
        return bestpos

    def place(m):
        pos = best(m)
        if pos is None:
            unplaced.append(m)
            return False
        x, y = pos
        for yy, xx in rect(x, y, m['w'], m['h']):
            occupied[yy][xx] = True
        slots.append([x, y, m])
        return True

    def stage(group):
        for m in group:
            place(m)

    def needs_power(m):
        return (m['type'] == 'Engine' or m['power'] > 0
                or (m['weapon'] and (m['powerfire'] > 0 or m['ordfire'] > 0)))

    command = {'Bridge', 'CIC', 'Cockpit', 'SubspaceSensors', 'Sensor1x2'}
    plants = [m for m in order if m['type'] == 'PowerPlant']
    engines = [m for m in order if m['type'] == 'Engine']
    armour = [m for m in order if m['type'] == 'Armor']
    rest = [m for m in order if m['type'] not in ('PowerPlant', 'Engine', 'Armor')]
    rest.sort(key=lambda m: (0 if m['uid'] in command else 1, -(m['w'] * m['h']), -m['cost']))

    # Power the ship the way the mod's own designs do: a 1x1 `PowerSolar` beside anything
    # that would otherwise be dark, not a conduit trunk. A plant lights every cell within
    # one, so a plant in the next hull cell powers a mount - and fitting it at the moment
    # the mount goes in means the cell is still free. Done at the end, the hull is full and
    # the mount stays dark.
    plant_uids = spec.get('plants', ['PowerSolar', 'BosonTransmiter'])
    plant_list = [modules[u] for u in plant_uids if u in modules]
    if not plant_list:
        raise SystemExit('none of the plant modules exist: %s' % ', '.join(plant_uids))
    conduits = 0

    def lit_now():
        lit = set()
        for x, y, m in slots:
            if m['type'] == 'PowerPlant':
                lit |= disc(x, y, m['w'], m['h'], 1)
        return lit

    def ensure_power(m, x, y):
        if not needs_power(m) or set(rect(x, y, m['w'], m['h'])) & lit_now():
            return True
        for yy, xx in sorted(disc(x, y, m['w'], m['h'], 1)):
            if not (0 <= yy < rows and 0 <= xx < cols):
                continue
            for plant in plant_list:
                if not accepts(grid[yy][xx], set(plant['restrict']) & set('IOE')):
                    continue
                if not occupied[yy][xx]:
                    occupied[yy][xx] = True
                    slots.append([xx, yy, plant])
                    return True
                i = next((k for k, s in enumerate(slots) if (s[0], s[1]) == (xx, yy)), None)
                if i is not None:
                    om = slots[i][2]
                    if om['type'] == 'Armor' and (om['w'], om['h']) == (1, 1):
                        slots[i] = [xx, yy, plant]
                        return True
        return False

    dark = []

    def place_powered(m):
        pos = best(m)
        if pos is None:
            unplaced.append(m)
            return
        x, y = pos
        for yy, xx in rect(x, y, m['w'], m['h']):
            occupied[yy][xx] = True
        slots.append([x, y, m])
        if not ensure_power(m, x, y):
            dark.append(m['uid'])

    stage(plants)
    for m in engines + rest:
        place_powered(m)
    stage(armour)
    for x, y, m in list(slots):
        if needs_power(m) and not (set(rect(x, y, m['w'], m['h'])) & lit_now()):
            if not ensure_power(m, x, y):
                dark.append(m['uid'])
    if dark:
        print('WARN unpowered: ' + ', '.join(sorted(set(dark))))
    if spec.get('verbose'):
        print('  plants fitted:', sum(1 for s in slots if s[2]['uid'] in plant_uids))
    if unplaced:
        print('SKIPPED: ' + ', '.join('%s x%d' % (u, n) for u, n in
                                      sorted({m['uid']: sum(1 for x in unplaced if x['uid'] == m['uid'])
                                              for m in unplaced}.items())))
    return slots, conduits


def write(spec, slots, hull):
    w, h = hull['size']
    centre = next(((x, y) for y, row in enumerate(hull['grid'])
                   for x, c in enumerate(row) if 'C' in c), None)
    if centre is None:
        raise SystemExit('hull has no grid centre (C)')
    uids = []
    for _, _, m in slots:
        if m['uid'] not in uids:
            uids.append(m['uid'])
    out_dir = spec['out_dir']
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, spec['name'] + '.design')
    lines = [
        'Version=1', 'Name=' + spec['name'], 'Hull=' + spec['hull'],
        'Role=' + spec.get('role', 'frigate'), 'ModName=Star Trek',
        'Style=' + spec.get('style', 'Terran'), 'Size=%d,%d' % (w, h),
        'GridCenter=%d,%d' % centre, 'DefaultAIState=DoNothing',
        'DefaultCombatState=' + spec.get('combatState', 'ShortRange'),
        'ShipCategory=Unclassified', 'HangarDesignation=General',
        'IsShipyard=false', 'IsOrbitalDefense=false',
        'IsCarrierOnly=' + ('true' if spec.get('carrierOnly') else 'false'),
        '# Maps module UIDs to Index, first UID has index 0',
        'ModuleUIDs=' + ';'.join(uids), 'Modules=%d' % len(slots),
    ]
    for x, y, m in slots:
        line = '%d,%d;%d' % (x, y, uids.index(m['uid']))
        if (m['w'], m['h']) != (1, 1):
            line += ';%d,%d' % (m['w'], m['h'])
        lines.append(line)
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    used = len({c for x, y, m in slots for c in rect(x, y, m['w'], m['h'])})
    print('%s\n  %d modules, %d/%d cells, cost %.0f, hp %.0f'
          % (path, len(slots), used, hull['cells'],
             sum(m['cost'] for _, _, m in slots), sum(m['hp'] for _, _, m in slots)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', nargs='?')
    ap.add_argument('--repo', default=DEFAULT_REPO)
    ap.add_argument('--mod', default=DEFAULT_MOD)
    ap.add_argument('--vanilla', default=DEFAULT_VANILLA)
    ap.add_argument('--list', choices=['hulls', 'modules'])
    ap.add_argument('--style')
    ap.add_argument('--grep')
    a = ap.parse_args()

    vanilla = os.path.join(os.path.abspath(a.vanilla), 'game', 'Content')
    mod_dir = os.path.join(os.path.abspath(a.repo), 'game', 'Mods', a.mod)
    if not os.path.isdir(mod_dir):
        sys.exit('no mod folder at ' + mod_dir)
    weapons = read_weapons(vanilla, mod_dir)
    modules = read_modules(vanilla, mod_dir, weapons)
    hulls = read_hulls(vanilla, mod_dir)

    if a.list == 'modules':
        for m in sorted(modules.values(), key=lambda m: (m['type'], m['uid'])):
            if a.grep and a.grep.lower() not in (m['uid'] + ' ' + m['type']).lower():
                continue
            print('%-42s %-15s %dx%d %-4s cost %6.0f pow %5.0f hp %8.0f'
                  % (m['uid'], m['type'], m['w'], m['h'], m['restrict'],
                     m['cost'], m['power'], m['hp']))
        return
    if a.list == 'hulls':
        for h in sorted(hulls.values(), key=lambda h: (h['style'], h['role'], h['name'])):
            if a.style and h['style'].lower() != a.style.lower():
                continue
            print('%-42s %-12s %-10s %5d cells' % (h['name'], h['style'], h['role'], h['cells']))
        return
    if not a.spec:
        sys.exit('give a spec JSON or --list')
    spec = json.load(open(a.spec))
    if spec['hull'] not in hulls:
        sys.exit('unknown hull %r' % spec['hull'])
    hull = hulls[spec['hull']]
    spec.setdefault('out_dir', os.path.join(mod_dir, 'ShipDesigns', spec.get('folder', 'klingons')))
    slots, conduits = pack(spec, modules, hull)
    write(spec, slots, hull)


if __name__ == '__main__':
    main()
