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
| one arm per spec | `seed=` pins the planet, not the universe: the planet's own turns run on `SeededRandom(index+1+steps)` and the scenario's position follows its line number, so the **slot** an arm sits in changes its run. Two *identical* arms in one batch (`llm-base`, `llm-sr`) gave 8 bombs each but `ordnanceMax` 22 vs 44 and hull 0.08 vs 0.15. For an A/B, give each arm its own one-line spec so both run at index 0 (`specs/stsa-planet-fleet-*.txt`) |

`designs/` keeps `ModName=Star Trek`; only the copy inside the install is blanked.

## First measurements

Spec `specs/stsa-planet.txt`. Attackers are `LLM-D7 Bomber mk1` unless stated,
preset `packed` (level 4, 1,900 shield, 23 defenders, 12 combat buildings,
10 docked launch-pad ships), 300 s.

The table is one run of the consolidated spec (all `seed=41600`), so it is the
reference batch - read it for directions, not for exact A/B deltas: the arms sit at
different slots, and the slot alone moves the result (see the row above).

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

## Arriving with the fleet's warships (2026-12-01)

Does a bomber that arrives with the fleet's orbiting warships deliver more than one
going in alone? `escort=` is exactly that order - warships spawned in an aggressive
orbit of the target, as `Fleet.OrbitWhileTroopsLand` sends them in while troops go
down. Three arms, each the only line in its own spec so it runs at index 0 (same
universe, planet, spawn and RNG): `specs/stsa-planet-fleet-{alone,k4,mixb}.txt`,
`packed`, `seed=41600`, 600 s. Three runs of each arm gave the same numbers.

| arm | bombs | volleys | bombed until | shield low | bomber at the end | escorts |
|---|---:|---:|---:|---:|---|---|
| alone | 8 | 1 | 5.7 s | 1,892 | 23% hp, `AwaitingOrders`, 1,078 units out | - |
| + 4x `LLM-D7 K'tinga mk1` | **40** | 5 | 42.7 s | 1,867 | 14% hp, `Flee` at 45 s | 0/4, all gone by 161 s |
| + `LLM-C9 Warblood Rampage mk1` + 2x K'tinga | **48** | 6 | 36.9 s | 1,858 | 22% hp, `Flee` at 40 s | 1/3 (the C9, 30% hp) |

