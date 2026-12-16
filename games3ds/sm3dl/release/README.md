# Super Mario 3D Land at 60 fps for Azahar (work in progress)

The game runs at a real 60 fps at its normal speed: Mario, the enemies and the level clock update
60 times a second, not 30, and they move exactly as fast as in the original. It is not frame
interpolation. Work in progress: so far only World 1-1 has been checked, see "What runs at 60".

## What you need
- Your own copy of **Super Mario 3D Land**, **European version** (3DS, title ID `0004000000053F00`),
  without updates. Other regions are not supported yet.
- The emulator **Azahar** (Android or PC).
- No other 60 fps mod for this game: use one or the other, never both.

## Install on Android (Retroid, phones)
1. Download this project: <https://github.com/WonderAliceUwU/60fps-ds-3ds/archive/refs/heads/main.zip>
   and unzip it. Open `games3ds`, then `sm3dl`, then `release`.
2. Copy the folder `0004000000053F00` to the device, into `Azahar/load/mods/` (create the `load`
   and `mods` folders if they don't exist). You should end up with
   `Azahar/load/mods/0004000000053F00/exefs/code.ips`.
3. Start the game. That's all: no cheat to switch on.

## Install on PC
1. Download and unzip the project as in step 1 above.
2. In Azahar, right-click the game > **Open Mods Location**, and copy the folder `0004000000053F00`
   there.
3. Start the game.

## Check that it works
Start a level and run around: Mario and the camera move smoothly, and the game is not faster than
usual (the level clock counts down at its normal pace).

Always start the game from the menu. Savestates made without the mod (or with an older version of
it) may misbehave; the mod is applied when the game starts, not when a savestate loads.

## Uninstall
Delete the folder `0004000000053F00` from `Azahar/load/mods/`.

## What runs at 60
- Title screen, intro and World 1 map.
- World 1-1: Mario walking, running and jumping (short and full jumps), walking along the tightrope
  and jumping off it, sliding down walls and wall jumps, climbing up and sliding down trees and
  jumping off them, Goombas, the level clock, the fish and coins in the river, the checkpoint flag,
  animations.
- Not checked yet: the rest of World 1 and later worlds, the goal pole, particles and effects, and
  Mario's other moves (long jump, crouch, ground pound, Tanooki suit).

## Known issues
- Climbing onto the tightrope plays twice as fast.
- Goombas start their charge a little early.
- Anything not listed above may still run too fast: please report it.

## Files (for the curious)
- `0004000000053F00/exefs/code.ips`: our code patches for the game's program. No game data is included.
