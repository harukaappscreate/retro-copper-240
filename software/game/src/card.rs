//! 24 rows and 80 columns of copper squares, 240 bytes, and how to read them.
//!
//! A square is a capacitor between its row and its column. The board moves one
//! row up and down and sees how much of that arrives on one column. Two more
//! rows are samples: all squares there, and no squares at all. Each column is
//! judged by its own samples, so it does not matter how thick the board is or
//! how strong the amplifier.

pub const COLUMNS: usize = 80;
pub const ROWS: usize = 24;
pub const BYTES: usize = 240;
/// The two rows of samples.
pub const ONE: usize = 24;
pub const ZERO: usize = 25;
/// Millivolts between the samples, at least. The drawing says about 250.
pub const CONTRAST: i32 = 40;
/// Looks at a square that is not clear.
const TRIES: usize = 12;

/// Row and column of a bit. Three times eight rows; a column of eight is one
/// byte, its highest bit on top.
pub const fn place(byte: usize, bit: usize) -> (usize, usize) {
    (byte / COLUMNS * 8 + bit, byte % COLUMNS)
}

pub trait Copper {
    /// What arrives on the column when the row goes up and down, in millivolts.
    fn look(&mut self, row: usize, column: usize) -> i32;
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Fault {
    /// The samples of this column look the same: the column, or everything, is dead.
    Column { column: usize, one: i32, zero: i32 },
    /// Neither 1 nor 0, also after many looks. In thousandths between the samples.
    Square { row: usize, column: usize, between: i32 },
}

/// How a column went.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Column {
    /// The three bytes, from the top.
    pub bytes: [u8; 3],
    pub one: i32,
    pub zero: i32,
    /// The closest to the middle, in thousandths: 500 is as good as the samples, 0 is a guess.
    pub margin: i32,
}

pub fn column(copper: &mut impl Copper, c: usize) -> Result<Column, Fault> {
    let mut mean = |r: usize, n: i32| (0..n).map(|_| copper.look(r, c)).sum::<i32>() / n;
    let (one, zero) = (mean(ONE, 8), mean(ZERO, 8));
    if one - zero < CONTRAST {
        return Err(Fault::Column { column: c, one, zero });
    }
    let mut out = Column { bytes: [0; 3], one, zero, margin: 500 };
    for r in 0..ROWS {
        let (mut sum, mut n, mut between) = (0, 0, 0);
        while n < TRIES as i32 {
            sum += copper.look(r, c);
            n += 1;
            between = (sum / n - zero) * 1000 / (one - zero);
            if !(300..=700).contains(&between) {
                break;
            }
        }
        if (400..=600).contains(&between) {
            return Err(Fault::Square { row: r, column: c, between });
        }
        out.margin = out.margin.min((between - 500).abs());
        out.bytes[r / 8] |= ((between > 500) as u8) << (7 - r % 8);
    }
    Ok(out)
}

/// The whole card, for tests and for the first look. `seen` hears about every column.
pub fn read(copper: &mut impl Copper, mut seen: impl FnMut(usize, &Column)) -> Result<[u8; BYTES], Fault> {
    let mut all = [0; BYTES];
    for c in 0..COLUMNS {
        let k = column(copper, c)?;
        for (g, b) in k.bytes.iter().enumerate() {
            all[g * COLUMNS + c] = *b;
        }
        seen(c, &k);
    }
    Ok(all)
}
