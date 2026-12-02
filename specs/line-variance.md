# The line's two dials

Planning doc for the Klingon line, and the shape every later line copies. A rung costs
the player twice: once in the lab (what it takes to *unlock* the ship) and once in the
yard (what it takes to *field* it). The first decides how fast the empire gets a new
class; the second decides whether it can afford to lose one. They are not the same
number and they do not move together, so the knob is one dial with two readings, not
one percentage.

Everything here is design-side. The play switches (`EnableShipTechLineFocusing`,
`DisableShipPicker`) and the race's `ShipCostMod` trait are not ours; what we set is
which modules a rung mounts, how much filler it carries, and how many designs sit at
that bill.

## 1. The two ledgers

**Research bill** - `tools/design-bill.py` (one design) or `tools/line-groups.py` (a
group's marginal). The sticker cost of every tech the design's hull and modules need,
each node once.

**Build bill** - `ShipDesign.GetCost` = `BaseCost` x `ProductionPace` x
(1 + `Traits.ShipCostMod`), where `BaseCost` is the sum of the mounted modules' `Cost`
(`ShipStats.GetBaseCost`, one term per placement). No hull surcharge exists: `.hull`
files carry no `Cost` tag and `ShipHull` has no cost field. Trait: Naval Tradition
**-20%** (Klingon, Dominion, Vulfen, Kulrathi, Draylok), Starfleet Standards **+25%**,
Forced Labour **-25%** (Cardassia), Drone Shipyards **-30%** (FreeBorg).

Measured on the 34 Klingon line designs (module sum, before the -20%), banded by
research bill:

| band | rungs | research bill | build bill | build / research |
|:--|:--|--:|--:|--:|
| bottom | G0-G2 | 5,450 | 3,336 | 0.61 |
| guns open | G3-G8b | 18,390 | 4,993 | 0.27 |
| refits + support | G9-G11b | 44,340 | 15,157 | 0.34 |
| capitals | G12-G16 | 62,511 | 55,012 | 0.88 |
| whole line | 34 designs | 130,691 | **78,498** | 0.60 |

The shape matters more than the total: **build cost overtakes research cost at the
top of the line**, exactly where the player is fielding capitals and can least afford
a fleet he cannot replace. Individual rungs swing either way by an order of magnitude:

- `LLM-Plasma Bird mk2` - research 2,880, build **130**. A refit of a hull already
  owned, mounting modules already paid for. Cheap to research, free to build.
- `LLM-SuQ'Jagh Rook mk1` - research 820, build **1,071**. A poor rung with a rich
  ship: the build bill exceeds the research bill. (Cut on 2026-12-01, section 7.1 -
  the example stands, the design does not.)
- `LLM-Qeh'Ral Iron Talon mk1` - research 5,100, build **8,703** (1.71x).
- `LLM-Negh'Var Warbringer mk1` - research 19,570, build **12,656** (0.65x, and
  **10,125** after Naval Tradition). 54% of it is armour filler.

So "high tech" and "expensive to build" are independent. A rung can be research-cheap
and build-rich (mount a plate the previous rung already unlocked), or research-dear
and build-poor (a new hull with the same guns). That is why one knob cannot set both.

## 2. Dial A - variance: how far a rung may go off script

Two kinds of off-path spend, and only one of them is a knob:

- **Detour** - nodes no later design mounts. Pure delay: the empire pays research and
  gets no ship. Budgeted, capped, and never allowed to be the reason a role is late.
- **Bridge** - nodes the current or the *next* design mounts, bought early on a hull
  already owned. Delay converted into strength: the empire flies something usable
  while the next rung's tech lands.

One number would let a `crusier_dock`-style dead end hide behind a legitimate forward
buy, so the schedule is per band and the two are counted separately.

| rung bill | detour cap | bridge | note |
|:--|:--|:--|:--|
| under 2,000 | 50% of the rung's own bill, **one node** | the theme's first weapon family | G1 Sabre: 570 off a 1,310 bill (43%) |
| 2,000-10,000 | 35% | one bridge design on the hull already owned | the guns-open band, where the family is chosen |
| 10,000-30,000 | 25%, scheduled roles only | **mandatory** if the hull chain alone is over 2x | G13b 13,601 is the test case |
| the top two rungs | 0 | - | no new branch at the end of the line |

**Anti-jump rule.** No rung's bill may exceed 2x the previous rung's. When the hull
chain alone breaks that, the rung that pays the hull must be a *complete* ship on that
hull: guns and plate already bought, so the jump buys a usable class instead of a
hull waiting for its armament. G2 1,010 -> G3 4,800 is the line's violation (the D7
hull is 4,400 of it, and its guns are bought at G4/G5/G8b/G10a-c *after* the hull).

