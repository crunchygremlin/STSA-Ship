# Flying STSA designs against a planet

The arena rig is ship-vs-ship only. Planet assaults are flown by the **vanilla**
test runner (it has the `planet` verb) against an STSA install's merged Content.
Measured 2026-12-01, all flights `PASS planet`.

## The route

```bash
INST=~/Code/STSA-Ship/stardrives/stardrive1

# 1. the design the spec names must be in the merged tree, with ModName blanked
mkdir -p "$INST/game/Content/ShipDesigns/STSA"
cp designs/"LLM-D7 Bomber mk1.design" "$INST/game/Content/ShipDesigns/STSA/"
sed -i 's/^ModName=Star Trek/ModName=/' \
  "$INST/game/Content/ShipDesigns/STSA/LLM-D7 Bomber mk1.design"

# 2. run from three levels under game/, so the test's ../../../game lands on the install
cd "$INST/UnitTests/bin/Debug"
STARDRIVE_COMBAT_DATA=/tmp/stsa-planet \
STARDRIVE_LOG_FILE="$INST/blackbox-planet.log" \
WINEPREFIX="$INST/prefix" WINEDEBUG=-all \
  wine 'C:\Program Files\dotnet\dotnet.exe' \
    'Z:\mnt\fire\StarDrive\UnitTests\bin\Debug\TestRunner.dll' planet "$PWD/spec.txt"
```

`TestRunner.dll` and `UnitTests.dll` come from `/mnt/fire/StarDrive/UnitTests/bin/Debug`
(built 2026-12-01, with the planet verb and the seed/telemetry seams). The game
binaries they load are the vanilla ones next to them, which is why the install's
older `game/StarDrive.dll` is not used.

### Why each part is needed

| rule | what breaks without it |
|---|---|
| `ModName=` blank on the install copy | `IsShipValidForCurrentMod` accepts only an empty `ModName` with no mod active: the ship fails as `Failed to find ship template` |
| designs under `Content/ShipDesigns/**` | `LoadStarterShipsForTesting` resolves names through `GatherFilesUnified("ShipDesigns")`, which is Content plus the active mod |
| install Content, not `/mnt/fire/StarDrive/game/Content` | the install's tree has STSA hulls, modules, weapons, races and 2,171 designs merged; vanilla has none of the mod's hulls |
| not `STARDRIVE_TEST_MOD` | the harness hard-codes vanilla `Platform Base mk1-a`, `Eletron Mk1` and `Ling mk1`, and `UseVanillaShips: false` would load designs only from the mod, which ships none of them |
| one batch per comparison, repeated | `seed=` pins the planet, not the universe. Two *identical* arms in one batch (`llm-base`, `llm-sr`) gave 8 bombs each but `ordnanceMax` 22 vs 44 and hull 0.08 vs 0.15, and the same seed on a 2-line and a 4-line spec gave different runs. Only large differences survive this; repeat an arm before believing a small one |

`designs/` keeps `ModName=Star Trek`; only the copy inside the install is blanked.

## First measurements

Spec `specs/stsa-planet.txt`. Attackers are `LLM-D7 Bomber mk1` unless stated,
preset `packed` (level 4, 1,900 shield, 23 defenders, 12 combat buildings,
10 docked launch-pad ships), 300 s.

The table is one run of the consolidated spec (all `seed=41600`), so it is the
reference batch:

| arm | bombs | first bomb | ordnance max | hull at end | escorts | notes |
|---|---:|---:|---|---:|---|---|
| `bare`, 120 s | **98** | 5.67 s | 208 -> 208 | 1.00 | - | the whole magazine: 208 ordnance / 2 = 104, 98 delivered, bays untouched |
| `packed` base | 8 | 5.58 s | 208 -> 22 | 0.08 | - | one volley, then the bays are gone |
| `packed`, `dock=0;money=0` | 16 | 5.60 s | 208 -> 148 | 0.47 | - | no defenders left; bays take half the loss |
| `packed` + 4x `LLM-D7 Anvil mk1` | **61** | 5.58 s | 208 -> 66 | 0.25 | 4/4 | best delivery of the batch; shield 1,900 -> 1,898 |
| `packed`, `spawnat=1100` | 16 | 1.93 s | 208 -> 208 | 0.46 | - | arrives inside the well: every bay survives, but it still stops after two volleys |
| `DefaultCombatState=Artillery` | 8 | 5.58 s | 208 -> 140 | 0.22 | - | same first-bomb time as `ShortRange` |
| `LLM-B'rel Bomber mk1` (3 bays) | 3 | 5.50 s | 78 -> 30 | 0.58 | - | one volley, hull survives |
| `LLM-C9 Warblood Rampage mk1` | 0 | - | 6,800 -> 1,800 | 0.81 | - | no bomb bays; `Bombard` state but nothing to drop |

What the table settles:

- **Bay attrition, not ammo, is the ceiling on a defended world.** A D7's magazine
  is 104 bombs and it empties it on a bare planet. Under the packed planet the
  `ordnanceMax` reading collapses whenever bombs stop (208 -> 22-148) because
  `OrdnanceMax` is the surviving bays plus lockers, and the bays are what died.
  `NuclearBombBay2x2` is 2,000 hp over four cells (500 hp/cell) against 1,791/cell
  for steel plate, and `Restrictions O` means a bay always sits on the outer ring,
  so no plate can cover one.
- **Escorts are the one lever that clearly moves delivery** (8-16 -> 61 bombs in the
  same batch, escorts 4/4 alive, launch-pad ships cleared). They buy the bomber time,
  not bay hit points: the bays still lost two thirds of their capacity.
- **The shield is a rate gate.** A `packed` world recharges 1 shield per 5 s = 12/min;
  61 bombs in 300 s is 12.2/min, which only just reached the shield (1,900 -> 1,898).
  Anything under ~12 bombs/min sustained is invisible to a shielded world, whatever
  its magazine.
- **Arriving inside the well saves the bays but not the clock:** 208 -> 208 capacity
  with 16 bombs, still only two volleys before the ship left orbit.

Also measured: the first volley's bombs land at 5.58 s, from ~4,700 units out, before
the hull has closed - `Orbit.InOrbit` is a state flag, not a distance test. Stance
(`ShortRange` vs `Artillery`) did not change the bomb clock at all.

## What it means for the line

The bomber rungs are not short of bays, magazine or research. They are short of
surviving bays, and no amount of plate protects an `O`-only module. Within the
design rules the levers are: stay out of the long-range buildings' envelope until
the fleet's warships have taken them (the game's own order sends only warships
in), use escorts to hold the launch pads off, and treat a bomber's delivery as
its bay hit points rather than its magazine.
