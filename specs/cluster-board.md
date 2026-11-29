# Cluster build board

Examination of the mod as shipped (2,099 designs, 21 races, 352 hulls), from
`docs/stsa-data.json`, plus the tech files. This is the map for building: what each
cluster already has, what is dead, and what to build next.

Regenerate the numbers with `tools/stsa-scan.py` + `tools/build-page.py`; do not quote
this page after content changes.

## What exists

Buildable designs only (broken = unbuildable for its own race, or over its hull's cells).

| cluster | races | designs | broken | foreign | buildable by era (E1..E6) |
|---|---|---|---|---|---|
| C1 Cordrazine | 8 vanilla | 1152 | 43 | 466 | 737 · 85 · 33 · 7 · 164 · 83 |
| C2 Corsair | Corsairs, Draugar | 29 | 25 | 28 | 3 · 1 · – · – · – · – |
| C3 Cardassia | Cardassia | 134 | 1 | 10 | 87 · 14 · 6 · 0 · 24 · 2 |
| C4 dominion | Dominion | 116 | 1 | 6 | 86 · 5 · 2 · 0 · 15 · 7 |
| C5 FreeBorg | FreeBorg | 164 | 1 | 164 | 106 · 12 · 10 · 3 · 25 · 7 |
| C6 Klingon | Klingon | 89 | 1 | 5 | 58 · 10 · 5 · 0 · 9 · 6 |
| C7 Corsair | Orion Syndicate | 17 | 9 | 14 | 4 · – · 2 · – · 1 · 1 |
| C8 Remnant | Remnant | 22 | 22 | 0 | none |
| C9 Romulan | Romulan | 97 | 1 | 7 | 66 · 2 · 5 · 2 · 18 · 3 |
| C10 fed | StarFleet | 170 | 17 | 43 | 107 · 6 · 12 · 2 · 17 · 9 |
| C11 vulcan | vulcan | 109 | 0 | 46 | 83 · 6 · 4 · 0 · 14 · 2 |

Mod-wide, buildable designs by role and era:

```
role            E1   E2   E3   E4   E5   E6  total
battleship      28    2    3    4   25   14     76
bomber          10    0    0    0    1    1     12
capital          3    1   26    3   23   33     89
carrier         40   20    5    6   39   43    153
colony          21    0    0    0    0    0     21
construction     9    0    0    0    0    0      9
corvette       324    0    4    1   26    8    363
cruiser        119   55    7    0   57    9    247
fighter        103    0    0    0    5    0    108
freighter       63    0    0    0    0    0     63
frigate        255   13    5    0   50    7    330
platform        70   13    3    0   11    0     97
scout           27    0    0    0    0    0     27
station        180   25   25    0   45    4    279
supply          19    0    0    0    0    0     19
support         20    0    0    0    0    0     20
troop           17    0    0    0    0    0     17
troopShip       24   12    1    0    5    0     42
```

Three facts drive the whole plan:

1. **E4 is the empty rung.** 18 buildable designs across the entire mod, and only 7 of
   them in a major cluster (C5 3, C9 2, C10 2). Klingon, Cardassia, Dominion and vulcan
   have **none**.
2. **Every civil role stops at E1.** Bomber (10 of 12 at E1), scout (27, all E1), supply
   (19, all E1), construction (9, all E1), colony (21, all E1), troop (17, all E1). No
   cluster ever builds a second-era one.
3. **C8 is not broken, it is event content.** All 22 Remnant designs mount
   `AncientArmor*`, `AncientShield*`, `Remnant*` — the `Technology/Secret/` branch. A
   secret tech is not on the research tree at all (it arrives by event/derelict), so
   "unbuildable for its race" is the wrong label for Remnant. Do not "fix" these by
   swapping modules; Remnant is meant to field what nobody can research.
   C2 (25 of 29) and C7 (9 of 17) are the genuinely broken ones, for the same reason:
   their Corsair/Draugar/Orion designs mount other factions' modules (Ancient, Crystal
   Armour, DarkMatterCannon, `Pirate*`).

## Era is a reach cost, not a tech's own price

