# STSA-Ship

Ship work for **Star Trek: Shattered Alliance**, a StarDrive mod, with the vanilla
game kept usable alongside it.

The game tree `/mnt/fire/StarDrive` stays vanilla and is the canonical source
checkout. Everything modded lives here, in throwaway installs.

## Layout

    designs/            the work product: .design files, exported out of the installs
    specs/              arena specs for STSA matchups
    docs/               what STSA changes: factions, hulls, tech, costs
    tools/              launch.sh, sync-designs.sh
    stardrives/         install copies, gitignored and disposable
      stardrive1/game     copy of /mnt/fire/StarDrive/game (1.1 G)
      stardrive1/prefix   private Wine prefix, carries its own .NET (1.4 G)
      stardrive1/saves    this install's Documents folder

## Launching

    tools/launch.sh 1

One install per copy, one Wine prefix per install, so config
(`AppData/Roaming/StarDrive/StarDrive.user.config`), saves and mod settings are
private. Two instances sharing a prefix race on that config.

The game is a Windows .NET app: `game/StarDrive` is a Linux apphost that cannot
resolve `libhostfxr`, and `StarDrive.runtimeconfig.json` needs
`Microsoft.WindowsDesktop.App`, which only exists for Windows. So it runs under
Wine via the prefix's own runtime:

    WINEPREFIX=…/prefix wine 'C:\Program Files\dotnet\dotnet.exe' StarDrive.dll

## Rules

- `/mnt/fire/StarDrive` is never modified from here: no mod files, no STSA
  designs. Vanilla testing depends on it.
- `stardrives/` is never committed. Designs are copied into `designs/` by
  `tools/sync-designs.sh`, and those are what gets committed.
- The game writes new designs into `game/Content/ShipDesigns/Prototypes/`, i.e.
  inside a gitignored copy. Sync before trusting that the work is saved.
