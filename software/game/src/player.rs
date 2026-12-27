//! From switching on to playing: reads the card column by column, shows and
//! sounds it like a tape, then starts what was read.

use crate::card::{self, Column, Copper, Fault, BYTES, COLUMNS};
use crate::chip8::Chip8;

pub const LEFT: u8 = 1;
pub const RIGHT: u8 = 2;
pub const START: u8 = 4;

/// Frames that START has to be held to read the card again.
const AGAIN: u8 = 90;

/// Some cuts make the program flicker. So every light may change four times, and
/// gets one change back every half second: at most three flashes in a second.
const CHANGES: u8 = 4;
const BACK: u32 = 30;

pub enum Stage {
    Reading(usize),
    /// Everything is read: a short pause.
    Read(u8),
    Playing,
    Broken(Fault),
}

pub struct Player {
    pub chip: Chip8,
    pub bytes: [u8; BYTES],
    pub stage: Stage,
    /// The weakest square of the card, and the columns with the samples closest together.
    pub margin: i32,
    pub contrast: i32,
    lights: [u16; 16],
    shown: [u16; 16],
    changes: [u8; 256],
    tone: u16,
    held: u8,
    count: u32,
}

impl Player {
    pub const fn new() -> Self {
        Player { chip: Chip8::new(), bytes: [0; BYTES], stage: Stage::Reading(0), margin: 500, contrast: i32::MAX, lights: [0; 16], shown: [0; 16], changes: [CHANGES; 256], tone: 0, held: 0, count: 0 }
    }

    /// One frame of 1/60 second.
    pub fn frame(&mut self, copper: &mut impl Copper, panel: u8) {
        self.count = self.count.wrapping_add(1);
        self.held = if panel & START != 0 { self.held.saturating_add(1) } else { 0 };
        if self.held == AGAIN {
            (self.stage, self.bytes, self.lights, self.margin, self.contrast) = (Stage::Reading(0), [0; BYTES], [0; 16], 500, i32::MAX);
        }
        self.tone = 0;
        match self.stage {
            Stage::Reading(c) => match card::column(copper, c) {
                Ok(k) => self.column(c, &k),
                Err(f) => self.stage = Stage::Broken(f),
            },
            Stage::Read(n) => {
                self.stage = if n > 0 { Stage::Read(n - 1) } else { Stage::Playing };
                if n == 0 {
                    self.chip.load(&self.bytes, self.count.wrapping_mul(0x9E37_79B9));
                }
            }
            Stage::Playing => {
                let mut keys = 0;
                for (b, k) in [(LEFT, 4), (START, 5), (RIGHT, 6)] {
                    keys |= ((panel & b != 0) as u16) << k;
                }
                self.chip.frame(keys);
                self.lights = self.chip.window();
                self.tone = if self.chip.sound > 0 { 880 } else { 0 };
                if self.chip.stop.is_some() && self.count / 30 % 2 == 0 {
                    // The program makes no sense: the last picture blinks.
                    self.lights = [0; 16];
                }
            }
            Stage::Broken(f) => self.lights = broken(f, self.count),
        }
        self.show();
    }

    fn show(&mut self) {
        let back = (self.count % BACK == 0) as u8;
        for (k, left) in self.changes.iter_mut().enumerate() {
            *left = CHANGES.min(*left + back);
            let (row, bit) = (k / 16, 1 << (k % 16));
            if (self.shown[row] ^ self.lights[row]) & bit != 0 && *left > 0 {
                self.shown[row] ^= bit;
                *left -= 1;
            }
        }
    }

    /// What the program wants to show. `lights` is calmer.
    pub fn wanted(&self) -> &[u16; 16] {
        &self.lights
    }

    fn column(&mut self, c: usize, k: &Column) {
        for (g, b) in k.bytes.iter().enumerate() {
            self.bytes[g * COLUMNS + c] = *b;
        }
        self.margin = self.margin.min(k.margin);
        self.contrast = self.contrast.min(k.one - k.zero);
        // One light more for each column, 16 in a row. The bits themselves would flicker, and that is bad for the eyes.
        self.lights[5 + c / 16] |= 0x8000 >> (c % 16);
        self.tone = 500 + 12 * k.bytes[2] as u16;
        self.stage = if c + 1 < COLUMNS { Stage::Reading(c + 1) } else { Stage::Read(30) };
    }

    pub fn lights(&self) -> &[u16; 16] {
        &self.shown
    }
    /// In hertz, 0 = silence.
    pub fn tone(&self) -> u16 {
        self.tone
    }
}

impl Default for Player {
    fn default() -> Self {
        Self::new()
    }
}

/// A cross, and below it the number of the column as eight dots, blinking.
fn broken(f: Fault, count: u32) -> [u16; 16] {
    let mut l = [0u16; 16];
    for r in 0..9 {
        l[1 + r] = 1 << (11 - r) | 1 << (3 + r);
    }
    let c = match f {
        Fault::Column { column, .. } | Fault::Square { column, .. } => column as u16 + 1,
    };
    if count / 30 % 2 == 0 {
        l[13] = c << 4;
    }
    l
}