**Bridge design.** If the next hull is more than 2x the current rung, the current rung
ships a refit on the hull already owned, carrying the next rung's modules. It is the
"next rung's tech on the hull we already have" rule, and it is what keeps the empire
from fielding sub-standard ships during a long research push.

## 3. Dial B - build cost: how rich a ship the empire can afford to lose

The racial concept is a cost concept, not a stat concept. Klingon is Naval Tradition
-20% and a corvette at reach 0: many, cheap, replaceable. A line that ends every rung
in crystal plate and 4x4 nacelles is a Starfleet line wearing a Klingon skin, and the
player feels it as "my ships cost too much to lose", not as "my designs are wrong".

Three postures, written in the words the theme uses. A rung sits at one of them, and
the posture is a property of the rung, not of the line:

| posture | plate | guns | engines | build / research |
|:--|:--|:--|:--|:--|
| **Lean** | cheapest legal filler; plate only on the bow | one family, hardpoints partly empty | just enough to move and turn | under 0.5 |
| **House** (default) | the era's plate the rung already paid for | the theme's two families | sized for the stance | 0.5-1.0 |
| **Gilded** | the best legal plate in the content | every hardpoint, full PD | top grade the hull fits | over 1.0 |

Rules:

- **Gilded is a showcase, never a default.** One rung per line, at the top, where the
  empire has already won the research race. If two neighbouring rungs are Gilded the
  line has drifted.
- **Detune by posture, not by damage.** A weaker ship is a *cheaper* ship - fewer
  modules, thinner plate, shorter engine - not a broken one. Unpowered mounts, wrong
  arcs and a role the modules do not support are bugs at any dial position.
- **Keep one Lean variant at every rung.** With `DisableShipPicker` the AI builds the
  cheapest researchable design, so the Lean design is the one it actually fields in
  numbers; the Gilded design is the player's choice. This is also what makes detuning
  safe - there is always a cheaper ship underneath.
- **Never both.** A rung may not be research-detoured *and* build-gilded: that is a
  2x research bill and a 2x fleet bill at the same time, which is how a line becomes
  unplayable rather than merely hard.
- **The yard bill is armour and engines.** Measured on our capitals: Warbringer 54%
  plate / 19% power+engines / 25% weapons; Ironclad 38% / 29% / 29%; Hive 40% plate
  and 33% hangar. On the C9 Rampage it is the other way - 73% weapons. Plate is the
  luxury dial; guns are the concept.
- **A shared node paid early distorts the ratio.** The posture is build / the rung's
  marginal, and a support rung that pre-pays a node a combat rung also needs makes that
  combat rung look richer than it is: G2 Torch reads 1.35 once the G1b bomber pays
  `Ace Training` for it, and 0.80 against its own 1,010. Read a combat rung against its
  own closure when a neighbouring support rung bought one of its nodes; the design did
  not change, only who paid first.

## 4. The detune ladder

This is the point of the switches. The designs are efficient on purpose, and an
efficient line can end up *too* efficient: the player stops having to choose, stops
losing ships, and stops caring. The knob is the answer, and it moves in both
directions on the same words.

| setting | Dial A | Dial B | when |
|:--|:--|:--|:--|
| **Lean** | detour 0, no branch, no bridge | every rung Lean | "too easy / boring", or a race whose concept is numbers |
| **Script** | the schedule in section 2 | House, one Gilded at the top | the default the line is built to |
| **Rich** | one branch per band, bridges everywhere | House with two Gilded rungs | "we want more variety, we can afford it" |
| **Gilded** | detour at the cap | every rung Gilded | a showcase line, not a playable one |

How to answer a complaint, in one step:

- **"It's too hard."** Drop the *rungs the player is stuck at* one posture (House ->
  Lean) and give that band a bridge design on the hull already owned. Do not touch the
  rest of the line: the player is not stuck at rung 3 and rung 14 at the same time.
