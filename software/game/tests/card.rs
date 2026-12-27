use copper::card::{self, place, Copper, Fault, BYTES, COLUMNS, ONE, ZERO};
use copper::chip8::{Chip8, Stop};
use copper::player::{Player, Stage, LEFT, RIGHT, START};

const GAME: &[u8] = include_bytes!("../../../game/bricks.bin");

fn full() -> [u8; BYTES] {
    let mut g = [0; BYTES];
    g[..GAME.len()].copy_from_slice(GAME);
    g
}

/// Copper with noise. The numbers are those of hardware/tools/simulate.py.
struct Fake {
    bytes: [u8; BYTES],
    one: i32,
    zero: i32,
    noise: i32,
    seed: u32,
    dead: Option<usize>,
}
impl Fake {
    fn new() -> Self {
        Fake { bytes: full(), one: 292, zero: 35, noise: 0, seed: 7, dead: None }
    }
}
impl Copper for Fake {
    fn look(&mut self, row: usize, column: usize) -> i32 {
        let on = match row {
            ONE => true,
            ZERO => false,
            r => self.bytes[r / 8 * COLUMNS + column] >> (7 - r % 8) & 1 != 0,
        };
        self.seed = self.seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        let n = (self.seed >> 16) as i32 % (2 * self.noise + 1) - self.noise;
        // no two columns are alike
        let k = 90 + (column * 7 % 21) as i32;
        if self.dead == Some(column) { n } else { (if on { self.one } else { self.zero }) * k / 100 + n }
    }
}

#[test]
fn places() {
    assert_eq!(place(0, 0), (0, 0));
    assert_eq!(place(79, 7), (7, 79));
    assert_eq!(place(80, 0), (8, 0));
    assert_eq!(place(239, 7), (23, 79));
}

#[test]
fn reads_what_is_there() {
    // up to noise of 60 mV in every single look, and with a weak or a strong amplifier
    for (one, zero, noise) in [(292, 35, 0), (292, 35, 60), (239, 28, 40), (344, 41, 60), (120, 14, 15), (900, 108, 100)] {
        let mut f = Fake { one, zero, noise, ..Fake::new() };
        assert_eq!(card::read(&mut f, |_, _| ()), Ok(full()), "{one} {zero} {noise}");
    }
}

#[test]
fn notices_a_dead_column() {
    let mut f = Fake { dead: Some(33), noise: 5, ..Fake::new() };
    assert!(matches!(card::read(&mut f, |_, _| ()), Err(Fault::Column { column: 33, .. })));
    let mut f = Fake { one: 0, zero: 0, noise: 5, ..Fake::new() };
    assert!(matches!(card::read(&mut f, |_, _| ()), Err(Fault::Column { column: 0, .. })));
}

#[test]
fn notices_half_a_square() {
    struct Half(Fake);
    impl Copper for Half {
        fn look(&mut self, row: usize, column: usize) -> i32 {
            if (row, column) == (3, 5) { (self.0.look(ONE, 5) + self.0.look(ZERO, 5)) / 2 } else { self.0.look(row, column) }
        }
    }
    assert!(matches!(card::read(&mut Half(Fake::new()), |_, _| ()), Err(Fault::Square { row: 3, column: 5, .. })));
}

/// Looks only at the lights, like a person.
fn follow(l: &[u16; 16]) -> u8 {
    if (9..15).map(|y| l[y].count_ones()).sum::<u32>() != 1 {
        return 0; // the number of balls is shown: it waits for a key
    }
    let ball = (9..15).rev().find(|&y| l[y] != 0).map(|y| l[y].leading_zeros() as i32);
    match (ball, l[15]) {
        (Some(x), b) if b != 0 => {
            let m = (b.leading_zeros() as i32 + 15 - b.trailing_zeros() as i32) / 2;
            if x < m { LEFT } else if x > m + 1 { RIGHT } else { 0 }
        }
        _ => 0,
    }
}

fn play(bytes: [u8; BYTES], frames: u32, skill: bool) -> (Player, Fake, u32, u32) {
    let (mut p, mut f) = (Player::new(), Fake { bytes, noise: 20, ..Fake::new() });
    let (mut best, mut games, mut last) = (0, 0, 0);
    for t in 0..frames {
        let mut keys = if skill { follow(p.lights()) } else { 0 };
        if t % 24 < 6 {
            keys |= START;
        }
        p.frame(&mut f, keys);
        if let Stage::Playing = p.stage {
            let s = p.chip.v[7] as u32;
            games += (s < last) as u32;
            last = s;
            best = best.max(s);
        }
    }
    (p, f, best, games)
}