- **Yes, by five to six times: 8 -> 40-48 bombs, and it is passes, not bays or
  ammunition.** Alone, the bomber closes for 5.6 s, drops one volley from 4,853
  units, is at 1,078 units and 23% hull by 40 s and never gets back into orbit (its
  `velocityMax` falls 1,356 -> 266, so the planet's fire has its engines). With
  escorts it holds the battlefield: 662 units, five or six volleys between 5.6 and
  42.7 s, and its bays still hold 92-140 capacity with 112-128 ordnance in the locker
  when it leaves.
- **The escort does two jobs, and the battleship does more of both.** Four frigates
  cut the launch-pad ships to 2 by 30 s and to 0 by 60; the C9 clears them before
  30 s. The frigates soak and die (0/4 after 161 s); the C9 holds the orbit and is
  still alive at 600 s.
- **None of it reaches the city.** Every bomb in all three arms is a shield hit
  (`shieldHits` = bombs, 0 aimed, 0 building damage): the shield bottoms at
  1,858-1,892 of 1,900 and is full again by 180-240 s. 48 bombs cost a peak of ~42
  shield against 600 s of recharge (120). **Against a shielded world, escorting the
  bomber still is not the lever** - the delivery only counts once the fleet has
  brought the shield down or the bomber can keep bombing past a minute.
- **With escorts the limit moves off the bays and onto the bomber's own survival.**
  It leaves at 25-31% hull with a live bay and over half its locker (112-128 of 208).
  For the line, the
  escort rung is worth more hull and a later `Flee` threshold (or a bomber that keeps
  bombing while damaged) rather than more magazines or more bay hit points.

Method note: the first version of this comparison was one 6-line spec, arms
interleaved and repeated. It gave 8/52/24/8/24/24, twice over - identical repeats,
but 52 for the first K'tinga arm and 24 for the second. That is the slot effect, not
the escort, which is why the numbers above come from three one-line specs.

## What a bomb is actually worth (2026-12-01)

Delivering 40-48 bombs only matters if a bomb is worth something. Against a colony it
is worth almost nothing:

- `Weapons/Bombs/NuclearBomb.xml` (stock content - byte-identical to
  `/mnt/fire/StarDrive/game/Content`) is `DamageAmount 0`, `BombHardDamage 1`,
  `BombTroopDamage 1`, `BombPopulationKillPerHit .025`. `GeodeticManager.DropBomb`
  takes `BombHardDamageMax` off the planetary shield - **one point per bomb** - and
  once the shield is down `OrbitalDrop.DamageColonySurface` spends the same 1 point on
  the tile and, after a 10-95% roll against the building's `Defense`, on one
  building's hp.
- The `packed` planet's 1,900 shield is three buildings' `PlanetaryShieldStrengthAdded`
  (`Planetary Shield` 600 + `Planet Fortification` 1,000 + `Colony Shield` 300), so it
  is a real colony's shield, not a harness number.

Two arms, each alone in its spec, same fleet and seed
(`specs/stsa-planet-dmg-{sh100,noshield}.txt`, `packed`, `seed=41600`, 600 s):

| planet | bombs | aimed | shield | building hp | population |
|---|---:|---:|---|---:|---:|
| `packed`, `shield=100` | 48 | 0 | 100 -> 100, floor 58 | 218 -> 218 | 2.16 -> 2.16 B |
| shield buildings removed (shield 0) | 61 | 32 | - | 143 -> 139, repaired to 143 | 2.16 -> 1.25 B |

- **48 bombs cannot empty even a 100-point shield**: 8 a volley against 1 hp per 5 s
  turn bottoms at 58 and is full again at 245 s, so the 1,900-point shield was never in
  play.
- **With no shield at all, 61 bombs did 4 building hp of 143 and killed 0.91 B people.**
  The payload is population; buildings mostly shrug (10-95% connect chance against
  `Defense`, 1 hp a hit, 40 hp Bunker), and the 4 points were repaired inside 2 minutes
  (`RepairBuildings(1)` per turn, `CanRepairOrHeal` rolling `100 - intensity` at
  intensity 74-99) while the 0.91 B dead never came back.
- **The fleet's rate was below the recharge.** Regen under threat is `max(1, ...)` per
  5 s turn = 0.2 bombs/s to break even; the best arm delivered 48/600 s = 0.08/s, so
  its shield only fell to 1,858 because it started full - it would never have reached
  0. Breaking 1,900 takes ~1,900 bombs, and ~3.4/s to do it inside 600 s (42x the
  observed rate).
- The locker caps it anyway: 208 ordnance at 2 a bomb = **104 bombs a sortie**, i.e.
  104 shield points - 5% of one `packed` shield.
- **The vanilla lab already flew this at scale, and it is the better citation:** on the
  same `packed` planet 16 `Neutron Bomber Mk2` delivered 1,107-1,515 bombs and still
  ended at 1,900 (floor 405), and 32 of them wiped the colony at ~87 s
  (`/mnt/fire/StarDrive/combat-data/BOMBER-SCENARIOS.md` §10.1, `def-packed-16/32`).
  Our 48-bomb arm is the low end of that curve - the law is the lab's, not a new find.

So 8 -> 48 is a survival result, not a siege result: the escort keeps the bomber
alive and bombing, but 48 one-point hits are noise against a colony's shield.

## What it means for the line

The bomber rungs are not short of bays, magazine or research. They are short of
surviving bays, and no amount of plate protects an `O`-only module. Within the
design rules the levers are: stay out of the long-range buildings' envelope until
the fleet's warships have taken them (the game's own order sends only warships
in), use escorts to hold the launch pads off, and treat a bomber's delivery as
its bay hit points rather than its magazine. And never plan a bombing run to strip a
developed colony: a bomb is 1 hard damage against a 1,900 shield, so the bomber is a
space-combat hull with a bay, not a siege unit.

## Bombs on the line: `LLM-C9 Warblood Bombardier mk1` (2026-12-02)