- **"It's too easy / I'm bored."** Move the band up one posture and add the second
  gun family there. Never raise research cost to create difficulty - that only makes
  the wait longer, which is the failure mode this whole spec exists to avoid.
- **"It's tedious."** That is not a dial. It is too many designs at one bill, or a
  role nobody fields; cut designs, do not re-tune them.

Both complaints are answered in the same two numbers per rung - research bill and
build bill - so the fix is always a table edit, never a redesign.

## 5. What the dials are not

- **Not the tech prices.** `ChangeResearchCostBasedOnSize` (threshold 3,000, x2 over)
  and the `TotalPopBillion` hull gate are the mod's. We choose *which* nodes, not what
  they cost.
- **Not the race traits.** `ShipCostMod`, `ProductionPace` and the free root techs are
  race data. A race that cannot afford the House posture needs a Lean line, not a
  cheaper module.
- **Not the picker.** Line focusing and `DisableShipPicker` decide *which* design is
  chased; they never decide what it carries. A bad order is a design-set bug.
- **Not flavour text.** The posture words are a design instruction: "Lean" means a
  specific filler, a specific engine grade, and a specific number of hardpoints.

## 6. The Klingon line against the dials

Findings, not fixes - each is a table edit in `klingon-line-groups.md`'s source:

1. **G2 -> G3 is the one real jump** (1,010 -> 4,800, D7 hull 4,400 first). The fix is
   the bridge rule: the D7 rung must ship a complete D7 (guns already paid at G0d/G2),
   not a hull refit waiting for the G4/G5 armament.
2. **G4b Rook is a rich ship at a poor rung** (build 1,071 against a 820 bill). Lean or
   move it: a 1,071-credit ship at rung 4b is the wrong side of the concept. (Cut on
   2026-12-01 - 7.1.)
3. **G13c/G14 are Gilded in a House line** (build 7,887 and 8,703 against 5,860 and
   5,100). Fine as the showcase pair, but then G13b and G15 must be Lean.
4. **G11a Hive is 5,129 of build for one design** and 11,300 of its research is a dead
   carrier branch. Off the line until a Klingon wing exists, per the carrier finding.
5. **The dead-end list is Dial A's real bill:** G1 360 (`WarpTheory` + `FigateEngines`),
   G1a 600 (`ShipboardAssault`), G2 600 (`Corvettes_2`), G4 530, G4b 820, G6 1,740,
   G8 2,000, G11a 11,300, G11b 2,150, G13b 2,501. `FigateEngines` is also the bomb-bay
   gate, so the G1 dead end becomes a **bomber rung** at zero new research - the
   cheapest Dial A fix on the board.
6. **Bomber placement is G1-G3, not late.** The bay is free once `FigateEngines` is
   bought, lockers come with `SpaceWeapons`, and a bomber must sit *just above* the
   combat ship of its rung in bill so the cheapest-bill picker does not make it the
   default pick. Cell budget on the hulls already on the line: B'rel 48 cells, 4 bays
   + 4 small lockers = 20 cells; D7 262 cells, 8 bays + 8 lockers = 40 cells.

Read the two bills together before adding anything: a rung is affordable when its
research bill is a step and its build bill is a ship the empire can lose.

**Built 2026-12-01: the bomber rungs, and what they cost.** Two designs, both
`Restrictions O` bays over as many cells as their hull can power:

- **G1b BOMBER - `LLM-B'rel Bomber mk1`** (corvette, 48 cells). Three 2x2 bays, three
  small lockers, one solar + one reactor, fighter shield, plastic plate. Build **167**,
  research **410** (0.41, Lean). The 410 is not the bay: `NuclearBombBay2x2` is 360
  (`FigateEngines`), already paid at G1. It is `Ace Training` (410), the gate on
  `CombatEngine_2x1`, the only engine that draws no power and so the only one that can
  fill this hull's aft row. It is a bridge, not a detour - G2 and G3 need the same node.
- **G3b BOMBER - `LLM-D7 Bomber mk1`** (frigate, 262 cells). Eight 2x2 bays, eight
  small lockers, four interceptors, one 1KW shield, free steel plate. Build **561**,
  research **0** - every node is already on the line by G1b. A genuinely free rung.

