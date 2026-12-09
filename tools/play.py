"""Window to play with the SAME emulator the tests use (DeSmuME via py-desmume).

    .venv/bin/python tools/play.py games/<game>

DS controls:  arrows = d-pad · X = A · Z = B · S = X · A = Y · Q = L · W = R
              Enter = Start · right Shift = Select · mouse = touch screen

F1..F9          save state N to states/N.dst (cheats off) or N-patch.dst (cheats on)
Shift+F1..F9    load state N
F10             toggle the cheats in codes.txt
F11             start / stop recording keys (saved in recordings/)
Tab (hold)      fast forward
Esc             quit

States (stored as states/N.dst.xz) used for measuring must be saved with cheats OFF: code patches stay in RAM
and "contaminate" the state (WoS lesson 10).
"""
from __future__ import annotations

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from codes import load_game, read_codes  # noqa: E402
from ds import Emu, state_path  # noqa: E402

import pygame  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCALE = 2
KEYMAP = {
    pygame.K_UP: "UP", pygame.K_DOWN: "DOWN", pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT",
    pygame.K_x: "A", pygame.K_z: "B", pygame.K_s: "X", pygame.K_a: "Y",
    pygame.K_q: "L", pygame.K_w: "R", pygame.K_RETURN: "START", pygame.K_RSHIFT: "SELECT",
}
FKEYS = [pygame.K_F1, pygame.K_F2, pygame.K_F3, pygame.K_F4, pygame.K_F5,
         pygame.K_F6, pygame.K_F7, pygame.K_F8, pygame.K_F9]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    gdir = os.path.abspath(sys.argv[1])
    g = load_game(gdir)
    emu = Emu(os.path.join(ROOT, g["rom"]))
    codes_path = os.path.join(gdir, "codes.txt")

    # The emulator's SDL stays on the "dummy" driver (set by ds.py); pygame's SDL needs the real one.
    # An empty SDL_VIDEODRIVER is not "default": SDL looks for a driver named "" and fails.
    os.environ.pop("SDL_VIDEODRIVER", None)
    pygame.init()
    screen = pygame.display.set_mode((256 * SCALE, 384 * SCALE))
    clock = pygame.time.Clock()
    cheats = False
    recording = None
    msg, msg_until = "", 0.0

    def say(text):
        nonlocal msg, msg_until
        msg, msg_until = text, time.time() + 3
        print(text)

    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    running = False
                elif ev.key in FKEYS:
                    n = FKEYS.index(ev.key) + 1
                    if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                        for name in (f"{n}.dst", f"{n}-patch.dst"):
                            p = os.path.join(gdir, "states", name)
                            if state_path(p):
                                emu.load_state(p)
                                say(f"Loaded states/{name}")
                                break
                        else:
                            say(f"State {n} does not exist")
                    else:
                        name = f"{n}-patch.dst" if cheats else f"{n}.dst"
                        emu.save_state(os.path.join(gdir, "states", name))
                        say(f"Saved states/{name}" + (" (WITH cheats: not usable for measuring)" if cheats else ""))
                elif ev.key == pygame.K_F10:
                    cheats = not cheats
                    emu.set_codes(read_codes(codes_path) if cheats else [])
                    say("Cheats ON" if cheats else "Cheats off (code patches stay in RAM until a state is loaded)")
                elif ev.key == pygame.K_F11:
                    if recording is None:
                        stamp = time.strftime("%Y%m%d-%H%M%S")
                        st = os.path.join(gdir, "recordings", f"{stamp}.dst")
                        emu.save_state(st)
                        recording = {"stamp": stamp, "state": os.path.relpath(st, gdir),
                                     "cheats": cheats, "frames": []}
                        say(f"Recording ({stamp})... F11 to stop")
                    else:
                        save_recording(gdir, recording)
                        say(f"Recording saved: recordings/{recording['stamp']}.json "
                            f"({len(recording['frames'])} frames)")
                        recording = None

        pressed = pygame.key.get_pressed()
        held = sorted({v for k, v in KEYMAP.items() if pressed[k]})
        mx, my = pygame.mouse.get_pos()
        if pygame.mouse.get_pressed()[0] and my >= 192 * SCALE:
            emu.e.input.touch_set_pos(mx // SCALE, my // SCALE - 192)
        else:
            emu.e.input.touch_release()
        emu.step(held)
        if recording is not None:
            recording["frames"].append(held)

        buf = emu.e.display_buffer_as_rgbx()
        img = pygame.image.frombuffer(bytes(buf), (256, 384), "RGBX")
        screen.blit(pygame.transform.scale(img, (256 * SCALE, 384 * SCALE)), (0, 0))
        pygame.display.flip()
        title = f"{g['name']}  f{emu.frame}  cheats:{'ON' if cheats else 'off'}"
        if recording is not None:
            title += "  ● REC"
        if msg and time.time() < msg_until:
            title += f"  | {msg}"
        pygame.display.set_caption(title)
        if not pressed[pygame.K_TAB]:
            clock.tick(60)

    if recording is not None:
        save_recording(gdir, recording)
    pygame.quit()


def save_recording(gdir, rec):
    inputs, start = [], {}
    for f, keys in enumerate(rec["frames"] + [[]]):
        for k in keys:
            start.setdefault(k, f)
        for k in [k for k in start if k not in keys]:
            inputs.append([start[k], f - start.pop(k), k])
    inputs.sort()
    data = {"state": rec["state"], "cheats": rec["cheats"], "frames": len(rec["frames"]), "inputs": inputs}
    with open(os.path.join(gdir, "recordings", f"{rec['stamp']}.json"), "w") as f:
        json.dump(data, f, indent=1)


if __name__ == "__main__":
    main()
