# Instrumentation knobs

Every knob added with the headless flight rig and the layout compiler, where it is
read, and what it lets you change **without a rebuild**. Checked against the source
on 2026-11-29; the harness hooks live in the vanilla checkout (`/mnt/fire/StarDrive`,
`UnitTests/`), the rig that sets them lives here in `tools/`.

Read it as three layers: what the harness listens to (env), what the rig turns those
into (positional args), and what the compiler turns a layout into (directives).

## 1. Harness env — `UnitTests/Ships/CombatDataCollectionTests.cs`

Set before `dotnet TestRunner.dll arena`; all are read once at construction, so none
of them can change mid-flight.

| knob | read at | default | what it allows |
|---|---|---|---|
| `STARDRIVE_TEST_MOD` | `StarDriveTestContext.cs:62` | unset = vanilla | loads that directory's `Globals.yaml` through `SetActiveModNoSave`, so every test runs against STSA content. Unset keeps the vanilla assertion intact - existing tests cannot see the mod |
| `STARDRIVE_COMBAT_SECONDS` | `:40` | `240` | the flight cap in sim seconds. The STSA rig flies 60-120 to fit many fights; a fight that reaches the cap is **censored**, not a result |
| `STARDRIVE_LOG_FILE` | `Ship_Game/Utils/Log.cs:117` | `blackbox.log` in cwd | one engine log per process. Without it four installs truncate each other's `blackbox.log`, because they start from the same directory |
| `STARDRIVE_COMBAT_ARENA` | `:56` | `../combat-data/arena.txt` | the spec path, read **before** the universe is created because the quadtree is sized from it once |
| `STARDRIVE_COMBAT_SPACING` | `:57` | `200000` | pair spacing in the arena grid; the universe radius is `max(2e6, grid corner + spacing)`, so on small maps the 2e6 floor wins and the knob is inert |
| `STARDRIVE_COMBAT_DATA` | `:872`, `:1684` | `<install>/combat-data` | output directory for the duel JSON and CSVs. The default is already per-install, which is what keeps parallel chunks apart |
| `STARDRIVE_COMBAT_LITE` | `:351` | off | `1`/`true` keeps hit counts and totals but drops per-hit rows, samples and per-pair files. A full run is ~390 KB a pair, so this is the knob that makes thousands of flights possible - and the one that costs you weapon attribution |
| `STARDRIVE_COMBAT_WING` | `:47` | empty | pins every non-troop hangar to one design and lets it launch. Left empty the arena **disables launching**, so a carrier tested without it is a hull-only test |
| `STARDRIVE_COMBAT_BOARD` | `:591` | unset | `1` forces the boarding path (scramble, then re-order every second) and prints the decision gates at 2 s and 30 s. `2` is **inert** - see below |
| `STARDRIVE_COMBAT_A` / `_B` | `:38-39` | `Ling mk1` / `Metving mk1-a` | a single duel with no arena spec, named by env |
| `STARDRIVE_COMBAT_TAG` | `:42` | empty | prefixes the written files, so a batch is findable without reading timestamps |

Step rate is fixed: `RunToConclusion` advances by `TestSimStep.FixedTime`, and
sampling / reissuing orders / boarding all key off `Frames % 60 == 0`. There is no
knob for the step size or for determinism - a seed is not exposed.

## 2. The parallel rig — `tools/arena-parallel.sh`

Positional, with one env override. This is the layer that turns the knobs above into
a throughput number.

| knob | default | what it allows |
|---|---|---|
| `$1` spec | required | one flight per line, `Attacker\|Defender\|tag[|wing]`; comments and blanks are stripped before splitting. The optional 4th column is a per-line wing design and it **overrides** `STARDRIVE_COMBAT_WING`, so one spec can fly several fighter designs against the same carrier |
| `$2` chunk | `100` | flights per arena map. Per-flight cost grows with map size, so this trades map size against per-instance startup; the harness also refuses a map with fewer than 2 flights |
| `$3` seconds | `60` | passed straight to `STARDRIVE_COMBAT_SECONDS` |
| `$4` installs | `4` | how many Wines run at once. Each install is a full game copy plus its own prefix, so this is the real parallelism limit and the reason the copies exist |
| `PARTS` | `/tmp/stsa-parts` | scratch directory for the chunk files and per-instance logs; wiped at start |

Each instance gets `STARDRIVE_TEST_MOD`, `STARDRIVE_COMBAT_SECONDS` and
`STARDRIVE_LOG_FILE` set to its own install, so a batch cannot cross-contaminate.
The rig sets a global wing nowhere, so a batch that needs fighters must name the
wing in the spec's 4th column or export `STARDRIVE_COMBAT_WING` itself - otherwise
every flight in it is hull-only. The
script prints per-batch and total flights/s and a `FAIL <chunk>` line with the first
`FATAL|FAIL|Exception|SPAWN-FAILED` it finds; the target is >=10 flights/s (measured
16.3/s on four installs, 7.9/s on two).

## 3. Design side — `tools/shiplayout.py`

