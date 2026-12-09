# Spider-Man 3 at 60 fps

Internal ROM name `SPIDERMAN3DS`, game ID `AQ3E C38FB991`. Codes in `codes.txt`, tests in `tests/`.

## Current status
- **The game scales physics by the limiter interval itself** (getter 0x02048BA8, 142 callers). The 60 fps
  code is `02134C70 00000001` (interval = 1 VBlank) instead of turning the limiter off. Run speed and
  gravity are correct with no other change: `run_right` 3.3 %.
- Variable-height jump fixed with a cave (first hold boost one substep too early at 60): `jump`,
  `jump_mid`, `jump_hold`, `run_jump` all OK (<= 9 %).
- Delivered to `master.xml` and uploaded to the Retroid (2026-12-09, with threat, mover and anim fixes). Not yet checked on the Retroid.
- **Punches fixed** (cave `caves/gate30.s`, codes "Combat and touch at the original 30 Hz"): `punch` OK
  (player 13.7 %, thug 9.9 %; the player's rest position after each of 3 punches is identical). The lunge
  was not ended by a timer: it ends when the character push-apart 0x02087F98 fires (overlap), and that
  check runs once per step, so at 30 the player penetrated one substep more. The touch gesture manager
  also runs per step with per-sample thresholds (short swipes passed and slow ones failed at 60). Both
  now run at 30 Hz during gameplay (details in Engine).
- **Animations ran at 2x at 60 (fixed)**: the per-step animation update 0x0205BA94 adds 1 frame per
  step, unscaled. Cave `caves/anim.s` (codes "Animations at the original speed") adds half a frame per
  step at 60. Every state that ends on an animation event now lasts as at 30 (web-pull wind-up 479,
  dodge follow-up 229, attack hit windows). This is visible everywhere: check it on the Retroid first.
- **Game clock at 30 Hz** (cave `caves/clock.s`, codes "Game clock at 30 Hz"): 0x02137224 is a step clock
  used as "now" for timestamp windows by 70+ functions. The wall double-tap Up jump (vertical walls only,
  player state 453) needs the second tap within 7 clock ticks: at 60 that was 117 ms instead of 233 ms
  (user report: hard to trigger). Now `wall_jump` OK and the accepted tap gap is 12 frames at 30 vs 13 at
  60 (it was 3 at 60). No change in any other test.
- **Hero animations look like 30 fps (not fixable cheaply)**: the player model uses baked, streamed poses
  (layer vtable 0x02119814, update 0x0205B2E4; pose offset = (time >> 2) * frame size, 0x200-aligned via
  0x02058634): one pose per 30-fps frame and no interpolation, so the original also shows 30 poses per
  second. Thugs (vtable 0x021197B8, 0x0205AFAC -> ITCM sampler 0x01FF8B78) interpolate keyframes with
  quarter-frame time and do show 60 poses per second. Smoothing the hero would mean blending two baked
  frames per step (engine-level work).
- **Mission threat meter fixed** (cave `caves/threat.s`, codes "Mission threat meter at the original
  speed"): threat sources (update 0x020981D0) tick +5 every 31 steps with an unscaled countdown, so at 60
  the first mission's meter filled in ~45 s instead of ~90 s. Now ticks only on even steps at 60: `threat`
  OK (threat value identical every 6 s, 1000 = fail at the same real time).
- **Mover fixed** (cave `caves/mover.s`, codes "Mover at 60", built by `notes/build_mover.py`): the
  launched/pulled thug's whole arc (rise, apex slow motion, fall, bounce, slide) matches 30 fps.
  `web_pull` OK (thug 10.7 %). `launch` and `web_retrieve`: thug OK (launch ex 2.1 % ey 8.1 %,
  retrieve ex 1.4 % ey 6.2 %), but **px FAILS** in both (51.8 %): the player's lunge moves one 60-fps step
  earlier relative to the game-time mapping (the attack starts on an odd step and the body integrates on
  the next 60-fps step instead of the next 30-fps step: transient at the first lunge sample), and the
  player gets one extra push-apart substep before the (animation-timed, now correct) hit, so it ends
  116 units further back (launch 357 vs 473, retrieve 233 vs 301, about 2 px). Gate-parity variants were
  measured and are worse (Lesson 14). The launch attack is random (Lesson 15): both tests now fix the
  RNG seed with the new test option `"poke_on_exec"`.
- **Combat still open**:
  1. `dodge` FAILS (px 39.8 %, was 62.5 % before the animation fix). State 229 now lasts 4 steps as at 30.
     Remaining: 480 ends 1 step early (10 vs 11) and 448 lasts 3.5 steps vs 2. Durations at 60:
     176 from step 4.5 (orig 5), 480 10, 229 4, 448 3.5, 449 4. Next: what ends 448.
  2. `punch` still OK but the thug knockback of punches 2 and 3 is now 80/228 units shorter (final ex
     1844 vs 2072, 11 %; it was 2080 before the animation fix): hit windows moved to the right anim time
     relative to the push-apart parity. Re-tune if it shows on the Retroid.
  3. Player position after launch: see above (one push-apart substep).
- State 6 only: at 60, touches in the first ~35 frames after loading are ignored (at 30 from frame 1),
  so the tutorial text is not dismissed. Tests tap at step 20. Not investigated (maybe a load artifact).
- Tutorial thug is invulnerable; use the tutorial lessons (states 2, 6-9) for combat motion and timing,
  and the mission (state 5) for damage and enemy attacks.
- Cutscenes: already 60 fps in the original (the game turns the limiter off: interval 0, enable 0) and
  identical with the patch at the same real times (state 4). Nothing to fix.
- Web-swing test still pending (see To do).

## States (clean savestates, saved with cheats OFF)
| State | What it is |
|---|---|
| 1 | Tutorial start, standing on the street, control free. Up+Right = web-swing, Right = run |
| 2 | Tutorial, first thug next to Spider-Man (combat lesson text on screen) |
| 3 | Mid web-swing to the right (state 1 + Up 8f, Right from f10, saved at f32) |
| 4 | Start of the first mission cutscene (Daily Bugle), right after swiping down on the purple marker |
| 5 | First mission (burning building, inside), control free, Spider-Man dialogue on the bottom screen |
| 6 | Tutorial lesson: launch attack (swipe up next to the thug) |
| 7 | Tutorial lesson: web pull (double-tap toward the thug, then quick swipe toward Spider-Man) |
| 8 | Tutorial lesson: web retrieve (launch, then double-tap the thug in the air) |
| 9 | Tutorial lesson: dodge (swipe down) |
| 10 | First mission, clinging to a vertical wall (state 5, dialogue dismissed, X jump to the ceiling, Right along it to the wall). Player object 0x02296CB0 (Y 0x02296D08, state 0x02296FA4). Double-tap Up = wall jump |

Thug object per state (vtable 0x0210A2B0, X at +0x54, Y at +0x58): states 2 and 6 0x022D1674,
state 7 0x022D4DE4, state 8 0x022D3F4C, state 9 none. Each lesson starts paused on its text: the first
tap dismisses it (resume ~4 steps later). Gestures that work at 30 from these states: punch = right swipe
of 5 steps (3-4 steps are not recognized at 30); launch = up swipe of 5-6 steps 140 px; web pull =
double-tap (2 one-step taps 2 steps apart) then a 3-step left swipe; dodge = down swipe of 5 steps.

The tutorial is the combat test suite (user): punches, throws, launch, web pull/retrieve, dodge, all
against an invulnerable thug. Leave it any time by running right to the purple marker "Carlyle Building"
(X ~42700) and swiping down fast on it (4 frames, y 60 -> 185; slower swipes just dodge).
Bottom-right stylus icon (218,150) advances tutorial text. `notes/nav.py` drives the game by script.

## Engine
Fixed step: one game step per sync call, same per-step distance whatever the VBlank interval.
NitroSDK threads; idle halt at 0x020094FC. `OS_WaitVBlankIntr` = 0x020092E4, called from the sync
function 0x02048A38 (callsite 0x02048A80). After the VBlank wait, if enable (+0x10) is set it spins
`while (vcount < target)` (0x02048AB0-0x02048AB8) then sets `target = vcount + interval` (0x02048AC4-ACC).
Setter 0x02048B6C(r0): r0==1 clears +8/+0xC/+0x10 (limiter off); otherwise interval=r0, enable=1.
Setter callers: 0x02052D58 (r0=2), 0x02053FD4 (r0=2), 0x020567B0 (r0=1), 0x02056AD4 (r0=1).
Other callers of 0x02048A38 (main-loop candidates, unchecked): 0x0204422C, 0x02048508, 0x0204DF58,
0x020448D8, 0x02056648.
**Built-in interval scaling**: `0x02048BA8` returns the interval (0x02134C70, 1 if 0). Movement integrates
`interval` substeps per step (0x020933F8: x += [b+0x10], y += [b+0x28] per substep; 2 x 230 = 460 running),
gravity is per substep (+34 rising, +22 falling), durations are divided by it (0x0200D81C). So with
interval = 1 the game runs natively at 60 with 1 substep per step. Leftover bugs are off-by-one/order
effects where something is applied once per step (see jump).
Jump: takeoff setter 0x0206FB30 sets limit [obj+0x2C4] = counter + [obj+0x320](16)/interval. Boost
0x0206E340: while counter ([obj+0x134]>>2, 0x01FFC6A0) < limit and X held (vfunc +0xE4 -> 0x0207432C,
input action 5), vy -= [obj+0x324](48)*interval once per step; on release limit = counter.

Step order (G = global step counter 0x02133CB8): object updates (player first, then other characters;
each object: push-apart, then its substep integration), ... touch sample 0x02048850, G++, VBlank sync.

Character push-apart 0x02087F98(self, other), called from collision callbacks 0x0207335C (player) and
0x0201E5F4 (enemies) while two characters overlap and flag [obj+0x21] bit 5 is set: if the body vx is not
already past it, vx = -/+128 with decel 12 (ramp struct at body+4: +0xC current = vx, +0x10 rate,
+0x14 target; setters 0x02087E00/E08/E10, ramp 0x02087E18 up / 0x02087E50 down). This is what ends a
punch lunge (vx 384 decaying 25 per substep) and starts the thug's knockback; the hit itself sets the thug
vx = 76 (0x02021F60). At 30 the check sees 2 substeps of motion, at 60 one.

Touch pipeline (per step): 0x02048850 (vfunc of the input manager) samples the touch screen
(0x02048694, NitroSDK TP 0x020118D4/0x02011968) and 0x020486EC updates the touch state at mgr+0x18:
+0 x, +4 y (u32), +8 touching, +9 latched press (cleared on release), +0xA release edge, +0xB press edge,
+0xC released counter. The player's gesture manager (player+0x1D4, update vfunc 0x02045708, called
from the player update 0x0206BBE4 via 0x02073B80) runs the stroke tracker 0x0204900C (tracker at
player+0x1F0): per sample, moving if |dx| > [+0x38] or |dy| > [+0x3C]; grace counter [+0x40] = 3
samples; direction smoothing 0x020492B0 (weight 0x1000 - 0x333 per sample); state [+0x34] 0 idle,
1 stroke, 2 ended; direction [+0x14]/[+0x28]. Also a hold counter at mgr+0xA8 and countdowns.
Consumers: player state machine 0x0207C5D0 (vfunc +0xEC), 0x0207C7FC, 0x0207E260 (punch start).
All per sample, so at 60 the same swipe gives twice the samples at half the distance each.

**30 Hz gate** (`caves/gate30.s`, only while the limiter enable byte is set): touch sample on even G,
gesture manager on odd G (so it sees exactly the 30 fps samples), player push-apart on even G, other
characters' push-apart on odd G. The parities follow from the step order: an attack starts in the step
where the gesture manager runs (odd), so the player's check falls at the start of each 30-fps step pair
and the other character's check at its end, like at 30. Other parities were measured and fail
(player-odd: lunge stops one substep early again).

**Dodge** (player state 480): after a wind-up counter [player+0x2DC] reaches 3 (0x02076F50, incremented
by 0x02076F10) a move object is created at player+0x480 (vtable 0x0211C630, ctor 0x0207FD7C, phases
0x020805D0 on +0x22C: 2 = move 0x020807BC, 4 = done 0x02080D00 -> idle). Its embedded mover at obj+0x230
(update 0x02094134: accelerate/decelerate toward a target, +4 accel, +0xC speed, +0x18/+0x1C pos,
+0x20/+0x24 target) gets accel = [0x020CC668](800) * interval (0x0207FDAC, 0x0208075C), applied once per
step: correct scaling would be interval^2. Fix: `020CC668 00000190` (400; only readers 0x0207FDA4,
0x02080754) and `02076F50 E3500006` (wind-up 6 steps). Residual 1 step: the 30-fps profile overshoots.

**Mover** (second integrator, obj+0xB4, init 0x02089720(m, divisor 16) sets f = 256): used instead of
the physics body when [obj+0x22] bit 3 is set (launch, juggle, web pull/retrieve). 0x0208AAEC calls the
update 0x02089748(m, &pos, gravity flag) once per step, then clears the requests (0x020898BC).
Update: a = [m+0x34]/[m+0x30] (x), [m+0x38]/[m+0x30] (+0x4C if gravity) (y); each axis is a ramp
(x at m+0, y at m+0x18: +0xC v, +0x10 rate, +0x14 target): target = +-0x800 by the sign of a, rate = |a|,
v moves toward the target by rate*f/256; then pos += v*f/256 (f = [m+0x3C]). So a request is a velocity
change, not a displacement. Requests are added by 0x02089850(m, dx, dy): one-shot impulses from the
launch 0x02022B2C (thug state 0x26: 880,-12860, f = 320) and 0x02050B14, hit/pull 0x0208753C, landing
bounce 0x0208A28C (-0.65*vy, after vy = 0); continuous ones every step from 0x0208A1C0 (contact response,
called by 0x0208A01C): ground friction 0x0208A328 (-sign(vx)*0x30*rate_y*k, -973 at 30) and edge
damping 0x0208A428 (-vx/2). Time-factor schedule (thug): launch state 0x26 runs at f = 320 until
vy > -200 (0x02022D74, velocity based: scales by itself); apex hang 0x02022E88 sets f = 128 (state
0x28), then 0x02022EB4 per step: countdown [obj+0x310] (from the attack data) and f -= 10 down to 0
(f = 0 = frozen); when the countdown ends, fall 0x02023048 sets f = 256 (state 0x27).
Fix (`caves/mover.s`, at 60 only): f/2 in the ramp and position step (F), requests x2 before gravity
(A: one-shots keep their full velocity change), friction and edge damping /2 (H: so they stay x1/2 per
step), hang countdown + f ramp on even steps only (T), gravity term v + dv_g/2 in the y position step (Y:
two semi-implicit Euler half steps give 2vh + 3ah^2 instead of 2vh + 4ah^2: the thug rose ~30 higher
per 30-fps step), floor query box 0x28 lower for movers (S, see Floor contact), player attack hit
check on even steps (P, 0x0207C50C -> 0x02070A38 -> hitbox test 0x01FFC054 -> attack hit vfunc +0x74,
e.g. 0x0207F130 -> launch).

**Floor contact** (characters, vfunc +0x88 = 0x0208AF3C for player and thugs, called from 0x0208AD30
when the box moved down or sideways): broadphase box [y - (p + 0x100), y] via 0x02095338, then
narrowphase 0x0208B2D8 snaps y = surface - 0x28 and sets the contact count [contact+0x20C] (read by
"on ground" vfunc +0x5C = 0x0201AE6C via obj+0x18/+0x1C). A character at rest has y = surface - 0x28, so
the broadphase only finds the floor once it sinks 0x28 below rest. A grounded mover sinks 76 per step at
30 (contact every step) but 19 then 57 at 60 (contact every other step: half friction, twice the slide).

**Animation clock**: 0x0205BA94 (per animated object, per step) = `0x0205BAA4(anim, 4)`: anim time
[anim+0x18] += 4 (quarter frames, frame = time >> 2), end/loop check. Not interval scaled. Player anim
controller at player+0x130. Anim events are read with 0x0205A2F4(anim data, event, -1, frame) (e.g. web
pull wind-up 479 in 0x02079708 waits for event 4). Attack hit windows open at an anim time (launch:
t = 6792, 3 frames after the attack start).

**Randomness**: RNG 0x0209D9A8 (LCG, state 0x021270CC, returns state >> 17). The up-swipe attack is
random: 0x0207CC58 -> 0x0207D014 picks player state 83/84/85 = rand % 3 (seed 0 -> 83, 2 -> 85).

## Memory map
| Address | What it is | How it was found |
|---|---|---|
| 0x02134C64 | limiter block base (BSS, just past arm9.bin) | static + boot hooks |
| 0x02134C68 | VBlank counter, ++ at 0x0204899C | boot hook, 1191 at frame 1199 |
| 0x02134C6C | next allowed frame (target) | static |
| 0x02134C70 | interval in VBlanks | static |
| 0x02134C74 | limiter enable (byte), 0 during boot, 1 in gameplay | boot hook, gameplay states |
| 0x02133CB8 | global step counter (+1 per game step, BSS) | RAM diff: +10/20 frames at 30, +20 with limiter off |
| 0x02134730 | player X (s32), also at 0x0225B570 (heap object). Running = 460/step | RAM diff while holding Right, state 1 |
| 0x02134C70 | limiter interval; the 60 fps code sets it to 1 | static + substep loop |
| 0x0225B51C | player object (vtable 0x0211C08C). +0x54/+0x58 = X/Y, +0x134 anim counter (>>2), +0x2C4 jump boost limit, +0x320 boost duration (16), +0x324 boost per interval (48) | write hooks on X, vy |
| 0x022D1674 | tutorial thug object (state 2), vtable 0x0210A2B0, same layout (+0x54/+0x58 X/Y, +0x134 counter) | RAM search near player |
| 0x0225B574 | player Y (s32, up is negative). Physics body vy at 0x0226A588 | RAM diff |
| 0x01FF80CC | main loop callsite of sync 0x02048A38 (ITCM, lr=0x01FF80D0) | on_exec in states 1-3 |
| 0x0225B810 | player state id (+0x2F4): 215 idle, 176/229/448/449 various, 480 dodge, 85/83/84 launch attack, 476/478/479 web pull (479 = pull wind-up, ends on an anim event), 83 also the pull itself | write hook, states 7-9 |
| player+0x1D4 / +0x1F0 | gesture manager / stroke tracker (see Engine "Touch pipeline") | stack trace from punch start |
| player+0x480 | move object during dodge (vtable 0x0211C630), phase +0x22C (4 = done) | 0x02074D34 |
| obj+0xB0 / obj+0xB4 | physics body (substeps) / mover (once per step, unscaled) | 0x0208AAEC |
| 0x02087F98 | character push-apart (ends the punch lunge) | write hook on player vx |
| 0x02045708 / 0x0204900C | gesture manager update / stroke tracker | stack trace + Ghidra |
| 0x02048850 / 0x020486EC | touch sample / touch state update (state at input mgr+0x18) | NitroSDK TP refs |
| m = obj+0xB4 | mover: +0 x ramp, +0x18 y ramp (+0xC v, +0x10 rate, +0x14 target), +0x30 divisor (16), +0x34/+0x38 requests, +0x3C time factor f | disassembly 0x02089748, `notes/mover_probe.py` |
| 0x02089850 | add a mover request (m, dx, dy) | exec hook with lr |
| obj+0x310 | thug apex-hang countdown (thug state 0x28, 0x02022EB4) | disassembly |
| 0x022D7658 / 0x022D0ED4 | thug mover in state 7 / state 6 | probe |
| 0x0205BA94 / 0x0205BAA4 | animation update wrapper (+4 per step) / advance; anim time at anim+0x18 | write hook on anim+0x18 |
| player+0x130 | player animation controller (time at +0x18) | 0x02079708 |
| player+0x3C4 | player state step counter (reset on state change) | RAM diff, state 7 |
| 0x02137224 | game clock: +1 per step in the world update 0x0204D52C (r2 at 0x0204D54C); "now" for timestamp windows (70+ readers) | write hook |
| 0x020CC620.. | player tuning table (e.g. 0x020CC640 = 7, wall double-tap window in clock ticks, read only by 0x02071980) | refs |
| 0x02071980 / 0x02071B54 | player wall state 148 update (after the first Up tap) / start wall jump 453 | state write hook |
| 0x0205B2E4 / 0x02058634 | player baked anim layer update / pose frame offset (time >> 2, no interpolation) | read hook on anim time |
| 0x02136F48 | mission threat value (meter, 1000 = mission failed; icon turns red); added by 0x02081EE0 (base 0x02136EA0, type 0xE) | write hook |
| 0x020981D0 | threat source update (vtable 0x02124FA0): [obj+0x50] countdown, reload [obj+0x4C] (30), add [obj+0x48] (5) | write hook on 0x02136F48 |
| 0x021270CC | RNG state (LCG 0x0209D9A8) | 0x0207D014 |
| 0x0208AF3C / 0x0208B2D8 | character floor check (vfunc +0x88): broadphase / narrowphase snap | y write hooks |
| 0x0207C50C | player vs target per step: attack hit check (0x02070A38) | stack trace from the launch |

## Code caves (free memory in use)
| Address | Purpose | Patched site |
|---|---|---|
| 0x023DFE00-0x023DFE1B | jump boost: also require counter >= limit - [obj+0x320] + 2 | 0x0206E36C `bl` (was `ldr r1,[r7,#0x2c4]`) |
| 0x023DFE1C-0x023DFED7 | 30 Hz gate (`caves/gate30.s`): A push-apart 0x023DFE1C, B gesture manager 0x023DFE7C, C touch sample 0x023DFEA4 | 0x02087FA0 `bl` A (was `ldrb r0,[r4,#0x21]`), 0x02045708 `b` B (was `push {r3,r4,lr}`), 0x020488A4 `bl` C (was `bl 0x020486EC`) |
| 0x023DFB00-0x023DFB27 | animation clock at 60 (`caves/anim.s`): 2 quarter frames per step | 0x0205BA98 `b` (was `mov r1,#4`) |
| 0x023DFB30-0x023DFB6B | threat meter at 60 (`caves/threat.s`): on odd G return from 0x020981D0 before the countdown | 0x0209822C `bl` (was `cmp r0,#0`) |
| 0x023DFB70-0x023DFBAB | game clock at 30 Hz (`caves/clock.s`): skip the clock increment on odd G | 0x0204D54C `bl` (was `add r2,r2,#1`) |
| 0x023DFC00-0x023DFD77 | mover at 60 (`caves/mover.s`, fixed offsets): A 0x023DFC00, F 0x023DFC30, H 0x023DFC58, T 0x023DFC80, P 0x023DFCC0, S 0x023DFD00, Y 0x023DFD40 | A 0x02089770, F 0x020897E4/0x020897F0/0x0208980C/0x02089818, H 0x0208A328/0x0208A428, T 0x0202300C, P 0x0207C518, S 0x0208AF78, Y 0x0208981C (all `bl`; originals in `caves/mover.s`) |
Free area: 0x023AA700-0x023DFF00 is zero in states 1-3 and 0x023DFE00 had no writes in 2700 frames of play.
Next caves: below 0x023DFB00 (e.g. from 0x023DFA00 down). 0x023DFB28-0x023DFB2F, 0x023DFB6C-0x023DFB6F and 0x023DFBAC-0x023DFBFF are also free.

## To do
- [x] Find the frame limiter (static; confirm in gameplay)
- [x] Clean states (1-3)
- [x] Confirm 30 fps in gameplay
- [x] Fixed or variable step? Fixed.
- [x] Run speed source (460/step): 2 substeps of 230, scaled by the interval
- [x] Jump and gravity (jump hold boost cave)
- [x] Punch lunge and knockback, touch gestures at 30 Hz (gate30 cave, `punch` OK)
- [x] Mover at 2x (mover cave): `web_pull` OK, thug OK in `launch` / `web_retrieve`
- [ ] Player end position after the launch hit: one extra push-apart substep (px FAIL in `launch`, `web_retrieve`)
- [x] Animations at 2x (anim cave)
- [x] Dodge arc and wind-up (2 codes), state 229; [ ] 448 lasts 3.5 steps vs 2, 480 one step short (`dodge` FAIL)
- [ ] Re-check on the Retroid: animation speed everywhere, launch arc, web pull
- [ ] Damage and enemy attacks in the mission (state 5)
- [ ] State 6: touches ignored for ~35 frames after load at 60 (check whether it happens in normal play)
- [ ] Which setter call (0x02052D58 or 0x02053FD4) enables it in gameplay; global step counter
- [x] Player X and step counter
- [ ] Web-swing test. User note: if Spider-Man is not high enough when swinging, he drops back to the
  ground without finishing the swing animation. A height threshold or timer like this must give the same
  result at 60 (swing from ground, swing after a jump; compare where it ends and whether it completes).

## To do (climbing)
- After the wall jump, hanging upside down at the wall/ceiling corner, the player's Y alternates by 1800
  units on odd steps at 60 (visible few-pixel jitter; stable at 30; present before the clock cave). Probably
  a wall/ceiling contact that only resolves every other step, like the floor contact (cave S). State 10 +
  double-tap Up 12 frames apart reproduces it from frame ~70.
- Other world-update counters in 0x0204D52C are also per step (param+0x18, stat 0x18, +0xB0, countdown
  param+0x1C): check whether any is a mission timer.

## Lessons for this game
<!-- Numbered. What was hard to find and must not be repeated. -->
1. The tutorial waits for touch actions (double-tap to web, swipes to attack); `Emu` has no touch helper,
   use `e.e.input.touch_set_pos(x, y)` / `touch_release()` (see `notes/strip.py`).
2. Only one `Emu` per Python process: creating a second one ends the process without an error.
   Reuse it with `load_state`.
3. Before rescaling anything, check whether the game reads the limiter interval (here 0x02048BA8): it
   was designed for it, so setting the interval to 1 did almost everything.
4. Jump hold boost: a fixed extra of half a 30-fps boost at every hold length points to an onset/offset
   error, not a wrong magnitude. Shortening the window end (first try) only fixed the long hold; the
   fix was delaying the first boost. Measure peak height for several hold lengths, not one.
5. A 1-step tap at 30 equals 2 steps at 60; the game checks "held" on the step after takeoff, so the
   test compares at most 1-orig-step taps for the minimum jump.
6. Combat inputs are touch swipes: `test.py` supports `"touch": [[start, dur, x0, y0, x1, y1]]`.
   Per-object counter [obj+0x134] (>>2 = +1 per step) is NOT interval-scaled; the code divides durations
   by the interval instead, so off-by-one errors on phase starts/ends are the typical leftover.
7. "Phase lasts one substep less" was not a duration: the punch lunge is ended by a collision check
   (push-apart) that runs once per step. At 30 it sees two substeps of motion, so the lunge penetrates
   one substep further. Look for the event that ends a phase (write hook on the velocity, then stack)
   before assuming a timer.
8. Touch gestures are sampled per game step and judged per sample (speed threshold, grace counts,
   smoothing). Rescaling each constant is fragile; running the whole touch pipeline at 30 Hz (sample on
   one parity, gesture manager on the other) reproduces the original exactly, and attacks then start
   on a known parity.
9. A 30 Hz gate needs the step order: an object's check sees the objects updated before it in the same
   step. Measure both parities per object (here player and others need opposite parities); the
   "obvious" uniform parity left the lunge one substep short.
10. Check a gesture is recognized in the ORIGINAL first: 3-4 step swipes are ignored at 30, so a test
    with them compares a punch against nothing. Each tutorial lesson starts paused on its text: tap first.
11. Not everything goes through the substep physics body: launched/pulled characters use the mover
    (obj+0xB4), which runs once per step unscaled. When a whole trajectory plays at 2x, find which
    integrator writes the position (write hook on X/Y, then the function's callers).
12. Check the animation clock early (write hook on the anim time, here anim+0x18 via player+0x130): it
    advanced 1 frame per step unscaled, so every animation and every animation-timed state (web-pull
    wind-up, dodge follow-up 229, hit windows) ran at 2x. Several "durations that do not scale" were this
    one bug. A state that lasts N steps at both rates with no counter compare is probably anim-timed.
13. A once-per-step integrator with a time factor (here the mover) is fixed by halving dt, but then
    sort its inputs: one-shot impulses must be doubled, continuous per-step requests must not. List every
    caller of the "add request" function with lr and classify it. Also check what reads the motion: the
    floor broadphase needed a minimum sink per step (0x28) that a half step no longer reached, and
    semi-implicit Euler at half dt loses a*h^2 per 30-fps step (fixed with v + dv/2 in the position step).
14. Gate parities are a joint tuning: with the animation fix, flipping the touch/gesture parity, the
    push-apart parity or the hit-check parity (alone or together) made `punch`, `launch` or `web_pull`
    worse. Keep gesture odd, player push-apart even, others odd, player hit check even.
15. Random branches diverge at 60 because the RNG is called once per step by many objects: the launch
    attack is rand % 3 (83/84/85). A test that compares a random choice must fix the seed
    (`"poke_on_exec"` in test.py: write the RNG state when the chooser runs, in both runs).
16. Not everything that counts steps is physics: mission timers and periodic ticks (threat meter, 0x020981D0)
    use plain per-step countdowns. Look for meters/timers that must last a real-time duration and measure
    them per real second (`tests/threat.json`). The value can be found by RAM diff over minutes of play
    and confirmed by poking it (the HUD icon reacts; the bar itself is animated toward the value).
17. Look for global step clocks used as "now" (here 0x02137224): one cave on the increment fixes every
    timestamp window at once (input double-taps, AI cooldowns). Measure input windows in real frames: the
    largest gap between two taps that still triggers the move, original vs patch.
18. Before promising smoother animation, check how the model samples time: baked per-frame poses
    (offset = (t >> 2) * size) cannot show more poses than the asset has; keyframed ones interpolate.
