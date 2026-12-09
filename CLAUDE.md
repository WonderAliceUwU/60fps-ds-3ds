# DS 60 fps patch workshop

Workshop for making Nintendo DS games run at 60 fps with Action Replay codes, played on a
Retroid Pocket Duo (melonDS). Full worked example: `games/wos/`. Method: `docs/METHOD.md`
(read it before starting a game).

## Language
Everything in this repository is written in English: docs, notes, code, comments, commit
messages, test files. The user speaks Spanish: **reply to the user in Spanish**, but write
files in English.

## How to work (important)
- **Context lives in files, not in the conversation.** Each game has `games/<g>/GAME.md`.
  At the start of a session read only its "Current status" section and what the task needs. When a
  task is done, update "Current status", the memory map and "Lessons" BEFORE moving on.
- **One session, one task.** If a session gets long, write what was learned into `GAME.md` and
  suggest the user opens a fresh one. Never let the conversation get compacted with unsaved findings.
- **Delegate to the Sonnet agents** (`.claude/agents/`) anything that produces a lot of output:
  - `tester`: run tests and return the table.
  - `explorer`: disassemble, search constants and references, understand a function.
  - `codes`: validate `codes.txt`, rebuild the XML and upload it to the Retroid.
  The director (Opus) decides what to measure, interprets results, designs patches and writes caves.
  Short queries (one `asm.py asm`, reading 10 lines) are done directly.
- **Measure, don't assume.** Every change is validated with `tools/test.py`. The user plays to save
  states and recordings and for the final check on the Retroid, not to describe the screen.

## Tools (`.venv/bin/python tools/...`)
| Command | Purpose |
|---|---|
| `new_game.py <short> "<ROM>.nds"` | creates `games/<short>/` and fetches the ROM from the Retroid |
| `play.py games/<g>` | window to play: F1-F9 save states, F10 cheats, F11 record keys |
| `test.py games/<g>/tests/<t>.json [--detail] [--only original\|patch]` | original vs patch |
| `ds.py` | library: `Emu` (states, `run`, `read`/`write`, `on_exec`, `on_write`, screenshots) |
| `asm.py asm <addr> "<arm>"` · `asm.py dis games/<g> <addr> <n> [--state] [--patch]` | assemble / disassemble |
| `rom.py info\|extract\|find games/<g> ...` | overlays, extract binaries, find constants |
| `ghidra.py games/<g>` | decompiles everything (~2 min) to `out/<g>/ghidra/`: `fn/<ADDR>.c`, `functions.tsv`, `refs.tsv` for grep |
| `codes.py check\|xml games/<g>` | validate, update `cheats/master.xml` (parts of 18) |
| `retroid.py roms\|pull-rom\|pull-cheats\|push-cheats` | Retroid over adb |
| `clean.py [roms\|out\|all]` | show disk usage / delete temporary ROMs and regenerable output |

Tool output is short on purpose. DeSmuME's noise goes to `out/desmume.log`.
For one-off scripts, import `ds.Emu` from a file in `games/<g>/notes/` or the scratchpad and print
only the result.

## Disk size
The git repo must stay small (codes, notes, tests, scripts; well under a few MB per game).
- `roms/` is a temporary copy. Any tool fetches a missing ROM from the Retroid by itself, so
  `tools/clean.py roms` is always safe. `out/` (Ghidra exports, screenshots) is regenerable.
- Savestates and recordings are stored xz-compressed (`*.dst.xz`, ~1.3 MB each) and are NOT in git.
  Code keeps using `states/N.dst` paths; compression is transparent. Don't hoard states: keep the
  few that tests use.
- A pre-commit hook (`tools/hooks`, enabled with `git config core.hooksPath tools/hooks`) refuses
  ROMs, savestates, binaries and any file over 1 MB.
- `tools/clean.py` reports what takes space. When a game's work is finished, run `clean.py all`.

## Fixed rules
- `cheats/master.xml` is the master file with ALL of the user's cheats (Pokémon, etc.). melonDS wipes
  previous imports, so the full file is always delivered. Only touch it through `codes.py xml`.
- States used for measuring are saved **with cheats off**. `N-patch.dst` is not valid for measuring.
- DeSmuME on this Mac may not reach 60 in heavy scenes where the Retroid does. Validate physics with
  `"axis": "steps"` (see `tools/test.py`); real-time speed is judged on the Retroid.
- Don't overwrite the user's states or recordings without asking.
- ROMs live on the Retroid (`retroid.py roms`) and are copied to `roms/`. They are never uploaded anywhere.
- 3DS (e.g. Project Mirai DX) is a different flow: see `docs/3DS.md`.