`last` in the scan is the **reach cost of the deepest tech in the design's bill** — the
cheapest cumulative research path to it from the free nodes, with secret nodes costing
nothing on that axis (`reach_costs` in `era-scan.py`). Designs are then banded with the
six seams `[0–9600] [9600–13000] [13000–16000] [16000–20000] [20000–21000] [21000+]`.

Consequences for building:

- A design does not become E4 by being expensive. It becomes E4 when its bill contains a
  node whose reach is 16,000–19,999. Existing examples: `BirdOfDeath mk4a` last 19,120,
  Klingon star base last 19,720.
- The E4 step is a **signature-weapon tier**, not a hull tier: every researchable hull
  unlocks inside E1 (304 of 318 unlocked hulls are E1 by unlock tech). Observed reach
  tiers: 12,340 (`Kling_TriTorpedoMk2`, `Fed_QuantumTorpedo_Mk2`, `dom_advanced_energy_torpoedo_mk2`),
  14,400 (`AC`), 15,200 (`Hellstorm`), 16,350 (`Assault_Cannon_Type20`),
  **18,200 (`Fed_Photonstorm`, `Klingon_cloaked_torpedo`, `cardassian_prototype_torpedo`,
  `dom_torpedo_BARAGE`, `vul_torpedo_BARAGE`, `gravametric_torpedo_mk3`, `singlarity_torpedo`)**,
  20,900 (`ACAP`), 21,700 (`LightningStormMiss`), 22,600+ (endgame).
- `Klingon_cloaked_torpedo` (2x6, `O`, 1,000 ordnance) is mounted by **zero** designs.
  So are most of the 18,200 tier. The races' own signature weapons are sitting unused
  while their lines jump E3 → E5.

## Build order

1. **C6 Klingon, E4 battleship (`BirdOfDeath mk2b`).** The BirdOfDeath line is
   mk2 (E3) → mk3/mk4 (E5) with nothing between; the hull is the right one and the
   cloaked torpedo is its own tier weapon and unused. First target.
2. **C3 Cardassia, C4 Dominion, C11 vulcan — any E4 combat ship.** All three have zero
   E4. Cardassia has no battleship at all; Dominion and vulcan no bomber; each one's
   18,200-tier torpedo gives the step.
3. **C10 StarFleet, E4 non-carrier.** E4 is two carriers (`Terran-Fed-Nebula mk2/mk2a`).
   StarFleet has no bomber, no construction ship and no troop design at any era, and 5
   battleships total.
4. **C2 Corsair rebuild.** 25 of 29 broken, only 4 buildable, stops at E2. This is
   content policy first (which modules a pirate faction may mount once the `Pirate*` and
   Ancient modules are removed), design second. Also the only cluster that never built
   10 of the roles.
5. **Civil roles at E2+.** One line each, in the cluster with the most hulls to spare —
   nothing anywhere covers scout/supply/construction/colony/troop/bomber after E1.

## Blocker: there is no STSA packer

Doing (1) by hand hits two walls:

- **Hulls are packed to 100%.** `BirdOfDeath mk2` is 178 modules on 724 of 725 cells,
  `Vorcha` 358/358, `SuQ'Jagh` 280/280, `Fek'Lhr` 438/438. A refit therefore has to be an
  equal-footprint swap: `Klingon_cloaked_torpedo` is 2x6 and nothing on the hull is 2x6
  (the closest are `Kling_TriTorpedoMk1` 2x3, `Kling_PhotonTorpedoMk2` 2x5,
  `Kling_HeavyPhotonTorpedoMk1` 3x6). Layout and power routing have to be redone.
- **`mkdesign.py` cannot be reused.** It is hardcoded to `/mnt/fire/StarDrive`
  (`ROOT`, `game/Content/Hulls`, `game/Content/ShipDesigns/Prototypes`) and reads
  `combat-data/catalog.txt`, dumped from vanilla content, so it has no STSA module
  footprints. It would need a catalogue generated from `Mods/Star Trek/ShipModules`
  and a mod-aware content root.

Until one of those exists, author in the in-game yard (`tools/launch.sh 1`) and copy the
result out of the prefix's `Saved Designs` into `Mods/Star Trek/ShipDesigns/<race>/` —
that is the only path that keeps placement, power and fit honest.