Line total did not move: **130,691 over 34 groups / 36 designs** (was 32/34). G2's
marginal fell 1,010 -> 600 because the bomber rung now pays `Ace Training`; G1's dead
end fell 360 -> 140 because the bay uses `FigateEngines`. After the retune in 7.1 the
counts are 33 groups and 35 designs, for the same 130,691.

Two lessons from the hulls, both power:

- A bay pair stacked without a plant between them goes dark - a reactor lights one
  strip, not a column. The D7 rake is four pairs with a `PowerSolar` between each.
- A plant cannot go on an engine mount, so the B'rel's bottom row (y8, all E) can only
  be lit by a module that fairly straddles it. Every 1x1 engine there is dropped as an
  unlit stub; `CombatEngine_2x1` is the only engine that covers the row, and that is
  where the 410 comes from - a hull constraint showing up as a research cost.

## 7. The line, labelled (2026-12-01)

`tools/build-bill.py --md` prints this table: build bill per design (module sum, before
Naval Tradition), the rung's research marginal, and the posture the two numbers imply.
**35 designs, build 79,155**; the research column sums to 134,031 only because the two
two-ship rungs (G6 1,740, G10 1,600) count their bill twice - the line is still
**130,691 over 33 groups**. Reworked 2026-12-01: Rook cut, the two hull-payers made
complete, Sentinel and Rampage brought back to House (section 7.1).

| rung | ship | research | build | b/r | posture | note |
|:--|:--|--:|--:|--:|:--|:--|
| G0 BARE | B'rel Ember mk1 | 0 | 144 | - | **Lean** | the free starter |
| G0a SHIELD | D12 Buckler mk1 | 350 | 187 | 0.53 | **House** | |
| G0b ARMOUR | D12 Rampart mk1 | 450 | 241 | 0.54 | **House** | |
| G0c FLAK | D12 Flak mk1 | 520 | 199 | 0.38 | **Lean** | |
| G0d STING | D12 Sting mk1 | 710 | 235 | 0.33 | **Lean** | |
| G1 SABRE | Riskadh Sabre mk1 | 1,310 | 945 | 0.72 | **House** | |
| G1a TROOP | D10Riskadh Legion mk1 | 1,100 | 573 | 0.52 | **House** | |
| **G1b BOMBER** | **B'rel Bomber mk1** | **410** | **167** | **0.41** | **Lean** | bridge node |
| G2 TORCH | Komo Val Torch mk1 | 600\* | 812 | 1.35\* | **House**\* | \*own 1,010 = 0.80 |
| **G3 K'TINGA** | **D7 K'tinga mk1** | **4,800** | **2,752** | **0.57** | **House** | rebuilt 2026-12-01 |
| **G3b BOMBER** | **D7 Bomber mk1** | **0** | **561** | **-** | **Lean** | free rung |
| G4 BIRD | Plasma Bird mk4 | 890 | 137 | 0.15 | **Lean** | |
| G5 BLAZE | SuQ'Jagh Blaze mk1 | 1,220 | 849 | 0.70 | **House** | |
| G6 PURPLE | B'rel mk1 / Plasma Bird mk3 | 1,740 | 157 / 147 | 0.09 | **Lean** | |
| G7 MISSILE | D4 Missile Bird mk1 | 2,820 | 143 | 0.05 | **Lean** | now pays `MissileTurret` |
| G8 PREDATOR | D4 Predator mk1 | 2,000 | 357 | 0.18 | **Lean** | |
| G8b HARRIER | D7 Harrier mk1 | 4,920 | 1,318 | 0.27 | **Lean** | tech-payer, no guns |
| G9 BLUE | Plasma Bird mk2 | 2,880 | 130 | 0.05 | **Lean** | |
| G10 KVORT | K'vort mk1 / Plasma Bird mk1 | 1,600 | 595 / 161 | 0.37 | **Lean** | |
| **G10a SENTINEL** | **D7 Sentinel mk1** | **1,500** | **1,003** | **0.67** | **House** | leaned 2026-12-01 |
| G10b ANVIL | D7 Anvil mk1 | 2,650 | 1,564 | 0.59 | **House** | |
| G10c AEGIS | D7 Aegis mk1 | 8,600 | 779 | 0.09 | **Lean** | same job, done lean |
| G11 HAMMER | D7 Hammer mk1 | 2,860 | 1,796 | 0.63 | **House** | |
| G11a HIVE | C9 Hive mk1 | 17,800 | 5,129 | 0.29 | **Lean** | off-line |
| G11b WARDEN | Kron Warden mk1 | 6,450 | 3,378 | 0.52 | **House** | |
| G12 KRON | Kron Warhammer mk1 | 0 | 4,540 | - | - | free refit, all build |
| G13 BLOODWING | Fek'Lhr Bloodwing mk1 | 4,000 | 2,697 | 0.67 | **House** | |
| G13a BLOODWING2 | Fek'Lhr Bloodwing mk2 | 6,860 | 2,904 | 0.42 | **Lean** | |
| G13b IRONCLAD | Qeh'Ral Ironclad mk1 | 13,601 | 7,899 | 0.58 | **House** | complete hull-payer |
| G13c VANGUARD | Qeh'Ral Vanguard mk1 | 5,860 | 7,887 | **1.35** | **Gilded** | shared-node reading, 7.1 |
| G14 TALON | Qeh'Ral Iron Talon mk1 | 5,100 | 8,703 | **1.71** | **Gilded** | the showcase |
| **G15 RAMPAGE** | **C9 Warblood Rampage mk1** | **7,520** | **7,410** | **0.99** | **House** | trimmed 2026-12-01 |
| G16 WARBRINGER | Negh'Var Warbringer mk1 | 19,570 | 12,656 | 0.65 | **House** | |

