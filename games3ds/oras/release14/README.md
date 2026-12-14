# Pokemon Omega Ruby (v1.4) at 60 fps for Azahar (test build)

The game runs at a real 60 fps at its normal speed. (The well-known "60FPS" codes only switch the
engine to 60 Hz, which makes the whole game run twice as fast; this one does not.) Work in progress:
see "What runs at 60".

## What you need
- Your own copy of **Pokemon Omega Ruby** (3DS, title ID `000400000011C400`) **with the v1.4 update
  installed** in Azahar. Without the update, use the [v1.0 patch](../release/README.md) instead.
- The emulator **Azahar** (Android or PC).
- No other 60 fps mod for this game: use one or the other, never both.

## Install on Android (Retroid, phones)
1. Download this project: <https://github.com/WonderAliceUwU/60fps-ds-3ds/archive/refs/heads/main.zip>
   and unzip it. Open `games3ds`, then `oras`, then `release14`.
2. Copy the folder `000400000011C400` to the device, into `Azahar/load/mods/` (create the `load`
   and `mods` folders if they don't exist). You should end up with
   `Azahar/load/mods/000400000011C400/exefs/code.ips` and `Azahar/load/mods/000400000011C400/romfs_ext/`.
3. Add the cheat: copy the file `000400000011C400.txt` into `Azahar/cheats/`. (This replaces any
   other cheats you had for this game. To keep them, open the game's cheats in Azahar instead and
   paste the contents of the file as a new cheat.)
4. Start the game, open its cheats and switch on
   **"60 fps (needs the 60 fps mod in load/mods), v1.4, hold R for 30"**.

## Install on PC
1. Download and unzip the project as in step 1 above.
2. In Azahar, right-click the game > **Open Mods Location**, and copy the folder `000400000011C400`
   there.
3. Add the cheat as in step 3 above (the `cheats` folder is next to `load` in Azahar's user folder),
   or paste it in the game's cheats window.
4. Switch the cheat on and start the game.

## Check that it works
Walk around: the character and the camera move smoothly and the game keeps its normal speed. Hold
**R** to see the original 30 fps for comparison. Without the cheat the mod does nothing, and the cheat
does nothing without the mod.

## Uninstall
Delete the folder `000400000011C400` from `Azahar/load/mods/` and switch the cheat off (or delete it).

## What runs at 60
- **Overworld**: walking, running, NPCs, the map, the sky, 3D animations, screen fades (doors,
  warps).
- **Battles**: turns, moves, the Poke Ball send-out, HP bars and text, at the original timing.
- **Cutscenes** played by the game's cutscene player: the new-game intro (truck, PokeNav), leaving
  the truck and the arrival in Littleroot.
- In the code but not checked yet: entering buildings, wild encounters, fishing, Waterfall.
- Anything not listed (for example the credits, the Hall of Fame and Soaring) stays at the original
  30 fps.

## Known issues
- The save screen runs a few frames ahead of the original.
- Heavy scenes may not reach 60 on weaker devices: the game then runs slower (it never runs fast).
- Not everything has been checked yet: please report anything that runs 2x fast or slow.

## Files (for the curious)
- `000400000011C400/exefs/code.ips`: our code (a patch of the game's program; no game data).
- `000400000011C400/romfs_ext/*.cro.bps`: patches for 9 game modules. Azahar applies them to your
  v1.4 files by itself when the game starts, so nothing has to be prepared on a PC.
- `000400000011C400.txt`: the cheat that switches the 60 fps on.

## Credits
Many ideas in this build (cutscenes, intro, event scenes) come from Schlemmes'
[Omega Ruby 1.4 True 60 FPS Patch](https://www.reddit.com/r/PokemonROMhacks/comments/1y5x2ym/omega_ruby_14_true_60_fps_patch_release_1/),
reimplemented here from scratch. None of its files are included. Thanks, Schlemmes!
