# RETRO COPPER 240 (rev 0.1)

**No chip holds this game. It is the copper on the back.**

![The board with a game on its lights](images/board_3d.jpg)

The back of this board is a card with 80 columns of copper squares. A square is a 1, no square is a 0. Together they are 240 bytes: a complete game in CHIP-8, a
little language for games from the 1970s. Plug in USB-C, and the board feels its own back, square by square. Then you can play what was etched there. The chips know how to read copper and how to run CHIP-8, but not the game.

![The back of the board: 853 gold squares in 80 columns](images/board_back.jpg)

*3D drawings made from the KiCad files, not photos.*

### ▶ [Play it in your browser](https://harukaappscreate.github.io/retro-copper-240/)

[![The board reads its back and plays. Then one square is cut, and the balls never run out](images/playing.gif)](https://harukaappscreate.github.io/retro-copper-240/)

**The page has no game in it either.** It reads `retro-copper-240-GAME.gbl`, the Gerber file a factory needs to etch the back, finds the squares, and plays
what it finds. Drop your own Gerber file there, and it plays yours.

An entry for **Retro Board Jam 2026** (fabPlane) by haruka_apps.

> **This is an unofficial project by one person, not affiliated with fabPlane, Espressif, or IBM.**
> **The board has not been manufactured or tested yet. Reading the copper was only simulated.** Use at your own risk. No warranty.

## Where the idea is from

In the 1960s, the IBM System/360 Model 30 kept its microcode in [cards](https://www.computerhistory.org/revolution/memory-storage/8/264): plastic, of the size of a
punched card, with small metal pads. The machine felt the pads through a thin film, without touching them. A hole from an ordinary card punch cut a pad off, and a 1 became a 0. The design is
described in J. W. Haskell, *Design of a Printed Card Capacitor Read-Only Store*, IBM Journal, March 1966.

This board has the size and the cut corner of such a card, 187.325 x 82.55 mm. A 1 is a square, and a knife can make it a 0.

## Change the game with a knife

In the 1980s you typed a POKE to never lose a life. Here you cut the thin neck below one square. Four are marked on the back:

| | Column, byte | What changes |
|---|---|---|
| **A** | 33, `78` → `68` | You never lose a ball |
| **B** | 8, `03` → `02` | The paddle and the ball are faster |
| **C** | 77, `F0` → `E0` | The paddle has three dots instead of four |
| **D** | 78, `E0` → `C0` | The bricks have two dots instead of three |

There are 773 squares in the game. I cut every one of them on the computer: 193 cuts stop the program, 67 change nothing, 513 make another game. No cut can crash the interpreter: it stops, and the lights blink.

On the page you can cut any square, and mend it again. On the board nobody has tried it.

## The game

A wall of 16 bricks. You have three balls. When the wall is gone, there is a new one, and the game gets faster. The number at the end is what you hit.

| | |
|---|---|
| **LEFT**, **RIGHT** | Move the paddle |
| **START** | Serve. The number shows how many balls are left |
| **START** for 1.5 seconds | Read the copper again |

If a column cannot be read, the lights show a cross, and below it the number of the column in eight dots.

The game is [150 lines of assembly](game/bricks.asm) with comments, 239 bytes, and one byte is free. It uses only 16 x 16 of the 64 x 32 dots of CHIP-8. It plays the same in 16 dialects of CHIP-8 that
I tried, but on another CHIP-8 you see it in the upper left corner.

**Easy on the eyes:** a light changes at most six times in a second, also when a cut makes the program flicker.

## How the board reads copper

    row (back)     ▄▄▄▄▄   a square of 1.4 x 1.85 mm: 0.47 pF to the strip above it. Without the square: 0.06 pF
    0.2 mm         ░░░░░   the board's own glass fibre
    column strip   ▀▀▀▀▀   inner layer, one for each of the 80 columns

1. One of 24 rows goes from 0 to 3.3 V (three 74HC595).
2. A little charge arrives on the strip above, more if there is a square. Five CD74HC4067 choose one of 80 strips.
3. An amplifier (TLV9062 with 10 pF) turns the charge into a voltage, and the ESP32-S3 measures it: about 290 mV for a 1, about 35 mV for a 0 (simulated).
4. Below the 24 rows is one more with all squares, and one with none. **Each column is compared with these two samples of its own**, so the thickness of the board does not matter much.

It should take 1.3 seconds. A light goes on for each column, and the sounder makes a noise like a tape.

**What this means for you:** the squares on the back are bare gold and connected to the chips. Do not lay the board on metal, and do not touch the back while it reads.

## The board

![The front of the board](images/board_front.jpg)

187.325 x 82.55 mm, 1.6 mm, 4 layers, 351 parts, all on the front. Matte black solder mask, white silkscreen, ENIG. No radio is used.

| Layer | |
|---|---|
| Front | Parts and wires |
| Inner 1 | Ground, a few wires |
| Inner 2 | The 80 strips |
| Back | The game |

| Part | What it does |
|---|---|
| 256 x red LED 0603, two IS31FL3733B | The picture |
| ESP32-S3-WROOM-1 N16R8 | Feels the copper, and has the CHIP-8 interpreter |
| 3 x SN74HC595, 5 x CD74HC4067, TLV9062 | Rows, columns, amplifier |
| 3 x C&K PTS645SL43SMTR92 LFS | LEFT, START, RIGHT |
| Same Sky CPT-9019S-SMT-TR | The sounds |
| USB-C, fuse, two protection parts, AP2112K | 5 V and 3.3 V, the same circuit as in [retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k) |

| GPIO | |
|---|---|
| 4 | The amplifier (ADC) |
| 6, 7, 15, 16 / 17, 18, 8, 9, 10 | Columns: which of 16 / which of five switches |
| 14, 21, 47 / 48, 38 | Rows: data, clock, latch / the two samples, 1 and 0 |
| 11, 12, 13 | The LED drivers: I2C, on |
| 5, 39, 40 | LEFT, START, RIGHT |
| 41, 42 | Both ends of the sounder |
| 0, 19, 20, 43, 44 | BOOT, USB, serial port on the test points |

## Building one

Nobody has built it yet, so take this as the plan.

1. **Order the board with assembly.** `hardware/manufacturing/retro-copper-240_gerbers.zip`: 4 layers, 187.325 x 82.55 mm, 1.6 mm, ENIG finish, smallest hole 0.2 mm,
   **matte black** solder mask, white silkscreen. Order of the layers: `F_Cu`, `GND`, `COLUMNS`, `GAME`. **About 0.2 mm between `COLUMNS` and `GAME`** (0.17 to 0.24 mm were simulated).
   Parts are in `..._bom.csv`, with a shop and a link for each, their places in `..._positions.csv`. One side only.
2. **Write this into the notes of the order:** *"The copper squares on the back are data, not a mistake. Please do not add, remove, connect or repair any copper on the
   bottom layer, no copper balancing, and add no text to it."*
   `WayWayWay` is printed at the lower edge of the back. PCBWay puts the order number there if you choose "Specify a location". With another factory, choose "no number".
3. **Stand it on nylon,** four M2.5 standoffs, not on metal.
4. **Check the power first.** Plug in USB-C and measure 5V and 3V3 against GND at the test points.
5. **Firmware:** write `firmware/dist/retro-copper-240.bin` to address `0x0` ([how](firmware/README.md#put-it-on-the-board)). On the serial port it tells how far 0 and 1 are apart, and which bytes it read.

## What has been checked, and what has not

| | |
|---|---|
| Schematic and board in KiCad 10.0.9 ([reports](hardware/checks)) | 0 errors, 0 warnings, 0 unconnected |
| The finished Gerber file of the back, read by the page and by a script | All 240 bytes are the same as `game/bricks.bin` |
| The game is not in the firmware, and not in the program of the page | Searched for it in both files: not there |
| Reading one column in ngspice, with capacitors out of the drawing | 292 mV for a 1, 35 mV for a 0. In the worst of nine cases 239 and 28 mV |
| The program that decides, with noise of up to 60 mV | All 240 bytes right. It notices a dead column, and a square that is cut only halfway |
| The game in the program of the board, two minutes with a player that sees only the lights | Plays, and draws nothing outside of the 16 x 16 lights |
| All 773 cuts | None can crash the interpreter. No light changes more than six times in a second |
| The pins of the firmware against the schematic | 23 of 23 |
| The firmware in Espressif's QEMU, with imitated copper and another small program | starts, reads, and plays |
| Silkscreen against pads, holes and openings of the solder mask, both sides | at least 0.155 mm apart (PCBWay asks for 0.15 mm) |
| Parts, looked up on 2026-12-27 | Every part was in stock somewhere, for at least five boards |
| **The board: power, lights, buttons, sound** | **not made, not tested** |
| **Reading real copper** | **not tested, only simulated.** Noise of the lights and of USB is not in the simulation |
| **Cutting a real neck** | **not tested** |

## Is it new?

Storing a program in the shape of copper is old. Besides IBM's cards, the HP 9100A calculator of 1968 had a [ROM that was a circuit board](https://www.hpmuseum.org/tech9100.htm). Newer: a [ROM of diodes for the Atari 2600](https://forums.atariage.com/topic/226940-diode-matrix-rom-for-atari-2600/).

When I searched on 2026-12-27, in English and Japanese, I found no board with a playable game in the pattern of its own copper that it reads and plays by itself. I may have missed one.

## Files

| Folder | |
|---|---|
| [game](game) | The game: source, listing, 239 bytes, and the tools for it |
| [hardware](hardware) | KiCad project (made with KiCad 7, checked with KiCad 10), [schematic as PDF](hardware/retro-copper-240-schematic.pdf), `manufacturing/` with Gerbers, parts list and positions, [checks](hardware/checks), and the [scripts](hardware/tools) that made it |
| [software](software) | Reading the card, and the CHIP-8, in Rust. The page and the firmware both use it |
| [firmware](firmware) | Source for the ESP32-S3, how to build, and `dist/` with the file to flash |
| [docs](docs) | The page |

**Your own game on the back:** replace `game/bricks.bin` with a program of up to 240 bytes that keeps to the upper left 16 x 16 dots. The holes of the board sit between the squares of *this* game, so the wires
have to be found again. A script does it, and it worked with 240 random bytes: [how](hardware/tools). For the page and for a first try, it is enough to change the squares in KiCad and plot the back.

## How AI was used

An AI assistant, **Claude** (Anthropic), did the design work and wrote the code. I asked it for ideas and chose this one, the name and the game, and ran the checks in KiCad 10 on my computer.
Another AI chat added two thoughts, CHIP-8 and the marked squares to cut, and looked up shops, stock and history.

- Claude read the data sheets, picked parts, wrote the scripts that make the schematic, the board and the Gerber files (`hardware/tools`), and a router for the wires.
- It wrote the game in CHIP-8, the interpreter and the firmware in Rust, the page and the tests.

What we learned:

- A sample of 1 and of 0 in every column is worth two rows. Without them, the thickness of the glass fibre would have to be known.
- The strips had been wires at first. KiCad then sees 80 loose ends. As filled areas they are clean.
- While the board reads, the lights showed the bits at first. That flickered too much, so now one light goes on for each column.

## License

MIT (c) 2026 haruka_apps. Parts by others: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

IBM and System/360 are trademarks of IBM. Other names belong to their owners as well. They are used here only to say what is meant.
