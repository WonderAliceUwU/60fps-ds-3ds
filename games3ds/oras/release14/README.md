# Pokemon Omega Ruby (v1.4) at 60 fps for Azahar (test build)

Runs the game at a real 60 fps with the game logic and animations at the original speed (the
well-known "60FPS" codes only flip the engine to 60 Hz, which makes the whole game run 2x fast).
This is the current test build, the same one played on the Retroid. It is a work in progress: see
the known issues below.

Game: **Pokemon Omega Ruby with the v1.4 update installed**, title ID `000400000011C400`.
Emulator: Azahar (tested on Android, Retroid Pocket Duo; desktop works the same).
For the game without the update, use the [v1.0 patch](../release/README.md) instead.

## What runs at 60
- **Overworld**: walking, running, NPCs, the map, the sky, 3D animations, screen fades (doors,
  warps).
- **Battles**: turns, moves, the Poke Ball send-out, HP bars and text, at the original timing.
- **Cutscenes** played by the game's cutscene player: the new-game intro (truck, PokeNav), leaving
  the truck and the arrival in Littleroot.
- In the code but not checked yet: entering buildings, wild encounters, fishing, Waterfall.
- Anything not listed (for example the credits, the Hall of Fame and Soaring) stays at the original
  30 fps.

## Files
- `000400000011C400/exefs/code.ips`: the code patch (hooks only, no game data).
- `000400000011C400/romfs_ext/*.cro.bps`: patches for 9 game modules. Azahar applies them to the
  v1.4 files itself when the game starts, so nothing has to be built on a PC.
- `000400000011C400.txt`: the cheat that turns the 60 fps on.

## Install
1. Install the v1.4 update in Azahar if you have not already.
2. Copy the folder `000400000011C400` into Azahar's mods folder, so that you get
   `<Azahar user folder>/load/mods/000400000011C400/exefs/code.ips` and `.../romfs_ext/`
   (Android: `/sdcard/Azahar/load/mods/...`; desktop: right-click the game > Open Mods Location).
   Remove any other 60 fps mod for this game first: use one or the other, never both.
3. Add the cheat: in Azahar open the game's cheats and paste the contents of
   `000400000011C400.txt`, or copy that file to `<Azahar user folder>/cheats/000400000011C400.txt`
   (this replaces your other cheats for this game; merge by hand if you have some).
4. Enable the cheat "60 fps (needs the 60 fps mod in load/mods), v1.4, hold R for 30" and start
   the game.

Hold **R** to see the original 30 fps for comparison. Without the cheat the mod does nothing, and
the cheat does nothing without the mod. To uninstall, delete the `000400000011C400` folder from the
mods folder and the cheat.

## Known issues
- The save screen runs a few frames ahead of the original.
- Heavy scenes may not reach 60 on weaker devices: the game then runs slower (it never runs fast).
- Not everything has been checked yet: please report anything that runs 2x fast or slow.

## Credits
Many ideas in this build (cutscenes, intro, event scenes) come from Schlemmes'
[Omega Ruby 1.4 True 60 FPS Patch](https://www.reddit.com/r/PokemonROMhacks/comments/1y5x2ym/omega_ruby_14_true_60_fps_patch_release_1/),
reimplemented here from scratch. None of its files are included. Thanks, Schlemmes!
