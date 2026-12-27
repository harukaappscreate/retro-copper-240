# Firmware of RETRO COPPER 240

For the ESP32-S3-WROOM-1 N16R8. Rust with esp-hal, no operating system.

**The board has not been manufactured, so this firmware has never run on it. There is no game in it: that is in the copper.**

| | |
|---|---|
| Reading the card, CHIP-8, lights (`../software/game`) | 10 tests pass |
| The pins in `src/wires.rs` against KiCad's netlist (`tools/check_pins.py`) | 23 of 23 |
| Espressif's QEMU, with imitated copper that holds another small program | starts, reads 240 bytes, and plays |
| Real copper, lights, buttons, sounder | **not tested**. Written from the data sheets |

This is an unofficial project, not affiliated with Espressif. No warranty.

## Put it on the board

`dist/retro-copper-240.bin` goes to address `0x0`:

    esptool --chip esp32s3 write-flash 0x0 retro-copper-240.bin

If the computer does not see the board, hold BOOT, press EN, let go of BOOT, and try again.

## What it tells

On the USB port and on GPIO 43 and 44 (115200 baud): whether both LED drivers answer, how many millivolts 0 and 1 are apart, how close the weakest square was to the
middle, and the 240 bytes. If a column cannot be read, its number and the two samples.

## How it works

- 60 times a second: the buttons, then one step of `player.rs` (one column of copper, or one frame of CHIP-8), then the lights if they changed.
- One look at a square: the row goes up, 2 us later the ADC measures, the row goes down, and the ADC measures again. The difference counts. The amplifier needs 60 us between
  the two, because it forgets slowly (10 pF and 2.2 M). All numbers are from the simulation (`../hardware/tools/simulate.py`).
- A square that is not clear is looked at up to 12 times.
- The sounder sits between two pins that always move against each other. In silence both are low, so that no voltage stays on it.

## Build

Needs Rust with the `esp` toolchain ([espup](https://github.com/esp-rs/espup)) and `espflash`.

    ./build.sh               # tests, then dist/retro-copper-240.bin
    BARE=out.bin ./build.sh  # also one for qemu-system-xtensa -M esp32s3

## License

MIT (c) 2026 haruka_apps. The image in `dist/` contains software by others:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and `licenses/`.
