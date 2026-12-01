# STSA-Ship

Ship work for **Star Trek: Shattered Alliance**, a StarDrive mod, with the vanilla
game kept usable alongside it.

The game tree `/mnt/fire/StarDrive` stays vanilla and is the canonical source
checkout. Everything modded lives here, in throwaway installs.

## Status

Surveyed 2026-11-29 from the installed mod (`Mods/Star Trek` v1.60.0014), merged
over the pristine vanilla content.

| | |
|---|---|
| races | 21 |
| hulls | 352 |
| designs | 2,099 mod (+1,791 vanilla loadable) |
| techs | 319 |
| tech clusters | 11 |
| eras | 6 |
| broken designs | 121 — 104 unbuildable for their own race, 17 over their hull's cells |
| designs on another race's hull | 158 |
| hulls no tech unlocks | 34 |
| modules no tech unlocks | 9 |
| races with a missing essential default | 0 |

Full detail: [`docs/roster.md`](docs/roster.md) (clusters x eras, gaps) and
[`docs/status.md`](docs/status.md) (the checks). Raw dataset:
`docs/stsa-data.json`.

**Status page:** https://crunchygremlin.github.io/STSA-Ship/ — the same survey as
one page, rendered from the dataset by `tools/build-page.py`. The Klingon weapon-type
tracker (four groups, their best ships, and the fights between them) is
[klingon.html](https://crunchygremlin.github.io/STSA-Ship/klingon.html), built from
`specs/klingon-clusters.json` by `tools/build-cluster-page.py`.

**Lines and plans:** [lines.html](https://crunchygremlin.github.io/STSA-Ship/lines.html)
— preliminary results per race: the Klingon line built and flown
([roster](https://crunchygremlin.github.io/STSA-Ship/klingon-line.html), 35 ships),
StarFleet's 15-step plan, and the era-4 fillers for Cardassia, Dominion and vulcan.
The Klingon ships download as one archive,
[packs/stsa-klingon-line.zip](https://crunchygremlin.github.io/STSA-Ship/packs/stsa-klingon-line.zip),
with a README on installing them and replacing the mod's own Klingon roster
(`specs/pack-readme.md`, packed by `tools/build-pack.sh`).

### What needs work

- **The Corsair/Draugar line stops at era 3.** Every other cluster reaches the
  top era (21,000 research); C2 has nothing past 13,000. That is the one cluster
  with no clear continuation.
- **Auxiliaries are almost all vanilla.** Only 9 construction designs and 21
  colony designs exist mod-wide, and most races rely on the vanilla defaults
  (`Colony Ship`, `Terran Constructor`, `Human Troop`). Adding race-flavoured
  auxiliaries is the cheapest way to widen every cluster at once.
- **Bombers and scouts are thin.** 15 bombers and 28 scouts across 21 races;
  6 clusters have no bomber at all.
- **Nine modules are dead tech** — `Raider Bay`, `MeteorPart`, `Pirate Inhibitor`,
  `PirateAssaultBay`, `CombatEngine_2x2`, `SalvageCargo1x1/2x2`, and two `TEST_*`
  leftovers. Designs mount them; nothing can unlock them.
- **34 hulls have no unlocking tech**, so they are unreachable in play.
- **104 designs mount modules their own race cannot research** (the common ones:
  `AncientShield2kw`, `Fighter Shield`, `AncientArmor_1x1`, `RemnantSmallReactor`).

The goal is a design for every race in every role and era: add, improve, replace.

## Layout

    designs/            the work product: .design files, exported out of the installs
    specs/              arena specs for STSA matchups
    docs/               index.html (the status page), roster.md, status.md, stsa-data.json
    tools/              launch.sh, sync-designs.sh, stsa-scan.py, build-page.py
    stardrives/         install copies, gitignored and disposable
      stardrive1/game     copy of /mnt/fire/StarDrive/game, modded
      stardrive1/prefix   private Wine prefix, carries its own .NET
      stardrive1/saves    this install's Documents

## Running

Launch an install (one Wine prefix each, or two instances race on the config):

    tools/launch.sh 1

Re-run the survey after any content change:

    python3 tools/stsa-scan.py --repo stardrives/stardrive1 --mod "Star Trek" --out docs

It merges the mod over `/mnt/fire/StarDrive/game/Content` (the *pristine* tree —
the install's own Content is already patched by STSA, so reading that counts
every mod file twice) and reuses `~/Code/era-explorer/era-scan.py` for anything
that needs the tech graph.

Re-render the status page after a scan (Pages serves `docs/` from `main`):

    python3 tools/build-page.py

Export designs made in the yard into `designs/`:

    tools/sync-designs.sh 1

## Rules

- `/mnt/fire/StarDrive` is never modified from here: no mod files, no STSA
  designs. Vanilla testing depends on it.
- `stardrives/` is never committed. Designs are copied into `designs/` by
  `tools/sync-designs.sh`, and those are what gets committed.
- The game writes new designs into the prefix (`Saved Designs`) and into
  `game/Content/ShipDesigns/Prototypes`, both inside a gitignored copy. Sync
  before trusting that the work is saved.
