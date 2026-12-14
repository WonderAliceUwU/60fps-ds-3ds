# Releases and install instructions (all games)

One way to publish every game, so a player who has never patched anything can install it. Every
session that releases a game follows this page. The public pages are the repo `README.md` table and,
per game, the file the table links to.

## What a release contains

**DS (melonDS, Action Replay):** nothing to package. `codes.txt` + `game.json` are the source;
`tools/codes.py export` writes `cheats/<Game> (<Region>).md` (codes in parts of 18 lines + how to
use them) and the melonDS `.xml`. Never edit those by hand.

**3DS (Azahar mod):** `games3ds/<g>/release/`, always with this layout:

| Path | What |
|---|---|
| `README.md` | the player page (template below); the table links here (`game.json` `cheats`) |
| `<TITLEID>/` | **the folder the player copies** into Azahar's mods folder, ready to use when possible |
| `<TITLEID>/exefs/code.ips` | our code (hooks and caves) |
| `<TITLEID>/romfs_ext/<file>.bps` | patches of game files at the **root** of the RomFS (Azahar applies them at boot) |
| `<TITLEID>.txt` | only if the mod needs a cheat to switch it on (Azahar cheat file) |
| `make_mod.py` + `patches/` | only when Azahar cannot apply a patch itself (see below) |

A game with several versions (for example Omega Ruby v1.0 and v1.4) gets one folder per version:
`release/` for the first, `release<version>/` for the others (`release14/`), each with its own page;
the pages link to each other in the intro, and `game.json` `cheats` points at the recommended one.

Rules:
- **Never publish game data.** Only our code (`code.ips`) and diffs (`.bps`) against the player's own files.
- **Prefer a folder that works as copied.** Azahar's LayeredFS applies `romfs_ext/<path>.ips|.bps` to the
  original file, but only for files at the RomFS root: `LoadExtRelocations` (Azahar
  `src/core/file_sys/layered_fs.cpp`) skips directories, so `romfs_ext/cro/x.cro.bps` is ignored.
  Files in subfolders (Inazuma's `cro/ina_main*.cro`) need either a helper that builds the patched file
  from the player's dump (`make_mod.py`, Python 3 only, writes `<TITLEID>/romfs/...`) or, better, code in
  `code.ips` that patches the module in memory when it loads (then the release is copy-only again).
- Release = the same build that passed the cold boot and is on the Retroid. Refresh it with the
  game's script (Inazuma `notes/make_release.py`, which re-checks every BPS), then
  `tools/codes.py export` for the table.
- Mark features measured only on the PC bench as *(new)* on the player page; remove the mark when
  the player confirms them on the Retroid.

## Player page template (`release/README.md`)

Write for someone who only knows how to play games on an emulator. Plain words; no IPS, BPS, CRO,
RomFS, hook or cave in the install steps (they can appear under "Files"). One action per step, every
folder path written out in full, Android first (most players), then PC. Sections, in this order:

```markdown
# <Game> at 60 fps for Azahar (<work in progress | finished>)

<One or two sentences: what it does, in player words. "The game runs at 60 fps at its normal speed.">

## What you need
- Your own copy of **<Game>** (<region/version>, title ID `<TITLEID>`)<, without updates>.
- The emulator **Azahar** (Android or PC).
<- For this game only: a PC with Python 3, once, to prepare the files.>

## Install on Android (Retroid, phones)
1. Download this project: <https://github.com/WonderAliceUwU/60fps-ds-3ds/archive/refs/heads/main.zip>
   and unzip it. Open `games3ds`, then `<g>`, then `release`.
2. Copy the folder `<TITLEID>` to `Azahar/load/mods/` on the device, so that you have
   `Azahar/load/mods/<TITLEID>/exefs/code.ips`.
3. <Cheat step, only if needed, with the exact cheat name to switch on.>
4. Start the game.

## Install on PC
1. In Azahar, right-click the game > **Open Mods Location**.
2. Copy the folder `<TITLEID>` there.
3. Start the game.

## Check that it works
<What the player sees: "walking looks smooth", "the menus move smoothly". How to compare with 30 if there is a switch.>

## Uninstall
Delete the folder `<TITLEID>` from `Azahar/load/mods/`<, and switch the cheat off>.

## What runs at 60
<Per part of the game; items measured only on the PC marked *(new)*. What is still at 30.>

## Known issues
<Short, in player words.>

## Files (for the curious)
<What each file is, and that no game data is included.>
```

If the game needs the PC helper, the Android section says so first ("you need a PC once") and the
steps become: run the helper on the PC, then copy the folder it makes. Show the command in a code block
with the file name in quotes, and say where the result appears.
