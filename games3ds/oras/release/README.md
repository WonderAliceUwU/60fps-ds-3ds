# Pokemon Omega Ruby (v1.0) at 60 fps for Azahar

Runs the field and battles at a real 60 fps with the game logic and animations at the
original speed (the well-known "60FPS" codes only flip the engine to 60 Hz, which makes the whole game
run 2x fast). Work in progress: see the known issues below.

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