#[test]
fn starts_and_plays() {
    let (p, _, best, _) = play(full(), 60 * 120, true);
    assert!(matches!(p.stage, Stage::Playing), "still not playing");
    assert_eq!(p.chip.stop, None);
    assert_eq!(p.bytes, full());
    assert!(best >= 16, "only {best} bricks in two minutes");
    assert!(p.picture_inside());
}

trait Inside {
    fn picture_inside(&self) -> bool;
}
impl Inside for Player {
    /// Nothing may be drawn where the board has no lights.
    fn picture_inside(&self) -> bool {
        self.chip.picture.iter().enumerate().all(|(y, r)| if y < 16 { r << 16 == 0 } else { *r == 0 })
    }
}

/// The squares with a mark on the back.
#[test]
fn a_knife_changes_the_game() {
    let cut = |byte: usize, bit: usize| {
        let mut b = full();
        assert_ne!(b[byte] & 128 >> bit, 0, "there is no square");
        b[byte] ^= 128 >> bit;
        b
    };
    // without moving the paddle, three balls are lost quickly
    assert!(play(full(), 60 * 100, false).3 > 3);
    // A: the number of balls never goes down to 0
    let (p, _, best, games) = play(cut(192, 3), 60 * 100, false);
    assert_eq!((games, p.chip.stop), (0, None), "{best}");
    // B: faster
    let hits = |b| play(b, 60 * 30, true).2;
    assert!(hits(cut(7, 7)) > hits(full()));
    // C and D: the shapes
    assert_eq!(play(cut(236, 3), 60 * 20, true).0.chip.picture[15].count_ones(), 3);
    assert!(play(cut(237, 2), 60 * 120, true).2 >= 8);
}

#[test]
fn no_cut_can_crash_it() {
    for byte in 0..BYTES {
        for bit in 0..8 {
            let mut b = full();
            b[byte] ^= 128 >> bit;
            play(b, 60 * 4, true);
        }
    }
}

#[test]
fn nonsense_stops() {
    let mut c = Chip8::new();
    c.load(&[0x12, 0x02, 0xFF, 0xFF], 1);
    c.frame(0);
    assert_eq!(c.stop, Some(Stop::Nonsense(0x202)));
    c.load(&[0x22, 0x00], 1);
    for _ in 0..3 {
        c.frame(0);
    }
    assert_eq!(c.stop, Some(Stop::Stack(0x200)));
}

/// Arithmetic with its flags, against sums done here.
#[test]
fn flags() {
    for (op, f) in [
        (4, (|a: u8, b: u8| (a.wrapping_add(b), a as u16 + b as u16 > 255)) as fn(u8, u8) -> (u8, bool)),
        (5, |a, b| (a.wrapping_sub(b), a >= b)),
        (7, |a, b| (b.wrapping_sub(a), b >= a)),
    ] {
        for a in (0..=255).step_by(5) {
            for b in (0..=255).step_by(3) {
                let mut c = Chip8::new();
                c.load(&[0x61, a, 0x62, b, 0x81, 0x20 | op, 0x12, 0x06], 1);
                c.frame(0);
                assert_eq!((c.v[1], c.v[15] != 0), f(a, b), "{op} {a} {b}");
            }
        }
    }
}

/// How often a light changes within one second, at most, and in how many frames the lights are not what the program wants.
fn flicker(bytes: [u8; BYTES], seconds: usize) -> (u32, u32) {
    let (mut p, mut f) = (Player::new(), Fake { bytes, ..Fake::new() });
    let (mut seen, mut changes, mut most, mut held) = (vec![[0u16; 16]], [0u32; 256], 0, 0);
    for t in 0..60 * seconds {
        let keys = follow(p.lights()) | if t % 24 < 6 { START } else { 0 };
        p.frame(&mut f, keys);
        held += (p.lights() != p.wanted()) as u32;
        seen.push(*p.lights());
        let changed = |t: usize, k: usize| ((seen[t][k / 16] ^ seen[t - 1][k / 16]) >> (k % 16) & 1) as u32;
        for (k, c) in changes.iter_mut().enumerate() {
            *c += changed(t + 1, k);
            if t >= 60 {
                *c -= changed(t - 59, k);
            }
            most = most.max(*c);
        }
    }
    (most, held)
}

#[test]
fn does_not_flicker() {
    let (most, held) = flicker(full(), 600);
    println!("the game: a light changes {most} times in a second, held back in {held} of 36000 frames");
    assert!(most <= 6);
    for a in 0..BYTES {
        for b in (0..8).filter(|b| full()[a] >> b & 1 != 0) {
            let mut cut = full();
            cut[a] ^= 1 << b;
            let (n, _) = flicker(cut, 20);
            assert!(n <= 6, "byte {a} bit {b}: a light changes {n} times in a second");
        }
    }
}
