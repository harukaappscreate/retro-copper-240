//! CHIP-8, the small language for games of 1977, as an interpreter.
//! A program out of copper can be anything: a square may be cut, or read
//! wrongly. So nothing in here can crash; a program that makes no sense stops.

/// The digits 0 to F, 4 x 5 dots.
const FONT: [u8; 80] = [
    0xF0, 0x90, 0x90, 0x90, 0xF0, 0x20, 0x60, 0x20, 0x20, 0x70, 0xF0, 0x10, 0xF0, 0x80, 0xF0, 0xF0, 0x10, 0xF0, 0x10, 0xF0,
    0x90, 0x90, 0xF0, 0x10, 0x10, 0xF0, 0x80, 0xF0, 0x10, 0xF0, 0xF0, 0x80, 0xF0, 0x90, 0xF0, 0xF0, 0x10, 0x20, 0x40, 0x40,
    0xF0, 0x90, 0xF0, 0x90, 0xF0, 0xF0, 0x90, 0xF0, 0x10, 0xF0, 0xF0, 0x90, 0xF0, 0x90, 0x90, 0xE0, 0x90, 0xE0, 0x90, 0xE0,
    0xF0, 0x80, 0x80, 0x80, 0xF0, 0xE0, 0x90, 0x90, 0x90, 0xE0, 0xF0, 0x80, 0xF0, 0x80, 0xF0, 0xF0, 0x80, 0xF0, 0x80, 0x80,
];
const DIGITS: usize = 0x050;
const START: u16 = 0x200;
/// Instructions in one frame of 1/60 second. The machines of 1977 did about 9. The game waits by
/// its timer, so more of them do not make it faster, but the picture no longer flickers.
pub const PACE: u32 = 100;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Stop {
    /// Not an instruction. The address.
    Nonsense(u16),
    /// More than 16 calls inside each other, or a return without a call.
    Stack(u16),
}

pub struct Chip8 {
    mem: [u8; 4096],
    pub v: [u8; 16],
    i: u16,
    pub pc: u16,
    stack: [u16; 16],
    depth: usize,
    delay: u8,
    pub sound: u8,
    /// Bit 63 of a row is its left end.
    pub picture: [u64; 32],
    /// The key that went down while the program waits for one.
    held: Option<u8>,
    seed: u32,
    pub stop: Option<Stop>,
}

impl Chip8 {
    pub const fn new() -> Self {
        Chip8 { mem: [0; 4096], v: [0; 16], i: 0, pc: START, stack: [0; 16], depth: 0, delay: 0, sound: 0, picture: [0; 32], held: None, seed: 1, stop: None }
    }

    /// Everything from the beginning, with this program.
    pub fn load(&mut self, program: &[u8], seed: u32) {
        *self = Chip8::new();
        self.seed = seed | 1;
        self.mem[DIGITS..DIGITS + 80].copy_from_slice(&FONT);
        let room = &mut self.mem[START as usize..];
        let n = program.len().min(room.len());
        room[..n].copy_from_slice(&program[..n]);
    }

    fn at(&self, a: u16) -> u8 {
        self.mem[a as usize & 0xFFF]
    }

    /// 1/60 second. Bit k of `keys` is key k.
    pub fn frame(&mut self, keys: u16) {
        self.delay = self.delay.saturating_sub(1);
        self.sound = self.sound.saturating_sub(1);
        for _ in 0..PACE {
            if self.stop.is_some() || !self.step(keys) {
                break;
            }
        }
    }

