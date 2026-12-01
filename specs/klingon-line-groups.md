# Klingon line - 33 research groups

Snapshot of `tools/line-groups.py --md`, 2026-12-01. 35 designs, total 135,021 (module 96,540 + hull 38,481).

`off` / `def` / `sup` split a group's module marginal by what each node unlocks; `hull` is its own column; `dead` is research no later design mounts. A node printed `>G8b` is mounted again by G8b; a node with no arrow is that group's dead end.

| group | off | def | sup | hull | all | dead | designs (win-draw-loss) |
|:--|--:|--:|--:|--:|--:|--:|:--|
| G0 BARE | 0 | 0 | 0 | 0 | 0 | 0 | LLM-B'rel Ember mk1 [PC] 3W 0D 6L |
| G0a SHIELD | 0 | 350 | 0 | 0 | 350 | 0 | LLM-D12 Buckler mk1 [PC] 3W 0D 0L |
| G0b ARMOUR | 0 | 450 | 0 | 0 | 450 | 0 | LLM-D12 Rampart mk1 [PC] 1W 0D 1L |
| G0c FLAK | 0 | 520 | 0 | 0 | 520 | 0 | LLM-D12 Flak mk1 [PC] 0W 1D 2L |
| G0d STING | 710 | 0 | 0 | 0 | 710 | 0 | LLM-D12 Sting mk1 [PC] 1W 0D 3L |
| G1 SABRE | 570 | 0 | 360 | 380 | 1,310 | 140 | LLM-Riskadh Sabre mk1 [PF] 14W 0D 2L |
| G1a TROOP | 0 | 0 | 1,100 | 0 | 1,100 | 600 | LLM-D10Riskadh Legion mk1 [PF] 0W 0D 1L |
| G1b BOMBER | 0 | 0 | 410 | 0 | 410 | 0 | LLM-B'rel Bomber mk1 [PC] unflown |
| G2 TORCH | 0 | 0 | 0 | 600 | 600 | 600 | LLM-Komo Val Torch mk1 [TB] 6W 0D 0L |
| G3 K'TINGA | 0 | 0 | 400 | 4,400 | 4,800 | 0 | LLM-D7 K'tinga mk1 [CA] 6W 0D 6L |
| G3b BOMBER | 0 | 0 | 0 | 0 | 0 | 0 | LLM-D7 Bomber mk1 [CA] unflown |
| G4 BIRD | 890 | 0 | 0 | 0 | 890 | 530 | LLM-Plasma Bird mk4 [PC] 0W 0D 3L |
| G5 BLAZE | 1,220 | 0 | 0 | 0 | 1,220 | 0 | LLM-SuQ'Jagh Blaze mk1 [CL] 9W 0D 5L |
| G6 PURPLE | 1,740 | 0 | 0 | 0 | 1,740 | 1,740 | LLM-B'rel mk1 [PC] 4W 0D 2L, LLM-Plasma Bird mk3 [PC] 1W 0D 0L |
| G7 MISSILE | 2,820 | 0 | 0 | 0 | 2,820 | 820 | LLM-D4 Missile Bird mk1 [PC] 2W 0D 3L |
| G8 PREDATOR | 0 | 0 | 0 | 2,000 | 2,000 | 2,000 | LLM-D4 Predator mk1 [DD] 0W 1D 6L |
| G8b HARRIER | 4,920 | 0 | 0 | 0 | 4,920 | 0 | LLM-D7 Harrier mk1 [CA] 0W 2D 0L |
| G9 BLUE | 2,880 | 0 | 0 | 0 | 2,880 | 0 | LLM-Plasma Bird mk2 [PC] 0W 3D 0L |
| G10 KVORT | 0 | 0 | 0 | 1,600 | 1,600 | 1,600 | LLM-K'vort mk1 [FF] 5W 0D 4L, LLM-Plasma Bird mk1 [PC] 8W 1D 1L |
| G10a SENTINEL | 0 | 1,500 | 0 | 0 | 1,500 | 0 | LLM-D7 Sentinel mk1 [CA] 2W 0D 4L |
| G10b ANVIL | 0 | 2,650 | 0 | 0 | 2,650 | 0 | LLM-D7 Anvil mk1 [CA] 4W 0D 0L |
| G10c AEGIS | 0 | 8,600 | 0 | 0 | 8,600 | 0 | LLM-D7 Aegis mk1 [CA] 0W 0D 2L |
| G11 HAMMER | 2,860 | 0 | 0 | 0 | 2,860 | 0 | LLM-D7 Hammer mk1 [CA] 7W 2D 6L |
| G11a HIVE | 0 | 0 | 11,300 | 6,500 | 17,800 | 11,300 | LLM-C9 Hive mk1 [CB] 0W 1D 0L |
| G11b WARDEN | 5,250 | 1,200 | 0 | 0 | 6,450 | 2,150 | LLM-Kron Warden mk1 [BC] 1W 1D 0L |
| G12 KRON | 0 | 0 | 0 | 0 | 0 | 0 | LLM-Kron Warhammer mk1 [BC] 6W 0D 1L |
| G13 BLOODWING | 0 | 0 | 0 | 4,000 | 4,000 | 0 | LLM-Fek'Lhr Bloodwing mk1 [CC] 6W 2D 6L |
| G13a BLOODWING2 | 6,860 | 0 | 0 | 0 | 6,860 | 0 | LLM-Fek'Lhr Bloodwing mk2 [CC] 1W 1D 0L |
| G13b IRONCLAD | 0 | 3,600 | 0 | 10,001 | 13,601 | 2,501 | LLM-Qeh'Ral Ironclad mk1 [BB] 0W 2D 0L |
| G13c VANGUARD | 5,860 | 0 | 0 | 0 | 5,860 | 0 | LLM-Qeh'Ral Vanguard mk1 [BB] 0W 2D 0L |
| G14 TALON | 0 | 5,100 | 0 | 0 | 5,100 | 0 | LLM-Qeh'Ral Iron Talon mk1 [BB] 12W 3D 1L |
| G16 WARBRINGER | 0 | 10,570 | 0 | 9,000 | 19,570 | 19,570 | LLM-Negh'Var Warbringer mk1 [DN] 3W 8D 1L |
| G15 RAMPAGE | 7,520 | 0 | 4,330 | 0 | 11,850 | 11,850 | LLM-C9 Warblood Rampage mk1 [CB] 16W 5D 8L |
| **total** | 44,100 | 34,540 | 17,900 | 38,481 | 135,021 | | 35 designs |

