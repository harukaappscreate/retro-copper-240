# The game

239 bytes of CHIP-8. On the board they are not a file but copper.

| File | |
|---|---|
| `bricks.asm` | The source |
| `bricks.bin` | The 239 bytes. `hardware/tools/design.py` makes the squares out of them |
| `bricks.lst` | Address, bytes and line |
| `asm.py` | The assembler: `python3 asm.py bricks.asm bricks.bin` |
| `cuts.py`, `chip8.py` | Cuts every one of the 773 squares, one at a time, plays, and counts what happened (about a minute) |

One column of the card is one byte, its highest bit on top. The first 80 bytes are the upper eight rows, then the middle eight, then the lower eight. The last byte is free, so column 80 of the lower rows is empty.