### What the labels say

1. **One Gilded rung is left, and it is the one the rule allows.** Talon 1.71 is the
   line's best record (10W 2D 0L) and the ship the empire fields after winning the
   research race. Torch and Vanguard still read over 1.0, but both are the shared-node
   artifact in section 3 rather than luxury: Torch is 0.80 against its own 1,010, and
   Vanguard 0.25 against its own 31,730.
2. **The Lean middle is correct, not a gap.** Fifteen of the 35 read under 0.5, and
   three more have no ratio at all, because the G4-G10 band is refits of hulls already
   paid for - 137, 130, 143 build on bills of 890-2,880. That is the Klingon concept
   working: cheap ships, many of them.
3. **Both hull-payers are complete ships now.** K'tinga is 2,752 on a 4,800 bill (0.57)
   with eighteen Mk1 photon tubes and four cannons at 100% fill; Ironclad 7,899 on
   13,601 (0.58) already carried six heavy photons, four tri-tubes and three PD. The
   earlier audit called the Ironclad unarmed and it never was - see 7.1.
4. **A zero-research rung has no ratio.** G12 Warhammer is 4,540 build for no new
   research - the line's reward for reuse. G3b Bomber is 561 for the same reason.
   Neither is Lean or Gilded; they are the line paying out.
5. **The line is still cheap in the lab and dear in the yard at the top.** 79,155 build
   against 130,691 research (0.59) for the whole line, but the top rung is 12,656 build
   on 19,570 - which is what section 1's band table said it would be.

## 7.1 What the retune changed, and what it refused

The section 7 list, applied on 2026-12-01. Two builds changed, one design cut, one
request refused with the reason.

| rung | ship | was | now | change |
|:--|:--|--:|--:|:--|
| G3 K'TINGA | `LLM-D7 K'tinga mk1` | 814 (0.17 Lean) | **2,752 (0.57 House)** | rebuilt: 18 Mk1 photon tubes + 4 cannons, 100% fill |
| G4b ROOK | `LLM-SuQ'Jagh Rook mk1` | 1,071 (1.31 Gilded) | **cut** | dead-end node *and* Gilded ship |
| G10a SENTINEL | `LLM-D7 Sentinel mk1` | 1,625 (1.08 Gilded) | **1,003 (0.67 House)** | one 10KW cell, one tri-tube |
| G15 RAMPAGE | `LLM-C9 Warblood Rampage mk1` | 7,726 (1.03 Gilded) | **7,410 (0.99 House)** | two dead `AdvAmplifier` removed |
| G13c VANGUARD | `LLM-Qeh'Ral Vanguard mk1` | 7,887 (1.35) | **unchanged** | refused - see below |