## What each group buys

### G0 BARE

- **dead** -

### G0a SHIELD

- **def** Energy_Shielding:350>G3b
- **dead** -

### G0b ARMOUR

- **def** Advanced Materials:450>G1b
- **dead** -

### G0c FLAK

- **def** Point Defense:520>G3b
- **dead** -

### G0d STING

- **off** Cannons:150>G1, PhotonTorpedo_Mk1:560>G2
- **dead** -

### G1 SABRE

- **off** beam_wepons:190>G8, MissileTheory:380>G7
- **sup** WarpTheory:140, FigateEngines:220>G1b
- **dead** WarpTheory:140

### G1a TROOP

- **sup** Fleet Supply:500>G11a, ShipboardAssault:600
- **dead** ShipboardAssault:600

### G1b BOMBER

- **sup** Ace Training:410>G2
- **dead** -

### G2 TORCH

- **dead** Corvettes_2:600

### G3 K'TINGA

- **sup** WirelessPower:400>G4
- **dead** -

### G3b BOMBER

- **dead** -

### G4 BIRD

- **off** PlasmaThrowers:180, Ionic Weaponry:350, PlasmaVectoringII:360>G5
- **dead** PlasmaThrowers:180, Ionic Weaponry:350

### G5 BLAZE

- **off** AutoTuretsMk1:160>G10c, AutoTuretsMk2:1060>G10b
- **dead** -

### G6 PURPLE

- **off** Plasma Vectoring III:1740
- **dead** Plasma Vectoring III:1740

### G7 MISSILE

- **off** MissileTurret:820, MRM_mk1:2000>G8
- **dead** MissileTurret:820

### G8 PREDATOR

- **dead** FrigateConstruction_2:2000

### G8b HARRIER

- **off** PhotonTorpedo_Mk2:1060>G10b, Advanced_Torpedos:3860>G10a
- **dead** -

### G9 BLUE

- **off** Plasma Vectoring IV:2880>G10
- **dead** -

### G10 KVORT

- **dead** Spaceport:200, Shipyards:400, SmallStations:1000

### G10a SENTINEL

- **def** Heavy_Shields:1500>G10b
- **dead** -

### G10b ANVIL

- **def** frigate_shealds:2650>G11
- **dead** -

### G10c AEGIS

- **def** Armored_Shield:3100>G12, CanopyShields:5500>G13b
- **dead** -

### G11 HAMMER

- **off** HeavyPhotonTorpedo_Mk1:2860>G11b
- **dead** -

### G11a HIVE

- **sup** FighterTheory:550, BattleRaiders:2250, Shuttlebay_5x9:4250, crusier_dock:4250
- **dead** FighterTheory:550, BattleRaiders:2250, Shuttlebay_5x9:4250, crusier_dock:4250

### G11b WARDEN

- **off** beam_wepons_mk2:400, beam_wepons_mk3:850, AntiFighterSystems:900, prototype_beams:3100>G12
- **def** HeavyPD:1200>G13
- **dead** beam_wepons_mk2:400, beam_wepons_mk3:850, AntiFighterSystems:900

### G12 KRON

- **dead** -

### G13 BLOODWING

- **dead** -

### G13a BLOODWING2

- **off** Advanced_Torpedos_mk2:6860>G14
- **dead** -

### G13b IRONCLAD

- **def** platform_armour:500, advanced_platform_armour:3100>G13c
- **dead** platform_armour:500, networked_Systems:2001

### G13c VANGUARD

- **off** HeavyPhotonTorpedo_Mk2:5860>G14
- **dead** -

### G14 TALON

- **def** prototype_platform_armour:5100>G15
- **dead** -

### G16 WARBRINGER

- **def** platform_biomechinal_armour:10570
- **dead** dreadnoughts:9000, platform_biomechinal_armour:10570

### G15 RAMPAGE

- **off** AutoTuretsMk3:2960, AutoTuretsMk4:4560
- **sup** FrigateConstruction:380, FusionReactor:450, ExtremeFusionReactor:1000, AntiMatter:2500
- **dead** FrigateConstruction:380, FusionReactor:450, ExtremeFusionReactor:1000, AntiMatter:2500, AutoTuretsMk3:2960, AutoTuretsMk4:4560

