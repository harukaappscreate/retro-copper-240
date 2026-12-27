#!/usr/bin/env python3
"""What happens if one square is cut? cuts.py [all]
Plays the game with every single square cut (a 1 becomes a 0) and compares it with the game as it is: once with a player that follows the
ball, once with one that never moves. `all` prints every cut that still plays. hardware/tools/design.py has the four that are marked on the board.
Copyright (c) 2026 haruka_apps. MIT License."""
import itertools, os, random, sys
import asm
from chip8 import C8, bot

HERE = os.path.dirname(os.path.abspath(__file__))
code, rows, _ = asm.assemble(open(HERE + '/bricks.asm').read())
rom = bytes(code) + bytes(240 - len(code))
line = {pc - 0x200 + k: text.strip() for pc, b, text in rows for k in range(len(b))}


def play(rom, skill, seconds, **dialect):
    c, r = C8(rom, seed=5, **dialect), random.Random(9)
    hits, games, last, still, picture = [], 0, 0, 0, None
    for f in range(60 * seconds):
        bot(c, skill, r)
        c.frame()
        score = c.v[7]
        hits += [f] if score > last else []
        games += score < last
        last = score
        p = tuple(map(tuple, c.g[:16]))
        still = still + 1 if p == picture else 0
        picture = p
        if c.bad or still > 400:
            return dict(stops=True)
    return dict(stops=False, hits=len(hits), third=hits[2] if len(hits) > 2 else None, games=games, out=c.out, balls=c.v[8], bricks=sum(map(sum, c.g[:9])), paddle=sum(c.g[15]))


good, lazy = play(rom, 1, 60), play(rom, 0, 100)
print(len(code), 'bytes. A player who follows the ball, 60 seconds:', good)
same = all(play(rom, 1, 60, shift=a, inc=b, vfreset=c, clip=d) == good for a, b, c, d in itertools.product((False, True), repeat=4))
print('the same in all 16 dialects:', same)
stop = nothing = 0
for i, b in itertools.product(range(240), range(8)):
    if not rom[i] >> (7 - b) & 1:
        continue
    m = bytearray(rom)
    m[i] ^= 128 >> b
    g = play(m, 1, 60)
    if g['stops']:
        stop += 1
        continue
    z = play(m, 0, 100)
    nothing += (g, z) == (good, lazy)
    if 'all' in sys.argv and (g, z) != (good, lazy) and not z['stops']:
        print(f"column {i % 80 + 1:2} group {i // 80 + 1} square {b + 1}  {rom[i]:02X} > {m[i]:02X}  {line.get(i, '')[:46]:46}", 'balls never end' if z['games'] == 0 else '', g)
total = sum(bin(x).count('1') for x in rom)
print(f'{total} squares: {stop} cuts stop the program, {nothing} change nothing, {total - stop - nothing} change the game')
