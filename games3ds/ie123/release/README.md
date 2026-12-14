# Inazuma Eleven 1-2-3 at 60 fps for Azahar (work in progress)

Inazuma Eleven 1 and 2 run at 60 fps at their normal speed: walking, story scenes, matches, menus.
Some scenes still run at 30 (listed below). Inazuma Eleven 3 is not done yet.

## What you need
- Your own copy of **Inazuma Eleven 1-2-3** (3DS, title ID `00040000000BB800`): the game file you
  open in Azahar (`.3ds` or `.cci`).
- The emulator **Azahar** (Android or PC).
- **For this game only: a PC with Python 3, once**, to prepare the mod from your game file. The mod
  has to be made from your own copy because it changes two of the game's files, and game files
  can't be shared. After that you just copy one folder.

## Prepare the mod (on a PC, once)
1. Install Python 3 if you don't have it: <https://www.python.org/downloads/> (on Windows, tick
   "Add python.exe to PATH" in the installer).
2. Download this project: <https://github.com/WonderAliceUwU/60fps-ds-3ds/archive/refs/heads/main.zip>
   and unzip it.
3. Open the unzipped folder, then `games3ds`, then `ie123`, then `release`. Put your game file in
   this `release` folder.
4. Open a terminal in that folder (Windows: click the address bar of the folder window, type `cmd`
   and press Enter) and run, with your game file's name:

   ```bash
   python make_mod.py "Inazuma Eleven 1-2-3.3ds"
   ```

   On Windows, if `python` is not found, use `py` instead. When it says `done`, a new folder
   `00040000000BB800` appears next to the file: that folder is the mod.

## Install on Android (Retroid, phones)
1. Copy the folder `00040000000BB800` to the device, into `Azahar/load/mods/` (create the
   `load` and `mods` folders if they don't exist). You should end up with
   `Azahar/load/mods/00040000000BB800/exefs/code.ips`.
2. Start the game. No cheat needed.

## Install on PC
1. In Azahar, right-click the game > **Open Mods Location**.
2. Copy the folder `00040000000BB800` there.
3. Start the game. No cheat needed.

## Check that it works
Walk around in Inazuma Eleven 1 or 2: the characters and the camera move smoothly instead of the
usual choppy 30 fps, and the game keeps its normal speed.

## Uninstall
Delete the folder `00040000000BB800` from `Azahar/load/mods/`.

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


## Known issues
- Work in progress: only the parts listed above run at 60.
- A clash between two special moves may look faster than the original (not investigated yet).
- Dialog boxes open about 0.1 s faster than the original.
- Goal replays are shorter (1.5 s instead of 3 s).
- Loading screens between maps are a little shorter, so a scene can start a fraction of a second earlier.

## Files (for the curious)
- `00040000000BB800/exefs/code.ips`: our code (a patch of the game's program; no game data).
- `patches/cro/ina_main1.cro.bps`, `patches/cro/ina_main2.cro.bps`: patches for the two game modules
  of IE1 and IE2. Azahar can patch game files by itself only when they are at the top level of the
  game's data, and these two are in a subfolder, so `make_mod.py` applies them to your copy instead.
- `make_mod.py`: builds the mod folder from your game file (Python 3, nothing to install).

Without Python: dump the game's RomFS with Azahar on PC, apply the two `.bps` files to
`cro/ina_main1.cro` and `cro/ina_main2.cro` with any BPS patcher (for example Rom Patcher JS), and put
the results in `load/mods/00040000000BB800/romfs/cro/` next to `exefs/code.ips`.
