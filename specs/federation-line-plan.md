# StarFleet line - plan (C10)

Planning only: **no `.design` files exist yet and nothing has been flown.** The
numbers are `tech-line.py`'s reach and the same closure model `line-groups.py`
prices a line with (`Ladder(REPO, 'StarFleet')`), so a group's key is the sticker
cost of every node a design's modules and hull need, each once, and `step` is the
part no earlier group bought. When the designs exist, `line-groups.py --md` should
reproduce this table exactly; if it does not, the build has drifted from the plan.

**Six hulls, fifteen research steps, 75,291 total** (offence 19,070 / defence
22,880 / support 2,960 / hull 30,381). The Federation does not field many classes:
one design per hull, and every other step is a refit of a hull already on the line.

## Theme - the rule the designs follow

Diplomacy with a big stick: the ship holds the range, shows the shield, and then
answers with more force than the other side brought.

- **Phasers first, as wide arcs.** `Fed_PhaserCannon` (90°) is free, the 2x2 is
  180° at 150, the 3x3 is **360°** at 2,210, the 4x4 heavy is 180° at 6,070.
- **Phasor beams are bow lances, not broadsides.** `Phasor_Beam_mk1` is **15°**,
  mk2 45°, mk3 90° - they go on the centreline, ahead of the tubes. The mk3 (3x8,
  11,000 range) is the spinal mount a capital fires every pass.
- **Photon torpedoes are the signature.** Mk1 (1x3, 45°) and Mk2 (2x6, 45°) as a
  massed bow rake; Heavy Mk1 (3x6, 90°) and Heavy Mk2 (3x8, **180°**) as the
  standoff battery. No quantum torpedoes on the line: 5,480 and 12,340 buy cells
  and range, not research, and photons are the stated identity.
- **Shields are the identity, armour is the cushion.** 2x2 1KW cells everywhere,
  canopy blocks forward, plate under it. Per cell: 1KW 3,166 hp, canopy 5,586,
  bioplates 18,810, organic crystal 25,080.
- **Good warp, mediocre STL.** Warp-only nacelles carry the fleet between systems;
  two or four STL engines give it just enough thrust to hold a line, not to run.
- **Stance.** `ShortRange` while the main battery is 45° photons (5,000 range);
  `Artillery` from the Lance on, when the 180° heavy tubes (11,000) arrive. Fed
  ships do not attack-run; they close once, then volley.

## The six hulls

| hull | reach | cells | role | kept because |
|:--|--:|--:|:--|:--|
| `Terran/Fed_Oberth` | 100 | 46 | corvette | the cheapest combat hull above the 12-cell shuttle; the corvette gate is 100 |
| `Terran/Fed_Miranda` | 480 | 208 | frigate | biggest of the three 480 hulls (Constitution 196, Centaur 126) |
| `Terran/Fed_Excelsior` | 1,380 | 450 | cruiser | the mid-game workhorse; 22 legal 2x2 engine origins |
| `Terran/Fed_Akira` | 4,880 | 642 | battleship | 3x3 nacelles fit (38 origins); bigger and cheaper than the Steamrunner (534 @ 6,700) |
| `Terran/Fed_Sovereign` | 11,380 | 1,096 | capital | 4x4 nacelles fit (41 origins); 1,096 cells for 11,380 |
| `Terran/Galaxy Class` | 23,881 | 2,038 | battleship | the top hull, and the only design that gets `dreadnoughts` |

Skipped on purpose: Defiant (82 cells @ 700), Intrepid/Constellation (248/224 @
2,700), Steamrunner (6,700), Nebula (778 @ 14,881 - see the Galaxy gate below),
and the fighter hulls (a wing is a carrier branch, not a line rung).

### What canon says about these names (flavour, not a constraint)

The six are canon classes, and their service histories agree with the jobs the plan
gives them. The mod's `Role=` field wins where it disagrees (Oberth is a *science
vessel* in canon but `corvette` here; Akira is a *heavy cruiser* but `battleship`).

- **Oberth** - the dedicated science surveyor from 2278 to the 2370s: ~150 m,
  crew 80, two light phaser banks and a single probe/photon tube. It still flew at
  Wolf 359 and Sector 001 because there was nothing else to send. That is G0
  exactly: the cheapest hull that can hold a line, and expected to be lost.
- **Miranda** - the 23rd-century workhorse still on front lines in the 2370s, with
  a roll bar full of torpedo tubes and more variants than any other class. It is
  the right chassis for four G1 refits.
- **Excelsior** - 2285, "the Great Experiment": built around transwarp drive,
  which failed, and then served as the standard heavy cruiser for eighty years.
  The mod hands it the first useful nacelle (`WarpEngine_2x2`), which is the same
  joke in reverse.
- **Akira** - 2371, a post-Wolf 359 design: torpedo pod forward, three shuttle
  bays, sold as a heavy cruiser and flown as a light carrier. Spear and Lance are
  that ship - photon rake first, hangar second.
- **Sovereign** - 2369, the tactical ship that took the Excelsior's place at the
  centre of the fleet, quantum torpedoes and all. The plan stays photon-only on
  purpose; canon is where the quantum option comes from if the line ever wants it.
- **Galaxy** - 2362, 641 m, crew 1,000: the explorer that was also the largest
  thing in the fleet, and the class that lost the *Odyssey* to the Jem'Hadar. At
  2,038 cells it is the only hull here where a 6x6 canopy wall and a broadside
  both fit.

