# tools

The scripts that made this board. They were written for KiCad 7.0.11 on Linux (`pcbnew`, `kicad-cli`), with NumPy, Shapely, OpenCV, ngspice and a C++ compiler, and run in
this folder. `make_all.sh` makes everything in `../` again. Comments are in Japanese.

1. `design.py`: every part, what it is wired to, and where it is. It reads `../../game/bricks.bin`, and `bit(row, column)` says where a square is. The rest is made from this file.
2. `make_3d.py`, `make_lib.py`: 3D shapes, and the library `../lib` with a copy of every symbol and footprint of the board, so that it looks the same in each version of KiCad.
   The card itself is one footprint, `CopperCard_240`.
3. `check.py`: does every pin exist, is every net used twice?
4. `make_sch.py`: the schematic, one page for each block (`run_sch.sh`). `netcmp.py` compares its netlist with `design.py`.
5. `place.py`: whether anything overlaps.
6. `fixed.py`: all wires that follow a rule: the lights, the rows and columns of the card, the way out of the LED drivers. `fixcheck.py` looks at the gaps between them.
7. `route_prep.py`, `route.cpp`: the router for the rest, on the front and the first inner layer (`run_route.sh`). `route_best.txt` and `route_best.json` are its result.
8. `make_pcb.py` puts it all into the board, with the silkscreen (`silk.py`). `fill.py` fills the areas, ties the ground together and runs KiCad's design rule check. `stackup.py`: layers and colours.
9. `orient.py`, `pcbcheck.py`: read the finished board again: polarity, every pad against `design.py`, and the 240 bytes out of the copper of the back. `silkgap.py`: is the
   silkscreen at least 0.15 mm away from every opening of the solder mask?
10. `fab.py`: Gerber and drill files, parts list with shops (`sources.csv`), positions, and the table of the columns for the firmware. `make_lit.py`: a copy of the board for the 3D pictures, with lights
    that are on.
11. `simulate.py`: one column in ngspice.

**Another game:** replace `../../game/bricks.bin` and take the marks out of `CUTS` in `design.py`. Some holes sit where this game has no square, so run `run_route.sh` first and `make_all.sh` after that.
The router takes some minutes for each try and keeps the shortest one without conflicts. `fill.py` prints how many violations KiCad still finds. I tried it with 240 random bytes: the second try had no conflicts, and KiCad 7 found 0 violations.

`from_my_earlier_boards/` holds the footprint of the ESP32-S3 module from [retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k). It starts from KiCad's library.
`haruka_apps_8.bdf` is [my font](https://github.com/harukaappscreate/haruka-apps-font).
