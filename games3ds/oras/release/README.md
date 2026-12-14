# Pokemon Omega Ruby (v1.0) at 60 fps for Azahar

Runs the field and battles at a real 60 fps with the game logic and animations at the
original speed (the well-known "60FPS" codes only flip the engine to 60 Hz, which makes the whole game
run 2x fast). Work in progress: see the known issues below.

## Another 60 fps patch: Schlemmes' "OR 1.4 True 60 FPS Patch"
This patch was made independently for **v1.0** (the version without updates): it hooks the field and
battle modules, rescales each system to the original speed, and keeps the other scenes at 30.
Schlemmes released a separate patch for **v1.4** (with the 1.4 update installed). It is an Azahar
mod that runs everything at 60, including cutscenes, the intro and credits, evolutions,
Soaring, fishing, the Pokedex and the title screen. Its approach is more complete in several places:
animation curves are interpolated with hard cuts detected, text is printed every frame, and HP bars
are smoothly interpolated. So **it may give better results**, and it is the one I play with now.
Get it, with install steps and credits, from its release thread:
[Omega Ruby 1.4 True 60 FPS Patch, Release 1 (r/PokemonROMhacks)](https://www.reddit.com/r/PokemonROMhacks/comments/1y5x2ym/omega_ruby_14_true_60_fps_patch_release_1/).
All credit for it goes to Schlemmes. Its files are not included here: please download them from the thread.

Use one patch or the other, never both: this one only works on v1.0 and that one only on v1.4.
This repo now also has its own v1.4 patch: [`../release14/`](../release14/README.md).

Game: **Pokemon Omega Ruby v1.0**, title ID `000400000011C400` (no update installed).
Emulator: Azahar (tested on Android, Retroid Pocket; desktop works the same).

## Files
- `000400000011C400/exefs/code.ips`: the code (hooks into free space of the game's code; contains no
  game data).
- `000400000011C400.txt`: the cheat that turns it on (it also writes the hooks into the field and
  battle modules when they load). The same cheat, plus "Sin contornos" (removes the outlines),
  is in [`../cheats.txt`](../cheats.txt).

## Install
1. Copy the folder `000400000011C400` into Azahar's mods folder, so that you get
   `<Azahar user folder>/load/mods/000400000011C400/exefs/code.ips`
   (Android: `/sdcard/Azahar/load/mods/...`; desktop: right-click the game > Open Mods Location).
2. Add the cheat: in Azahar open the game's cheats and paste the contents of
   `000400000011C400.txt`, or copy that file to `<Azahar user folder>/cheats/000400000011C400.txt`
   (this replaces your other cheats for this game; merge by hand if you have some).
3. Enable the cheat "60 fps v1.0 (needs code.ips in load/mods), hold R for 30" and start the game.

Hold **R** to see the original 30 fps for comparison. Without the cheat the mod does nothing. Never
enable the cheat without the mod: it hooks the game into code that is only there with `code.ips`,
so the game would crash.

## Known issues
- Heavy scenes may not reach 60 on weaker devices: the game then runs slower (it never runs fast).
- Not everything has been checked yet: surfing, some battle effects and cutscenes may still run some
  part at 2x. Please report what you see.