The skipped hulls are canon-correct too: Defiant the ablative pulse-phaser escort
(the mod's own ablative armour text already names it), Nebula the Galaxy's cheaper
sister (buying it first only cuts the Galaxy hull chain from 19,001 to 11,001 while
adding a hull the line never flies), Steamrunner the Miranda replacement, Intrepid
the long-range scout. One naming caveat: **Sabre/Saber is its own 2370s scout
class**, not a Miranda variant, so `LLM-Miranda Sabre mk1` is a ship name rather
than a class reference.

## The fifteen groups

`step` is what the ladder pays here; `key` is the design's whole bill; `rung` is
its deepest node. A key can run far ahead of its rung - Phalanx is rung 10,700 and
bills 23,700 - so pick opponents by bill, as the Klingon reports do.

| group | off | def | sup | hull | step | key | rung | design |
|:--|--:|--:|--:|--:|--:|--:|--:|:--|
| G0 OBERTH CUTTER | 0 | 210 | 0 | 100 | 310 | 310 | 210 | LLM-Oberth Cutter mk1 |
| G1 MIRANDA SABRE | 710 | 0 | 0 | 380 | 1090 | 1400 | 560 | LLM-Miranda Sabre mk1 |
| G1a MIRANDA BULWARK | 0 | 1050 | 0 | 0 | 1050 | 2450 | 660 | LLM-Miranda Bulwark mk1 |
| G1b MIRANDA FLAK | 320 | 520 | 0 | 0 | 840 | 3290 | 660 | LLM-Miranda Flak mk1 |
| G2 EXCELSIOR HALBERD | 190 | 0 | 360 | 900 | 1450 | 4740 | 1380 | LLM-Excelsior Halberd mk1 |
| G2a EXCELSIOR RAMPART | 0 | 4700 | 0 | 0 | 4700 | 9440 | 4260 | LLM-Excelsior Rampart mk1 |
| G2b EXCELSIOR AEGIS | 2060 | 0 | 0 | 0 | 2060 | 11500 | 4260 | LLM-Excelsior Aegis mk1 |
| G2c EXCELSIOR SENTINEL | 900 | 1200 | 0 | 0 | 2100 | 13600 | 4260 | LLM-Excelsior Sentinel mk1 |
| G2d EXCELSIOR SHIELD | 0 | 4600 | 0 | 0 | 4600 | 18200 | 5200 | LLM-Excelsior Shield mk1 |
| G2e EXCELSIOR PHALANX | 0 | 5500 | 0 | 0 | 5500 | 23700 | 10700 | LLM-Excelsior Phalanx mk1 |
| G3 AKIRA SPEAR | 1060 | 0 | 600 | 3500 | 5160 | 28860 | 10700 | LLM-Akira Spear mk1 |
| G3a AKIRA LANCE | 2860 | 0 | 0 | 0 | 2860 | 34460 | 10700 | LLM-Akira Lance mk1 |
| G4 SOVEREIGN VANGUARD | 5860 | 0 | 2000 | 6500 | 14360 | 47330 | 11380 | LLM-Sovereign Vanguard mk1 |
| G4a SOVEREIGN BASTION | 3860 | 5100 | 0 | 0 | 8960 | 56290 | 11380 | LLM-Sovereign Bastion mk1 |
| G5 GALAXY BASTION | 0 | 0 | 0 | 19001 | 19001 | 68791 | 23881 | LLM-Galaxy Bastion mk1 |
| **total** | 17820 | 22880 | 2960 | 30381 | 74041 | | | 15 steps |

### What each group buys

**G0 Oberth Cutter - key 310, step 310.** `Corvettes:100`, `ArmorTheory:210`.
StarFleet's free set is Colonization, Energy, Logistics, Physics, SpaceWeapons,
StarshipConstruction, StarshipDefences and Startrek_Weapons - no free armour, so
unlike the free Klingon corvette this line's first hull costs 210. The free
`Fed_PhaserCannon`, `Engine` and `WarpEngine_1x1` come with it.

**G1 Miranda Sabre - key 1,400, step 1,090.** `FrigateConstruction:380`,
`Cannons:150`, `PhotonTorpedo_Mk1:560`. The 2x2 phaser (237 dps, 180°) and the
1x3 photon (2,734 dps, 45°) arrive together: the first ship that can hurt
something.

**G1a Miranda Bulwark - key 2,450, step 1,050.** `Fighter_Shields:250`,
`Energy_Shielding:350`, `Advanced Materials:450`. The 1KW cell is 12,665 hp in 4
cells - the shield line starts here, and every later ship mounts it.

**G1b Miranda Flak - key 3,290, step 840.** `KineticWeapons:160`,
`AutoTuretsMk1:160`, `Point Defense:520`. A 180° 600-dps turret plus 1x1
interceptors; the answer to Klingon torpedoes and wings.

**G2 Excelsior Halberd - key 4,740, step 1,450.** `Cruisers:900`, `beam_wepons:190`,
`WarpTheory:140`, `FigateEngines:220`. The cruiser hull, the first beam (a 15°
lance - mounted on the centreline), and the 2x2 warp nacelle (`WarpEngine_2x2`,
468k warp each; `FrigateEngine` 61.2k thrust).

**G2a Excelsior Rampart - key 9,440, step 4,700.** `CeramicArmor:1,100`,
`platform_armour:500`, `advanced_platform_armour:3,100`. Organic bioplates are
**18,810 hp/cell** for less research than composite alloys' 5,894 at 4,360 - the
single best defensive step in the line, and it gates the organic crystal later.

**G2b Excelsior Aegis - key 11,500, step 2,060.** `Cannons_mk2:2,060`. The 3x3
**360°** phaser array (383 dps, 5,000 range): from here a Fed ship answers a stern
or flank attack without turning.

**G2c Excelsior Sentinel - key 13,600, step 2,100.** `AntiFighterSystems:900`,
`HeavyPD:1,200`. `EnergyPDHeavy` (2x2, 120°) - the real interceptor, and the node
every later hull mounts.

**G2d Excelsior Shield - key 18,200, step 4,600.** `Heavy_Shields:1,500`,
`Armored_Shield:3,100`. The 4x4 armoured shield is 34,485 hp (2,155/cell, worse
than 1KW) - it is bought as the gate to the canopy, and mounted because a 4x4 block
fits where four 2x2 cells do not.

**G2e Excelsior Phalanx - key 23,700, step 5,500.** `CanopyShields:5,500`.
100,556 hp per 3x6 block, two side by side = a 6x6, 201k bow wall. This is the
"heavy forward shields" the theme promises.

**G3 Akira Spear - key 28,860, step 5,160.** `Battleships:3,500`,
`PhotonTorpedo_Mk2:1,060`, `CruiserEngines:600`. 642 cells, eight 2x6 photon tubes
(6,054 dps, 45°, 8,000 range), and the 3x3 nacelle: 1.37M warp each.

**G3a Akira Lance - key 34,460, step 2,860 (planned 4,110).**
`HeavyPhotonTorpedo_Mk1:2,860` on the line; `beam_wepons_mk2:400` and
`beam_wepons_mk3:850` are bought by nobody, because the 3x8 beam has no legal
origin on the Akira that is not the canopy wall (see the Lance section below).
Six 3x6 heavy photons (90°) go where the Mk2 rake was; the ship switches to
`Artillery` here.

**G4 Sovereign Vanguard - key 47,330, step 14,360.** `Titans:6,500`,
`CapitalEngines:2,000`, `HeavyPhotonTorpedo_Mk2:5,860`. The capital hull and the
**180°** heavy tube (8,593 dps, 11,000): eight of them fire without pointing the
bow, which is what makes a standoff line work. 4x4 nacelles fit here and nowhere
below (41 origins; 3.17M warp each).

**G4a Sovereign Bastion - key 56,290, step 8,960.** `Cannons_mk3:3,860`,
`prototype_platform_armour:5,100`. The 180° heavy phaser (4x4, 728 dps) and organic
crystal plate at **25,080 hp/cell** - the best plate in the content.

**G5 Galaxy Bastion - key 68,791, step 19,001.** `Battleships_2:8,000`,
`networked_Systems:2,001`, `dreadnoughts:9,000`. Hull only: 2,038 cells, no new
module. This is the one step in the line that buys no gun and no plate.

## Loadouts

Counts are the planning figure; the layout decides the exact cells. "Shield" is the
cumulative module hp of the canopy blocks, 1KW cells and 4x4 armoured shield carried
at that step, not including plate.

| step | hull | bow / spinal | all-round | shields | plate | engines | warp / thrust |
|:--|:--|:--|:--|:--|:--|:--|:--|
| Cutter | Oberth 46 | 2x phaser 1x3 (90°) | - | - | steel | 1 Engine + 4 WarpEngine_1x1 | 224k / 12.7k |
| Sabre | Miranda 208 | 4x photon Mk1 (45°) | 6x phaser 1x3 + 4x 2x2 | - | steel | Engine + WarpEngine_1x1 | 280k / 25k |
| Bulwark | Miranda | same | same | 8x 1KW = 101k | plastic | same | same |
| Flak | Miranda | same | + 8x LaserCannon, 2x auto turret (180°) | 101k | plastic | same | same |
| Halberd | Excelsior 450 | 6x photon Mk1, 2x beam mk1 (15°) | 8x 2x2 (180°) | 8x 1KW = 101k | plastic | 2x WarpEngine_2x2 + 2x FrigateEngine + 4x CombatEngine_2x1 | 0.94M / 365k |
| Rampart | Excelsior | same | same | 101k | bioplates | same | same |
| Aegis | Excelsior | same | 6x 3x3 (360°) | 101k | bioplates | same | same |
| Sentinel | Excelsior | same | same + 6x EnergyPDHeavy | 101k | bioplates | same | same |
| Shield | Excelsior | same | same | + 4x ArmoredShield = 239k | bioplates | same | same |
| Phalanx | Excelsior | same | same | + 2x canopy = 440k (201k forward) | bioplates | same | same |
| Spear | Akira 642 | 8x photon Mk2 (45°) | 6x 3x3 (360°) + 6x EnergyPDHeavy | 641k (4 canopy) | bioplates | 6x WarpEngine_3x3 + 4x CapEngines | 8.2M / 672k |
| Lance | Akira | 6x Heavy Mk1 (90°), no beam | 6x 3x3 (360°) + 6x EnergyPDHeavy | same | bioplates | same | same |
| Vanguard | Sovereign 1096 | 8x Heavy Mk2 (180°) | 8x 3x3 + 12x EnergyPDHeavy | 1.04M (8 canopy) | bioplates | 8x WarpEngine_4x4 + 4x Titan | 25.4M / 1.38M |
| Bastion | Sovereign | + 4x heavy phaser (180°) | same | 1.04M | organic crystal | same | same |
| Galaxy | Galaxy 2038 | 12x Heavy Mk2 (180°) | 12x 3x3 + 16x EnergyPDHeavy | 1.44M (12 canopy) | organic crystal | 12x WarpEngine_4x4 + 6x Titan | 38M / 2.07M |

## Layout rules for Fed hulls

- Fed hulls are saucers with nacelle columns: E is **3 wide** on the Akira (x0-2
  and x21-23, rows 18-38 of 39) and **2 wide** on the Miranda and Excelsior.
- `WarpEngine_4x4` and `Titan Engine` have **0 legal origins** on the Oberth,
  Miranda, Excelsior and Akira; the 3x3 pair has 0 on the first three. Verify with
  `python3 tools/shiplayout.py --fits <hull> <module>` before writing a layout.
- Put the 45°/90° tubes on the centreline (`x = Size/2`) as a column so their arcs
  overlap into one bow cone; the 360° 3x3 arrays ring the saucer's O band; the
  canopy blocks sit on the forward IO band, two side by side for the bow wall.
- `Fill:` per era: `Fed_SteelArmorSmall`, `Fed_PlaSteelArmorSmall`,
  `Fed_Ceramic_Armor_Small`, `Fed_Organic_Bioplates_Small`,
  `Fed_Organic_cristal_Small`. Never composite, crystal or ablative (below).
- PD on the rim where a 2x2 fits; the compiler's plumbing needs an orthogonal
  reactor next to every mount, and Fed saucers are wide enough that the filler
  handles it.

## What the numbers say (traps found in planning)

1. **`Fed_frigate_shealds` is frigate-only.** `FrigateModule=true`, all other role
   flags false. It is the best shield in the content per cell (37,745 in 4 cells =
   9,436/cell) and it is **not** mountable on a cruiser, battleship or capital
   without bypassing the yard. Either it is a Miranda upgrade or it is off the
   line; this plan leaves it off.
2. **Armour: organic dominates.** Bioplates 18,810 hp/cell at 4,260; organic
   crystal 25,080 at 9,360; composite 5,894 at 4,360; crystal 8,276 at 8,760;
   ablative ship plate 20,652 at 19,330. Composite and crystal are dominated by a
   cheaper node, and ablative is **worse per cell** than organic crystal for
   9,970 more research. That is the Klingon organic-vs-ablative lesson again.
3. **Shield modules that look big are not efficient.** 10KW 1,978/cell, armoured
   4x4 2,155/cell, advanced cruiser 6,995/cell (and cruiser-only), canopy
   5,586/cell, advanced canopy 6,945/cell at 18,200. Only the canopy earns its
   place as a *forward block*; the 1KW cell is the all-around filler and the
   frigate shield is the efficiency king the yard will not give a capital.
4. **Beam arcs are 15/45/90.** "Beams with good firing arcs" is delivered by the
   phaser *cannon* family (90/180/360/180) and by the 180° heavy photon; the 3x8
   beam is a 90° spinal lance, and the mk1 at 15° is a bow-only gun.
5. **The Galaxy gate is 19,001 of pure hull.** Its chain runs through
   `Battleships_2` (8,000 - the Nebula's tech) and `networked_Systems` (2,001)
   before `dreadnoughts` (9,000). Building the Nebula at 14,881 first would cut
   the Galaxy step to 11,001, at the price of a seventh hull (778 cells).
6. **StarFleet has no free armour or weapon beyond `Startrek_Weapons`.** The line
   cannot start at literal 0; the free Klingon corvette has no Fed equivalent.

## First flights, when the rig is free

Build in order; fly each new step against the Klingon design at the nearest bill
(the Klingon line's records are on disk) and against its own predecessor:

- `Sabre` vs `LLM-D12 Sting mk1` (710) and `LLM-D12 Flak mk1` (520) - does a 45°
  photon rake + 180° phaser beat a cannon/torpedo corvette?
- `Bulwark` vs `Sabre` - is 1,050 research of 1KW shield worth 101k hp on 208 cells?
- `Phalanx` vs `LLM-Excelsior Shield mk1` - is the 5,500 canopy worth it on 450
  cells, or does it repeat the Klingon Aegis result (0W 2L)?
- `Vanguard` vs `LLM-C9 Warblood Rampage mk1` (key 50,110) - do massed 180° heavy
  tubes win the standoff against a Klingon beam/torpedo capital?

Read the last sample's `HealthPercent` on both sides (±5% is a draw), not
`Winner`; check `ShipA.Weapons` is non-empty and `MaxSTLSpeed` is as expected
(the Fed plan is deliberately slow); a zero `MissileKills` against a torpedo
opponent is a PD gap.

## Built and flown (2026-12-01, Akira 2026-12-02)

Twelve of the fifteen steps are `.design` files in `designs/fed/`, authored as
`specs/layouts/LLM-*.layout` and compiled by `shiplayout.py`; all eleven compile with 0
errors. Price them with `design-bill.py --race StarFleet` - the tool defaults to Klingon,
and on the default a Fed design reads rung 0 with every module "DEAD".

| group | design | rung | key | cells | build | vs its step | record |
|:--|:--|--:|--:|--:|--:|--:|:--|
| G0 OBERTH CUTTER | LLM-Oberth Cutter mk1 | 210 | 310 | 46/46 | 216 | 0.70 House | 1W 0D 1L vs the free B'rel, 0W 0L vs Buckler |
| G1 MIRANDA SABRE | LLM-Miranda Sabre mk1 | 560 | 1,400 | 194/208 | 1,466 | 1.35 Gilded | **2W 0D 0L vs Klingon Flak (520)**, **2W 0D 0L vs Sting (710)** |
| G1a MIRANDA BULWARK | LLM-Miranda Bulwark mk1 | 660 | 2,450 | 194/208 | 1,503 | 1.43 Gilded | **2W 0D 0L vs Sabre** |
| G1b MIRANDA FLAK | LLM-Miranda Flak mk1 | 660 | 3,290 | 194/208 | 1,595 | 1.90 Gilded | **2W 0D 0L vs Sabre** |
| G2 EXCELSIOR HALBERD | LLM-Excelsior Halberd mk1 | 1,380 | 4,740 | 427/450 | 2,917 | 2.11 Gilded | **6W 0D 0L**: Blaze (1,280) 1W 1D, K'tinga (4,780) 2W, Flak 2W |
| G2a EXCELSIOR RAMPART | LLM-Excelsior Rampart mk1 | 4,260 | 9,440 | 427/450 | 3,532 | 0.83 House | **2W 0D 0L vs the Halberd** (96.9% / 51.8%) |
| G2b EXCELSIOR AEGIS | LLM-Excelsior Aegis mk1 | 4,260 | 11,500 | 427/450 | 3,368 | 0.79 House | **1W 1D 0L vs the Rampart** |
| G2c EXCELSIOR SENTINEL | LLM-Excelsior Sentinel mk1 | 4,260 | 13,600 | 427/450 | 3,471 | 0.81 House | **2W 0D 0L vs the Aegis**; 93 PD kills in the pair |
| G2d EXCELSIOR SHIELD | LLM-Excelsior Shield mk1 | 5,200 | 18,200 | 427/450 | 3,678 | 0.71 House | **2W 0D 0L vs the Sentinel**; draws/loses to the 16,360 Warden at 180 s |
| G2e EXCELSIOR PHALANX | LLM-Excelsior Phalanx mk1 | 10,700 | 23,700 | 427/450 | 3,850 | 0.36 Lean | 0W 2D 1L: draws Shield and Sentinel, loses to the 21,310 Bloodwing |
| G3 AKIRA SPEAR | LLM-Akira Spear mk1 | 10,700 | 31,600 | 642/642 | 5,061 | 0.64 House | **2W 0D 0L vs the Kron Warhammer (4,540)**, 2W vs the C9 Hive, 2 draws vs the Phalanx |
| G3a AKIRA LANCE | LLM-Akira Lance mk1 | 10,700 | 34,460 | 642/642 | 4,554 | 0.57 House | 4W 3D 3L: **2W each vs the Warhammer (4,540) and the Hive (5,129)**, 2 draws vs the Spear, 1D 1L to the 8,703 Iron Talon, 2L to the 7,932 Rampage |

`specs/fed-first.txt`, tags `fed-`: 12 flights, both directions, 90 s, two installs.
`specs/fed-halberd.txt`, tags `fed-halberd-`: the G2 step's 6 flights the same way.

- **The Sabre is the pick of the four.** Four 1x3 photon tubes and eight phasers beat the
  Klingon Flak and Sting in every flight at 100% health - a 45&#176; torpedo rake and a
  180&#176; phaser ring is simply more gun than a Klingon corvette at the same bill.
- **The Cutter is a floor, not a ship.** Two free phasers (232 dps) on 46 cells; it split
  with the free B'rel and lost both to the 350-research Buckler (60% vs 100%). That is the
  expected shape for the cheapest hull, but it is the weakest rung in either line.
- **The refits work.** Bulwark and Flak each took the Sabre 2-0, so the shield and the
  flak steps both buy something measurable on a 208-cell hull.
- **Posture is Gilded from the Sabre on** (1.35, 1.43, 1.90 against each step's own
  marginal). Fed modules are cheap in research and dear in build, and the first build
  spent the cells; a later pass can lean the Sabre or accept that the Federation fields
  fewer, richer hulls, which is the theme.
- **Two layout constraints found the hard way.** A bow-row mount on the Miranda is more
  than a plant's reach from the only I cells (the packer will not leave a gun dark), so
  the tubes sit on the rim rows beside the wing root; and the Flak's bow turrets need
  explicit `BosonTransmiter` relays because the nearest I cell is five rows away.
- **The Halberd beats everything at its own bill.** The Blaze (1,280) went 1W 1D - the draw
  is a 90 s timeout at 98% against 30%, i.e. a frigate that could not be caught - and the
  D7 K'tinga (4,780) and its own Flak went 2-0 each. 16,406 of its 18,308 dps is the
  six-tube photon rake, so the 45 degree bow cone is the ship, not the beam.
- **The beam is 3 dps, not a gun.** `Phasor_Beam_mk1` is 15 damage every 5 s, 15 degrees,
  6,600 range. The plan's first loadout asked for four; that is 12 dps for 16 cells of a
  450-cell hull. Two are mounted because the 190-credit node is what buys the mk2 and mk3
  later - the pair is a deposit, not a battery.
- **The nacelle is a trap for engines, and the loadout table was wrong about it.** The
  Excelsior's nacelles are E at y20-26 and y35-40 with I only at y27-34, and a 1x1 fission
  plant reaches 3.25 cells. The only powerable 2x2 origins are y24-25, y35-36 and y37-38 -
  three per column, six in all - so the plan's ten 2x2 engines **cannot be lit**. Thrust
  came from `CombatEngine_2x1` (44,800 each) in the two single rows still in reach (y26 and
  y37): 365,100 total against the 245k planned, but 0.94M warp instead of 2.8M.
- **95% fill is the ceiling on this hull.** The 23 cells at the dark end of both nacelles
  stay empty: nothing can be powered there and no armour fits an E cell.

### The five Excelsior refits, flown (2026-12-01)

`specs/fed-refits.txt` (tags `fed-refit-`, 90 s), `specs/fed-refits-180.txt`
(`fed-long-`, 180 s), `specs/fed-phalanx2.txt` and `specs/fed-phalanx3.txt` (`fed-p2-`,
`fed-p3-`, 180 s). Each refit flies the step below it both ways; the top two also fly
the Klingon line at a comparable bill. All five keep the Halberd's 427/450 cells, its
engines, its six-tube photon rake and its two lances - the refit swaps plate, shields
and arrays only.

- **Bioplates are the block's best 4,260.** One filler line (`Fill:
  Fed_Organic_Bioplates_Small ...`) took the Rampart 2-0 against the Halberd: 96.9% to
  51.8% one way, 84.7% to 83.8% the other. 205 plate cells at 18,810 hp each is 3.86M
  hull points where the Halberd's plastic gives 0.57M, and nothing else on the ship
  changed. This is the single cheapest upgrade in the line.
- **Six 360-degree arrays beat eight 180-degree ones.** The Aegis carries 2,297 dps in
  six 3x3s (2,298 in theory) against the Halberd's 1,896 in eight 2x2s, and it answers
  every bearing: the compile's coverage line reads 2.3k at bow, beam and stern where
  the Halberd reads 1.9k at bow and 0 at the stern quarter. Flown, it beat the Rampart
  99.5% to 70.2% one way and drew the reverse 89.4% to 89.5% - the arrays kill, but
  the draw is the plate doing its job.
- **Interceptors are a real step, not a token.** The Sentinel's six `EnergyPDHeavy`
  took 93 missile kills across its two Aegis flights and won both (96.4/75.4,
  99.3/78.7). A 240-dps battery that costs 2,100 research is worth more than another
  phaser on a hull that already has 18k dps against torpedoes.
- **The 4x4 armoured shield is a gate that also fights.** `Fed_ArmoredShield4x4` is
  34,485 hp in 16 cells (2,155/cell, worse than a 1KW cell) but it tiles the saucer's
  flanks where four 2x2s do not, so the Shield carries four of them, keeps the belt and
  two stern arrays, and beats the Sentinel 2-0 (100/79.7, 100/83.2). Against the 16,360
  Kron Warden it draws at 90 s (95/100, 100/89.6) and loses at 180 s - a 450-cell
  cruiser holding a battleship to a split is the right answer at this rung.
- **The canopy is the block's flat note, exactly as the Klingon Aegis was.** The
  Phalanx's 6x6 bow wall (two `Fed_CanopyShield`, 201k hp) forced the belt into the
  neck and cost two of the six arrays and two interceptors. It draws the Shield
  (99.2/100, 100/85.5) and loses to the 21,310-bill Bloodwing (94/100, 86.6/100). A
  rebalance that traded two 4x4s back for two arrays (four arrays, two armoured
  shields) was worse still: the Shield then won 100% to 61.9%. So the canopy stays as
  the gate to the Akira/Sovereign blocks, not as a combat step - the wall it buys is
  2.2M hp on a hull that already has 2.6M, and the guns it costs are what fought.
- **Nothing on this hull can be gilded into a winner at 21,410.** The Bloodwing
  (21,310) is a 6,600-rung cruiser with a 48,650 bill; the Phalanx answers it with
  half the research and holds 94%. That gap closes with the Akira, not with another
  module on 450 cells.

### G3 the Akira: a relay, not a conduit (2026-12-02)

The Akira's nacelles are **3-wide E columns (x0-2 and x21-23, y18-38) separated from
the saucer by two empty columns** (x3-4 empty from y18 to y28). A 1x1 plant can only
stand on a hull cell, and `shiplayout.py`'s plumbing needs one within 3.25 cells of a
mount's origin (1.25 on an outer cell, where it can only place a `PowerSolar`). The
nearest non-E cell to an engine origin is x3 at y29-31 - three cells away and outer -
and that is the only place on the whole hull where a nacelle engine touches the ship.

Measured with a throwaway probe (`specs/wip/akira-power.layout`, written with
`--force`, 60 s flights, tags `akiraprobe-`): two `WarpEngine_3x3` and two
`CapEngines`, one of each per nacelle, compiled **3 unpowered errors and 90 unlit
engine stubs dropped**; in the arena the ship reports **thrust 168,000** (one of the
two CapEngines) and **MaxSTLSpeed 61.5**, against the Excelsior Shield's 365,100 and
93.9. So the engines are dark in the game too, not just in the model: the nacelle
block has no power path.

The diagnosis named the wrong module. **`BosonTransmiter` was already in the content**:
1x1, `ModuleType PowerPlant`, **`Restrictions IOE`**, `PowerRadius 4`, `PowerFlowMax 1`,
10 power draw, 8 build - "carries power across a ship" - and the mod's own
`Akira mk3.design` puts six of them down its nacelles. It is a *wireless* relay: it may
stand on an engine cell and radiate power onward, and relays light each other, so a run of
them carries power to the far end of a detached nacelle. The packer never placed one; it
only ever offered `NuclearReactorSmall`/`PowerSolar`, and a plant cannot stand on E.

So the fix is 40 lines in `shiplayout.py`, not a new module:

- `power_lit()` computes the lit set as a **fixed point** - plants first, then the relays
  that are themselves lit, repeated until nothing changes - and `dark_modules()` uses it.
  A mount no plant can reach gets a `BosonTransmiter` on the nearest cell whose radius
  covers it and which a plant can feed; the next pass feeds the relay from a plant beside
  it. Relays are reported in `plumbing:` and priced in the design like anything else.

**Verified in the arena, not just in the model.** `specs/wip/akira-power2.layout` mounts
both topologies at once - a solar-fed relay on the port nacelle, a four-relay chain on the
starboard one - and the duel's module dump reports **every module `Powered=True`** (5
relays, 2 `CapEngines`, 64 filler engines), thrust **1,148,800** exactly as the model
summed it, and `MaxSTLSpeed` 383.8, against the old probe's 168,000 and 61.5. Relays work
in the game and the model agrees with the game to the credit.

### The Spear: what it took to fly (2026-12-02)

`LLM-Akira Spear mk1` fills all **642 of 642 cells** with 0 errors: eight 2x6 Mk2 photon
tubes down the rims, six 3x3 360-degree arrays, six `EnergyPDHeavy`, two canopy blocks
forward, seventeen 1KW cells, bioplates, and **six 3x3 warp engines plus four
`CapEngines`** in the nacelles - five 3x3 slots a side, each column carrying its own
relay row so every engine is powered. It compiles to 50,972 dps, thrust 1,002,200, bill
5,061 at rung 10,700 (0.64, House).

The first flight of that ship still did **zero damage** and ended at `Power` 0. Relays
solved the nacelles; the power budget did not exist. Flow was **2,601 against a 5,189
draw**, and the largest single term was the shield line itself: a `Fed_CanopyShield` draws
**900** power, so four of them are 3,600 before a gun fires. Two changes fixed it:

- **the rear canopy pair became 1KW cells.** 12,665 hp for 45 power beats 100,556 hp for
  900 when the alternative is a ship that cannot shoot; the bow keeps its two-block wall.
- **the plant is `small_antimatter_reactor`** (1x1, `I`, **110 flow**, 300 store, radius 5,
  15 build) instead of `NuclearReactorSmall` (57 flow, 100 store) - the same swap the C9
  Rampage needed. That is 3,950 of research behind it (`FusionReactor` 450,
  `ExtremeFusionReactor` 1,000, `AntiMatter` 2,500) and it is the Akira's real power bill:
  a 642-cell hull with eight 45-degree tubes, six arrays, two canopies and six interceptors
  does not run on fission. The rung stays 10,700 - the canopy is the deeper node.

After both: flow **7,476**, store **20,100**, draw **3,834**, and every flight of the
finished ship ends with the plant still full.

### Fed vs Klingon, matched bill, 90 s, both directions (2026-12-02)

`specs/fed-vs-klingon.txt`, tags `fkv-`: every built Fed step against the Klingon design
nearest its build bill. Score is the last sample's health on both sides; a margin inside
5% is a draw.

| Fed step (build) | Klingon (build) | both ways (Fed% / theirs) | record |
|:--|:--|:--|:--|
| Oberth Cutter 216 | D12 Buckler 187 | 47.0 / 100, 40.6 / 100 | 0W 0D 2L |
| Oberth Cutter 216 | D12 Rampart 241 | 89.5 / 91.0, 59.3 / 91.2 | 0W 1D 1L |
| Miranda Sabre 1,466 | D7 Sentinel 1,604 | 57.6 / 100, 71.8 / 100 | 0W 0D 2L |
| Miranda Sabre 1,466 | D7 Anvil 1,564 | 53.5 / 90.1, 70.9 / 93.5 | 0W 0D 2L |
| Miranda Bulwark 1,503 | D7 Anvil 1,564 | 37.5 / 83.8, 45.1 / 83.5 | 0W 0D 2L |
| Miranda Flak 1,595 | D7 Sentinel 1,604 | 89.8 / 100, 100 / 100 | 0W 1D 1L |
| Excelsior Halberd 2,917 | D7 K'tinga 2,752 | **100 / 70.8, 67.3 / 52.3** | **2W 0D 0L** |
| Excelsior Halberd 2,917 | Fek'Lhr Bloodwing 2,697 | 51.1 / 100, 35.8 / 100 | 0W 0D 2L |
| Excelsior Rampart 3,532 | D7 K'tinga 2,752 | **100 / 74.3, 74.2 / 68.6** | **2W 0D 0L** |
| Excelsior Aegis 3,368 | Kron Warden 3,378 | 76.8 / 100, 84.1 / 100 | 0W 0D 2L |
| Excelsior Sentinel 3,471 | Kron Warden 3,378 | 92.3 / 100, 83.9 / 99.2 | 0W 0D 2L |
| Excelsior Shield 3,678 | Bloodwing mk2 2,904 | 96.2 / 100, 94.6 / 100 | 0W 1D 1L |
| Excelsior Phalanx 3,850 | Kron Warden 3,378 | 96.9 / 100, 94.7 / 100 | 0W 2D 0L |
| **Akira Spear 5,061** | Kron Warhammer 4,540 | **100 / 49.3, 100 / 30.7** | **2W 0D 0L** |
| **Akira Spear 5,061** | C9 Hive 5,129 | **100 / 87.2, 100 / 49.2** | **2W 0D 0L** |
| Akira Spear 5,061 | Excelsior Phalanx 3,850 | 100 / 98.2, 100 / 99.1 | 0W 2D 0L |

- **The Sabre's 4-0 record was against corvettes.** At its own bill (1,466) it loses both
  ways to the 1,564-1,604 D7s, and so do the Bulwark and the Flak. Cheap research, dear
  build on a 208-cell hull is a real disadvantage once the opponent is a frigate that
  spends its research on guns; the Miranda block tops out two rungs below the D7 block.
- **The Halberd is the first Fed ship that beats a same-bill Klingon**, and the Rampart
  repeats it: both take the D7 K'tinga 2-0 without dropping below 67%, and the K'tinga is
  the Klingon line's own complete-ship rung. The Fed photon rake wins the cruiser fight.
- **Then the Kron/Bloodwing wall.** Bloodwing mk1 (2,697) beats the Halberd 2-0 and
  Bloodwing mk2 holds the Shield to a draw and a loss; the Kron Warden (3,378) beats the
  Aegis and the Sentinel and only draws the Phalanx. Between 2,700 and 3,900 bills the
  Klingon line has better hulls per credit, which is exactly what its b/r sits at.
- **The Akira is the break.** At 5,061 it wins every flight against the 4,540 Warhammer and
  the 5,129 Hive and holds 100% in three of four, and it draws its own predecessor twice.
  That is the jump the Excelsior block could not make at 21,410 key: 642 cells, eight
  tubes, six 360-degree arrays and a powered nacelle.

### The Lance: a bearing upgrade, not a damage one (2026-12-02)

`LLM-Akira Lance mk1` is the Spear's layout with one swap: the eight 2x6 Mk2 tubes come
off the rims and six 3x6 `Fed_HeavyPhotonTorpedo_Mk1` go on in their place. Three per
side is the most the rim holds - two side by side at y6-11 and a third in the band the
rim narrows through at y12-17 - so the plan's six heavies are exactly what the geometry
allows. Everything else is the Spear: the canopy wall, six 360-degree arrays, six
interceptors, the 1KW belt, bioplates, the relay-fed nacelles, and `Combat: Artillery`.
It compiles 642/642 with 0 errors at **28,481 dps in six heavies** (31,018 total),
thrust 1,002,200, build **4,554** - 507 cheaper than the Spear, because six launchers
cost less than eight and the power bill is smaller.

**The mk3 beam is not mountable, and that is why the step is 2,860 and not 4,110.**
`Phasor_Beam_mk3` is 3x8 at 90 degrees, and `shiplayout.py --fits` shows its legal
origins exist only in the bow triangle (y0-16). The one 3-wide by 8-tall run big enough
for it, x10-12 at y0-7, is the canopy wall: mounting a beam means deleting a
`Fed_CanopyShield` block, which is 100,556 hp for a weapon the armoury prices at **9
dps** (56 damage every 6 s). So no beam goes on the hull, `beam_wepons_mk2` and
`beam_wepons_mk3` (1,250 of research) are bought by nothing on the line, and the G3a
group's real marginal is just `HeavyPhotonTorpedo_Mk1` at 2,860. The line total drops
from 75,291 to 74,041 for the same reason.

**On paper the rake wins on dps and loses on bearing.** A Mk2 tube is 505 dps per cell
against the heavy's 264 - eight of them are 48,435 dps where six heavies are 28,481. But
the compile's coverage line is the other half of the story: the Spear reads **bow 51.0k /
fwd45 2.5k**, the Lance reads **bow 31.0k / fwd45 31.0k**. The heavy battery keeps firing
when the target is 45 degrees off the bow and opens at 10,000 instead of 8,000.

### The Lance flown (2026-12-02)

`specs/akira-lance.txt`, tags `lan-`: ten flights, both directions, 90 s, four installs.
Score is the last sample's health; a margin inside 5% is a draw.

| Lance (build 4,554) | opponent (build) | both ways (Lance% / theirs) | record |
|:--|:--|:--|:--|
| Akira Lance | Akira Spear 5,061 | 100 / 98.8, 100 / 97.9 | 0W 2D 0L |
| Akira Lance | Kron Warhammer 4,540 | **99.9 / 47.6, 100 / 20.2** | **2W 0D 0L** |
| Akira Lance | C9 Hive 5,129 | **100 / 78.0, 100 / 72.1** | **2W 0D 0L** |
| Akira Lance | C9 Warblood Rampage 7,932 | 54.4 / 100, 64.6 / 99.9 | 0W 0D 2L |
| Akira Lance | Qeh'Ral Iron Talon 8,703 | 79.5 / 100, 100 / 100 | 0W 1D 1L |

- **Against its own step it is a stalemate, not a pass.** Both ships end a 90 s duel at
  ~100%: on a 642-cell hull with 156 bioplate cells the health pool is larger than either
  battery can chew through in the clock, so the head-to-head says nothing about which
  gun is better - only that neither is a downgrade. The Lance does the same job for 507
  less build, which is the honest case for it.
- **It beats the two Klingon ships at its own bill 2-0 each, holding 100%**, exactly as
  the Spear did: the Warhammer (4,540) down to 47.6 / 20.2 and the Hive (5,129) to 78.0 /
  72.1. The 90-degree arcs are what make the second flight look better than the Spear's -
  the Hive is a carrier that manoeuvres, and the Lance's battery stays on it.
- **Its ceiling is about 1.7x its bill.** The C9 Warblood Rampage (7,932) takes it 2-0
  and the Qeh'Ral Iron Talon (8,703) takes it once and draws once at 100/100 - the two
  ships are 3,400-4,100 dearer, so losing is the expected shape, but 54% against the
  Rampage is a real gap, not a clock artefact. That gap is the Sovereign's job.
- **Power holds.** 308 modules, every one `Powered=True`, and the plant still has
  charge at the end of the fight; the relay rows that light the nacelles are unchanged
  from the Spear.

### What that leaves for G4 and above

The relay fix unblocks the Sovereign and Galaxy authoring as well - both have detached
nacelle columns - but neither is authored yet. The Sovereign needs `shiplayout.py --fits`
run for its 4x4 engines first, and the Galaxy's 19,001 hull chain is still the line's
worst step per credit.

## Open choices

- **Nebula as the cheap second capital.** 14,881 for 778 cells, and it makes the
  Galaxy 8,000 cheaper. Only worth it if the line wants two capitals.
- **Frigate shields on the Miranda.** 4,150 once `Heavy_Shields` is on the line, for
  37,745 hp per 4 cells on a hull the line leaves behind; the "old hulls stay useful"
  argument, not the current plan.
- **Advanced canopy (18,200).** 125,019 per 3x6, +25% over the canopy for +70%
  research; a late luxury, not on the line.
- **Carrier / troop branch.** `FighterBay` at 1,060 and `ShipboardAssault` at 1,100
  are cheap, but a wing is only as good as the fighter design and the Klingon
  experiment showed a bigger dock buys nothing. Off-line until a Fed wing exists.
