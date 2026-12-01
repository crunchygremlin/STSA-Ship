#!/usr/bin/env python3
"""Make a stardrive install able to fly STSA ships headless.

The arena (`combat-data/tools/install-arena.sh`) loads whatever sits in
`<root>/game/Content`; it never activates the mod. The mod keeps its hulls,
modules and weapons outside `Content`, and its hulls point at a literal
`mod Model/` directory inside the mod root. So the install has to be given a
merged content tree before it can be flown.

    python3 tools/arena-content.py stardrives/stardrive1
    python3 tools/arena-content.py stardrives/stardrive2 --prune

What it does, per directory:

  Hulls, ShipModules, Weapons, Technology, Races, Buildings, Model
      copy every mod file over `game/Content/<dir>`, preserving paths, with
      hard links where the filesystem allows it (installs are on the same
      volume as the mod) and a real copy otherwise.

      A mod file is skipped when its *basename* collides case-insensitively
      with a vanilla basename but is not an exact-name override. The loaders
      index by file name (`UniqueFileSet`), so `Weapons/Missiles/EMPTorpedo.xml`
      and vanilla `Weapons/Special/EmpTorpedo.xml` are one file to the game and
      `EmpTorpedo` silently never registers. Exact-name overrides are kept,
      because those are the mod's intended replacements.

  mod Model
      linked in as `Content/mod Model`, which is the path the hull files ask
      for (`ModelPath=mod Model/Terran/Hunter/Fed_Akira`).

  ShipDesigns
      added the same way; names are the arena's addressing, so a skipped
      design would be a missing opponent.

`--prune` only removes offending files already merged into the install; it is
what cleans up an install that was merged before this rule existed. Run it
before a merge or on its own, it is idempotent either way.
"""
import argparse
import os
import shutil
import sys

VANILLA = '/mnt/fire/StarDrive'
# Content trees the mod adds to and the loader needs to reach the arena: the ships
# themselves, and the two things that fail first once a mod race exists at all -
# its race file and the diplomacy dialogs that file names.
DIRS = ['Hulls', 'ShipModules', 'Weapons', 'Technology', 'Races', 'Buildings',
        'Model', 'ShipDesigns', 'DiplomacyDialogs']


def walk_files(root):
    for dirpath, _, names in os.walk(root):
        for name in names:
            yield os.path.join(dirpath, name)


def relpaths(root):
    """Every file's path below root, casefolded, with the exact spellings in use.

    The whole path, not the file name: STSA ships `Hulls/terran/Shuttle.hull`
    next to vanilla `Hulls/Terran/Shuttle.hull`, and both declare the same
    `HullName`. Two hull files with one name make the hull list ambiguous and
    every design on it fails to build a template.
    """
    names = {}
    for path in walk_files(root):
        rel = os.path.relpath(path, root)
        names.setdefault(rel.casefold(), set()).add(rel)
    return names


def basenames(root):
    names = {}
    for path in walk_files(root):
        name = os.path.basename(path)
        names.setdefault(name.casefold(), set()).add(name)
    return names


def rule_allows(rel, spanned):
    """An exact match is the mod's replacement; a case twin is a collision.

    Two twins matter, and they are different bugs:

      * the file name, anywhere in the tree - weapons and ship modules are indexed
        by file name, so `Weapons/Missiles/EMPTorpedo.xml` and
        `Weapons/Special/EmpTorpedo.xml` cannot both register;
      * the path below the content dir - `terran/Shuttle.hull` next to
        `Terran/Shuttle.hull` is two hull files declaring `Terran/Shuttle`.
    """
    name = os.path.basename(rel)
    for key, table in ((rel, spanned['paths']), (name, spanned['names'])):
        spellings = table.get(key.casefold())
        if spellings and key not in spellings:
            return False
    return True


def link_or_copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        os.link(src, dst)
        return 'linked'
    except OSError:
        shutil.copy2(src, dst)
        return 'copied'


def prune(install, content, vanilla_names, dirs):
    """Delete case twins of vanilla files from an already-merged Content tree.

    Content is not ours alone: STSA's own patcher merged ~544 mod files into it
    before this tool ran, so a colliding file can be there without us putting it
    there. Anything whose basename matches a vanilla basename case-insensitively
    but is not spelled the same way is the one the loader may pick instead.
    """
    pruned = []
    for d in dirs:
        root = os.path.join(content, d)
        if not os.path.isdir(root):
            continue
        for path in walk_files(root):
            rel = os.path.relpath(path, root)
            if not rule_allows(rel, vanilla_names.get(d, {'paths': {}, 'names': {}})):
                os.remove(path)
                pruned.append(os.path.relpath(path, content))
    return pruned


