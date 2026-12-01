# Filling era 4 with ships, not weapons

Era 4 is the empty rung: 18 of the mod's 2,099 designs sit in it, and Klingon,
Cardassia, Dominion and vulcan had none at all. This is four ships that fill it
with **existing** weapons — no new module, no new technology, no re-priced node.
The designs are in `designs/`, the generator is `tools/stsa-pack.py`, the shopping
lists are `specs/ships/*.json`.

## Era is a band over reach cost, and 4 is a narrow one

A design's era is the band its most advanced requirement's **reach cost** falls in
(cheapest cumulative path through the tree, secret nodes free). The bands the scan
cuts are `[0–9000] [9600–10570] [13000] [16000] [20000] [21000+]`, so:

| era | reach of the deepest tech |
|---|---|
| E3 | up to 13,000 |
| **E4** | **13,001 – 16,000** |
| E5 | 16,001 – 20,000 |
| E6 | 21,000+ |

That is worth stating plainly, because the 18,200-reach signature weapons
(`Klingon_cloaked_torpedo`, `cardassian_prototype_torpedo`, `dom_torpedo_BARAGE`,
`vul_torpedo_BARAGE`, `Fed_Photonstorm`) are **E5** steps, not E4. The E4 rung is
made by a hull tech or by a mid-tier module:

- `Battleships_2`, cost 8,000 → reach 14,781
- `AC`, 14,400 · `Hellstorm`, 15,200

`Battleships_2` is the useful one, because it unlocks exactly the right hulls:

| race | hull unlocked there | role | cells |
|---|---|---|---|
| Klingon | `Klingon/Kling_QehRal` | capital | 1,188 |
| Cardassia | `Cardassia/Car_Brinok` | capital | 1,000 |
| Dominion | `dominion/Dom_Demolisher` | battleship | 708 |
| vulcan | `vulcan/Vul_Vultres` | battleship | 762 |
| StarFleet | `Terran/Fed_Nebula` | capital | 778 |

StarFleet already has E4 (`Terran-Fed-Nebula mk2`/`mk2a`), so it did not need one
of these. The other four hulls were unused at that era, which is why a ship built
on them lands at E4 and nothing else has to change.

## The four ships

Every weapon on them already exists and is researchable at E3 or below. The era
comes entirely from the hull.

| design | race | hull | role | cells | cost | hp |
|---|---|---|---|---|---:|---:|
| `LLM-Qeh'Ral Class carrier mk1` | Klingon | `Kling_QehRal` | carrier | 1,060/1,188 | 8,312 | 2.37 M |
| `LLM-Brinock mk1` | Cardassia | `Car_Brinok` | capital | 861/1,000 | 6,452 | 2.46 M |
| `LLM-Demolisher Class mk1` | Dominion | `Dom_Demolisher` | battleship | 584/708 | 4,357 | 1.15 M |
| `LLM-Vultres Class mk1` | vulcan | `Vul_Vultres` | battleship | 657/762 | 6,631 | 2.71 M |

Battery, all existing modules:

| design | main guns | torpedoes | PD | hangar |
|---|---|---|---|---:|---|
| Qeh'Ral mk1 | 6× `Kling_DisruptorBeamMk3`, 4× `Kling_DisruptorCannonMk3` | 4× `Kling_TriTorpedoMk2` | 8 | 6× `FighterBay` |
| LLM-Brinock mk1 | 8× `Car_DisruptorBeamMk3`, 6× `Car_DisruptorCannonMk2` | 4× `Car_PhotonTorpedoMk4` | 4 | 4× `FighterBay` |
| LLM-Demolisher Class mk1 | 2× `dom_particalPhasor_beam_mk4`, 2× `dom_phased_cannon_mk3` | 3× `dom_hevey_torpedo_mk2` | 5 | 2× `Raider_Bay` |
| LLM-Vultres Class mk1 | 4× `vul_particalPhasor_beam_mk4`, 2× `vul_phased_cannon_mk3` | 3× `vul_advanced_energy_torpoedo_mk2` | 6 | `Shuttlebay_5x9` |

Why these weapons: each is the race's own line at the top of E3, so the ship is
the best hull the race can field with everything it could already research — the
gap is that nobody had built the ship, not that the gun was missing. PD is
deliberate: only 4 of 44 Klingon E1 combatants carry any, and `EnergyPDHeavy`
(2x2, reach 4,650) is the one every race can mount cheaply.

## How they were built

`tools/stsa-pack.py` reads the modules and hulls from the same XML the game loads
(vanilla `Content` first, the mod's `ShipModules`/`Hulls` over it) and lays a
spec out in the order a ship has to work in:

1. power plants, inside
2. engines, at the aft edge and next to plating they can be powered from
3. weapons, shields, hangars and command, biggest first
4. armour into what is left
5. one 1x1 plant (`PowerSolar`, else `BosonTransmiter`) beside anything still
   dark — the same way the mod's own designs are powered, since none of them runs
   a conduit trunk

A spec is `specs/ships/<race>-<class>.json`; regenerate with

    python3 tools/stsa-pack.py specs/ships/klingon-qehrral-mk1.json
    python3 tools/stsa-pack.py --list hulls --style Klingon
    python3 tools/stsa-pack.py --list modules --grep Torpedo

and copy the result out of the install into `designs/`.

## What was checked

`python3 tools/stsa-scan.py --repo stardrives/stardrive1 --mod "Star Trek" --out /tmp/stsa-final`:

- 2,103 mod designs (2,099 shipped + 4), techs 319 (unchanged), eras unchanged
- each new design: `era=E4`, `buildable=True`, hull style matches its race
  (`foreign=False`), modules within the hull's cells, no name collision
- the shipped checks are untouched: 121 broken, 158 foreign, 0 missing defaults,
  34 hulls without tech — the same as before the ships were added

Not checked: how they fly. The arena cannot load STSA
(`UnitTests/StarDriveTestContext.cs:59` clears the active mod), so these are
stat-sheet ships. `docs/` is deliberately not regenerated — it is the survey of
the mod *as shipped*.

## Still open

- **StarFleet E4 is carriers only.** `Terran-Fed-Nebula mk2`/`mk2a` carry fighters;
  a gunship variant would need a layout that fits `Fed_Photonstorm` (6x6).
- **Cardassia has no battleship at any era.** `LLM-Brinock mk1` is a capital; the
  class gap is older than the era gap.
- **Dominion and vulcan E4 are thin light.** One design each, and the Demolisher
  carries only two beams at 3x5 — the hull's shape limits how many fit (see
  `--list hulls`), so a second Dominion E4 would want a different hull.
- **The E4 rung is one ship deep per race.** A `mk2` of each, using the 18,200
  signature weapons, is the E5 step — a separate, larger job.
- **Civil roles still stop at E1** (bomber, scout, supply, construction, colony,
  troop). That is the next gap, not this one.
