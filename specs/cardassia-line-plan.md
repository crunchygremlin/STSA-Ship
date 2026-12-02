# Cardassia line - plan (C3)

Cardassia is one race in its own cluster (C3) and the second line started after the
Klingons and StarFleet. Written the way the skill asks: the theme first, because it
settles which families the rungs spend on.

## Theme - the gunboat that arrives with more tubes than it should

Cardassia is the cheap aggressor: **Forced Labour (-25% build)** and a free corvette,
so the line can afford to field more hulls than anyone and lose them. Aim is better
than a Klingon's (Militaristic and Eagle Eyed both on the race), which is what makes
a massed torpedo boat work at a bill where a beam ship would miss.

- **Torpedoes are the line.** `Car_PhotonTorpedoMk1` (560, 1x4, 2,382 dps, 45&#176;,
  4,500), Mk2 (2x3, 5,273, 7,200), `Car_HeavyPhotonTorpedoMk1/Mk2` (3x6 and 3x8,
  90&#176;/180&#176;), and `torpedo_bomb_mk1` (2x5, 11,250, 30&#176;) at the capital
  rungs. The free `LaserBeamTurret2x2` (120 dps, 3,500) is the only gun the first rung
  can carry and stays as the close-range filler.
- **Disruptors are the second family**, not the first: `Car_DisruptorCannonMk1/2/3`
  (2x2, 360&#176; on the mk3) and `Car_DisruptorBeamMk1/2/3` (the 3x8 spinal lance at
  mk3). A Cardassian ship answers a flank with a cannon and the bow with tubes.
- **No free armour, and that is the first problem.** `SteelArmorSmall`,
  `PlaSteelArmorSmall` and the composite alloys are all DEAD for Cardassia
  (`design-bill.py --race Cardassia`), and the cheapest live plate is
  `Car_Ceramic_Armor_Small` at **1,550**. `Car_Crystal_Armor_Small` is 8,550 and
  `Car_ablative_armor_Small` 19,720.
- **Shields are Cardassian-specific:** `Car_frigate_shealds` (9,436 hp/cell, the best
  per cell in the content, frigate-only), `Car_advanced_crusier_sheaild` on cruisers,
  `Car_ArmoredShield4x4`, `Car_CanopyShield` and `Car_advanced_CanopyShields` later.
- **Stance:** `ShortRange` while the battery is 45&#176; tubes; `Artillery` once the
  90&#176;/180&#176; heavy tubes and the 3x8 beam are on, the same switch as StarFleet.

## The hulls

`tech-line.py --race Cardassia`: 20 combat hulls, top reach 23,781. The line takes the
cheapest hull per rung and refits it once:

| rung | hull | cells | role | why |
|--:|:--|--:|:--|:--|
| 0 | `Car_Rasilak` | 44 | corvette | free, and the cheapest chassis to lose |
| 600 | `Car_Kimal` | 100 | corvette | the torpedo corvette; `Car_Norin` (82) is the cheaper sister |
| 1,280 | `Car_Makur` | 390 | cruiser | the first 390-cell hull; Legate 304 and Barkus 286 are alternatives |
| 2,600 | `Car_GulVystan` | 260 | frigate | the Mk2 photon (7,200 range) on a frigate |
| 4,780 | `Car_Loknar` | 449 | cruiser | `torpedo_bomb_mk1` arrives: 11,250 dps for 10 cells |
| 6,600 | `Car_Kulinor` | 460 | cruiser | the second 6600 hull; refit of the Loknar's tech |
| 11,280 | `Car_Hutet` | 978 | capital | the first capital |
| 14,781 | `Car_Brinok` | 1,000 | capital | already has an era-4 design (see below) |
| 23,781 | `Car_Tonga` | 1,126 | capital | the top |

The existing `designs/e4/LLM-Brinock mk1` is a capital on `Car_Brinok` that mounts
**CompositeAlloys**, which are dead for Cardassia, so it cannot be the line's rung -
it is kept as the era-4 filler only.

## Built and flown (2026-12-01)

| group | design | rung | cells | build | record |
|:--|:--|--:|--:|--:|:--|
| C0 DAGGER | LLM-Rasilak Dagger mk1 | 0 | 44/44 | 191 | 0W 0D 6L in 3 matchups: the free B'rel (50.7/100), the 350 Buckler (56.3/100), its own Javelin |
| C1 JAVELIN | LLM-Kimal Javelin mk1 | 560 | 100/100 | 596 | **8W 0D 0L in 4 matchups**: B'rel, D12 Flak (520), D12 Sting (710), Dagger |

`specs/cardassia.txt`, tags `car-`, 12 flights, 90 s, four installs.

- **The solar skin is the free rung.** A 44-cell corvette with no plate at all is
  under the yard's 75% floor, and Cardassia has no live plate under 1,550, so the
  Dagger's outer cells are `PowerSolar`. It flies, powers itself and loses to
  everything - which is what a 0-credit conscript hull is for. The Corvette hull is
  free because Cardassia is Militaristic, not because the ship is good.
- **The Javelin is the line's first real ship.** Six 1x4 tubes in two bow columns and
  a midship pair give 14,289 dps on 100 cells at 45&#176;, and it beat everything at
  or below its bill in both directions. The two bow tubes at x2 and x9 could not be
  powered (nothing but empty space within a plant's reach of the bow tips), so the
  columns sit at x3-4 and x7-8 - the same "the packer decides the layout" rule as the
  Fed nacelles.
- **Next:** the ceramic step (1,550) as a refit of the Javelin, then `Car_Makur`
  (1,280) with the Mk1 photon and the first cruiser shield.

## Traps found so far

1. **`Hull:` is the HullName tag.** `Cardassian/Car_Kimal` resolves as a *path* and
   compiles, then the game refuses it: `Warning: Hull='Cardassian/Car_Kimal' does not
   exist`. The tag is `Cardassia/Car_Kimal` (same for `Cardassia/Car_Rasilak`). Every
   Cardassian design must use the tag or the arena aborts on
   `Failed to find ship template`.
2. **Half the armour catalogue is dead for this race** - the same trap as the
   Klingon composite alloys, from the other side: `Car_CompositeAlloys_*` is live
   here, the generic plates are not.
3. **A design name must equal its file name.** A probe written as
   `wip-probe.design` with `Name=LLM-Akira Probe mk1` fails the same way; the game
   keys designs by file name.