def fix_weapon_types(content, vanilla_names):
    """Point a module's <WeaponType> at the spelling that actually loads.

    Weapon UIDs are the file names, and the loader builds one map keyed by that
    file name, so `Weapons/Special/EmpTorpedo.xml` and
    `Weapons/Missiles/EMPTorpedo.xml` cannot both register: one is dropped and
    the surviving key is the one every module has to name. STSA's own modules
    were written against a loader that kept both.

    Returns the list of (file, old, new) rewrites.
    """
    weapons = {}
    root = os.path.join(content, 'Weapons')
    for path in walk_files(root):
        if path.endswith('.xml'):
            stem = os.path.splitext(os.path.basename(path))[0]
            weapons.setdefault(stem.casefold(), set()).add(stem)

    fixed = []
    mods = os.path.join(content, 'ShipModules')
    for path in walk_files(mods):
        if not path.endswith('.xml'):
            continue
        try:
            body = open(path, 'rb').read().decode('utf-8-sig', 'replace')
        except OSError:
            continue
        start = body.find('<WeaponType>')
        if start < 0:
            continue
        end = body.find('</WeaponType>', start)
        if end < 0:
            continue
        old = body[start + len('<WeaponType>'):end].strip()
        if not old:
            continue
        exact = weapons.get(old.casefold())
        if not exact or old in exact:
            continue
        # One of the pair is dropped by the loader and the map is case-sensitive,
        # so aim at the spelling the merged tree registered. With a case pair there
        # is no warning to read the choice out of, and the game's own content is
        # spelled upper-case-first in the survivor (EMPTorpedo), so sort and take it.
        new = sorted(exact)[0]
        body = body[:start + len('<WeaponType>')] + new + body[end:]
        open(path, 'wb').write(body.encode('utf-8'))
        fixed.append((os.path.relpath(path, content), old, new))
    return fixed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('install', help='e.g. stardrives/stardrive1')
    ap.add_argument('--prune', action='store_true', help='only delete collisions already merged')
    ap.add_argument('--vanilla', default=VANILLA)
    a = ap.parse_args()

    install = os.path.abspath(a.install)
    game = os.path.join(install, 'game')
    content = os.path.join(game, 'Content')
    mod = os.path.join(game, 'Mods', 'Star Trek')
    if not os.path.isdir(mod):
        sys.exit(f'no mod at {mod}')
    if not os.path.isdir(content):
        sys.exit(f'no content at {content}')

    # Per directory, not per tree: `ShipModules/Weapons/Missiles/EMPTorpedo.xml`
    # legitimately exists in vanilla and must not make the mod's *weapon*
    # `Weapons/Missiles/EMPTorpedo.xml` look like a spelling vanilla already has.
    vanilla_names = {}
    for d in DIRS:
        root = os.path.join(a.vanilla, 'game', 'Content', d)
        vanilla_names[d] = {'paths': relpaths(root), 'names': basenames(root)}

    if a.prune:
        removed = prune(install, content, vanilla_names, DIRS)
        for rel in removed:
            print(f'  prune {rel}')
        print(f'{os.path.basename(install)}: pruned={len(removed)}')
        return

    fixed = fix_weapon_types(content, vanilla_names)
    for rel, old, new in fixed:
        print(f'  weapontype {rel}: {old} -> {new}')

    added = present = skipped = 0
    for d in DIRS:
        src_root = os.path.join(mod, d)
        if not os.path.isdir(src_root):
            continue
        for src in walk_files(src_root):
            rel = os.path.relpath(src, src_root)
            dst = os.path.join(content, d, rel)
            if not rule_allows(rel, vanilla_names.get(d, {})):
                skipped += 1
                continue
            if os.path.exists(dst):
                present += 1
                continue
            link_or_copy(src, dst)
            added += 1

    # the mod's model tree, addressed by hull files as "mod Model/..."
    src_models = os.path.join(mod, 'mod Model')
    dst_models = os.path.join(content, 'mod Model')
    if os.path.isdir(src_models):
        if not os.path.isdir(dst_models):
            try:
                shutil.copytree(src_models, dst_models, copy_function=os.link)
            except OSError:
                shutil.copytree(src_models, dst_models)
        models = sum(len(f) for _, _, f in os.walk(dst_models))
    else:
        models = 0

    print(f'{os.path.basename(install)}: added={added} already={present} '
          f'collisions_skipped={skipped} mod-models={models}')


if __name__ == '__main__':
    main()
