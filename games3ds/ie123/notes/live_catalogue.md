# IE1 live-play per-update catalogue (ina_main1.cro, base 0xA89000)

Legend: [V]=verified by disassembly/literal read (cdis.py, static); [I]=inferred from decompiled C / context.
No emulator run: nothing here is runtime-verified. "dt" = 1/2 for 60 Hz.

## 0. Structure of the per-update path (verified call structure)
- 0xB84FCC (virtual, no static caller) = match frame fn: calls 0xB7B3AC (logic); then, if it returned true (live update ran),
  **0xA9B890** (per-player timer decrements, see 3.B) -- this is OUTSIDE the three roots but runs every live update. Also calls
  0xB85718, 0xB4DD38, 0xB7B0E8, 0xB7BD30, 0xB79FA4 (not walked; B7BD30 has a short at +0xC decremented at ~line 65, B7B0E8 has a +8 counter).
- 0xB37768 (manager update) -> in order: 0xAA1E6C (periodic 31-update AI tick), 0xABE0A4 (team slot table), 0xB5DC84, 0xA97870,
  0xAB06BC, **0xA93A28 (per-player loop: movement + timers)**, 22x 0xA99D28 (player-vs-player contest), 0xA974F0 (**ball update**), 0xA997B8 (ball-contact decisions),
  0xA9CF84/0xB6D564 (state sets), 0xA93058/0xAA4044 (player select). 0xA97B80 = 22x 0xAC2C94 (per-player, not walked; looks like sprite/anim [I]).
- 0xB374FC = pure scene/command state transition (switch on manager+0xB44); no dynamics, no counters (it only queues states via 0xB38E60/0xB38E2C/0xB39508). [I]

## 0b. GLOBAL KNOBS (best leverage) -- the game's own time-step config  [V]
Function 0xAB08AC (init, reads config keys GAME_TIME_STEPS / LOGIC_MOVE_STEP / LOGIC_BALL_STEP; no static caller):
| manager field | value | store instr | meaning |
|---|---|---|---|
| mgr+0x155E4 | LOGIC_MOVE_STEP(14)/16 *0x1000 = 0xE00 | `vstr s0,[r0]` @0xAB0974 | player max-speed scale |
| mgr+0x155E8 | LOGIC_BALL_STEP(7)*0.0125*0x1000 = 358 (0x166) | `vstr s0,[r0]` @0xAB09D0 | ball time step dt |
| mgr+0xB50 | GAME_TIME_STEPS (default 12) | | (clock; already handled) |
(a clone init also writes them: 0xC112DC, store not located; verify with on_write.) Default ini values: out of [1..30] -> 14 / 7.
LOGIC_MOVE_STEP=7 is a legal ini value (0x700); LOGIC_BALL_STEP=3.5 is not (use patch of the store).