**Rook, cut.** The 820 did not leave the line: `MissileTurret` is in the Missile
Bird's own chain, so G7's marginal rose 2,000 -> 2,820 and the total stayed 130,691.
What left is a 1,071-credit cruiser at rung 4b and the group itself - the line is 33
groups and 35 designs, not 34/36. `MissileTheory` (380, G1) still opens missiles; the
turret is now bought at the rung that mounts it, which is where it belongs.

**Sentinel, leaned.** It carried four tri-tube bays and two 10KW cells, `def 583K`, for
1,625 on a 1,500 bill - a Gilded ship at a defensive rung, while the Aegis does the same
job at 779. One cell and one bay is 1,003 (0.67): still a ship with a gun, no longer the
richest thing below the Anvil.

**Rampage, trimmed.** The 384 was two `AdvAmplifier` at 192 each, and `design-bill.py`
flags the module `DEAD` - no tech in the content unlocks it. Removing them bought
nothing and cost nothing; the eight cells became crystal plate, 7,726 -> 7,410 (0.99).
That is a better fix than treating 1.0-1.05 as House, because the module was dead.

**Vanguard, refused.** The list asked for ~5,500 (0.94). It cannot be done without
making the line worse. G13b Ironclad is the same hull, the same canopy, the same
bioplate and the same 2x armored cells, and it builds **7,899**; a 5,500 Vanguard would
be the weaker ship at the deeper rung, bought for 5,860 of new research. The Vanguard's
only difference from the Ironclad is the Mk2 tube (243 against 230 - thirteen credits a
tube), and its job is to pull `HeavyPhotonTorpedo_Mk2` forward so the Talon's step is
5,100 instead of 11,960. Its 1.35 is the section 3 artifact in its purest form: the
Ironclad pre-paid the hull and almost every node, so the marginal it is divided by is
one node. Read against its own closure it is **0.25**. Leave it, and read the pair -
Ironclad 0.58 against its 13,601, Vanguard 7,887 - as House.

**The hull-payers.** The K'tinga was the real defect: 814 build on a rung that pays
4,400 for the D7 hull, with two photon tubes and four cannons on a 262-cell hull. It is
now a complete D7 - eighteen tubes down the neck and out along the wings, four cannons
at the wing roots and stern tips, 100% fill, 0 errors - at 2,752, House. Two details:
the plate stays **steel**, not laminate, because laminate's +10% hp/cell (1,791 against
1,628) is not worth pulling `Advanced Materials` into the closure and moving the group
key 1,520 -> 1,970, which would sort the D7 rung after the Bird; and the neck's six
`BosonTransmiter` relays are what gives the bow its power (radius 4), which is also why
the group still buys `WirelessPower` (400) as the Bird's bridge.

The Ironclad needed nothing. It carries six `Kling_HeavyPhotonTorpedoMk1`, four
tri-tube bays and three PD mounts - thirteen weapons in the flight log, 5,199,996 hull
points, 895 placements into 1,180 of 1,188 cells. The audit's "no gun" and its
`0W 2D 0L` were two different mistakes: the first was wrong about the file, and the
second is two 60-second standoffs against the Vanguard and the Talon, not an unarmed
ship. Its 0.58 was already House.

### Flown, 2026-12-01

`specs/retune.txt`, tags `rt-`: 16 flights, two installs, 90 s cap, both directions,
against the group before and after each ship on the line and the mod's own designs at the
same bill. Records are this batch only - the older figures were built from different
opponents, so they are not a before/after of the same test.

| ship | this batch | was (old build) | opponents |
|:--|:--|:--|:--|
| K'tinga | **6W 0D 0L** | 1W 5L | Kulrathi-Pitsaw MK1, Opteris-Soldier mk1, Plasma Bird mk4 |
| Sentinel | **0W 0D 4L** | 1W 1L | K'vort mk1, Anvil mk1 |
| Rampage | **2W 0D 4L** | - | C9Warblood mk1, Romulan-Rom-Hveik mk2, Iron Talon |

**The K'tinga's rebuild is the batch.** It ends at 98-100% health in all six flights, and
its opponents end at 8-34%: a 4,400-credit hull finally carries a ship worth it.

