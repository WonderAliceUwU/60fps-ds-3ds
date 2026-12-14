# Inazuma Eleven 1-2-3 at 60 fps for Azahar (work in progress)

The current test build, the same one played on the Retroid. Parts of the game run at a real
60 fps at the original speed. The rest still runs at the original 30 fps, or is experimental.

Game: **Inazuma Eleven 1-2-3** (3DS), title ID `00040000000BB800`. Emulator: Azahar (tested on
Android, Retroid Pocket Duo, New 3DS mode).

## What runs at 60
Checked on a Retroid Pocket Duo, except the items marked *(new)*, which were measured on the PC
bench and are waiting for a check on the Retroid.

**Inazuma Eleven 1**
- **Overworld**: walking, followers, NPCs, dialogs, entering buildings, random encounters.
- **Story scenes** *(new)*: scripted walks, fades and dialogs keep the original timing.
- **Matches**: live play with the game logic really running at 60 (players, ball, clock and AI at
  the original speed), duels, the 3D special-move animations and the goal celebration.
- **Menus**: the pause menu and its screens, the title screen and the game selector.
- Still at 30: the dialogs and scenes before a match or a duel.

**Inazuma Eleven 2**
- Everything listed for IE1.
- **Before a match** *(new)*: the 3D flyover of the stadium. **Goals** *(new)*: the shot of the
  ball going into the net.
- Still at 30: the conversation and the panels before a match or a duel.

**Inazuma Eleven 3**: not started, runs at the original 30 fps.

Known differences everywhere: goal replays are shorter (1.5 s instead of 3 s), and loading
screens between maps are a little shorter, so a scene can start a fraction of a second earlier.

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
- A clash between two special moves may look faster than the original (not investigated yet).
- Dialog boxes open about 0.1 s faster than the original.