| knob | what it allows |
|---|---|
| `--new HULL` | writes a starter `.layout`: header from the `.hull`, filler legend, and the hull's cell map as comment rows - the map in the form the compiler reads it |
| `--map HULL` | prints that grid on demand: one character per cell, `O` outer, `I` inner, `B` either, `E` engine, `.` empty, with a tens/units ruler |
| `--runs HULL` | the same grid as `x0-x1 kind` runs per row - the form a block line is actually written in |
| `--fits HULL UID` | every legal origin for one module as a `%` overlay plus a per-row x list, checked against the module's native size and the hull's `Restrictions` |
| `--dry` | compile and report, write nothing |
| `--out` | where the `.design` goes (default `designs/`) |
| `--force` | writes the design **even when it has compile errors**. Default off; a forced design is the only way a known-bad artifact can reach `designs/` |

Layout directives (in the `.layout`, not the CLI):

| directive | what it allows |
|---|---|
| `Name:`, `Hull:`, `Role:`, `Style:` | the `.design` header. `Role` is written as given and never re-derived, so a wrong role is a silent design bug |
| `Combat:` | writes `DefaultCombatState` (`ShortRange`, `Artillery`, `AttackRuns`) |
| `Fill:` | three UIDs - outer, inner, engine mount. Defaults `Kli_PlaSteelArmorSmall`, `NuclearReactorSmall`, `Engine` |
| `legend:` | `letter UID`, the only place a module is named |
| `blocks:` | `<letter> <x0>-<x1> <y0>-<y1>`; a span that is a multiple of the module's size tiles copies, a 1x1 fills cell by cell |
| `grid:` | an ASCII cell map instead of blocks |

The compiler's report is the instrumentation on this side: placements, fill %,
thrust, filler and plumbing counts, errors, and paper dps with coverage at bow /
fwd45 / beam / aft135 / stern. Coverage is **arc width, not a firing solution** - it
sums dps whose half-arc covers a bearing and ignores where the mount sits or points.

## 4. Read side — what queries the runs

| tool | knobs | what they allow |
|---|---|---|
| `tech-line.py` | `--switches`, `--races`, `--race`, `--fruit REACH`, `--role`, `--settings`, `--json` | print the actual switches and gates, first rung per race, the rung table, or the modules a rung can already mount. `--settings` scales every cost by the galaxy research modifier |
| `design-bill.py` | `--tree`, `--near`, `--sort rung\|name\|cells`, `--cost UID...` | price a whole design (rung = max of hull and modules), find peers within a rung, and list `DEAD:` modules nothing unlocks |
| `armoury.py` | `--grep`, `--max-arc`, `--min-arc`, `--rng`, `--rest`, `--sort dps\|dpc\|arc\|rng`, `--top` | filter weapons by arc, range, restriction and damage per cell |
| `klingon-clusters.py` | `--results FILE...`, `--spec`, `--out` | re-score arena output onto existing matchups; idempotent, so `--out` JSON is always analysis plus every fight so far |
| `step-matrix.py` | `--steps 1-9`, `--installs`, `--dry-run` | turn walk steps into designs + an arena spec without flying them |
| `arena-content.py` | `--prune`, `--vanilla` | delete only content-file collisions already merged, so a mod-aware install stops double-loading |
| `stsa-scan.py` | `--out`, `--vanilla-repo` | write the roster/status reports and the dataset |

## 5. Traps in the knobs themselves

- **`STARDRIVE_COMBAT_BOARD=2` does nothing.** `ForcedBoarding` is `== "1"` only, and
  `DiagBoarding` is called from inside `DriveBoarding`, which returns early unless
  forced - so `2` neither forces nor prints. `1` already prints the gates at frames
  120 and 1800. The comment claims otherwise; the code is the truth.
- **Omitting `STARDRIVE_COMBAT_WING` silently disables carriers.** No error, no log
  line - the hangars simply never launch, which reads as "boarding cannot win".
- **`STARDRIVE_COMBAT_LITE` is not reversible after the run.** It drops the hit rows
  that weapon attribution and `SHIPDIED`/`MODULEDIED` joins need; a lite batch can be
  re-flown, not re-analysed.
- **`STARDRIVE_COMBAT_SPACING` below the floor is a no-op** on any map small enough
  that `max(2_000_000, ...)` wins.
- **A cap hit is censored, not a draw.** Quote `Duration` against `MaxSeconds` before
  reading an exchange; the 240 default and the 60/90 the rig uses are not comparable.
- **`--force` is the only way to publish an unverified design**, and it is silent
  afterwards: the `.design` looks like any other file in `designs/`.

## 6. Canonical sequence

```bash
python3 tools/shiplayout.py --new Klingon/Kling_C9Warblood specs/layouts/c9.layout
python3 tools/shiplayout.py --map  Klingon/Kling_C9Warblood     # read the cells
python3 tools/shiplayout.py --fits Klingon/Kling_C9Warblood EnergyPDHeavy
python3 tools/shiplayout.py specs/layouts/c9.layout --dry       # compile, report
python3 tools/shiplayout.py specs/layouts/c9.layout             # write the .design
python3 tools/design-bill.py designs/"LLM-C9 Warblood Rampage mk1.design"
bash tools/arena-parallel.sh specs/c9-warblood.txt 32 90 4      # 4 installs
python3 tools/klingon-clusters.py --results stardrives/stardrive*/combat-data/arena-*.json
```
