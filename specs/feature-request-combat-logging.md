# Feature request: log combat outcomes

Submitted 2026-11-30 as https://github.com/TeamStarDrive/StarDrive/issues/568
Title used: `[ENHANCEMENT] Add verbose logging for combat outcomes`
Type: diagnostic only — no behaviour change. Line numbers are from our 2026-11-29
checkout of `main`.

---

**Title:** Combat outcomes are invisible in `blackbox.log`: log the death, the module
loss, the launch, the boarding, the landing and the capture, behind the existing
verbose switch

## The problem

A whole fight can happen and `blackbox.log` will not say a word about it.

No line when a ship dies. No line when a gun gets shot off. No line when a carrier
launches, or when it should launch and doesn't. No line when a boarding works. No
line when troops land. No line when a planet changes hands.

So the only record is the summary box on screen and whatever the player happened to
be looking at. Every "why did this ship blow up", "why did the carrier never launch",
"why did that planet flip" turns into a guessing game: watch the hull number tick
down and try to work backwards.

The game already knows all of these answers when they happen. It just doesn't write
them down.

## What we could not answer from a duel log

We fly scripted fights with no UI, then read `blackbox.log`. Here is what kept
happening:

- **A ship dies and nothing says what killed it.** One fight had the defender at
  98.9% hull in the last log sample and "defender destroyed" in the result. Nothing
  in the log covered the jump from 98.9% to zero. Which hit? Which weapon? No idea.
- **Module damage can't be traced.** We see hull percent fall, but not which modules
  broke, where on the ship, or what broke them. A weapon that always misses looks
  exactly like a weapon whose damage is all soaked up by armour.
- **Missiles vanish unaccounted for.** Point defence either works or doesn't, and the
  only evidence is that the missile isn't there any more.
- **A carrier that won't launch looks the same as one that never tried.** On
  2026-11-29 a CV17 and a stock dropship each flew 20 fights at boarding range with
  marines aboard: zero launches, no error, no log line.
- **Boarding, landings and invasions are silent.** A freighter taken by troops, a
  troop landing on a world, a colony captured — none of it gets logged. The
  `Notifications` popup only goes to the player, not to the file.

Each one of those is a single line of text, written at the spot where the game has
already made the decision. Nothing is missing from the code that decides. Only the
reporting is missing.

## The change we are asking for

One line per event, printed at the place that already knows the answer, and only
when `GlobalStats.VerboseLogging` is on (see the switch note below). Everything in
the line is a value the site already has.

| event | where | line should carry | why we can't work it out today |
|---|---|---|---|
| hull lost | `Ship.Die` | ship name, hull % and hp/max, killing weapon UID, attacker ship, source type, `cleanupOnly`, `ReallyDie`, position, speed | hull samples stop the frame the ship leaves; the killing hit left with the projectile |
| module lost | `ShipModule.Die` | parent, module UID, module type, grid `Pos` and `XSize`x`YSize`, max hp, explosive, critical (bridge / power plant), source kind, weapon UID, parent hull % | hull numbers show damage happened, not where; a fight can't be replayed as a damage map |
| missile shot down | `Projectile.DamageMissile` | interceptor weapon and ship, missile weapon UID, killing damage, position | a missile that disappears proves nothing right now |
| carrier launch | `Ship.OnShipLaunched` | carrier, launched design, hangar module, launch cost | 20 fights with no launch and no line is how we found this |
| ship boarded | `LoyaltyChangeDueToBoarding` | ship, old empire, new empire, hull %, troops still aboard | the only sign is the ship changing colour on screen |
| troop lands on a hull | `Troop.LandOnShip` | hull boarded, hull it came from, that hull's empire | boarding parties and cargo moves look the same |
| troop lands on a world | `Troop.AssignTroopToTile` | planet, owner, troop level, host ship it came from | an invasion and a lost troop are both silent |
| colony captured | `Planet.ChangeOwnerByInvasion` | planet, old owner, new owner, planet level, troops | the notification is player-facing only |
| boarding declined | `AssaultShipCombat.TryBoardShip` / `AssaultTargetShip` | the gate that returned, plus its operands (role, committed vs half defence, range) | see below; this is the one that started it |

The two that matter most, as copyable sketches:

```csharp
// Ship.Die — one line per ship lost
string weapon   = LastDamagedByWeapon ?? "none";
string attacker = LastDamagedBy is Ship s ? s.Name : "none";
string source   = pSource != null ? pSource.GetType().Name : "none";
Log.WarningVerbose($"SHIPDIED {Name} hull={HealthPercent*100f:0.0}% ({Health:0}/{HealthMax:0}) "
                 + $"lastWeapon={weapon} attacker={attacker} src={source} "
                 + $"cleanup={cleanupOnly} pos={Position} speed={Velocity.Length():0}");
```

```csharp
// ShipModule.Die — one line per module lost, at the cell it occupied
if (!cleanupOnly) // the bulk pass at ship removal would log the whole grid
    Log.WarningVerbose($"MODULEDIED {Parent.Name} {UID} type={ModuleType} at={Pos.X},{Pos.Y} "
                     + $"size={XSize}x{YSize} hp={ActualMaxHealth:0} explosive={Explodes} "
                     + $"critical={(IsCommandModule ? "bridge" : ModuleType == ShipModuleType.PowerPlant ? "power" : "none")} "
                     + $"by={sourceKind(source)} weapon={weaponUID(source)} shipHull={Parent.HealthPercent*100f:0.0}%");
```

