# Pokemon Omega Ruby (v1.0) at 60 fps for Azahar (work in progress)

The overworld and battles run at a real 60 fps at the game's normal speed. (The well-known "60FPS"
codes only switch the engine to 60 Hz, which makes the whole game run twice as fast; this one does
not.) Other scenes stay at 30.

**Have the v1.4 update installed?** Use one of these instead, they cover more of the game:
- this repo's own [v1.4 patch](../release14/README.md);
- Schlemmes' [Omega Ruby 1.4 True 60 FPS Patch](https://www.reddit.com/r/PokemonROMhacks/comments/1y5x2ym/omega_ruby_14_true_60_fps_patch_release_1/)
  (made independently; it runs everything at 60, including cutscenes, the intro and credits,
  evolutions, Soaring, fishing, the Pokedex and the title screen, with interpolated animations, text
  printed every frame and smooth HP bars, so it may give better results). Get it, with install steps
  and credits, from its thread: its files are not included here, and all credit for it goes to
  Schlemmes.

Use only one 60 fps patch at a time: this one works only on v1.0, the other two only on v1.4.

## What you need
- Your own copy of **Pokemon Omega Ruby** (3DS, title ID `000400000011C400`) **without any update
  installed** (v1.0).
- The emulator **Azahar** (Android or PC).

## Install on Android (Retroid, phones)
1. Download this project: <https://github.com/WonderAliceUwU/60fps-ds-3ds/archive/refs/heads/main.zip>
   and unzip it. Open `games3ds`, then `oras`, then `release`.
2. Copy the folder `000400000011C400` to the device, into `Azahar/load/mods/` (create the `load`
   and `mods` folders if they don't exist). You should end up with
   `Azahar/load/mods/000400000011C400/exefs/code.ips`.
3. Add the cheat: copy the file `000400000011C400.txt` into `Azahar/cheats/`. (This replaces any
   other cheats you had for this game. To keep them, open the game's cheats in Azahar instead and
   paste the contents of the file as a new cheat.) The same cheat, plus "Sin contornos" (removes the
   outlines), is in [`../cheats.txt`](../cheats.txt).
4. Start the game, open its cheats and switch on
   **"60 fps v1.0 (needs code.ips in load/mods), hold R for 30"**.

## Install on PC
1. Download and unzip the project as in step 1 above.
2. In Azahar, right-click the game > **Open Mods Location**, and copy the folder `000400000011C400`
   there.
3. Add the cheat as in step 3 above (the `cheats` folder is next to `load` in Azahar's user folder),
   or paste it in the game's cheats window.
4. Switch the cheat on and start the game.

**Never switch the cheat on without the mod folder:** the cheat jumps into code that only exists
with `code.ips`, so the game would crash.

## Check that it works
Walk around: the character and the camera move smoothly and the game keeps its normal speed. Hold
**R** to see the original 30 fps for comparison. Without the cheat the mod does nothing.

## Uninstall
Switch the cheat off (or delete it), then delete the folder `000400000011C400` from
`Azahar/load/mods/`.

## What runs at 60
- **Overworld** and **battles**, with the game logic and animations at the original speed.
- Everything else (for example cutscenes and the intro) stays at the original 30 fps.

## Known issues
- Heavy scenes may not reach 60 on weaker devices: the game then runs slower (it never runs fast).
- Not everything has been checked yet: surfing, some battle effects and cutscenes may still run some
  part at 2x. Please report what you see.

## Files (for the curious)
- `000400000011C400/exefs/code.ips`: our code (hooks placed in free space of the game's program; no
  game data).
- `000400000011C400.txt`: the cheat that switches it on (it also writes the hooks into the field and
  battle modules when they load).