**The Sentinel's lean made it worse, and that is the finding.** It lost all four flights,
both directions against both neighbours, where the 1,625 build went 1-1. On 262 cells the
622 credits of hull points were doing the fighting, not the gun - the Aegis argument (same
job at 779 with a canopy) does not survive the D7's small hull, because the canopy is what
the 1,625 bought. Reverting the lean is the open question on this rung; leaving it means
the line has one Lean rung that loses to both of its neighbours, which is acceptable only
if it is deliberately the cheap step.

**The Rampage lost nothing by losing the dead module.** 2W 4L against three opponents: the
Romulan cruiser at 100% both ways, the mod's own C9 both ways, and the Talon a rung above
by five points each way. Deleting two `AdvAmplifier` removed 384 of build and no weapon,
so the change cannot show in a flight record - and does not.

### Evolved, 2026-12-01 (the two losers rebuilt)

`specs/evolve.txt` (tags `evo-`), plus a second pass on the Rampage's stance (`evo2-`).
Twelve flights, both directions, 90 s cap, same installs as the retune. The ships were
rebuilt, so this is a different design, not a re-roll.

| ship | retune | evolved | what changed |
|:--|:--|:--|:--|
| Sentinel | 0W 0D 4L | **2W 0D 2L** | one tri-tube -> four, one 10KW cell -> two, one cockpit -> three |
| Rampage | 2W 0D 3L | **2W 2D 0L** | Bridge + second cockpit, `ShortRange` |

The Sentinel now beats the K'vort (6,320) in both directions at 100% health and loses only
to the Anvil (8,350), the rung above it. The flight log for the old lean build explains the
whole result: against the Anvil it fired **two tri-tube shots and dealt zero damage**, so it
was a 262-cell shield cell with a gun bolted on. The rebuild keeps the group key at 8,190
(the Bridge would have cost `FrigateConstruction` 380 and pushed the key past the Anvil's
8,350, which is why it has three cockpits instead), and costs 1,604 build, House.

**The Rampage's failure was command and local power, not gunnery.** In both C9 flights
every weapon went silent at t~20 s while the ship still had 97% health. The module report
is the evidence: the single 500-hp `Cockpit` died (a command module is a critical hit and
`HasCommand` off means the engines go), and 90 of the 106 1x1 `NuclearReactorSmall` plants
died in the same volleys - power in this game is radius-local, so the surviving guns lost
their plants even though the reactor count was "redundant". A `Bridge` (2,700 hp, +6
accuracy, 380 research that every later capital reuses) plus a second cockpit fixed the
silence: the same six disruptors went from 24 shots to 90-115 and from 0.5M damage to
1.2-2.0M.

Closing to `ShortRange` is the second half. The four `auto_turets_mk4` are 7,000-range
guns and an `Artillery` ship stands off at 12,600, so they had **never fired**; at
ShortRange they fired 144-320 shots for 271-611K. The result is 2W 0D 0L against the Talon
(14,781, 3,500 research above the Rampage) and two draws against the mod's own C9 (rung
12,150, bill 147,540 against our 114,480) - both 90 s timeouts with the two ships inside
five points of each other, where before it lost both.

### The Rampage's power core, 2026-12-01

`specs/c9-power.txt` (tags `evo5-`), four flights, the same two opponents the evolution
pass flew. Revision 4 fixed the command module and the stance; it still lost 90 of 106
reactors, because the cell that lights a muzzle band was `NuclearReactorSmall` - 57 flow,
200 hp. `AntiMatter` (3,950 through its closure) unlocks `small_antimatter_reactor`: the
same 1x1 inner cell at 110 flow, 300 store, 1,200 hp and radius 5 instead of 3, so the whole
fix is one filler swap. Measured on the compiled design: **flow 6,875 -> 12,440, reactor
hit pool 105,880 -> 210,880**, build 7,520 -> 7,932, bill 50,490 -> 54,440.

Nothing goes dark now - every flight ends with the Rampage holding 95k-163k power, and it
took the Talon 2-0 again. Against the mod's own C9 (rung 12,150, bill 147,540 against our
114,480) it is ahead on score in one direction (77% / 61% at the 90 s cap) and loses its
command module in the other, so that matchup is still a draw at best. The power core bought
the ship's own systems, not a win over a hull that costs 137,000 more to put in space.

