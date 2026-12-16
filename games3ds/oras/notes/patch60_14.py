"""patch60 (v1.0) ported to Omega Ruby v1.4: same hooks and cave sources, v1.4 addresses.

Hook sites come from port14.py (masked instruction windows, unique in v1.4); the absolute
addresses inside the cave sources are replaced through CONST below (each found the same way or
at runtime in a v1.4 bench state, see GAME.md "v1.4 port"). The module exposes the same API as
patch60 (HOOKS, layout, patches, branch, CRO_LO/HI, FLAG), so build_mod.py can use either.

    .venv/bin/python games3ds/oras/notes/patch60_14.py      # hook table v1.0 -> v1.4
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import patch60 as P10  # noqa: E402

VERSION = "1.4"
SYS = 0x08C69094            # Reshiban's v1.4 flag 0x08C690A1 = SYS + 0xD; checked in field14.st
FLAG = SYS + 0xD
CRO_LO, CRO_HI = P10.CRO_LO, P10.CRO_HI
branch = P10.branch
# v1.4 text ends 0x0057980C (segment size 0x47980C): caves in the text padding up to 0x57A000.
CAVES, CAVES_END = 0x00579810, 0x0057A000

# v1.0 constant in a cave source -> v1.4 value
CONST = {
    P10.SYS + 0xC: SYS + 0xC,     # GATE
    P10.FLAG: FLAG,               # INPUT
    0x08C3BEB4: 0x08C3FEA4,       # VBlank counter (same 3-counter pattern +0x3CC, +0x798)
    0x003BF9C4: 0x003BFCBC,       # proj::motion character Update (= MOTC's v1.4 bl target)
    0x003C4F98: 0x003C5258,       # SEQ import target
    0x004DDBFC: 0x004DDE00,       # MOVE: MoveActor + 4
    0x00767DB0: 0x00768150,       # LSRV2: DllBattle bl target (= v1.4 bl at the hook)
    0x007FAC18: 0x007FAC30,       # field::mmodel::Move3DModel vtable (runtime, field14.st)
}
# addresses written in v1.4 already (new hooks): keep as they are
_V14 = {0x006AEF0C, 0x00014094, 0x0000ABE0, 0x00011760, 0x00008CB0, 0x0000E80C, 0x0000FE8C,
        0x000101FC, 0x00108AD8, 0x00727C9C, 0x00775354, 0x00777818, 0x00771C1C, 0x006AEF00, 0x08C3FEA4,
        0x004C2D94, 0x004CC6FC, 0x004CC598, 0x004CCBD0}
CONST.update({v: v for v in _V14})

# name -> v1.4 hook address and original word (port14.py output, frozen so building needs no ROM)
SITES = {
    "REQ": (0x00108B2C, None), "DUR": (0x00775148, None), "MOVE": (0x004DDDFC, None),
    "WAIT": (0x007CEC08, None), "FTIME": (0x0076C808, None), "LYT": (0x0014D6C0, None),
    "SKY": (0x0048BF64, None), "MOTF": (0x006F4EDC, None), "MOTB": (0x006F498C, None),
    "MOTC": (0x00477784, 0xEBFD214C), "SEQ": (0x006F429C, None), "TASK": (0x003A7980, None),
    "APPEAR": (0x00777CC8, None), "CAM": (0x00729E88, None), "H3D": (0x003823B4, None),
    "MSGW": (0x0071D3A8, None), "IDLE": (0x00730518, None), "TEXT": (0x003A6174, None),
    "BWAIT": (0x00725648, None), "PLIFE": (0x0077A7A4, None), "TVEC1": (0x007CA37C, None),
    "TVEC2": (0x007CA65C, None), "TVEC3": (0x007CA9F8, None), "LSRV": (0x00709E48, None),
    "LSRV2": (0x00709E78, 0xEB0178B4), "LCLI": (0x00709EB4, None), "GAUGE": (0x0071E9F8, None),
    "VDLY": (0x00734E14, None), "PRINT": (0x003A6EFC, None), "BLINK": (0x0072B924, None),
    "TURN": (0x00775618, None), "JUMP": (0x00774C74, None), "NEWS1": (0x00419D50, None),
    "NEWS2": (0x00419E30, None), "WSTEP": (0x007CE814, None), "INPUT1": (0x003705B8, None),
    "INPUT2": (0x003707C8, None), "STEP": (0x003AE8A4, None),
}


def _port_src(src):
    def sub(m):
        v = int(m.group(0), 16)
        if v in CONST:
            return "0x%08X" % CONST[v]
        if 0x00100000 <= v < 0x09000000:
            raise SystemExit(f"unported constant {m.group(0)}")
        return m.group(0)
    return re.sub(r"0x[0-9A-Fa-f]{8}", sub, src)


# --- v1.4 merge (step 2): ideas from Schlemmes' community patch, reimplemented with our gating ---
# CROs are mapped whole; between the end of a CRO's text segment and its next segment (page
# aligned) there is zero padding inside the code region (executable on hardware too). Caves of
# CRO hooks go there: PC-relative within the CRO, so they no longer depend on where it loads and
# code.bin's text padding is left for code.bin hooks. Runtime addresses (DllField and DllBattle
# both load at 0x006F3000; CRO file offset = address - 0x006F3000).
FIXED_BASE = 0x006F3000
GAP = {"DllField.cro": (0x007E3498, 0x007E4000), "DllBattle.cro": (0x007CAD3C, 0x007CB000),
       # CROs that load anywhere: hook and cave addresses are file offsets (base 0); caves use
       # only PC-relative branches inside the CRO and absolute literals
       "DllSequence.cro": (0x00014714, 0x00015000), "DllSangoIntro.cro": (0x00007028, 0x00008000),
       "DllFieldEventEntranceIn.cro": (0x00001BB0, 0x00002000),
       "DllFieldEventContactEncount.cro": (0x000007C0, 0x00001000),
       "DllReport.cro": (0x00003218, 0x00004000),
       "DllFieldEventFishing.cro": (0x00001D9C, 0x00002000),
       "DllFieldEventTakinobori.cro": (0x000021E8, 0x00003000)}
# CROs that load anywhere: their hooks and caves are written as file offsets (assembled there,
# so branches inside the CRO are right), but `layout` keys them by a per-CRO virtual base
# (BASE) because their gaps overlap as file offsets. Consumers subtract BASE (ab14, build_mod).
ANYWHERE = [c for c in GAP if c not in ("DllField.cro", "DllBattle.cro")]
BASE = {c: (0x40000000 + 0x100000 * ANYWHERE.index(c) if c in ANYWHERE else FIXED_BASE)
        for c in GAP}
GAP = {c: (lo + BASE[c], hi + BASE[c]) if c in ANYWHERE else (lo, hi) for c, (lo, hi) in GAP.items()}
CRO_OF = {n: "DllField.cro" for n in ("DUR", "WAIT", "FTIME", "MOTF", "BLINK", "TURN", "JUMP",
                                      "WSTEP")}
CRO_OF.update({n: "DllBattle.cro" for n in (
    "MOTB", "SEQ", "APPEAR", "CAM", "MSGW", "IDLE", "BWAIT", "PLIFE", "TVEC1", "TVEC2", "TVEC3",
    "LSRV", "LSRV2", "LCLI", "GAUGE", "VDLY", "THROW1", "THROW2", "THROW3", "APP1", "APP2",
    "APP3", "APP4", "APP5")})

# Spare words in the page tail after code.bin's BSS (v1.4 exheader: data 0x5EC000 + 0x439F4,
# BSS 0x7EC2C -> ends 0x6AE620; the page is mapped and zeroed at boot, nothing uses it).
HB = 0x006AEF00      # VBlank counter value at the last update of a covered scene (heartbeat)
ENABLE = HB + 4      # written by VBL every VBlank: always 1 (kept for the gates that read it)
FORCED = HB + 8      # byte: VBL forced 60 Hz on the last VBlank
HALF = HB + 12       # byte: DllSequence half step running (odd VBlank)
DSP = HB + 13        # byte: a battle SeqSys command is being dispatched (SQDSP)
CUTF = HB + 16       # byte: cut-aware curve sampling on (CUTB1/2); word HB + 20: their saved lr
VBLANK = 0x08C3FEA4
TASK_THROW, TASK_APPEAR, TASK_GROW = 0x00775354, 0x00777818, 0x00771C1C  # DllBattle view tasks

# VBL: per-VBlank hook on the main loop's FrameSystem_Run(sys) call (`bl 0x108AD8` at 0x106860,
# r0 = sys). It is the mod's on-switch (it replaced the enabler cheat, so the release is only the
# mod folder) and does three things every VBlank:
# 1. ENABLE = 1 (the old cheat's "hold R for 30" was dropped at the player's request; the game's
#    held-buttons word is 0x08C3FD84, R = 0x100, if a toggle is ever wanted again).
# 2. Covered scenes without DllField/DllBattle (cutscenes...): while one has updated within the
#    last 8 VBlanks (heartbeat HB) and the game asked for 30 Hz, run the engine at 60
#    (sys+0xD = 0); when the heartbeat stops, put back the 30 Hz the game asked for.
# 3. Field and battle (what the cheat's two `5` blocks did): if the CRO mapped at 0x6F3000 is
#    the patched DllField (size 0x143000, DUR hook in place) or DllBattle (0x10A000, MOTB thunk
#    patched), sys+0xD = 0 (60 Hz). The CRO is found through RO's linked list
#    (static CRS pointer CRS_PTR; node +0x88 next, +0x90 size), so nothing unmapped is read when
#    no CRO is at 0x6F3000. A CRO whose hook word is still the original (mod not applied) is
#    left alone, as the cheat did. Runs after 2, so field/battle always win.
CODE_ENABLER = True  # VBL switches the mod on itself (bench scripts stop emulating the cheat)
CRS_PTR = 0x00617290  # static pointer to the CRS (RO's loaded-CRO list head)
CRO_FIX = 0x006F3000  # where DllField / DllBattle are mapped
CHK = {"DllField.cro": (0x143000, 0x00775148, 0xE1C421B0),    # size, DUR site, original word
       "DllBattle.cro": (0x10A000, 0x006F4988, 0xE51FF004)}   # size, MOTB thunk, original word
VBL_SRC = f"""
    ldr   ip, ={HB:#x}
    mov   r3, #1
    str   r3, [ip, #4]
    ldr   r1, [ip]
    cmp   r1, #0
    beq   2f
    ldr   r2, ={VBLANK:#x}
    ldr   r2, [r2]
    sub   r2, r2, r1
    cmp   r2, #8
    bhs   2f
    ldrb  r2, [r0, #15]
    cmp   r2, #0
    bne   3f
    strb  r2, [r0, #13]
    mov   r2, #1
    strb  r2, [ip, #8]
    b     3f
2:  ldrb  r2, [ip, #8]
    cmp   r2, #0
    beq   3f
    mov   r2, #0
    strb  r2, [ip, #8]
    ldrb  r2, [r0, #15]
    cmp   r2, #0
    moveq r2, #1
    strbeq r2, [r0, #13]
3:  ldr   r1, ={CRS_PTR:#x}
    ldr   r1, [r1]
    cmp   r1, #0
    beq   6f
    ldr   ip, ={CRO_FIX:#x}
5:  ldr   r1, [r1, #0x88]
    cmp   r1, #0
    beq   6f
    cmp   r1, ip
    bne   5b
    ldr   r2, [r1, #0x90]
    ldr   r1, ={CHK["DllField.cro"][0]:#x}
    cmp   r2, r1
    ldreq r1, ={CHK["DllField.cro"][1]:#x}
    ldreq r2, ={CHK["DllField.cro"][2]:#x}
    beq   7f
    ldr   r1, ={CHK["DllBattle.cro"][0]:#x}
    cmp   r2, r1
    bne   6f
    ldr   r1, ={CHK["DllBattle.cro"][1]:#x}
    ldr   r2, ={CHK["DllBattle.cro"][2]:#x}
7:  ldr   r1, [r1]
    cmp   r1, r2
    beq   6f
    mov   r3, #0
    strb  r3, [r0, #13]
6:  b     0x00108AD8
"""

# Heartbeat for a covered scene's per-update code (clobbers ip only).
HEARTBEAT = f"""
    push  {{r0}}
    ldr   ip, ={VBLANK:#x}
    ldr   r0, [ip]
    ldr   ip, ={HB:#x}
    str   r0, [ip]
    pop   {{r0}}
"""


def _cmp2(reg, n, n2=None):
    """`cmp reg, #n` with the limit doubled (or n2) when boosted; flags as the original cmp."""
    return P10.GATE + f"""
    movne ip, #{n}
    moveq ip, #{n2 if n2 is not None else 2 * n}
    cmp   {reg}, ip
    bx    lr
"""


# Poke Ball throw and send-out (DllBattle; Schlemmes' patch runs these tasks every update with
# their counters doubled, which the player found smoother than our TASK's even-VBlank cadence).
# Ours: the throw task 0x775354, the appearance task 0x777818 and the scale-up 0x771C1C are
# exempt from TASK (run every VBlank) and their per-call counters are doubled when boosted
# (limits from their patch, 2n or 2n+1; THROW1-3 are not reached in battle14.st's wild battle).
# Their TransVec durations are doubled by TVEC (APPEAR, which kept dur 5, is dropped), and their
# stack-arg doublings of 0x7500E8/0x7503F0/0x75004C/0x7546C4 are not needed: those all
# reach TransVec::Start (0x7CA36C), already doubled by TVEC. Their seq-command halvings
# (0x773560, 0x7746C8, 0x76B5C8...) go with their doubled SeqSys timelines, which we do not use.
EXTRA = {
    "VBL": (0x00106860, 0xEB00089C, "bl", VBL_SRC),
    # FCTL: a second frame controller, separate from H3dAnimationSlot (H3D): frame +0x38 +=
    # step +0x40, wrapped to [+0x44, +0x48] by the func at +0x4C (0x2FDB6C, only reached through
    # three vtables 0x5DB5A0/0x5DB8DC/0x5DBA28). The new-game intro's camera animation runs on it
    # (truck scene: the camera flew off at 2x and left the truck out of frame). Step x0.5 when
    # boosted. Not called in field14.st or battle14.st.
    # FADE: screen fade (update 0x14C5B4: count +0x10 += 1 per update, colour = from + (to -
    # from) * count / dur). StartFade 0x11CC50 (11 code.bin callers) stores dur at +0xC: x2 when
    # boosted. Truck exit (n_2250 + RIGHT/DOWN, t_event14.py): white fade VBlank 86-177
    # original, 77-123 before (2x). StartFade is a leaf (lr live): `b`, the cave ends it
    # (str dur; strb ip,[r0,#0x45]; strb r4,[r0]; pop {r4,r5}; bx lr).
    "FADE": (0x0011CCA4, 0xE580300C, "b", """
    push  {ip}
""" + P10.GATE + """
    pop   {ip}
    lsleq r3, r3, #1
    str   r3, [r0, #0xc]
    strb  ip, [r0, #0x45]
    strb  r4, [r0]
    pop   {r4, r5}
    bx    lr
"""),
    # FCTL2: a third frame controller (0x4822D4, vfunc +0x118 of the anim slots that 0x4823AC
    # walks: frame +0x10 += step +0xC). Truck intro, doors opening in the PokeNav scene: 2x. In
    # battle its caller is already on even VBlanks (battle14.st: 2 frames per 4 VBlanks with the
    # patch, as the original), so the step is halved only while the cutscene heartbeat is fresh.
    "FCTL2": (0x004822D8, 0xEDD10A03, "b", f"""
    vldr  s1, [r1, #0xc]
""" + P10.GATE + f"""
    bne   1f
    push  {{r1, r2}}
    ldr   r1, ={HB:#x}
    ldr   r1, [r1]
    ldr   ip, ={VBLANK:#x}
    ldr   ip, [ip]
    sub   r2, ip, r1
    cmp   r1, #0
    cmpne r2, #8
    pop   {{r1, r2}}
    vldrlo s2, half
    vmullo.f32 s1, s1, s2
1:  vadd.f32 s0, s0, s1
    vstr  s0, [r1, #0x10]
    bx    lr
"""),                                   # leaf function: `b`, the cave ends it (add, store, return)
    "FCTL": (0x002FDB84, 0xEDD00A0E, "bl", P10.GATE + """
    vldr  s1, [r0, #0x38]
    bxne  lr
    vldr  s1, half
    vmul.f32 s0, s0, s1
    vldr  s1, [r0, #0x38]
    bx    lr
"""),
    "THROW1": (0x007768F8, 0xE350000C, "bl", _cmp2("r0", 12)),            # [+0x84] counter
    "THROW2": (0x007775D4, 0x03A00028, "bl", P10.GATE + """
    mov   r0, #40
    moveq r0, #81
    cmp   r0, r0
    bx    lr
"""),                                    # bleq (only on the eq path; Z set again for what follows)
    "THROW3": (0x0077762C, 0xE3500028, "bl", _cmp2("r0", 40, 81)),
    "APP1": (0x00777A68, 0xE3500005, "bl", _cmp2("r0", 5, 11)),          # [+0x60] counter
    "APP2": (0x00777B68, 0xE350000A, "bl", _cmp2("r0", 10)),
    "APP3": (0x00777B88, 0xEE608A29, "bl", """
    vmul.f32 s17, s0, s19
""" + P10.GATE + """
    bxne  lr
    vldr  s0, half
    vmul.f32 s17, s17, s0
    bx    lr
"""),                                    # per-call scale/angle step x0.5 (s0 is reloaded next)
    "APP4": (0x00778150, 0xEBFEBED1, "bl", P10.GATE + """
    lsleq r1, r1, #1
    b     0x00727C9C
"""),                                    # duration argument (30) of 0x727C9C x2
    "APP5": (0x007782A0, 0xE3A01028, "bl", P10.GATE + """
    mov   r1, #40
    lsleq r1, r1, #1
    bx    lr
"""),                                    # particle life +0xBC = 40 (like PLIFE) x2
}
# --- Intro and cutscenes: DllSequence (event/cutscene player; also drives the new-game intro) ---
# The player update (file 0x13EE0, `Update(seq, step)`) runs a frame counter [[seq+0xC]+0x2D8]
# (+step per update, 0x1407C) and a sorted command list (seq+0x20; node = cmd+4, start +0x18,
# end +0x1C; vfuncs +0x20 start, +0x2C per update, +0x24 end, +0x28 past end). Schlemmes runs the
# timeline at 60 with doubled units and halves the command's int->float local times. Ours keeps
# the original units: when boosted, even VBlanks run the player unchanged (counter c, then c+1)
# and odd VBlanks run a half step: only the per-update vfunc of commands active at both c and
# c+1, with HALF set so every `float(counter - start)` (7 sites, the same ones they halve) is
# 0.5 lower. Start/end/past callbacks and the counter keep the original cadence; positions,
# camera and fades are evaluated every VBlank. Per-update steps of 1.0 per call (2 sites) are
# x0.5 when boosted. SQLOOP is also the heartbeat that makes VBL force 60 Hz in these scenes.
# SEQ60 (default on; env SEQ60=0 for a build without it): SQLOOP also writes the heartbeat, so
# VBL forces 60 Hz in DllSequence scenes. New-game intro (t_intro14.py, intro14_2000.st, no
# input): counter exact, truck and camera positions equal to the original every 10 VBlanks
# (the truck is a H3D skeletal anim, H3D x0.5; the camera runs on FCTL), image diff 2-8.
SEQ60 = os.environ.get("SEQ60", "1") == "1"


def _seq_t(reg, back=None):
    return f"""
    vcvt.f32.s32 {reg}, s0
    ldr   ip, ={HALF:#x}
    ldrb  ip, [ip]
    cmp   ip, #0
    vldrne s15, half
    vsubne.f32 {reg}, {reg}, s15
""" + (f"    b     {back:#x}\n" if back else "    bx    lr\n")


def _seq_one(reg):
    return P10.GATE + f"""
    vldrne {reg}, one
    vldreq {reg}, half
    bx    lr
one: .float 1.0
"""


SEQ_HOOKS = {
    "SQLOOP": (0x00013FC4, 0xE5945020, "bl", (HEARTBEAT if SEQ60 else "") + P10.GATE + P10.ODD + f"""
    ldreq r5, [r4, #32]
    bxeq  lr
""" + ("""    mvn   r7, #0
    b     0x00014094
""" if os.environ.get("SQHALF") == "0" else "") + f"""
    push  {{r0, r1, r2, r3, r5, r6, r7, lr}}
    ldr   ip, ={HALF:#x}
    mov   r0, #1
    strb  r0, [ip]
    ldr   r5, [r4, #32]
1:  add   r0, r4, #32
    cmp   r5, r0
    beq   3f
    ldr   r2, [r4, #12]
    ldr   r2, [r2, #0x2D8]
    ldr   r1, [r5, #24]
    cmp   r2, r1
    ble   3f
    ldr   r6, [r5, #28]
    cmp   r2, r6
    bgt   2f
    sub   r0, r5, #4
    ldr   r1, [r0]
    ldr   r1, [r1, #44]
    blx   r1
2:  ldr   r5, [r5]
    b     1b
3:  ldr   ip, ={HALF:#x}
    mov   r0, #0
    strb  r0, [ip]
    pop   {{r0, r1, r2, r3, r5, r6, r7, lr}}
    mvn   r7, #0
    b     0x00014094
"""),                                   # odd VBlank: no increment, no done check (r7 = -1)
    # DllSequence's own import thunk to proj::motion character Update(delta) (0x3BFCBC), like
    # MOTF/MOTB: delta x0.5 when boosted (the scene's models moved 2x without it). The thunk
    # instruction itself is hooked (b), so the cave ends in `ldr pc, =Update`.
    "MOTS": (0x00000240, 0xE51FF004, "b", P10.GATE + P10.MOTION_SRC),
    "SQT1": (0x00008CAC, 0xEEB80AC0, "b", _seq_t("s0", 0x8CB0)),
    "SQT2": (0x0000AFD8, 0xEEB80AC0, "bl", _seq_t("s0")),
    "SQT3": (0x0000DD88, 0xEEB80AC0, "bl", _seq_t("s0")),
    "SQT4": (0x0000E808, 0xEEB80AC0, "b", _seq_t("s0", 0xE80C)),
    "SQT5": (0x0000E950, 0xEEB88AC0, "bl", _seq_t("s16")),
    "SQT6": (0x0000FE88, 0xEEB80AC0, "b", _seq_t("s0", 0xFE8C)),
    "SQT7": (0x000101F8, 0xEEB80AC0, "b", _seq_t("s0", 0x101FC)),
    "SQS1": (0x0000ABDC, 0xED9F0A0F, "bl", _seq_one("s0")),
    "SQS2": (0x0001175C, 0xEDDF0A7E, "bl", _seq_one("s1")),
    # DllSangoIntro (new-game intro; reads the DllSequence counter, which keeps its units here,
    # so their halved reads are not needed): a 92-update wait (`mov r1,#92` before 0x268) x2.
    # IDIV (their `asr #4` -> #5 at file 0xB50) is NOT ported: the same BGM-position / rate
    # pattern as DllFieldDemo 0xA54 (imports 0x1B0 = 0x44F73C, 0x1B8 = 0x44F2AC); it compensates
    # their frame-rate request change, which we do not make (FieldDemo measured 2x with it).
    "IWAIT": (0x00001C8C, 0xE3A0105C, "bl", P10.GATE + """
    mov   r1, #92
    lsleq r1, r1, #1
    bx    lr
"""),
}
for _n in SEQ_HOOKS:
    CRO_OF[_n] = "DllSangoIntro.cro" if _n.startswith("I") else "DllSequence.cro"
EXTRA.update(SEQ_HOOKS)


def _fconst(reg, normal, boosted):
    """`vldr reg, =normal`, or `boosted` when boosted (a per-update float step)."""
    return P10.GATE + f"""
    vldrne {reg}, 1f
    vldreq {reg}, 2f
    bx    lr
1:  .float {normal}
2:  .float {boosted}
"""


def _imm2(op):
    """`op` (e.g. `mov r1, #10`), then its register doubled when boosted (flags clobbered)."""
    reg = op.split()[1].rstrip(",")
    return P10.GATE + f"""
    {op}
    lsleq {reg}, {reg}, #1
    bx    lr
"""


# Field event modules (they run while DllField is loaded, so the field enabler already forces
# 60 Hz there and they ran 2x). Sites from Schlemmes' patch (their changes are constants in place,
# always on); ours are gated. File offsets, CROs load anywhere (base 0, caves in their own gap).
EVENT_HOOKS = {
    # DllFieldEventEntranceIn (walking into a door): per-update move step 3.125 and angle step
    # pi/4 x0.5, end of the 32-update counter +0x64 doubled.
    "EIN1": (0x00000FE8, 0xED9F0A5A, "bl", _fconst("s0", 3.125, 1.5625)),
    "EIN2": (0x0000107C, 0xEDDF0A38, "bl", _fconst("s1", 0.78539818525314331, 0.39269909262657166)),
    "EIN3": (0x000010E8, 0xE3500020, "bl", _cmp2("r0", 0x20)),
    # DllFieldEventContactEncount: 31-update counter (+0x20, `ble`) -> 62.
    "ENC": (0x000004A8, 0xE350001E, "bl", _cmp2("r0", 30, 61)),
    # DllFieldDemo: NOT ported. Their 1.002 -> 0.501 at file 0xA54 (time = BGM position / (rate
    # * 1.002 / 30)) compensates their own change (they set the frame-rate request to 60; we
    # force 60 and leave the request at 30). With it the truck-exit demo ran 2x (exit.st,
    # t_event14.py); without it the demo matches the original (diff 0.0, offset 0..-2).
    # DllReport (save): fade +0.1 per update up to 0.5 -> +0.05.
    "RPT": (0x00002A54, 0xEDDF0A06, "bl", _fconst("s1", 0.1, 0.05)),
    # DllFieldEventFishing: waits in updates x2 (10 at +0xE4, 30 + 15*rnd at +0xD0, 2 at +0xD8,
    # 10 + 15*rnd clamped 10..60 at +0xD4).
    "FISH1": (0x000010B0, 0xE3A0100A, "bl", _imm2("mov r1, #10")),
    "FISH2": (0x0000142C, 0xE280201E, "bl", _imm2("add r2, r0, #30")),
    "FISH3": (0x00001480, 0xE3A00002, "bl", _imm2("mov r0, #2")),
    "FISH4": (0x00001608, 0xE350000A, "b", P10.GATE + """
    mrs   ip, CPSR
    cmp   r0, #10
    movlt r0, #10
    cmp   r0, #60
    movgt r0, #60
    msr   CPSR_f, ip
    lsleq r0, r0, #1
    b     0x00001624
"""),
    # DllFieldEventTakinobori (Waterfall): per-update speed dist/time stored at +0x58 x0.5.
    "TAKI": (0x00001814, 0xED841A16, "bl", P10.GATE + """
    vldreq s0, half
    vmuleq.f32 s2, s2, s0
    vstr  s2, [r4, #0x58]
    bx    lr
"""),
}
_EVENT_CRO = {"EIN": "DllFieldEventEntranceIn.cro", "ENC": "DllFieldEventContactEncount.cro",
              "RPT": "DllReport.cro", "FISH": "DllFieldEventFishing.cro",
              "TAKI": "DllFieldEventTakinobori.cro"}
for _n in EVENT_HOOKS:
    CRO_OF[_n] = next(c for k, c in _EVENT_CRO.items() if _n.startswith(k))
EXTRA.update(EVENT_HOOKS)

# --- Battle at a real 60 (2026-12-14): doubled SeqSys timelines and a half-step camera ---
# Before, battle sequences (SEQ), their start delay (VDLY) and the view tasks (TASK) ran on even
# VBlanks and the battle camera (CAM) stepped on even VBlanks only, so the intro fly-in and move
# animations changed on one parity (a 30 fps cadence in a 60 Hz image; cadence14.py).
# SQD: battle sequences get doubled timelines (Schlemmes' idea): when DllBattle loads a sequence
# (code.bin SeqSys Load 0x3C53FC, called through DllBattle's import thunk, so the caller saved at
# [sp+28] is in DllBattle) its length (+0x18) and every command's start/end frame are doubled in
# place; SeqSys Update then steps every VBlank (SEQ dropped). Command record: start, end (s32),
# u16, [u16 when the version +0x20 >= 2], u16 type, then a payload of table[type] bytes (table
# [sys+4]); start -1 ends the list. The buffer is freshly read per Load, so nothing is doubled
# twice. Handlers now get durations (end - start) in 60 Hz updates.
SQD_SRC = P10.GATE + """
    bne   9f
    ldr   ip, [sp, #28]
    sub   ip, ip, #0x6F0000
    sub   ip, ip, #0x3000
    cmp   ip, #0x110000
    bhs   9f
    ldr   r1, [r0, #0x18]
    lsl   r1, r1, #1
    str   r1, [r0, #0x18]
    ldr   r2, [r0, #0xc]
    add   r2, r2, #4
    ldr   r3, [r5, #4]
1:  ldr   r1, [r2]
    cmn   r1, #1
    beq   9f
    lsl   r1, r1, #1
    str   r1, [r2], #4
    ldr   r1, [r2]
    lsl   r1, r1, #1
    str   r1, [r2], #4
    ldr   r1, [r0, #0x20]
    cmp   r1, #2
    addge r2, r2, #2
    ldrh  r1, [r2, #2]
    add   r2, r2, #4
    cmp   r3, #0
    ldrne r1, [r3, r1, lsl #2]
    addne r2, r2, r1
    b     1b
9:  ldr   r1, [r0, #0xc]
    bx    lr
"""
# SQDSP: DSP = 1 while SeqSys dispatches a command to its handler (Update's `blx r3` 0x3C5344;
# SQDSP2: Seek's 0x3C51CC, same cave; the old value is restored, so a Seek from inside a handler
# keeps it). TransVec::Start (TVEC) does not double a duration while DSP is set: a handler's
# duration comes from the doubled timeline already (commands 43, 52, 53 of the test battle start
# TransVecs with end - start through 0x75004C / 0x754554 / 0x74FEF0).
SQDSP_SRC = f"""
    push  {{r4, lr}}
    ldr   ip, ={DSP:#x}
    ldrb  r4, [ip]
    mov   lr, #1
    strb  lr, [ip]
    blx   r3
    ldr   ip, ={DSP:#x}
    strb  r4, [ip]
    pop   {{r4, pc}}
"""
# Seq command 133 (0x784280) picks a frame and a length from its payload (original units): it
# seeks the sequence there (SeqSys Seek 0x3C5128, r1 = frame; -1 = to the end) and sets the
# length (+0x18). Both x2 when boosted (found by a watchpoint on +0x18: the attack sequence ended
# at half its doubled length). The other Seek callers in DllBattle pass -1.
# CAM: the battle camera's anim frame (+0x1B0 += step +0x1B8) now takes a x0.5 step when boosted
# (it stepped on even VBlanks only, i.e. 30 fps cadence). Its curves have hard cuts (keys on
# consecutive frames), which a half frame would show as a half-way shot: CUTB1/CUTB2 wrap the
# camera's two curve-sampler imports (vec3 0x4CC6FC, scalar 0x4CC598; the only callers in
# DllBattle are the camera update 0x729AC4..0x729CAC) with CUTF set, and CUT (entry of the core
# curve sampler 0x4C2D90, code.bin) makes sampling at a fractional frame cut-aware while CUTF is
# set (Schlemmes' idea, reimplemented): sample n-1, n, n+1, n+2; if |f(n+1) - f(n)| > 4 * the
# larger neighbouring step (+1e-4) it is a cut and frame n is returned, else the normal sample.
CAM_SRC = P10.GATE + """
    bne   1f
    vldr  s3, half
    vmul.f32 s2, s2, s3
1:  vadd.f32 s0, s0, s2
    bx    lr
"""


def _cutb(target):
    return f"""
    ldr   ip, ={CUTF:#x}
    str   lr, [ip, #4]
""" + P10.GATE.replace("ip", "lr") + f"""
    moveq lr, #1
    movne lr, #0
    strb  lr, [ip]
    bl    {target:#x}
    ldr   ip, ={CUTF:#x}
    mov   r1, #0
    strb  r1, [ip]
    ldr   pc, [ip, #4]
"""


# CUT also runs its test at integer frames (camera frames n, n + 0.5, n + 1: every other VBlank
# is integer) and, when some curve finds the segment n..n+1 irregular, stores n at CUTN and the
# VBlank counter at CUTV. Irregular = a cut (|f(n+1) - f(n)| > 4 * the larger neighbouring step
# + 1e-4) or a hold (4 * |f(n+1) - f(n)| + 1e-4 < the larger neighbouring step: a nearly static
# segment after or before a fast move, where the Hermite sample at n + 0.5 overshoots; seen in the
# Poke Ball throw close-up at camera frame 11.5, one VBlank of a different shot). At a fractional
# frame the curve itself samples frame n when irregular.
# CUTB0: the camera POSITION (+0x170, first sample of the update, 0x729AD4) goes through a third
# thunk, 0x6F3D58 -> 0x4CCBD0, which samples a whole transform (core sampler type 5, a 3x4 matrix,
# too big for CUT's scalar probe) and returns its translation. It is not cut-aware itself: at a
# fractional frame f with CUTN == int f set within the last 2 VBlanks (by the target / scalar
# curves of the same camera at the integer frame before) it samples int f; else f. Tail call.
CUTN = CUTF + 8
CUTV = CUTF + 12
CUTB0_SRC = P10.GATE + f"""
    bne   9f
    vcvt.s32.f32 s1, s0
    vcvt.f32.s32 s1, s1
    ldr   ip, ={CUTN:#x}
    vldr  s2, [ip]
    vcmp.f32 s1, s2
    vmrs  APSR_nzcv, fpscr
    bne   9f
    ldr   ip, [ip, #4]
    push  {{r0}}
    ldr   r0, ={VBLANK:#x}
    ldr   r0, [r0]
    sub   r0, r0, ip
    cmp   r0, #2
    pop   {{r0}}
    vmovls.f32 s0, s1
9:  b     0x004CCBD0
"""


CUT_SRC = f"""
    ldr   ip, ={CUTF:#x}
    ldrb  ip, [ip]
    cmp   ip, #0
    beq   9f
    vcvt.s32.f32 s1, s0
    vcvt.f32.s32 s1, s1
    push  {{r4, r5, r6, r7, r8, lr}}
    vpush {{d8-d11}}
    sub   sp, sp, #8
    mov   r4, r0
    mov   r5, r1
    mov   r6, r2
    mov   r7, r3
    vmov.f32 s16, s1
    vmov.f32 s17, s0
    vldr  s18, 1f
    vsub.f32 s0, s16, s18
    bl    5f
    vmov.f32 s19, s0
    vmov.f32 s0, s16
    bl    5f
    vmov.f32 s20, s0
    vadd.f32 s0, s16, s18
    bl    5f
    vmov.f32 s21, s0
    vadd.f32 s0, s16, s18
    vadd.f32 s0, s0, s18
    bl    5f
    vsub.f32 s1, s21, s20
    vabs.f32 s1, s1
    vsub.f32 s2, s20, s19
    vabs.f32 s2, s2
    vsub.f32 s3, s0, s21
    vabs.f32 s3, s3
    vcmp.f32 s2, s3
    vmrs  APSR_nzcv, fpscr
    vmovlt.f32 s2, s3
    vldr  s3, 2f
    vldr  s4, 3f
    vmul.f32 s5, s2, s3
    vadd.f32 s5, s5, s4
    vmul.f32 s6, s1, s3
    vadd.f32 s6, s6, s4
    mov   r8, #0
    vcmp.f32 s1, s5
    vmrs  APSR_nzcv, fpscr
    movgt r8, #1
    vcmp.f32 s6, s2
    vmrs  APSR_nzcv, fpscr
    movmi r8, #1
    cmp   r8, #0
    beq   6f
    vmov.f32 s17, s16
    ldr   ip, ={CUTN:#x}
    vstr  s16, [ip]
    ldr   r8, ={VBLANK:#x}
    ldr   r8, [r8]
    str   r8, [ip, #4]
6:  vmov.f32 s0, s17
    mov   r0, r4
    mov   r1, r5
    mov   r2, r6
    mov   r3, r7
    bl    9f
    add   sp, sp, #8
    vpop  {{d8-d11}}
    pop   {{r4, r5, r6, r7, r8, pc}}
5:  push  {{lr}}
    mov   r0, r4
    add   r1, sp, #4
    mov   r2, r6
    add   r3, sp, #8
    bl    9f
    vldr  s0, [sp, #4]
    pop   {{pc}}
9:  push  {{r4, r5, r6, r7, r8, lr}}
    b     {0x4C2D94:#x}
1:  .float 1.0
2:  .float 4.0
3:  .float 0.0001
"""


def _dsp2(dst, src):
    """`mov dst, src`, doubled when boosted unless a seq command is being dispatched (DSP)."""
    return f"""
    mov   {dst}, {src}
    ldr   ip, ={DSP:#x}
    ldrb  ip, [ip]
    cmp   ip, #0
    bxne  lr
""" + P10.GATE + f"""
    lsleq {dst}, {dst}, #1
    bx    lr
"""


def _cmpz_half(reg):
    """`cmp reg, #0` with reg halved first when boosted (a seq-command duration in real-time units:
    back to the original from the doubled timeline; flags as the original cmp)."""
    return P10.GATE + f"""
    asreq {reg}, {reg}, #1
    cmp   {reg}, #0
    bx    lr
"""


BATTLE_HOOKS = {
    "SQD": (0x003C54B4, 0xE590100C, "bl", SQD_SRC),
    "SQDSP": (0x003C5344, 0xE12FFF33, "bl", SQDSP_SRC),
    "SQDSP2": (0x003C51CC, 0xE12FFF33, "bl", SQDSP_SRC),
    "C133A": (0x007842E0, 0xE3A02001, "bl", P10.GATE + """
    lsleq r1, r1, #1
    mov   r2, #1
    bx    lr
"""),
    "C133B": (0x007842F4, 0xE5860018, "bl", P10.GATE + """
    lsleq r0, r0, #1
    str   r0, [r6, #24]
    bx    lr
"""),
    "CUT": (0x004C2D90, 0xE92D41F0, "b", CUT_SRC),
    # import thunks `ldr pc,[pc,#-4]` + word: "word" hooks (like MOTB), so the bench tells them
    # by the linked word; DllField at the same base has the same thunk instruction there
    "CUTB1": (0x006F3D64, 0x004CC6FC, "word", _cutb(0x4CC6FC)),
    "CUTB2": (0x006F3D6C, 0x004CC598, "word", _cutb(0x4CC598)),
    # CUTB0: the camera POSITION (+0x170) goes through a third thunk, 0x6F3D58 -> 0x4CCBD0 (see
    # CUTB0_SRC). Without it the position blended across a cut while the target (CUTB1) snapped:
    # Poke Ball throw, close-up (camera frame 12) -> throw shot (13), one VBlank of sky at 12.5.
    "CUTB0": (0x006F3D5C, 0x004CCBD0, "word", CUTB0_SRC),
    # Seq commands 112 (0x773520) and 113 (0x7746C8): the duration goes to gfl::ui imports
    # (0x371518 / 0x3719F0 / 0x371B54), which keep their own time: halved back (Schlemmes).
    # TASK is dropped: every battle view task runs every VBlank. Most tasks drive a TransVec
    # (done byte +0x30) whose duration is already doubled (TVEC, or the doubled timeline); gated,
    # they took 2x (tasklog14: 0x771EBC 26 -> 48, 0x771E2C 30 -> 62, 0x773254 8 -> 18 VBlanks).
    # The delay tasks count down their own +8 once per call: DLY1/DLY2 double the count when
    # they are created (0x74DD04 -> task 0x771834, 0x74DD6C -> task 0x76FCAC, Schlemmes' sites),
    # unless a seq command creates them (DSP: already on the doubled timeline).
    "DLY1": (0x0074DD0C, 0xE1A06001, "bl", _dsp2("r6", "r1")),
    "DLY2": (0x0074DD74, 0xE1A06001, "bl", _dsp2("r6", "r1")),
    "SND1": (0x00773560, 0xE3550000, "bl", _cmpz_half("r5")),
    "SND2": (0x00774708, 0xE3540000, "bl", _cmpz_half("r4")),
    # Seq commands 104 (0x7735FC) and 105 (0x779D54): default duration 40 when end == start and a
    # constant 5, both in updates: x2 when boosted (Schlemmes' values).
    "C104A": (0x00773644, 0x03A07028, "bl", _imm2("mov r7, #40")),
    "C104B": (0x00773650, 0xE3A0B005, "bl", _imm2("mov fp, #5")),
    "C105A": (0x00779D78, 0x03A06028, "bl", _imm2("mov r6, #40")),
    "C105B": (0x00779D84, 0xE3A0B005, "bl", _imm2("mov fp, #5")),
}
for _n in ("DLY1", "DLY2", "C133A", "C133B", "CUTB0", "CUTB1", "CUTB2", "SND1", "SND2", "C104A", "C104B", "C105A", "C105B"):
    CRO_OF[_n] = "DllBattle.cro"
EXTRA.update(BATTLE_HOOKS)


# --- Particles at a real 60 (2026-12-14) ---
# nw::gfx particle scene update 0x305824: for each particle model (list +0xDC, frame controller
# at +0x24C) and emitter (list +0xCC, controller at +0x15C) frame = wrap(frame + step) (vadd
# 0x30585C / 0x3058A8, old frame kept at ctrl+0xC), then every particle set is simulated
# (0x2E81AC) with dt = frame - old frame of its model. So the step drives the whole effect
# (emission, motion, life). It is 1 per update: at 60 Hz every particle effect ran 2x (the wild
# encounter's leaf swirl: patch VBlank k = original 2k exactly; also move effects). PSTEP: step
# x0.5 when boosted (bl: the function saved lr; s3 is scratch here).
PSTEP_SRC = P10.GATE + """
    bne   1f
    vldr  s3, half
    vmul.f32 s1, s1, s3
1:  vadd.f32 s2, s0, s1
    bx    lr
"""
EXTRA.update({
    "PSTEP": (0x0030585C, 0xEE301A20, "bl", PSTEP_SRC),
    "PSTEP2": (0x003058A8, 0xEE301A20, "bl", PSTEP_SRC),
})

# THROW2 replaces a `moveq`: conditional bl
COND = {"THROW2": 0x0, "C104A": 0x0, "C105A": 0x0}

# v1.4 source overrides of ported hooks
OVERRIDE = {
    # TASK: the Poke Ball tasks run every VBlank (their counters are doubled above): throw,
    # appearance, and 0x771C1C (Pokemon scale-up: updates two interpolators that APP4 starts
    # with a doubled duration; gated, it took 2x). Bench (tasklog14.py, battle14.st) spans in
    # VBlanks orig / patch: throw 224/217, appearance 100/99, scale-up 58/59, delay 58/59.
    "TASK": "".join(f"""
    ldr   ip, ={t:#x}
    cmp   r2, ip
    bxeq  r2
""" for t in [int(x, 16) for x in os.environ.get("TASKX", "").split(",") if x]
         or (TASK_THROW, TASK_APPEAR, TASK_GROW)) + P10.GATE + P10.ODD + """
    bxeq  r2
    bx    lr
""",
    "CAM": CAM_SRC,
    # TransVec::Start dur x2 when boosted, except bit 31 (APPEAR's old mark) and while a seq
    # command is dispatched (DSP: the duration is already on the doubled timeline).
    "TVEC1": f"""
    movs  r7, r3
    bicmi r7, r7, #0x80000000
    bxmi  lr
    ldr   ip, ={DSP:#x}
    ldrb  ip, [ip]
    cmp   ip, #0
    bxne  lr
""" + P10.GATE + """
    lsleq r7, r7, #1
    bx    lr
""",
}
DROP = {"APPEAR", "SEQ", "TASK"}
# hooks that branch to another hook's cave (identical source)
SHARE = {"TVEC2": "TVEC1", "TVEC3": "TVEC1", "SQDSP2": "SQDSP", "PSTEP2": "PSTEP"}

HOOKS = {}
for _n, (_a, _o, _how, _src) in P10.HOOKS.items():
    if _n in DROP:
        continue
    _a14, _o14 = SITES[_n]
    if _how == "word":
        _o14 = CONST[_o]
    HOOKS[_n] = (_a14, _o if _o14 is None else _o14, _how, _port_src(OVERRIDE.get(_n) or _src))
for _n, (_a, _o, _how, _src) in EXTRA.items():  # written with patch60's v1.0 GATE/ODD: port too
    HOOKS[_n] = (_a, _o, _how, _port_src(_src))


_NOGAP = set(os.environ.get("NOGAP", "").split(","))  # bench: keep these CROs' caves in code.bin


def cro_of(name):
    return CRO_OF.get(name)


# DllBattle/DllField hooks whose caves do not fit their CRO's gap go to the page padding after
# code.bin's rodata (0x5EBC24..0x5EC000; bench tools use 0x5EBF80.. for their logging caves).
# Only patched-CRO hooks branch there, and patched CROs exist only with Azahar's romfs_ext BPS,
# where that page is executable (Schlemmes' patch runs code there too); on hardware the CROs are
# unpatched, so it is never reached. code.bin hooks keep their caves in the text padding.
RO_CAVES = (0x005EBC24, 0x005EBF80)


def assemble(addr, src):
    """patch60.assemble, but the `half` constant is only appended when a cave uses it."""
    import subprocess
    import tempfile
    BIN = P10.BIN
    with tempfile.TemporaryDirectory() as d:
        s, o, elf, b = (os.path.join(d, n) for n in ("p.s", "p.o", "p.elf", "p.bin"))
        tail = "\n    .balign 4\nhalf: .float 0.5\n" if re.search(r"\bhalf\b", src) else ""
        open(s, "w").write(".syntax unified\n.arm\n.global _start\n_start:\n" + src + tail +
                           "\n    .pool\n")
        for cmd in ([BIN + "as", "-mcpu=mpcore", "-mfpu=vfpv2", "-mfloat-abi=hard", "-o", o, s],
                    [BIN + "ld", "-Ttext=0x%08X" % addr, "-e", "_start", "-o", elf, o],
                    [BIN + "objcopy", "-O", "binary", "-j", ".text", elf, b]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stderr.strip())
        data = open(b, "rb").read()
    return {addr + i: int.from_bytes(data[i:i + 4], "little") for i in range(0, len(data), 4)}


def layout(names=None):
    """-> (cave words, {name: (hook addr, orig, new word)}). Caves 4-byte aligned: code.bin hooks
    in v1.4's text padding, CRO hooks in the padding after their own CRO's text (GAP), or (only for
    the 0x6F3000 CROs) in RO_CAVES when that is full, then code.bin. SHARE hooks reuse a cave."""
    caves, hooks, placed = {}, {}, {}
    at = {None: CAVES, "ro": RO_CAVES[0]}
    end = {None: CAVES_END, "ro": RO_CAVES[1]}
    shift = {c: (BASE[c] if c in ANYWHERE else 0) for c in GAP}
    shift[None] = shift["ro"] = 0
    for c, (lo, hi) in GAP.items():
        at[c], end[c] = lo - shift[c], hi - shift[c]   # assembly addresses (file offsets)
    for name, (addr, orig, how, src) in HOOKS.items():
        if names is not None and name not in names:
            continue
        region = cro_of(name)
        region = None if region in _NOGAP else region
        if SHARE.get(name) in placed:
            cave, region = placed[SHARE[name]]
        else:
            words = assemble(at[region], src)
            for spill in ("ro", None):
                if not region or max(words) + 4 <= end[region]:
                    break
                # gap full: DllField/DllBattle load at 0x6F3000, so absolute places work too
                assert region not in ANYWHERE, f"cave gap of {region} full"
                region = spill
                words = assemble(at[region], src)
            cave = at[region]
            caves.update({a + shift[region]: w for a, w in words.items()})
            at[region] = max(words) + 4
            assert at[region] <= end[region], f"caves overflow {region or 'code.bin'} ({at[region]:#x})"
            placed[name] = (cave, region)
        op = 0xEB000000 if how == "bl" else 0xEA000000
        if name in COND:
            op = (op & 0x0FFFFFFF) | (COND[name] << 28)
        new = {"bl": branch(op, addr, cave), "b": branch(op, addr, cave), "word": cave}[how]
        hooks[name] = (addr + shift.get(cro_of(name), 0), orig, new)
    return caves, hooks


def room():
    caves, _ = layout()
    used = {}
    for a in caves:
        r = next((c for c, (lo, hi) in GAP.items() if lo <= a < hi), None)
        if r is None and RO_CAVES[0] <= a < RO_CAVES[1]:
            r = "ro"
        used[r] = max(used.get(r, 0), a + 4)
    out = {"code.bin": (used.get(None, CAVES) - CAVES, CAVES_END - CAVES),
           "rodata pad": (used.get("ro", RO_CAVES[0]) - RO_CAVES[0], RO_CAVES[1] - RO_CAVES[0])}
    for c, (lo, hi) in GAP.items():
        out[c] = (used.get(c, lo) - lo, hi - lo)
    return out


def patches(names=None):
    caves, hooks = layout(names)
    p = dict(caves)
    p.update({a: new for a, _, new in hooks.values()})
    return p


if __name__ == "__main__":
    caves, hooks = layout()
    print(f"caves {min(caves):08X}..{max(caves) + 4:08X} ({max(caves) + 4 - min(caves):#x} bytes, "
          f"room {CAVES_END - CAVES:#x})")
    for name, (a, o, new) in hooks.items():
        v10 = P10.HOOKS[name][0] if name in P10.HOOKS else 0
        print(f"{name:7s} {v10:08X} -> {a:08X} orig {o:08X} new {new:08X}")
    for r, (u, t) in room().items():
        print(f"room {r}: {u:#x} of {t:#x} bytes used")
