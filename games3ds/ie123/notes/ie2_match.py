"""IE2 matches at real 60 Hz logic: port of patch60's IE1 LIVE60 / DUEL / THINK / banner work to ina_main2.cro.

Same design as IE1 (see patch60.py and GAME.md "sixth/seventh session"): the IE2 match logic 0xAA6200 runs
every VBlank in live play (state 4) and in duels (state 11); FLAG (code.bin gate) is set by those branches,
LPAR flips on each 60 Hz update, DEC is 1 on exactly one update per 2 VBlanks, and per-update timers, rolls
and steps use DEC or are halved. FLAG/LPAR/DEC live in code.bin bss and are shared with IE1 (one game runs at
a time); IE2 keeps its own SCALE copy (SCALE2).

Caves go into blocks freed inside ina_main2 by compact.py (CRO 2 instance), hooked only from ina_main2
(it is mapped only while IE2 runs, at 0x9EC000, overlapping IE1's range: never apply both to one state).

    from ie2_match import apply; apply(emu)    # bench, IE2 state, right after load_state (field words too)
    ie2_match.py                                # list words
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch60 as P  # noqa: E402
from hook import assemble, branch  # noqa: E402

M2 = (0x009EC000, 0x00C8B000)
MGR = 0x0857FAF8                # IE2 match manager
FLAG, LPAR, DEC = P.FLAG, P.LPAR, P.DEC
SCALE2 = P.FLAG + 0x18          # IE2: original move step (mgr+0x11904) and ball dt (mgr+0x11908), 0 until seen
PANEL = P.FLAG + 0x50           # IE2: 1 during the duel panel's text calls (NAMEK, CONDK); +4 = CONDK's saved lr
ON = os.environ.get("IE_IE2MATCH", "1") == "1"

# name: (hook address, original word, how, cave source)
HOOKS = {
    # live play: end of the live branch of 0xAA6200 (nop at 0xAA6750, then nop, `b 0xAA6784` = `mov r0, r4`).
    # duel: state 11 -> 0xAA6358 `mov r0, r4` (then `bl 0xB21A94`, the whole duel). Both: FLAG = 2, LPAR flips.
    "LIVE": (0xAA6750, 0xE320F000, "bl", f"""
        ldr ip, =0x{FLAG:X}
        ldr r0, [ip, #4]
        eor r0, r0, #1
        str r0, [ip, #4]
        mov r0, #2
        str r0, [ip]
        mov r0, r4
        bx lr
        .ltorg"""),
    # 0xAA6200, first call of every match update (`bl 0xB20774`, r0 = proc): DEC for this update, and the
    # move step / ball dt for it (halved on 60 Hz updates, originals kept in SCALE2), like IE1's DEC.
    "DEC": (0xAA621C, 0xEB01E954, "bl", f"""
        push {{r0, r1, r2, r3}}
        ldr ip, =0x{FLAG:X}
        ldr r0, [ip]
        cmp r0, #0
        ldrne r1, [ip, #4]
        moveq r1, #1
        str r1, [ip, #8]
        ldr r3, =0x{MGR + 0x11904:X}
        add ip, ip, #0x18
        ldr r1, [ip]
        cmp r1, #0
        ldreq r1, [r3]
        streq r1, [ip]
        cmp r0, #0
        asrne r1, r1, #1
        str r1, [r3]
        ldr r1, [ip, #4]
        cmp r1, #0
        ldreq r1, [r3, #4]
        streq r1, [ip, #4]
        cmp r0, #0
        asrne r1, r1, #1
        str r1, [r3, #4]
        ldr r3, =0x{MGR:X}
        ldr r3, [r3, #0xB7C]
        cmp r3, #0
        strne r1, [r3, #8]
        pop {{r0, r1, r2, r3}}
        b 0xB20774
        .ltorg"""),
    # 0xAA6200 live play: clock tick 0xB05D78(mgr, 0) on DEC updates only
    "TICK": (0xAA627C, 0xEB017EBD, "bl", f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bxeq lr
        b 0xB05D78
        .ltorg"""),
    # match process 0xB25F64, live play: tail call 0xB05F10(mgr, 1) = per-player countdowns (IE1 0xA9B890)
    "TAIL": (0xB25FFC, 0xEAFF7FC3, "b", f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bne 0xB05F10
        bx lr
        .ltorg"""),
}
ENTRIES = {
    "DUEL": (0xAA6358, 0xE1A00004, "bl", "LIVE", 0),
}
# per-update calls run on DEC updates only (return 0 otherwise): name: (call site, original word, function)
DEC_CALLS = {
    # match process: 2D banner/text layer manager 0xAE4ED0(0x8571DF0, 0) (IE1 R_B4DD38)
    "R_BANNER": (0xB25FA4, 0xEBFEFBC9, 0xAE4ED0),
}
# per-update timers: name: (address, original word, condition, instruction using ip = DEC)
DEC_SITES = {
    "T_P100": (0x9F71CC, 0xC2430001, "gt", "sub r0, r3, ip"),   # [[player+0xEC]+0x20] timer (IE1 player+0x100), in 0x9F6F10
    "T_P108": (0x9F8B84, 0xE2411001, "", "sub r1, r1, ip"),     # [[player+0xEC]+0x28] give-up countdown, steering 0x9F85E0
    "T_STAM": (0xB02510, 0xE2800001, "", "add r0, r0, ip"),     # stamina recovery counter, 0xB024D0
    "T_P115": (0xA0782C, 0xE2811001, "", "add r1, r1, ip"),     # state-9 phase [[player+0xEC]+0x2D], 0xA076F8
    "T_M572": (0xAC795C, 0xE2411001, "", "sub r1, r1, ip"),     # manager update 0xAC77F8: mgr+0x1187C timeout
    "T_DRIB": (0x9FAB18, 0xE2800001, "", "add r0, r0, ip"),     # dribble phase
    # 0xB217DC, called for the states that share the live branch (0x23/0x29/0x2B/0x3C run at 60 too): their
    # end countdown [proc+0x10] (goal celebration 0x2B, player report 2026-12-13: "celebration too fast")
    "T_PR10A": (0xB21818, 0xE2400001, "", "sub r0, r0, ip"),    # state 0x23
    "T_PR10B": (0xB219F0, 0xE2400001, "", "sub r0, r0, ip"),    # states 0x29/0x2B (celebration)
}
# manager update 0xAC77F8, AI think section 0xAC7C8C-0xAC7D30 (IE1 THINK): only on DEC updates; mgr+0xB94 then
# counts DEC updates (threshold 10 at 0xAC7D08 unchanged)
HOOKS["THINK"] = (0xAC7C8C, 0xE2847C0B, "bl", f"""
        add r7, r4, #0xB00
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        bxne lr
        b 0xAC7D30
        .ltorg""")
# static words (IE1 LIVE_STEP2)
WORDS = {
    0xA09190: (0x266, 0x133),            # literal: accel per update 0.15 -> 0.075
    0x9F90A8: (0x266, 0x133),            # literal: steering accel floor, same
    0xA0F6D8: (0xE3A0107B, 0xE3A0103D),  # braking M*0x7B -> M*0x3D per update
    0x9F8E00: (0xE0818081, 0xE04881C8),  # sharp turn: speed*0.75 -> speed*0.875 per update
    0x9F8E0C: (0xC2811B01, 0xC2811C02),  # sharp turn heading +0x71C -> +0x390 per update
    0x9F8E10: (0xC2811FC7, 0xC2811E19),
    0x9F8E14: (0xD2811B3E, 0xD2811B3F),  # and -0x71C -> -0x390
    0x9F8E18: (0xD28110E4, 0xD2811070),
    0xBF49D0: (0xE2400B02, 0xE2400B01),  # rolling ball: speed -= 0x800 -> 0x400 per update
    0xBF4A94: (0xE08002C2, 0xE0800342),  # ball spin += speed>>5 -> >>6
    0xA07190: (0xE351001E, 0xE351003D),  # AI cycle of 31 updates -> 62
}
if P.MENU60:
    WORDS.update({    # auto-repeat in the main loop 0xBF3034 made real-time (see patch60 MENU60 WORDS)
        0xBF3028: (0xE3A0900E, 0xE5156008),  # mov sb, #0xe   -> ldr r6, [r5, #-8] (delta 0x8566468)
        0xBF302C: (0xE0607800, 0xE6E26016),  # rsb r7, r0, r0, lsl #16 -> usat r6, #2, r6 (cap 3)
        0xBF3030: (0xE1A06000, 0xE286901A),  # mov r6, r0 (1) -> add sb, r6, #26
        0xBF3084: (0xE0070080, 0xE1A00080),  # and r0, r7, r0, lsl #1 -> lsl r0, r0, #1
        0xBF304C: (0xE35B0010, 0xE35B0021),  # cmp fp, #0x10  -> #0x21
        0xBF305C: (0x928BB001, 0x908BB006),  # addls fp, fp, #1 -> addls fp, fp, r6
    })
# iz2_ main screens with the gate open (see patch60 ADV_VT1): field map + menu screens. Not listed: Wc*, Tournament,
# MovieView, story 3D scenes, mini-games.
ADV_VT2 = [
    0xC17188,                                   # CMainAdventureScreenMap
    0xC15C9C, 0xC15DA8, 0xC16230, 0xC162A8,     # MenuScreen Item, Shop, Equip, Minna
    0xC1675C, 0xC167D4, 0xC1684C, 0xC168C4,     # Binder, Emblem, Option, Tokkun
    0xC16D78, 0xC17200, 0xC17754, 0xC177E0,     # Uniform, Waza_den, EnterName, Formation
    0xC17858, 0xC18250, 0xC182C8, 0xC18340,     # GlobalMap, CharaSelect, EmblemCheck, HenseiStory
    0xC183B8, 0xC18430, 0xC18CA4, 0xC18D94,     # ReplaceUnit, SelectField, HenseiTsushin, SpecialCommand
    0xC19464,                                   # TokkunCharaSelect
    0xC15D14, 0xC16AF0, 0xC17018, 0xC18A1C, 0xC18F20, 0xC18FC8, 0xC1905C,   # Save (+ vtables sharing its GetName)
]
# IE2 adventure phase (field, pause menu and the menu screens behind it) at 60 (session 10, port of patch60
# HOOKS["ADV"]): adventure screen-manager dispatcher 0xB3624C (same bytes as IE1's 0xB926BC; the other copy,
# 0xA2F0B0, is the base class used by the other phase managers), called from the main loop at 0xBF3314.
if P.MENU60:
    HOOKS["ADV"] = (0xB3624C, 0xE3510000, "b", f"""
        ldr r2, [r0, #0x2C]             @ main screen
        cmp r2, #0
        beq done
        ldr r2, [r2]
        adr ip, table
    next:
        ldr r3, [ip], #4
        cmp r3, #0
        beq done
        cmp r3, r2
        bne next
        ldr ip, =0x{FLAG:X}
        mov r2, #2
        str r2, [ip]
    done:
        cmp r1, #0
        b 0xB36250
    table:
        .word {", ".join(f"0x{v:X}" for v in ADV_VT2)}, 0
        .ltorg""")

# IE2 title screen (session 11, see patch60 HOOKS["TITLE"]): generic dispatcher 0xA2F0B0 (r1 = 0 main screen, then
# 1 sub screen, once each per update), main screen iz2_CMainTitleScreenInit (vtable 0xC164AC), same object layout as
# IE1 (state byte +0xC, idle countdown +0x28 in state 4, fade-out state 5 left at 30). Unlike IE1, the IE2 title's
# logo/sparkle sequence is timed by the SUB screen (0x15653190 in ie2_title.st: frame counter +0x1C with keyframe
# events, sub-state +0x20, more per-update timers): it runs on one update per 2 VBlanks (HPAR, flipped by the
# main-screen call at 60, 1 at 30) and the dispatcher returns 0 on the others, as it does after an update.
FADE60 = os.environ.get("IE_FADE60", "1") == "1"   # screen fader real-time at 60 (session 12)
VM30 = os.environ.get("IE_VM30", "1") == "1"       # event script VM at 30 Hz with a doubled delta (session 12)
CAM3D = os.environ.get("IE_CAM3D", "1") == "1"     # EVENT3D gate keyed on the camera anim (session 12)
VT_TITLE2 = 0xC164AC
VT_LOGO2 = 0xC161B8             # iz2_CMainLogoScreenDCBmp: its manager keeps updating under the title, skipped likewise
if P.TEXTW:   # proportional Latin text (see patch60 TEXTW): same function, `movgt sl, sb` at 0xA1FA30
    HOOKS["TEXTW"] = (0xA1FA30, 0xC1A0A009, "b", P.textw_src(0xA1FA30, 0xA1FB1C))
    HOOKS["NAMEK"] = (0xB6781C, 0xE12FFF3C, "bl", P.namek_src(0xC01EB0, PANEL))   # duel team names, IE2 sites
    ENTRIES["NAMEK2"] = (0xB678C8, 0xE12FFF3C, "bl", "NAMEK", 0)
    # Translation v3.2 (2026-12-15): its text mode ([base+0xEEF78] = 1, set by its own caller patches) skips the
    # fixed pitch (sb = 0), takes the raw glyph width as the advance and draws each glyph at the absolute x/y
    # (`moveq r3, r6` / `streq r8, [sp, #4]` at 0xA1FC80), unscaled. But this function gives every glyph its own
    # sprite slot ([sp+0x38], a grid of W/8 columns) and the duel panel draws each slot at its grid origin, 8 units
    # = 10 px apart: the original subtracts the slot origin (x - 8 * column, scaled 1.25). So in the panel every
    # letter got +10 px ("M e t e   e l"), and a name longer than one slot row (14 glyphs) went on in the next slot
    # row, one line down ("Los Plant / cha"). PANEL (set by NAMEK and CONDK around the panel's three text calls,
    # 0xB67768 condition, 0xB6781C/0xB678C8 names) makes
    # CELL subtract the slot origin in px (x - 10 * column, y - 10 * row; the condition, PANEL = 2, 6 px in from the
    # box border) and GAP narrow the small font (names) by 1 px (its widths carry 2 px of bearing: 3 px gaps against
    # the condition's 1-2). Other mode-1 text untouched.
    HOOKS["CONDK"] = (0xB67768, 0xEBFE945E, "bl", f"""
        ldr r1, =0x{PANEL:X}
        str lr, [r1, #4]                @ not on the stack: the callee reads its stack arguments
        mov lr, #2                      @ 2 = condition (CELL: left margin)
        str lr, [r1]
        mov r1, #0x384                  @ the site's r1
        bl 0xB0C8E8                     @ text box routine -> layout call at 0xB0C9B0
        ldr r1, =0x{PANEL:X}
        mov r2, #0
        str r2, [r1]
        ldr pc, [r1, #4]
        .ltorg""")   # duel panel condition text ("Condicion para ganar"), same panel function as NAMEK
    HOOKS["CELL"] = (0xA1FC7C, 0xE3510001, "b", f"""
        cmp r1, #1                      @ v3.2 text mode
        bne 0xA1FC8C
        ldr r1, =0x{PANEL:X}
        ldr r1, [r1]
        cmp r1, #0
        moveq r3, r6                    @ not the panel: as v3.2
        streq r8, [sp, #4]
        beq 0xA1FCB4
        sub r1, r6, ip                  @ 8 * slot column (ip = x - 8 * column)
        sub r3, ip, r1, asr #2          @ x - 10 * column
        ldr r2, [sp, #0x38]             @ slot index
        sub r2, r2, r1, lsr #3          @ row * columns
        ldr r1, [sp, #0x44]             @ columns
        mov ip, r8
        cmp r1, #0
        ble 2f
    1:  cmp r2, r1
        subge r2, r2, r1
        subge ip, ip, #10               @ y - 10 * row
        bge 1b
    2:  str ip, [sp, #4]
        ldr r1, =0x{PANEL:X}
        ldr r1, [r1]
        cmp r1, #2
        addeq r3, r3, #6                @ condition: 6 px margin (v3.2's leading narrow glyph sat on the border)
        b 0xA1FCB4
        .ltorg""")
    HOOKS["GAP"] = (0xA1FA48, 0xE35A0001, "b", f"""
        cmp sl, #1                      @ v3.2 text mode: advance = glyph width
        bne 0xA1FA54
        mov sl, r0
        ldr r1, =0x{PANEL:X}
        ldr r1, [r1]
        cmp r1, #0
        ldrne r1, [r5, #0x24]           @ font
        cmpne r1, #0
        subne sl, sl, #1                @ panel, small font: 1 px narrower
        b 0xBFD6B8                      @ v3.2's own next step
        .ltorg""")
    # Status screen with v3.2 (2026-12-16, player report "Mar k", "K evin", "Ja ck"; GAME.md "Player report
    # 2026-12-15 22:00"). FLOOR: the slot-relative draw position (x - 8 * column, y - 8 * row, times 1.25) is
    # converted toward zero. v3.2 text runs past its slots (negative values), so it rounds up there and down
    # elsewhere: letters 1 px uneven, and the glyphs past the 14th of a row (slot row 1, y - 8 < 0) land 1 px lower
    # ("Arietes Maníacos"). Round toward minus infinity instead (FPSCR RMode for one vcvtr, restored); equal for
    # values >= 0, so the original layout is unchanged.
    HOOKS["FLOOR"] = (0xA1FC50, 0xEEBD0AC0, "bl", P.FLOOR_SRC)
    ENTRIES["FLOOR2"] = (0xA1FC68, 0xEEBD0AC0, "bl", "FLOOR", 0)
    # LIGW (tried, off): v3.2 sends codes >= 0x88 (its letters and two-letter pieces in kanji code points) to a fixed cell
    # (small font: 8 units = 10 px) unless its -1 mode recentres them. On the status screen's names (small font,
    # other markers) a one-letter glyph after a piece sat 2-4 px too far. Outside mode 1 and the -1 marker,
    # small-font codes >= 0x88 take the width path like Latin letters (needs v3.2's FONT8 widths fixed: charW =
    # glyphW, done in fixfonts.py, ../ie123-traduccion-fixes/).
    # Not hooked: with it (and v3.2's FONT8 widths/bearings made Latin-like) "Kevin" and "Tod" were right but "Jack"
    # became "Ja dk" (bench 2026-12-16). Kept for the next try:
    # HOOKS["LIGW"] = (0xA1FB14, 0xE51F3250, "b", P.ligw_src(0xA1FA44, 0xBFD658))
if P.TITLE60:
    HOOKS["TITLE"] = (0xA2F0B0, 0xE3510000, "b", f"""
        ldr r2, [r0, #0x2C]
        cmp r2, #0
        beq done
        ldr r3, [r2]
        ldr ip, =0x{VT_LOGO2:X}
        cmp r3, ip
        beq logo
        ldr ip, =0x{VT_TITLE2:X}
        cmp r3, ip
        bne done
        ldrb r3, [r2, #0xC]             @ title state
        cmp r3, #5                      @ fade-out to the next screen: stays at 30
        beq done
        ldr ip, =0x{FLAG:X}
        cmp r1, #0
        bne sub
        ldr r1, [ip]
        cmp r1, #1                      @ the last frame went through the gate at 60
        ldr r1, [ip, #0x20]
        eoreq r1, r1, #1
        movne r1, #1
        str r1, [ip, #0x20]             @ HPAR: 1 = the sub screen runs on this update
        cmp r3, #4                      @ idle countdown to the demo, -1 per update: undone on the other updates
        bne open
        cmp r1, #0
        ldreq r3, [r2, #0x28]
        addeq r3, r3, #1
        streq r3, [r2, #0x28]
    open:
        mov r3, #2
        str r3, [ip]
        mov r1, #0                      @ main-screen call
    done:
        cmp r1, #0                      @ moved instruction
        b 0xA2F0B4
    logo:                               @ the logo manager (top-screen bitmap sequence) under the title
        ldr ip, =0x{FLAG:X}
        ldr r3, [ip]
        cmp r3, #0                      @ gate closed (boot logos, anything at 30): as the original
        beq done
    sub:
        ldr r3, [ip, #0x20]
        cmp r3, #0
        bne done
        mov r0, #0                      @ skipped on this update (the dispatcher returns 0 after an update too)
        bx lr
        .ltorg""")
    # Screen fader step 0xAEA7E0 (per-screen fade at 0x085A27E8 + 8 * screen, one step per update), called from the
    # base phase manager's method 0xA2F060 (main loop 0xBF3694, after the dispatcher): the title's sub screen waits
    # on it, so it is skipped on the same updates as the sub screen while the title or logo screen has the gate open.
    # FADE60 (session 12, `IE_FADE60=0` = off): everywhere else the fader runs once per 2 VBlanks whenever the engine
    # delta is 1 (any scene at 60 Hz updates): skipped on odd VBlank counts (0x2B3AFC). Field events wait on these
    # fades (bus exit, fade-ins after a load): at 60 they were 2x and the scripts ran ahead of the original.
    HOOKS["TFADE"] = (0xA2F070, 0xEB02EDDA, "bl", f"""
        ldr r1, [r4, #0x2C]
        cmp r1, #0
        beq gen
        ldr r1, [r1]
        ldr ip, =0x{VT_TITLE2:X}
        cmp r1, ip
        ldrne ip, =0x{VT_LOGO2:X}
        cmpne r1, ip
        bne gen
        ldr ip, =0x{FLAG:X}             @ title / logo: skipped with the sub screen (HPAR 0)
        ldr r1, [ip]
        cmp r1, #2
        bne go
        ldr r1, [ip, #0x20]
        cmp r1, #0
        bxeq lr
        b go
    gen:
        {"" if FADE60 else "b go"}
        ldr ip, =0x08566468             @ IE2 engine delta
        ldr r1, [ip]
        cmp r1, #1
        bne go
        ldr ip, =0x002B3AFC             @ VBlank count
        ldr r1, [ip]
        tst r1, #1
        bxne lr
    go:
        b 0xAEA7E0
        .ltorg""")

if FADE60:
    # The adventure phase manager (field, menus, story scenes) has its own copy of that method, 0xB36028: same rule.
    HOOKS["AFADE"] = (0xB36038, 0xEBFED1E8, "bl", f"""
        ldr ip, =0x002B3AFC             @ stamp ADVVB (VM30 runs at 30 only in the adventure phase)
        ldr r1, [ip]
        ldr ip, =0x{FLAG + 0x30:X}
        str r1, [ip]
        ldr ip, =0x08566468             @ IE2 engine delta
        ldr r1, [ip]
        cmp r1, #1
        bne go
        ldr ip, =0x002B3AFC             @ VBlank count
        ldr r1, [ip]
        tst r1, #1
        bxne lr
    go:
        b 0xAEA7E0
        .ltorg""")

# VM30 (session 12, `IE_VM30=0` = off): the field/story event script VM. Its per-update function copies the engine
# delta to [ctx+0x178] (0xA4FF18-0xA4FF24; every wait command subtracts it) and walks the command list
# (0xAE28E8). Waits were real time, but every command that yields costs one update, so at 60 a scene's script ran
# ahead (car park ie2_s03c: first box 22 VBlanks early, its text 27). Hook on `ldr r0, =0x08566468`: while the
# delta is 1, an update less than 2 VBlanks after the last one that ran the VM skips it (lr -> the function's exit
# 0xA50018, as when nothing runs; several script contexts in one update share the decision) and the others run it
# with delta 2 (session 13: it was "odd VBlanks skip", but a match calls the VM from its special-move scene on odd
# VBlanks only, so the move stalled until the camera's tail dropped to 30: Retroid freeze between animations) (VMD holds the value the original `ldr r0, [r0]` then reads), so the VM steps exactly
# as at 30 while the field around it renders at 60.
VMD = P.FLAG + 0x2C
ADVVB = P.FLAG + 0x30           # VBlank count of the last adventure-phase update (stamped by AFADE)
if VM30:
    HOOKS["VM30"] = (0xA4FF18, 0xE59F0110, "bl", f"""
        ldr r0, =0x08566468
        ldr r0, [r0]
        cmp r0, #1
        bne store
        ldr ip, =0x002B3AFC             @ VBlank count (r1, r2 are dead here and at the exit)
        ldr r1, [ip]
        ldr ip, ={ADVVB:#x}             @ VBlank of the last adventure-phase update (AFADE)
        ldr r2, [ip]
        sub r2, r1, r2
        cmp r2, #3
        bhi store                       @ not in the adventure phase (a match): delta 1 as before
        tst r1, #1
        bne 0xA50018                     @ the function's exit (cave and VM are in the same CRO)
        mov r0, #2
    store:
        ldr ip, ={VMD:#x}
        str r0, [ip]
        mov r0, ip
        bx lr
        .ltorg""")

for _n, (_a, _o, _f) in DEC_CALLS.items():
    HOOKS[_n] = (_a, _o, "bl", f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        cmp ip, #0
        moveq r0, #0
        bxeq lr
        b 0x{_f:X}
        .ltorg""")


# IE2 special-move 3D cutscenes: update method 0xB2F82C of iz2_CMainPlayScreenEvent3D (vtable 0xC16E8C +0x1C),
# same shape as IE1's 0xB8E0A4 (see patch60 REWRITES["EVENT3D"]): its tail 0xB2F8E0-0xB2F930 is rewritten in
# place, the gate opens only while anim entry 0 plays (speed != 0), and the clock tick 0xB05D78 runs every other
# update. r5 = 0x08566188 (event anim manager), literals: 0x0857FAF8 at 0xB2F958, 0x08573324 at 0xB2F940.
# CAM3D (session 12, `IE_CAM3D=0` = old rule): the gate keys on the cutscene camera anim instead, the anim player
# in [0x08566268] (r4 still holds that address here, set at 0xB2F8D0): +0x1E4 = its speed, nonzero while a
# camera anim plays, and +0x1EC = "segment ended" flag (set when a camera segment ends; the duel sets it at the
# end of the move, VBlank 321-333, which must stay at 30 or the cutscene ends 19 VBlanks early). [0x08566268] is
# a manager created at boot, never 0. Gate open = speed != 0 and +0x1EC == 0. That covers the special moves (VBlank 255-333 of ie2_duel.st, entry 0 plays 248-320) and
# the pre-match stadium flyover, which binds no anim entry at all (ie2_pre.st, from VBlank 49). The camera
# player steps by the delta, so the flyover keeps its original length at 60.
_EV3D_ENTRY = """ldr r1, [r5]
        ldr r1, [r1, #0xC]
        cmp r1, #0
        ldrne r1, [r1, #0x10]
        cmpne r1, #0
        ldrne r1, [r1, #0x948]"""
_EV3D_CAM = """ldr r1, [r4]
        ldr r2, [r1, #0x1EC]
        cmp r2, #0
        ldreq r1, [r1, #0x1E4]
        movne r1, #0
        nop"""
REWRITES = {
    "EVENT3D": (0xB2F8E0, [0xE320F000, 0xEBFE4313, 0xE59F0068, 0xE320F000, 0xEBFF6762, 0xE3500000, 0xE320F000,
                           0x1A00000C, 0xE59F0038, 0xEBFF92A5, 0xE2401A01, 0xE2511011, 0x1A000003, 0xE8BD4070,
                           0xE3A01001, 0xE59F0034, 0xEAFF5914, 0xE8BD4070, 0xE3A01000, 0xE59F0024, 0xEAFF5910], """
        bl 0xAC0538
        ldr r0, [pc, #0x6C]
        bl 0xB09680
        cmp r0, #0
        bne 0xB2F934
        {EV3D_SPEED}
        bl {CAVE_EVENT3D}
        bne 0xB2F934
        ldr r0, [pc, #0x24]
        bl 0xB143A0
        sub r1, r0, #0x1000
        subs r1, r1, #0x11
        moveq r1, #1
        movne r1, #0
        ldr r0, [pc, #0x24]
        bl 0xB05D78"""),
}


def event3d_cave():
    """patch60's EVENT3D cave in code.bin (GATE cave + 0x2C)."""
    _, hooks, _ = P.layout()
    a, _, w = hooks["GATE"]
    off = (w & 0xFFFFFF) - ((w & 0x800000) << 1)
    return a + 8 + off * 4 + P.CAVE_OFFSETS["EVENT3D"][1]


_C2 = None


def _compact():
    global _C2
    if _C2 is None:
        import compact
        _C2 = compact.load(2)
    return _C2


_BLOCKS = []


def cro_blocks():
    if not _BLOCKS:
        C = _compact()
        fs = [f for f in C.funcs() if f < C.THI] + [C.THI]
        for lo, hi in zip(fs, fs[1:]):
            try:
                _, free = C.compact(lo, hi)
            except Exception:
                continue
            _BLOCKS.extend([a, b, lo, hi] for a, b in free if b - a >= 16)
        _BLOCKS.sort(key=lambda b: b[1] - b[0])
    return _BLOCKS


def hooks_all():
    h = dict(HOOKS)
    for n, (a, o, c, i) in DEC_SITES.items():
        h[n] = (a, o, "bl" + c, f"""
        ldr ip, =0x{DEC:X}
        ldr ip, [ip]
        {i}
        bx lr
        .ltorg""")
    return h


def _cached(name, fn):
    """fn() -> {addr: (orig, new)}, cached in out/ie123/ie2_match.<name>.json, keyed by the sources' mtimes
    (patch60's IE1 compaction takes minutes, IE2's ~30 s)."""
    import json
    here = os.path.dirname(os.path.abspath(__file__))
    key = "|".join(f"{os.path.getmtime(os.path.join(here, f))}" for f in
                   ("ie2_match.py", "ie2_field.py", "compact.py", "patch60.py", "hook.py"))
    key += "|" + os.environ.get("IE2_ONLY", "") + "|" + str(ON) + "|" + str(P.LIVE60) + "|" + str(FADE60) + "|" + str(CAM3D) + "|" + str(VM30) + "|" + str(P.TEXTW)
    cache = os.path.join(here, "..", "..", "..", "out", "ie123", f"ie2_match.{name}.json")
    try:
        c = json.load(open(cache))
        if c["key"] == key:
            return {int(a): tuple(v) for a, v in c["p"].items()}
    except (OSError, ValueError, KeyError):
        pass
    p = fn()
    json.dump({"key": key, "p": p}, open(cache, "w"))
    return p


def patches():
    """-> {addr: (orig, new)} inside ina_main2 (match only)."""
    return _cached("cro", _patches) if ON else {}


def bench_patches():
    """-> every word for an IE2 bench state: patch60's code.bin part, ie2_field, and the match words."""
    def f():
        import ie2_field
        p = ie2_field.code_patches()
        p.update(ie2_field.cro_patches())
        p.update(patches())
        return p
    return _cached("bench", f)


def _patches():
    only = set(filter(None, os.environ.get("IE2_ONLY", "").split(",")))   # bisect: only these hooks/words groups
    C = _compact()
    hooks = hooks_all()
    if only:
        hooks = {k: v for k, v in hooks.items() if k in only}
        globals()["ENTRIES"] = {k: v for k, v in ENTRIES.items() if v[3] in hooks}
    pinned = ([a for a, *_ in hooks.values()] + [a for a, *_ in ENTRIES.values()] + list(WORDS)
              + [a + 4 * i for a, o, _ in REWRITES.values() for i in range(len(o))])
    taken, used, start, p = set(), set(), {}, {}
    for name, (addr, orig, how, src) in hooks.items():
        for blk in cro_blocks():
            if blk[0] in taken or (blk[2], blk[3]) in used or any(blk[2] <= x < blk[3] for x in pinned):
                continue
            words = assemble(blk[0], src)
            if max(words) + 4 <= blk[1]:
                taken.add(blk[0])
                used.add((blk[2], blk[3]))
                break
        else:
            raise SystemExit(f"no room for IE2 cave {name}")
        start[name] = blk[0]
        for a, w in words.items():
            p[a] = (None, w)
        p[addr] = (orig, branch(P.OPS[how], addr, blk[0]))
    for name, (addr, orig, how, cave, off) in ENTRIES.items():
        p[addr] = (orig, branch(P.OPS[how], addr, start[cave] + off))
    comp = {}
    for lo, hi in used:
        comp.update(C.compact(lo, hi)[0])
    for a, v in p.items():
        if v[0] is None:
            comp_o = comp.get(a, (C.w(a), None))[0]
            p[a] = (comp_o, v[1])
    for a, v in comp.items():
        p.setdefault(a, v)
    if not only or "WORDS" in only:
        p.update(WORDS)
    cave = event3d_cave()
    for name, (addr, origs, src) in REWRITES.items():
        if only and name not in only:
            continue
        words = assemble(addr, src.format(CAVE_EVENT3D=f"0x{cave:X}", EV3D_SPEED=_EV3D_CAM if CAM3D else _EV3D_ENTRY))
        assert len(words) == len(origs), f"rewrite {name}: {len(words)} words"
        for i, o in enumerate(origs):
            p[addr + 4 * i] = (o, words[addr + 4 * i])
    return p


def apply(emu, check=True):
    """Bench: IE2 field + match words (and patch60's code.bin part), right after loading an IE2 state."""
    p = bench_patches()
    if check:
        bad = [f"{a:08X}" for a, (o, _) in p.items() if o and emu.read(a) != o]
        assert not bad, "unexpected original words at " + " ".join(bad[:20])
    for a, (_, n) in p.items():
        emu.write(a, n, 4)
    emu.write(P.FLAG, 0, 4)


if __name__ == "__main__":
    for a, (o, n) in sorted(patches().items()):
        print(f"{a:08X} {o:08X} -> {n:08X}")