One side effect worth recording: 54,440 is **180 over the Warbringer's 54,260**, so the
group table's bill order now prints G15 after G16. Labels are permanent; the order is the
bill's.

## 7.2 The StarFleet Excelsior block, 2026-12-01

The first place the two dials were read on a race other than the Klingons, and the result
is the opposite of the Klingon pattern. The Fed hull is expensive in the lab and cheap in
the yard, so **the same 450-cell cruiser is House at every step**, and the last one is Lean
because its rung runs away from its build:

| design | rung | build | build / rung | posture | what the step buys |
|---|---:|---:|---:|:--|:--|
| Halberd | 1,380 | 2,917 | 2.11 | Gilded | the hull, the rake, two lances |
| Rampart | 4,260 | 3,532 | 0.83 | House | bioplates, 3.86M hull points |
| Aegis | 4,260 | 3,368 | 0.79 | House | six 360-degree arrays |
| Sentinel | 4,260 | 3,471 | 0.81 | House | six interceptors |
| Shield | 5,200 | 3,678 | 0.71 | House | four armoured 4x4s |
| Phalanx | 10,700 | 3,850 | 0.36 | Lean | two canopy shields |

The dial says what the flights said: the Halberd is the only Gilded ship in the block and
it is the one that arrived with a 6-0 record, because the hull and the rake were all
purchased at once. Every later step is a swap on the same cells - plate for plastic,
arrays for arrays, interceptors for empty rim - so the build bill barely moves (2,917 to
3,850, +32%) while the research bill goes 1,380 to 10,700 (+675%). That is a **research
dial at work, not a build dial**: the Federation's difficulty is the wait, not the yard
bill, and a detune of this line should buy fewer cells on the same hull, never a dearer
module.

The Phalanx being Lean is the honest reading of a 10,700 rung on a 3,850 build: it is a
gate to the Akira, and it flew like one (0W 2D 1L). Do not gild it to compensate - the
Klingon lesson and the Fed flights agree that the last 5,500 of research does not buy a
gun on 450 cells.

## 7.3 The Akira Spear, and the two power rules, 2026-12-02

| design | rung | build | build / rung | posture | what the step buys |
|---|---:|---:|---:|:--|:--|
| Akira Spear | 10,700 | 5,061 | 0.64 | House | 642 cells, eight Mk2 tubes, six arrays, powered nacelles |

Two rules came out of the first Fed battleship, and both are about power, not guns.

**1. A detached nacelle needs a relay, and `BosonTransmiter` already is one.** The
module is 1x1, radius **4**, `Restrictions IOE`, 10 draw, 8 build - a wireless power
plant, so it may stand on an engine cell and radiate into a column that no reactor can
touch. Relays light each other, so a chain carries power the length of a nacelle: an
arena probe with a solar-fed relay on one side and a four-relay chain on the other came
back with **every module `Powered=True`** and the thrust the model predicted. The packer
now solves the lit set as a fixed point (`power_lit()`) and places relays where no plant
reaches; before that it dropped the mounts instead. **Any hull with detached E columns is
a relay job, not a hull to skip.**

**2. Power draw is a design constraint the dial does not show.** The finished Spear's
first flight did zero damage with `Power` at 0: flow 2,601 against a 5,189 draw, and
**3,600 of that draw was four canopy blocks at 900 each**. Two changes fixed it - the rear
canopy pair became 1KW cells (12,665 hp for 45 power, against 100,556 hp for 900) and the
plant became `small_antimatter_reactor` (110 flow and 300 store for one cell, the same
swap the C9 Rampage needed) - and the ship went to flow 7,476 / store 20,100 / draw 3,834,
ending every flight with the plant full. The Klingon 4x4 shield draws 300 for 34,485 hp;
the Fed canopy draws 900 for 6x that, and a hull that mounts four of them is choosing
between a shield wall and a battery. **Budget the draw before the flight, not after a
zero-damage duel.**

On the dial, the Spear is House at 0.64: 10,700 of research on a 5,061 build, the first
Fed ship where the research bill and the yard bill move together. It is also the first
Fed step that beats the Klingon line at its own bill (2-0 over the Kron Warhammer and the
C9 Hive at 100% health), which is what a 0.64 is supposed to look like on a 642-cell hull.
