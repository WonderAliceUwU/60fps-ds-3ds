# Physics: findings (no$gba, jump tutorial)

Early notes from the Windows work. Superseded in part by `windows_history.md`.

- Words that drop by 921 per step when jumping (no$gba RAM): 0x0229BA3C, 0x022A529C, 0x022B25F8.
- Write breakpoint on [022A529C] hits at 0x02087CAC (copies r5->r7 inside 0x02087C0C = collision test,
  returns the input position).
- Active caller: 0x02070E6C, inside 0x02070A5C = MoveWithCollision(this=r0, pos*=r1, delta*=r2). Computes
  new_pos = pos + delta and checks collision. It is the shared integrator.
- 0x02070A5C is called by 0x020708E4 (inside 0x0207069C) and 0x02072F08.
- Pending at the time: where delta (speed) comes from and where gravity is applied. To keep the
  trajectory at 60 updates/s, both delta/2 AND gravity/2 are needed.
- Careful: running/hitting already use the animation dt (patched); don't halve their delta again.
- Tab = jump in no$gba. Live no$gba RAM: 0x7f19100 (changes on every launch).

## Update (second round)
- Halving delta in 0x02070A5C does NOT change the jump (steps stay at -921): that path carries
  animation movement, not falling.
- The jump: vertical speed v0 ~ 14745-g (3.6 in fixed point) and v -= 921 per update; y += v.
  921 = gravity per update (confirmed).
- Putting 230 into the 921 literals [0x2070A40 (not the hero's), 0x2093BBC, 0x209569C, 0x20A1C68,
  0x20ADA18, 0x20B0978, 0x20B2080] changes the step to 230 -> one of them is the hero's gravity (bisect).
- v0 is not a literal, nor 0x3999 in code; 0x0211A5D4 (=0x399A) is NOT v0 (poke had no effect). v0 still
  to be located (to halve it). Recipe at 60 Hz: g/4, v0/2.
