# Inazuma Eleven 1-2-3 at 60 fps for Azahar (work in progress)

The current test build, the same one played on the Retroid. Parts of the game run at a real
60 fps at the original speed. The rest still runs at the original 30 fps, or is experimental.

Game: **Inazuma Eleven 1-2-3** (3DS), title ID `00040000000BB800`. Emulator: Azahar (tested on
Android, Retroid Pocket Duo, New 3DS mode).

## What runs at 60
- **IE1 overworld**: walking, followers, NPCs, dialogs, entering buildings, random encounters
  (checked on the Retroid).
- **IE2 overworld**: walking and the field (checked in the emulator on a PC).
- **IE1 special-move cutscenes** (the 3D animations during matches; checked in the emulator on a PC).
- **IE1 matches**: in progress and experimental. Some things may still move at the wrong speed.

Menus, IE3, and the rest of IE2 still run at 30 fps.

## Files
- `00040000000BB800/exefs/code.ips`: the code patch (hooks only, no game data).
- `patches/cro/ina_main1.cro.bps`, `patches/cro/ina_main2.cro.bps`: patches for two game modules.
  Azahar cannot apply patches to files inside folders of the game's RomFS, so the patched modules
  have to be made from your own copy of the game.
- `make_mod.py`: makes the full mod folder from your game dump (needs Python 3 on a PC).

## Install
1. On a PC, from this folder:

   ```bash
   python make_mod.py "Inazuma Eleven 1-2-3.3ds"
   ```

   The `.3ds` must be a decrypted dump, the kind Azahar plays. This creates a folder
   `00040000000BB800` with `exefs/code.ips` and `romfs/cro/*.cro`.
2. Copy that folder into Azahar's mods folder:
   `<Azahar user folder>/load/mods/00040000000BB800/`
   (Android: `/sdcard/Azahar/load/mods/...`; desktop: right-click the game > Open Mods Location).
3. Start the game. No cheat needed.

Without a PC: dump the game's RomFS with Azahar, then apply the two `.bps` files to `cro/ina_main1.cro`
and `cro/ina_main2.cro` with any BPS patcher (for example Rom Patcher JS). Put the results in
`load/mods/00040000000BB800/romfs/cro/` next to `exefs/code.ips`.

To uninstall, delete the `00040000000BB800` folder from the mods folder.

## Known issues
- Work in progress: only the parts listed above run at 60.
- Some story events on the field (for example, the team gathering at a door) end a bit early.
- Special-move cutscenes are a few frames shorter than the original.
