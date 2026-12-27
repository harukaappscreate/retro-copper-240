//! RETRO COPPER 240: the firmware.
//!
//! 60 times a second: look at the buttons, do one step (read one column of
//! copper, or run the CHIP-8 for one frame), show 16 x 16 lights. All of that
//! is in ../software/game, the same as on the page. There is no game in this
//! program. It is in the copper.
//!
//! What it does is told as text, on the USB port and on GPIO 43 and 44
//! (115200 baud): how far apart 0 and 1 were, and the bytes that were read.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]
#![no_main]

mod serial;
#[cfg_attr(feature = "bare", allow(dead_code))]
mod wires;

use copper::card::{COLUMNS, Fault};
use copper::player::{Player, Stage};
use core::fmt::Write as _;
use esp_hal::clock::CpuClock;
use esp_hal::main;
use esp_hal::time::Instant;
use serial::Serial;

esp_bootloader_esp_idf::esp_app_desc!();

const FRAME: u64 = 1_000_000 / 60;
static mut PLAYER: Player = Player::new();

fn now() -> u64 {
    Instant::now().duration_since_epoch().as_micros()
}

#[main]
fn main() -> ! {
    let p = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    let _ = write!(out, "\nRETRO COPPER 240 {}\n", env!("CARGO_PKG_VERSION"));

    #[cfg(not(feature = "bare"))]
    let (mut card, mut lights, mut sounder, buttons) = {
        let lights = wires::Lights::new(wires::LedPins { i2c: p.I2C0, sda: p.GPIO11, scl: p.GPIO12, on: p.GPIO13 });
        let _ = writeln!(out, "LED drivers answer: {:?}", lights.alive);
        let card = wires::Card::new(wires::CopperPins {
            adc: p.ADC1,
            read: p.GPIO4,
            sel0: p.GPIO6,
            sel1: p.GPIO7,
            sel2: p.GPIO15,
            sel3: p.GPIO16,
            en1: p.GPIO17,
            en2: p.GPIO18,
            en3: p.GPIO8,
            en4: p.GPIO9,
            en5: p.GPIO10,
            data: p.GPIO14,
            clock: p.GPIO21,
            latch: p.GPIO47,
            one: p.GPIO48,
            zero: p.GPIO38,
        });
        (card, lights, wires::Sounder::new(p.RMT, p.GPIO41, p.GPIO42), wires::Buttons::new(p.GPIO5, p.GPIO40, p.GPIO39))
    };
    #[cfg(feature = "bare")]
    let mut card = bare::Card;

    // SAFETY: there is only this one loop.
    let player = unsafe { &mut *core::ptr::addr_of_mut!(PLAYER) };
    let (mut next, mut told, mut longest, mut frames) = (now(), u32::MAX, 0, 0u32);
    let mut last = [0u16; 16];
    loop {
        let begin = now();
        #[cfg(not(feature = "bare"))]
        let panel = buttons.pressed();
        #[cfg(feature = "bare")]
        let panel = 0;
        player.frame(&mut card, panel);
        #[cfg(not(feature = "bare"))]
        {
            lights.show(player.lights());
            sounder.play(player.tone());
        }
        longest = longest.max((now() - begin) as u32);
        tell(&mut out, player, &mut told);
        frames += 1;
        if cfg!(feature = "bare") && *player.lights() != last && frames % 30 == 0 {
            last = *player.lights();
            picture(&mut out, &last);
        }
        if frames % 600 == 0 {
            let _ = writeln!(out, "the longest of 600 frames took {longest} us of {FRAME}");
            longest = 0;
        }
        next += FRAME;
        if now() > next + 5 * FRAME {
            next = now();
        }
        while now() < next {
            out.send();
        }
    }
}

/// Once for every change of the stage.
fn tell(out: &mut Serial, p: &Player, told: &mut u32) {
    let k = match p.stage {
        Stage::Reading(_) => 0,
        Stage::Read(_) => 1,
        Stage::Playing => 2 + p.chip.stop.is_some() as u32,
        Stage::Broken(_) => 4,
    };
    if core::mem::replace(told, k) == k {
        return;
    }
    let _ = match p.stage {
        Stage::Reading(_) => writeln!(out, "reads the copper"),
        Stage::Read(_) => {
            let _ = writeln!(out, "240 bytes. 0 and 1 are {} mV apart or more, the weakest square is {} of 500 away from the middle", p.contrast, p.margin);
            for line in p.bytes.chunks(COLUMNS / 4) {
                for b in line {
                    let _ = write!(out, "{b:02X} ");
                }
                let _ = writeln!(out);
            }
            Ok(())
        }
        Stage::Playing => match p.chip.stop {
            None => writeln!(out, "plays"),
            Some(s) => writeln!(out, "the program makes no sense: {s:X?}"),
        },
        Stage::Broken(Fault::Column { column, one, zero }) => writeln!(out, "column {}: the samples of 1 and 0 are {one} and {zero} mV", column + 1),
        Stage::Broken(Fault::Square { row, column, between }) => writeln!(out, "row {}, column {}: neither 1 nor 0 ({between} of 1000)", row + 1, column + 1),
    };
}

#[cfg_attr(not(feature = "bare"), allow(dead_code))]
fn picture(out: &mut Serial, rows: &[u16; 16]) {
    let _ = writeln!(out);
    for r in rows {
        for x in (0..16).rev() {
            let _ = out.write_str(if r >> x & 1 != 0 { "##" } else { " ." });
        }
        let _ = writeln!(out);
    }
}

/// An ESP32-S3 without the board.
#[cfg(feature = "bare")]
mod bare {
    use copper::card::{Copper, COLUMNS, ONE, ZERO};

    /// Shows the digits 0 to F, one after another. Not the game of the board.
    const DIGITS: [u8; 24] = [
        0x60, 0x00, 0x61, 0x06, 0x62, 0x05, 0x00, 0xE0, 0xF0, 0x29, 0xD1, 0x25, 0x63, 0x1E, 0xF3, 0x15, 0xF3, 0x07, 0x33, 0x00, 0x12, 0x10, 0x70, 0x01,
    ];
    const END: [u8; 2] = [0x12, 0x06];

    pub struct Card;
    impl Copper for Card {
        fn look(&mut self, row: usize, column: usize) -> i32 {
            let on = match row {
                ONE => true,
                ZERO => false,
                r => {
                    let a = r / 8 * COLUMNS + column;
                    let b = DIGITS.get(a).or(END.get(a.wrapping_sub(DIGITS.len())));
                    b.is_some_and(|b| b >> (7 - r % 8) & 1 != 0)
                }
            };
            if on { 292 } else { 35 }
        }
    }
}

#[panic_handler]
fn panic(info: &core::panic::PanicInfo) -> ! {
    // SAFETY: nothing else runs any more.
    let p = unsafe { esp_hal::peripherals::Peripherals::steal() };
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    loop {
        let _ = writeln!(out, "\n*** PANIC: {info}");
        let t = now();
        while now() - t < 2_000_000 {
            out.send();
        }
    }
}