### 0b.1 mgr+0x155E4 consumers (player speed)  [V]
- 0xB6A370 (max speed M, args (mgr,player,flag)): M = (((stat(0xB6382C)+0x5A)*[mgr+0x155E4])*0x3D>>12 * job_byte(+0xE or +0xF) * 0x19A>>12; literals: 0x155E4 @0xB6A5B4, 0x19A @0xB6A5B8, 0xCCD @0xB6A5C0 (tired penalty). Used by A94E18, AA392C, AA52D0, AA98A0, B64CB8, B6D0C4.
- 0xAA2370 (speed for state-9 mover 0xAABE0C): same formula (literal 0x155E4 @0xAA24EC, 0x19A @0xAA24F0) x phase multiplier table (see 3).
=> Rescale: halve value stored at 0xAB0974 (0xE00 -> 0x700). Everything expressed as fraction of M (speeds, thresholds M*x, accel floor) halves automatically.
   BUT accelerations/decelerations that are `M * K` per update must be quartered in total => K must be halved on top (see 2).

### 0b.2 mgr+0x155E8 consumers (ball dt)  [V]
- Copied into ball controller (obj 0x86376FC, vtable 0xC323C0) +8 at match init: 0xA97CA8..0xA97CC0 (`ldr r2,[r0,r4]` r0=0x155E8 literal @0xA9840C; `bl 0xAB6834` stores ctrl+4, ctrl+8). So patching only mgr+0x155E8 AFTER init is not enough; patch the store @0xAB09D0 (or ctrl+8 at runtime) -- verify order with on_write.
- ctrl vtable +0x24 = 0xC193A0: `ldr r0,[r0,#8]; ldr r2,[r1,#0x44]; add r0,r0,r2; str r0,[r1,#0x44]` => ball+0x44 (time since last origin) += dt each update. [V]
- ctrl vtable +0x2C(0xC193B4) returns dt*ball+0x38>>12 (step length) [V, used by AI predictors].
- 0xA99528..0xA99538: `15*[mgr+0x155E8]` compared with ball+0x44 (flight-time threshold 15 updates in dt units) -> scales automatically with dt [V].

## 1. Position integration sites
### Ball [V]
Closed-form: pos = origin(+0x20/+0x24) + (speed(+0x38)*t(+0x44)>>12) * cos/sin(angle +0x52>>4 table 0x27B822). Not an accumulation; the accumulation is t.
- 0xAA5B7C (called 0xA9F2E4 -> out x,y): step = ball+0x38 * ball+0x44; sin/cos float-scaled; adds origin ball+0x20/+0x24. No per-update constant.
- t advance: 0xC193A8 (`add r0,r0,r2`) (vtable +0x24, called from 0xA9F2E4 at start).  => halve dt (0b.2). Position per update then halves automatically.
- Height: vtable +0x1C = 0xC192B8: z(+0x30) = +0x40 + (vz(+0x3C)*t>>12) - (0x4E66*(t*t>>12)>>12); literal 0x4E66 @0xC192FC. Pure function of t => NO rescale if dt is rescaled. (Gravity per second preserved.)
- Ground contact (vtable +0x18 = 0xC1959C, runs when z<=0): sets origin=(new x,y) (+0x20 via `stm r0,{r5,r6}` @0xC19634), t=0 (@0xC19760), z0=0 (@0xC19764), z=0 (@0xC19768).
- Ball held by player (0xA974F0 branch ball+0x48>=0): position written by 0xA9764x-0xA976E0 (player pos + dir*(0xC-(8>>(cnt>>1)))*0x1000 ...) and calls ctrl vtable+0x20 (C19784). Distance-based, not step-based.
### Players [V]
All normal movement flows: 0xA93A28 -> 0xAB0328 -> 0xA94E18/0xAA52D0/0xAA98A0/0xAABE0C -> out (x,y) -> **0xAB03A4 `strd r0,r1,[r4,#0xc0]`** (only store to player +0xC0/+0xC4 in the walked tree, besides setup in 0xAA458C/0xAA45BC).
Step computation sites (step = speed * cos/sin(heading>>4) via table 0x27B822):
- 0xA94E18 (AI/default steering): vector build 0xA95410..0xA95500; final step from +0xF8 speed at 0xA95618..0xA95654 (r7=x step, r6=y step); `add r1,fp,r7` @0xA95788 -> *out.x (store 0xA9578C); `add r0,r0,r6` @0xA95790 -> out.y (store 0xA95794). Collision-probe variant 0xA95680/0xA95684. Speed saved to player+0xF8 @0xA955FC, heading +0xD8 @0xA95608.
- 0xAA52D0 (path / "controlled" mover, called from A94E18 when 0xB6E3E4(player)!=0): step vector 0xAA5550/0xAA556C (speed [sp+8] * sin/cos); `add r1,r7,[sp]` @0xAA56E4, `add r2,sb,fp` @0xAA56E0; stores 0xAA56EC/0xAA56F4. Also reached-waypoint snap 0xAA56A8/0xAA56B0.
- 0xAA98A0 (state 0x2B braking slide): `add r0,r0,sl` @0xAA99AC, `add r0,r0,sb` @0xAA99B8 (sl/sb = speed*cos/sin from 0xAA9940 area), stores 0xAA99B0/0xAA99BC.
- 0xAABE0C (state 9 fixed-speed mover, speed from 0xAA2370): `str` x@0xAABFB0, y@0xAABFAC (adds param_6/7 + step: 0xAABFA0/0xAABFA8).
Step source field: player+0xF8 (speed, written @0xA955FC / 0xAA98xx / AA2370 ret) for A94E18/AA52D0/AA98A0; not stored for AABE0C (AA2370 returns speed, also stores +0xF8).
Rescale: halve M (0b.1) -> every step halves. No instruction edits needed at the integration sites.

## 2. Velocity dynamics (constants)
### Player (all relative to M=B6A370)  [V unless noted]
| addr | what | value (literal addr) | proposed |
|---|---|---|---|
| 0xAA3A58 (+smull @0xAA3A5C) | AA392C: next target speed = cur + M*K (acceleration per update, K=0x266/0x1000=0.15) | 0x266 (@0xAA3A94) | halve to 0x133 (on top of halving M => accel per update /4) |
| 0xA9537C | A94E18: accel floor = M*0x266>>12 (lower clamp of delta-speed) | 0x266 (@0xA957A4) | halve to 0x133 |
| 0xA953A8 | accel ceiling = M (delta-speed <= M) | - | none (no longer binding) |
| 0xA95410..0xA954A0 | new velocity = old_speed*dir(old heading) + delta*dir(target heading) (vector add => heading blend); heading= atan2(), speed = sqrt (0xA89630/0xA89648 thunks) | - | consistent once accel is /4 |
| 0xA95590 / 0xA955A0 | sharp-turn test: |angle diff| > 0xAAA | 0xAAA (@0xA957B0) | keep (angle) |
| 0xA955A8,0xA955B0 | on sharp turn: speed = (speed>>2)*3 (x0.75 per update) | - | per-update factor f=0.75 -> sqrt = 0.866 = 0xDDB/4096 (replace `asr #2; add lsl #1` by smull 0xDDB>>12) |
| 0xA955BC..0xA955C8 | on sharp turn heading += 0x71C (+) / 0xF8E4 (-) per update (10 deg) | 0x400+0x31C / 0xF800+0xE4 imm | halve: 0x38E / 0xFC72 (note 0x38E is already in pool @0xA95370/0xA957A8 = 0xA957A8 literal used with fn 0xB6A2C0) |
| 0xA95370 literal 0x38E | angle tolerance for 0xB6A2C0(heading,target,0x38E) check | 0x38E | keep (angle) |
| 0xA94F88..0xA952E0 | arrival: if dist < speed*4 snap; +0x108 countdown (see 3) | - | - |
| 0xAA98C4 `mov r1,#0x7b`(+smull 0xAA98C8) | 0xAA98A0 braking: speed -= M*0x7B>>12 (3%/update of M) | imm 0x7B | halve to 0x3D (M halves too => decel /4) |
| 0xAA99C4 | anim switch when speed < M*0x4CD>>12 | 0x4CD (@0xAA9A18) | keep (relative to M) |
| 0xAA23DC..0xAA2400 (AA2370 phase table jump) | state-9 speed multipliers per phase +0x115: [1.0,1.5,1.5,1.25,1.0,0.5,0.25,0] (0x1000,0x1800,0x1800,0x1400,0x1000,0x800,0x400,0) | see 3 | see 3 |
| 0xB6A3D8.. | M variants: x job_byte(+0xF if flag/+0x10 bit) / x0x800 (b6a31c true) / x2.0 (0x2000) near ball in state 3/0xB/0xE/8 / tired x0xCCD | 0x2000, 0x800, 0xCCD@0xB6A5C0 | keep (relative to M) |
| A9BA1C (called AA52D0 @~0xAA5420) | path mover heading: snaps to target heading but spends "speed budget" `*param_4 -= [0x860A0B8+0x18]` per 0x18E3 of turn | budget value in RAM (0x860A0D0), step 0x18E3 | [I] if that RAM const is per-update distance, halve it |

### Ball  [V]
| addr | what | value | proposed |
|---|---|---|---|
| 0xC196C8 (`sub r0,r0,#0x800`) | rolling (ball+0x58==2) speed decel per update (speed in per-t units; step=speed*dt) | 0x800 | halve: 0x400 (dv per update ∝ dt) |
| 0xC19640..0xC19658 (smull 0xCCD) | ground-contact speed multiplier x0.8 per bounce event (non-rolling) | 0xCCD (@0xC19778) | event based: keep. [I] verify the bounce does not repeat every update |
| 0xC1966C..0xC196A4 | bounce: vz' = ((0x9CCD*t>>12) - vz)*0xB33>>12 (restitution 0.70; 0x9CCD = 2*gravity) when z0(+0x40)>0 else vz*0xB33 | 0x9CCD (@0xC1977C), 0xB33 (@0xC19780) | keep (t-based) |
| 0xC196DC | rolling starts when vz < 0xCCD | 0xCCD | keep |
| 0xC19784..0xC19790 (vtable +0x20) | ball spin angle +0x54 (u16) += speed(+0x38)>>5 per update (visual) | `asr #5` | `asr #6` (or skip every other) |
| 0xAA5B7C / 0xC192B8 | position/height closed forms | - | none (dt) |
| 0xA974F0 ~0xA975F8-0xA97608 | held-ball dribble phase counter (byte, &0xF) | +1/update | 3 |
| 0xA974F0 piVar2[0xE]=0x14000 | held ball speed set to 0x14000 each update | 0x14000 | keep (not integrated) |

## 3. Counters/timers  (decrement/increment per update)  [V addresses; semantics I]
### A. Player-object (stride 0x188 @0x863ADC0)
| field | site (load..store) | what | proposed |
|---|---|---|---|
| +0x100 (s16) | 0xA93CB4..0xA93CC0 (in 0xA93A28 per player: `ldrsh;cmp 0;subgt #1;strhgt`) | state duration countdown; set at 0xB6D7A4/0xB6D7A8 from state record byte +8 ([mgr+0xB70]+state*0x18) in 0xB6D564; when <=0 and flag +0x10 bit 8 -> +0x117=1 (state end) | decrement every other update, OR double table byte at load [mgr+0xB70] (file load 0xAB08AC..0xB74B88) |
| +0x108 (s16) | 0xA952A0..0xA952A8 (A94E18: `ldrh [r6,#8] (r6=+0x100);sub #1;strh`) | AI move "give-up" countdown: if +0x108*M(B6A370,1) < dist(AA6DC0)  => flag +0xD6|=0x10; used `short*M` | decrement every other update (set site not found) |
| +0xFE,+0xD2/+0xD4,+0x104,+0x106,+0x118,+0x102,+0x10A | **0xA9B890** (runs after each live update via 0xB84FCC): +0xFE 0xA9B8D0..D8; +0xD2-- /+0xD4++ 0xA9B900..0xA9B924 (clears +0xDD at 0); +0x104 0xA9B938..0xA9B944; +0x106 0xA9B948..0xA9B954; +0x118(byte) 0xA9B968..0xA9B974; +0x102 0xA9B98C..0xA9B994 (only if 0xC19C34); +0x10A ++ 0xA9B9FC..0xA9BA04 | status/anim/cooldown timers (+0xD2/+0xD4 = effect timer with elapsed), +0x10A = time-in-state counter [I] | single fix: run 0xA9B890 only on every other update (tail-call `b 0xA9B890` at 0xB8505C in 0xB84FCC, taken when 0xB7B3AC returned true) [halves all 7] |
| +0x94 stamina (via 0xA957B4) | 0xA957EC..0xA95800: ctr=[ctx(B6D094)+0x18]++ ; if ctr > [ctx+0x1A] { +0x94 += 1 (B6A2A0 clamps to +0x10C); ctr=0 } | stamina recovery, period [ctx+0x1A]+1 updates | double [ctx+0x1A] limit or skip counter every other update (cmp at 0xA957FC) |
| +0x115 (byte) | 0xAA24A8..0xAA24B4 (AA2370: `add #1; and #7; strb`) | phase of 8-step speed profile for state-9 mover | advance every other update (profile spans 8 updates -> 16) |
| +0x178/+0x179/+0x17A | 0xAA4448..0xAA4450, 0xAA450C..0xAA451C (AA4248 `+0x178 += 1`) | waypoint index along path (not time) | none |
| +0xD6 flags / +0x17C | - | flags | - |
### B. Manager (0x0862210C)
| field | site | what | proposed |
|---|---|---|---|
| +0xB54 (s32) | 0xB37B64..0xB37B70 (`ldr;add #1;cmp #0xa;str`) | frames without manual control before auto control-switch: switch when >10 (`cmp r0,#0xa` @0xB37B6C) | `cmp #0x14` (0xB37B6C) |
| mgr+0x15572 (s16) | 0xB378A0..0xB378B4 (`ldrh [r0,#0x72] (r0=mgr+0x15500);sub #1;sxth;strh`) | timeout of pending command (clears +0xB49/+0xB4A when <=0); gated by 0xB6AE00==0 | decrement every other update (set site: not found) |
| mgr+0x15594 (byte) | 0xAA1E80..0xAA1E90 (AA1E6C: `add #1; cmp #0x1e; strb; movhi 0`) | 31-update cycle; on wrap (0) runs "pick nearest free defender" and calls 0xB6B994 | `cmp #0x3c`(0xAA1E8C) so cycle is 61, or call 0xAA1E6C every other update |
| +0xB46/+0xB47 | 0xB6E2B0..0xB6E2CC (B6E278), 0xB5E8D4..0xB5E8EC (B5E8A4) | round-robin 0..3 event-slot allocators, not time | none |
| +0xC18/+0xC1C/+0xC24 | 0xB63894/0xB64654 replay/command ring (index math at 0xB63918..0xB6392C) | ring of 8-byte commands | ignore (as agreed) |
| ball+0x44 | see 0b.2 | t | via dt |
| 0xA99528 | 15*dt vs ball+0x44 | threshold in dt units | auto |

## 4. RNG
RNG fns [V]: **0xB6BCAC(n)** = gameplay RNG, 64-bit LCG (mult 0x5D588B656C078965, inc 0x269EC3, state @0x860C468; returns hi32*n>>32 in [0,n)); **0xB69144(n)** = second (cosmetic) LCG, state @0x860C480 (callers AA67E8, B6B994 at this level).
Rolls inside the tree (call site = `bl 0xB6BCAC`; arg = preceding `mov r0,#N`):
| site | fn | arg | meaning [I] |
|---|---|---|---|
| 0xA938E4,0xA93914,0xA93928 | A93830 (reception result 2) | 8,100,0x10000 | rolls on ball-player contact (event) |
| 0xA96E34 | A96DF8 | var | from caller |
| 0xA970FC | A96EF8 | 3 | contact/pass quality |
| 0xA9955C, 0xA99638 | A992D8 | 100,100 | **reception outcome (stop/trap/header) `rand(100)+stat vs threshold 0x28(-0x32/-10)`**; called from A997B8 each update ball is catchable -> repeated rolls [I] |
| 0xA99F70 | A99D28 | 100 | tie-break (<0x32) in player-vs-player contest, per overlapping pair per update |
| 0xA9C94C,0xA9C9E8 | A9C8EC | 0x1E,100 | AI |
| 0xA9CE94 | A9CB64 | 100 | AI |
| 0xA9D3D4 | A9D338 | var | AI |
| 0xA9F138 | A9EEFC | 100 | AI |
| 0xAA0700 | AA0594 | 100 | AI (chance-to-act, per update) [I] |
| 0xAA0F5C | AA0F40 | 0x10 | AI |
| 0xAA7B6C | AA79B8 | 100 | |
| 0xAA8304..0xAA8520 (17 rolls) | AA8290 | 100 each | table of per-action probabilities (AI decision) |
| 0xAA9A30 | AA9A20 | 0x1E | |
| 0xAABFFC | AABFE4 | 100 | |
| 0xB5E330 | B5E248 | 100 | |
| 0xB631A8,0xB631B4 | B63198 | 99 | |
| 0xB65288 | B650D0 | 100 | |
| 0xB6C1BC | B6C120 | 0x10 | pass/shot command (event) |
| 0xB6DE38 | B6DC40 | var | |
Rescale: for rolls that repeat every update while a condition holds, use p' = 1-(1-p)^0.5 (p=0.28: ~0.151; 0.5: 0.293) or gate the roll with a parity bit (roll on even updates only). Event-triggered rolls (B6C120, A9D338...) keep unchanged. Which are "repeat" vs "event" is [I]; confirm with on_exec counts per second.

## 5. Input / touch
- No stylus/touch read in the walked tree [V]. Input has been turned into manager commands before: mgr+0xB44 (command), +0xB45 (arg), +0xB4E (mode), +0xB60/+0xB64 (params), ring +0xC18.. [I].
- Touch target for AI-controlled pass/path: 0xA9C728 writes mgr+0x154C8/+0x154CC (x,y; 0x80000000 = none), flags at +0x15590; called ONLY from 0xB7ED90 (non-live scene) [V]. Consumed in 0xA93A28: `bl 0xB6C120(mgr, [+0x154C8],[+0x154CC], ...)` each update for the controlled player (0xA93A28 @~0xA93A88) [V]; cleared by 0xB6B930.
- Pad bits (L/R?) read in 0xB5DCC4: `ldrh [DAT_A96688+DAT_B5DCCC]` bits 10/11 -> returns 0xB/10/1 [V reading, meaning I]; called from 0xB6C120.
- Path following: waypoints at player+0x128+idx*8 (x), +0x12C (y), count +0x179, current +0x178, dest idx +0x17A; mover 0xAA52D0 (see 1). No windows counted in updates found.
- Tap windows (if any) live in the input code before 0xB7B3AC (not in this tree) -- look at 0xB7B3AC callees 0xB37C80/0xB6E614/0xB37C34 (timers there).

## Priority list for the patch (see summary)
1 mgr+0x155E4 halve (0xAB0974); 2 ball dt halve (0xAB09D0 + ctrl+8); 3 accel K 0x266 x2 sites; 4 brake 0x7B (0xAA98C4);
5 sharp-turn factor/nudge (0xA955A8..0xA955C8); 6 rolling decel 0xC196C8; 7 spin 0xC19790; 8 0xA9B890 every other update;
9 +0x100 (0xA93CB4) every other update; 10 +0x108 (0xA952A0); 11 stamina 0xA957EC; 12 +0xB54 cmp (0xB37B6C); 13 0x15594 (0xAA1E8C);
14 0x15572 (0xB378A0); 15 +0x115 phase (0xAA24A8); then RNG probabilities.