    /// One instruction. False: it waits for a key.
    fn step(&mut self, keys: u16) -> bool {
        let here = self.pc;
        let op = (self.at(here) as u16) << 8 | self.at(here.wrapping_add(1)) as u16;
        self.pc = here.wrapping_add(2) & 0xFFF;
        let (x, y) = ((op >> 8 & 15) as usize, (op >> 4 & 15) as usize);
        let (n, nn, nnn) = (op & 15, op as u8, op & 0xFFF);
        let (vx, vy) = (self.v[x], self.v[y]);
        let mut skip = false;
        match (op >> 12, n) {
            (0, _) if op == 0x00E0 => self.picture = [0; 32],
            (0, _) if op == 0x00EE => match self.depth.checked_sub(1) {
                Some(d) => (self.depth, self.pc) = (d, self.stack[d]),
                None => self.stop = Some(Stop::Stack(here)),
            },
            (1, _) => self.pc = nnn,
            (2, _) if self.depth == 16 => self.stop = Some(Stop::Stack(here)),
            (2, _) => {
                self.stack[self.depth] = self.pc;
                self.depth += 1;
                self.pc = nnn;
            }
            (3, _) => skip = vx == nn,
            (4, _) => skip = vx != nn,
            (5, 0) => skip = vx == vy,
            (6, _) => self.v[x] = nn,
            (7, _) => self.v[x] = vx.wrapping_add(nn),
            (8, 0) => self.v[x] = vy,
            (8, 1) => self.v[x] |= vy,
            (8, 2) => self.v[x] &= vy,
            (8, 3) => self.v[x] ^= vy,
            (8, 4) => self.flagged(x, vx.overflowing_add(vy), false),
            (8, 5) => self.flagged(x, vx.overflowing_sub(vy), true),
            (8, 7) => self.flagged(x, vy.overflowing_sub(vx), true),
            (8, 6) => self.flagged(x, (vy >> 1, vy & 1 != 0), false),
            (8, 14) => self.flagged(x, (vy << 1, vy & 128 != 0), false),
            (9, 0) => skip = vx != vy,
            (10, _) => self.i = nnn,
            (11, _) => self.pc = nnn.wrapping_add(self.v[0] as u16) & 0xFFF,
            (12, _) => {
                self.seed ^= self.seed << 13;
                self.seed ^= self.seed >> 17;
                self.seed ^= self.seed << 5;
                self.v[x] = (self.seed >> 11) as u8 & nn;
            }
            (13, _) => {
                let (left, top) = (vx as u32 & 63, vy as usize & 31);
                let mut hit = false;
                for r in 0..(n as usize).min(32 - top) {
                    let dots = (self.at(self.i.wrapping_add(r as u16)) as u64) << 56 >> left;
                    hit |= self.picture[top + r] & dots != 0;
                    self.picture[top + r] ^= dots;
                }
                self.v[15] = hit as u8;
            }
            (14, _) if nn == 0x9E => skip = keys >> (vx & 15) & 1 != 0,
            (14, _) if nn == 0xA1 => skip = keys >> (vx & 15) & 1 == 0,
            (15, _) => match nn {
                0x07 => self.v[x] = self.delay,
                0x0A => match self.held {
                    Some(k) if keys >> k & 1 == 0 => {
                        self.v[x] = k;
                        self.held = None;
                    }
                    held => {
                        self.held = held.or((keys != 0).then(|| keys.trailing_zeros() as u8));
                        self.pc = here;
                        return false;
                    }
                },
                0x15 => self.delay = vx,
                0x18 => self.sound = vx,
                0x1E => self.i = self.i.wrapping_add(vx as u16) & 0xFFF,
                0x29 => self.i = (DIGITS + 5 * (vx & 15) as usize) as u16,
                0x33 => {
                    for (k, d) in [vx / 100, vx / 10 % 10, vx % 10].into_iter().enumerate() {
                        self.mem[(self.i as usize + k) & 0xFFF] = d;
                    }
                }
                0x55 | 0x65 => {
                    for k in 0..=x {
                        let a = (self.i as usize + k) & 0xFFF;
                        if nn == 0x55 {
                            self.mem[a] = self.v[k];
                        } else {
                            self.v[k] = self.mem[a];
                        }
                    }
                    self.i = (self.i + x as u16 + 1) & 0xFFF;
                }
                _ => self.stop = Some(Stop::Nonsense(here)),
            },
            _ => self.stop = Some(Stop::Nonsense(here)),
        }
        if skip {
            self.pc = self.pc.wrapping_add(2) & 0xFFF;
        }
        true
    }

    fn flagged(&mut self, x: usize, (value, flag): (u8, bool), turned: bool) {
        self.v[x] = value;
        self.v[15] = (flag != turned) as u8;
    }

    /// The upper left 16 x 16 dots, bit 15 of a row is its left end.
    pub fn window(&self) -> [u16; 16] {
        core::array::from_fn(|r| (self.picture[r] >> 48) as u16)
    }
}

impl Default for Chip8 {
    fn default() -> Self {
        Self::new()
    }
}