Two small things the sites need before the line can tell the truth:

- **Remember which weapon landed the hit.** By the time a module or ship dies, the
  projectile no longer carries its weapon (or it was a beam and is gone). So save the
  weapon UID when the damage arrives — one string field on `ShipModule` and one on
  `Ship`, set in `ApplyDamage` / `SetLastDamagedBy` — and read it when the thing dies.
- **Keep that field separate from `LastDamagedBy`.** Blast damage with no source
  clears `LastDamagedBy`, which is right for gameplay but would also wipe the weapon
  exactly in the chain reactions where we most want to know what started it.

## The boarding gate (the case that led to the rest)

`AssaultShipCombat.TryBoardShip()` gives up without a word. Four bare `return;` lines
at 24, 28, 30 and 34 (no owner / still spooling / player turned it off; no troop bay
or no marines; target role at or below `RoleName.drone`; nothing worth committing),
and `AssaultTargetShip()` has three `return false` guards at 46, 50 and 53 (2 s spawn
delay; same team, can't be boarded, or may-not-board; no assault ops, or target
outside `DesiredCombatRange * 2`). Between them sits one silent skip: the
commit-vs-defence check, where `totalTroopStrengthToCommit` has to beat half the
defender's `BoardingDefenseTotal` and the loser is never named.

What we measured: a CV17 and a stock dropship each flew 20 fights and never launched.
The same CV17 against a stock `Neutron Mk1` captures in 5 of 6 fights, in 39–68 s —
again with no line either way. Ordered by hand (`shuttle.AI.OrderTroopToBoardShip`),
its shuttles board straight away. So the ship can do it; the order is what's missing.
And that is the whole point: "never got the order" and "got the order and refused"
leave the same evidence today. One gate is broad on purpose — line 29 turns down any
non-faction target at or below `drone`, and carriers, bombers, support ships and troop
ships all sit there.

```csharp
Log.WarningVerbose($"[board {Owner.Name}] declined: role {Target?.ShipData.Role} <= drone, non-faction");
Log.WarningVerbose($"[board {Owner.Name}] declined: commit {totalTroopStrengthToCommit:0} <= "
                 + $"defense {enemyStrength:0} at range {Owner.Position.Distance(Target?.Position ?? Owner.Position):0}");

// AssaultTargetShip returns a bare bool: either log at each return false,
// or give it an out string gate that TryBoardShip logs once. ~15 lines either way.
```

## Why `Log.WarningVerbose` and not `Log.Info`

`Log.Info` is `[Conditional("DEBUG")]` (`Utils/Log.cs:616`), which means the compiler
deletes the call in a release build. It can never reach a player's log, no matter what
the settings say.

`Log.WarningVerbose` (`:637`) checks `GlobalStats.VerboseLogging`, a saved config
option (`GlobalStats.cs:394`). That option is forced on in DEBUG builds (`:397-399`)
and whenever a debugger is attached (`Log.cs:143`). So: our debug runs always print
it, a release player who turns the option on gets the reasons in the log they would
paste into a bug report, and everyone else gets nothing.

## Volume

A handful of lines per event, not per frame. A 240 s duel gives a few lines per ship
killed plus one per module, and only with the option on. The per-hit and per-shot
detail we also read locally is far higher volume, and we are **not** asking for it
here — if anyone wants it, it needs its own switch, not this one.

## What we did on our side (for reference, not part of the ask)

We collected this from a headless duel runner, using a small static `CombatTelemetry`
class of `Action` hooks (`OnDamage`, `OnModuleDestroyed`, `OnMissileIntercepted`,
`OnShipLaunched`, `OnShipBoarded`, `OnTroopLanded`, `OnPlanetCaptured`) called at the
sites in the table, plus `STARDRIVE_LOG_FILE` so parallel headless runs each get their
own `blackbox.log`. That shape is right for a test harness and wrong to ask for as a
game feature: every call site needs a null check, it adds public API, and normal play
never sets any of the hooks. The log lines above give a player the same answers with
no new API. We are happy to match whatever shape upstream prefers — lines in place,
hooks, or both.

## Non-goals

- No change to any condition, threshold or order. A fight must play out identically
  with the option on and off.
- No new environment variable, config entry or UI. `GlobalStats.VerboseLogging`
  already exists and stays the only switch.
- No new file. Output goes into the existing `blackbox.log`.
- Nothing written when the option is off: the log is byte-for-byte what it is today,
  debug or release.

## Acceptance

With `VerboseLogging` on, a duel that ends in a kill writes: one `SHIPDIED` line
naming the winning weapon, one `MODULEDIED` line per module lost including its grid
position, a line for every launch and every interception, one line each for boardings,
troop landings and planet captures, and — for a carrier that gets to boarding range
and still doesn't launch — exactly one line naming the gate that stopped it and the
values it compared. With the option off, `blackbox.log` is unchanged.
