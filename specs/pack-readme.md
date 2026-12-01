# The Klingon line — install and replacement notes

36 hand-built `.design` files for **Star Trek: Shattered Alliance** (StarDrive mod
v1.60.0014): the 35-ship Klingon research line, plus the era-4 Qeh'Ral carrier.
Every file is named `LLM-…` and its `Name=` field matches, so nothing collides
with a design the mod ships.

They were built for the mod's own modules and hulls. No new tech, no new module,
no re-priced node: each ship is a loadout you could assemble in the yard at the
research its own row costs.

## What is in the pack

    designs/   36 .design files
    README.md  this file

The line is documented, with every ship's guns, rung and flight record, at
<https://crunchygremlin.github.io/STSA-Ship/klingon-line.html>.

## Install (add them)

1. Close the game.
2. Find the mod folder:

       <StarDrive>/Mods/Star Trek/ShipDesigns/klingons/

   In a default Windows install that is
   `C:\Program Files (x86)\Steam\steamapps\common\StarDrive\Mods\Star Trek\ShipDesigns\klingons\`
   (or `%USERPROFILE%\Documents\My Games\StarDrive\Mods\...` on the GoG build).
3. Copy the `designs/*.design` files into that folder.
4. Start the game with the Star Trek mod active. The ships appear in the ship
   yard, each at the research in the Rung column of the roster page.

If your install keeps designs under `game/Content/ShipDesigns/klingons/`
instead — that is where the headless arena reads them — copy them there too.
Copying to both does no harm; the loaders index by file name.

## Replace the mod's Klingon ships (Klingons only, for now)

The mod ships **146 designs in `ShipDesigns/klingons/`**, and only 22 of the
armed ones are priceable: 70 mount modules no Klingon tech unlocks, so the AI
can research them forever and never build them. Replacing that roster is the
point of this pack, but do it with a backup, and keep the civil hulls.

1. Close the game.
2. Make a backup **outside** `ShipDesigns/`:

       <StarDrive>/Mods/Star Trek/ShipDesigns-backup/klingons-original/

   Moving the files out of `ShipDesigns/` is what disables them — the loader
   reads every `.design` under it, subfolders included, so renaming a folder
   inside `ShipDesigns/` does not help.
3. Move the **combat** designs into the backup. That is every file in
   `klingons/` whose name starts with `Klingon-S-`, `Klingon-Kling`, `D7 `,
   `D11`, `D12`, `D4`, `C9`, `Fek`, `Kron`, `Negh`, `Qeh`, `SuQ`, `K'vort`,
   `Kvek`, `Komo`, `Vorcha`, `VoDleh`, `L24`, `JoH`, `BirdOfDeath`, `D1 `,
   `TekEt`, `Shuttle`, or one of the other races' hull names the mod left in
   this folder (`Brinock`, `Demolisher`, `Vultres`).
4. **Keep** the civil defaults, which the AI needs at every era:
   `Klingon basic mining station`, the colony/constructor/troop designs
   (`D10Riskadh troop transport*`, `SuQ'Jagh Class troop transport*`), the star
   base and the supply/scout designs. If you are unsure, keep anything with
   `basic`, `colony`, `constructor`, `troop`, `supply`, `scout` or `mining` in
   the name.
5. Copy the pack's `designs/*.design` into `klingons/`.
6. Start the game. The Klingon yard now offers the line: a rung-0 turret boat,
   frigate and corvette rungs through the D7, the carriers, and the capitals up
   to the 23,781-point Negh'Var.

### What the AI will do with it

The mod runs with `DisableShipPicker: true` and `EnableShipTechLineFocusing:
false`, so the AI researches the cheapest researchable design and builds what
that unlocks. The line is ordered for exactly that: 33 research groups, each
buying only what it mounts, no single-use detours on the way up. Removing the
old roster is what makes the AI follow it.

### Undo

Move the files back from `ShipDesigns-backup/klingons-original/` into
`ShipDesigns/klingons/` and delete the `LLM-…` files.

## Notes and limits

- **Built and flown in a headless arena, not in a campaign.** Every ship has
  flight records against the mod's own designs at the same research bill; the
  records are on the roster page. Balance in a real campaign — production pace,
  Naval Tradition's -20% build cost, AI difficulty — is untested.
- **Two designs still carry no PD.** Most of the line mounts no point defence;
  the capitals carry `EnergyPDHeavy`.
- **Rung is research, not build.** Build cost is the module sum and is much
  cheaper than the research step: the whole line is 79,155 build against
  130,691 research.
- **Not a mod.** This pack changes no tech, no module and no hull — only which
  `.design` files exist. Remove it and the mod is exactly as shipped.
