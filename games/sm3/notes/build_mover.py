"""Assemble caves/mover.s and print its AR codes (cave words + patch sites) for codes.txt.
Usage: .venv/bin/python games/sm3/notes/build_mover.py"""
import subprocess
ROOT = __import__("os").path.abspath(__file__ + "/../../../..")
BASE = 0x023DFC00
ENTRY = {'A': 0x00, 'F': 0x30, 'H': 0x58, 'T': 0x80, 'P': 0xC0, 'S': 0x100, 'Y': 0x140}
SITES = [  # (site, entry, comment)
    (0x02089770, 'A', 'A: double the requests (was mov r7,r0)'),
    (0x020897E4, 'F', 'F: f/2 in the x ramp (was ldr r1,[r5,#0x3c])'),
    (0x020897F0, 'F', 'F: f/2 in the x position step'),
    (0x0208980C, 'F', 'F: f/2 in the y ramp'),
    (0x02089818, 'F', 'F: f/2 in the y position step'),
    (0x0208A328, 'H', 'H: half ground friction request (was bl 0x02089850)'),
    (0x0208A428, 'H', 'H: half edge damping request (was bl 0x02089850)'),
    (0x0202300C, 'T', 'T: apex hang countdown on even steps (was sub r0,r0,#1)'),
    (0x0207C518, 'P', 'P: player attack hit check on even steps (was bl 0x02070A38)'),
    (0x0208981C, 'Y', 'Y: gravity term in the y position step (was ldr r0,[r5,#0x24])'),
    (0x0208AF78, 'S', 'S: floor query box +0x28 down for movers (was str ip,[sp,#0x10])'),
]

def run(*a):
    return subprocess.run([f'{ROOT}/.venv/bin/python', f'{ROOT}/tools/asm.py', *a],
                          capture_output=True, text=True, check=True, cwd=ROOT).stdout.strip()

for line in run('asm', f'{BASE:08X}', '-f', 'games/sm3/caves/mover.s').splitlines():
    if not line.endswith(' 00000000'):  # .org padding: the free area is already zero
        print(line)
for site, ent, note in SITES:
    print(f'# {note}')
    print(run('asm', f'{site:08X}', f'bl 0x{BASE + ENTRY[ent]:08X}'))