The follow-up question was whether a *warship* with a few bays helps, and whether enough of them
remove the need for a bomber hull. Answer: it does not merely help, it out-delivers the bomber
wing, because the bay count is the payload and the hull decides how much of it is ever fired.

The hull is the fleet's battleship with a bomb fit and nothing removed:
`specs/layouts/LLM-C9 Warblood Bombardier mk1.layout` -> `designs/LLM-C9 Warblood Bombardier mk1.design`,
4 x `NuclearBombBay2x2` + 2 x `OrdnanceLocker` in the port wing band. 24 of 1,124 cells (2.1 %),
22 credits, 0 compile errors, rung unchanged at 11,280, bomb surface 1.4 % - so `Role` stays
`battleship` and the fleet keeps it in a flank.

**The magazine was already aboard.** `OrdinanceMax` 7,076 = 2 `Kling_HeavyPhotonTorpedoMk2` x 500 +
4 `Kling_TriTorpedoMk1` x 1,000 + 4 `auto_turets_mk4` x 450 + the two lockers' 260 + 16 base.
`baseOrdnanceMax` sums every module's `OrdinanceCapacity` into one pool and `DropBombsAtGoal`
spends from it, so the bays draw on the torpedo store: 2,091 bombs cost 4,182 of 56,608, and each
ship ended at 6,516/7,076. On a torpedo hull the lockers are 3.7 % of the magazine.

| spec | force | bombs | shield @60/120/180/240/300 | end |
|---|---|---:|---|---|
| `bbombs-base.txt` | 1 x Rampage, no bays | **0** | 1900 / 1900 / 1900 / 1900 / 1900 | untouched, 1/1 alive at 75 % |
| `bbombs-1.txt` | 1 x Bombardier | 54 | 1868 / 1872 / 1880 / 1892 / 1900 | dead; one hull is a target |
| `bbombs-8.txt` | 8 x Bombardier (32 bays) | **2 091** | 1618 / 1165 / 708 / 250 / **0** | **wiped 290 s**, 8/8 at 100 % |
| `bbombs-8d7.txt` | 4 x `LLM-D7 Bomber mk1` (32 bays) | 389 | 1647 / 1534 / 1546 / 1558 / 1570 | all 4 dead by 80 s |
| `bbombs-8noshield.txt` | 8 x Bombardier, shield buildings stripped | 985 (853 aimed) | 0 throughout | wiped 44 s, 9 -> 4 buildings, 143 -> 55 hp, free tiles 26 -> 32 |

All `packed`, `seed=41600`, 600 s, `money=0;dock=0`, one arm per spec, one run each (no repeat yet).

- **Equal bays, 5.4x the delivery.** 32 bays on 8 battleships against 32 bays on 4 D7 bombers:
  2,091 vs 389 bombs, and only the battleship arm survived. The vanilla lab's 32-bay arms agree
  (4 Neutron Mk2 = 652, 16 Maggots = 254; `BOMBER-SCENARIOS.md` §13.3).
- **It matches a 256-bay bomber strike** with 32 bays and no losses: 8 hulls x 4 bays wiped `packed`
  at 290 s, against 32 Neutron Mk2 (2,295 bombs, wipe at 87 s) in §11.3. Slower to arrive, but the
  payload is the same order with an eighth of the bays.
- **One hull is worse than none.** The single Bombardier fired 54 bombs (1,900 -> 1,868 and back) and
  died; the unarmed control lived. `Bombard` pulls it out of the line alone, which is where `packed`'s
  long-range buildings want a battleship.
- **It is not a siege answer and not a timing answer.** The shield still has to reach 0 before any
  bomb touches the ground, and the first bomb lands at 14.0 s against the D7's 5.6 s - late for the
  25 s `BombingLeadTurns`.
- **Design rule:** on a line hull that already carries torpedo tubes, fit 4 bays + 2 lockers before
  buying a bomber rung; on a clean gun hull the lockers have to carry the magazine themselves. Fly
  the fit in squadron strength (8+), never as one ship. Full write-up: `BOMBER-SCENARIOS.md` §18.
