# Spider-Man: Web of Shadows (USA) at 60 fps

Game ID `CS5E 87DEB62E`. Full technical write-up from the Windows work (engine, memory map, caves,
12 lessons): `notes/windows_history.md`. This file only keeps the status and what is new since the
Mac workshop.

## Current status
- Delivered and played on the Retroid (153 codes, 9 parts). Open items in section 6 of
  `notes/windows_history.md`.
- 2026-12-09: migrated to the workshop as the example game. `codes.txt` = the old `codigos_finales.txt`.
  The rebuilt XML has the same 153 codes as the one on the Retroid.

## States
| State | What it is |
|---|---|
| `title.dst` | title screen (made by script) |
| `nav.dst` | start of the tutorial ("Press + to move"), full health (made by script) |

States 1, 2, 7, 9 and 10 from the history were DeSmuME-on-Windows states and are not here.

## New findings (Mac workshop, DeSmuME 0.9.12)
| Address | What it is | How it was found |
|---|---|---|
| `0x022A4D58` | hero object in `nav.dst` (vtable `0x0212E3F0`) | searched RAM for the vtable |
| hero+`0x148` | x (4.12 fixed point) | diffed the object before and after walking |
| hero+`0x18` | vx per step (6144 original, 3072 with patch) | same |

- On DeSmuME 0.9.12 (Mac) the patched tutorial runs at **~43 steps/s, not 60**. The player confirms the
  Retroid reaches 60, so it is a limit of the Mac emulator. **Per game step the physics are correct**:
  `tests/walk_tutorial.json` with `"axis": "steps"` gives a 3.6 % difference in x.

## To do
- See section 6 of `notes/windows_history.md`.
