//! The board in a browser. The page reads the Gerber file of the back and says
//! where there is copper; from there on it is the program of the board.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

use copper::card::{Copper, Fault, BYTES, COLUMNS, ONE, ROWS, ZERO};
use copper::player::{Player, Stage};

/// Millivolts of a square and of no square: from hardware/tools/simulate.py.
const SQUARE: i32 = 292;
const NOTHING: i32 = 35;

/// One byte for each square, row by row, then the row of samples: 1 = copper.
static mut CARD: [u8; (ROWS + 1) * COLUMNS] = [0; (ROWS + 1) * COLUMNS];
static mut PLAYER: Player = Player::new();

macro_rules! the {
    // SAFETY: a page has one thread, and no function here calls another one of them.
    ($x:ident) => { unsafe { &mut *core::ptr::addr_of_mut!($x) } };
}
struct Seen;
impl Copper for Seen {
    fn look(&mut self, row: usize, column: usize) -> i32 {
        let there = match row {
            ZERO => false,
            r => the!(CARD)[r.min(ONE) * COLUMNS + column] != 0,
        };
        if there { SQUARE } else { NOTHING }
    }
}

#[no_mangle]
pub extern "C" fn card() -> *mut u8 {
    the!(CARD).as_mut_ptr()
}
#[no_mangle]
pub extern "C" fn power() {
    *the!(PLAYER) = Player::new();
}
#[no_mangle]
pub extern "C" fn frame(panel: u8) {
    the!(PLAYER).frame(&mut Seen, panel);
}
/// 16 rows of 16 lights, bit 15 is the left end.
#[no_mangle]
pub extern "C" fn lights() -> *const u16 {
    the!(PLAYER).lights().as_ptr()
}
#[no_mangle]
pub extern "C" fn tone() -> u16 {
    the!(PLAYER).tone()
}
/// The bytes that were read.
#[no_mangle]
pub extern "C" fn bytes() -> *const u8 {
    const { assert!(BYTES == 240) };
    the!(PLAYER).bytes.as_ptr()
}
/// 0 to 79 = reads this column, 80 = read, 81 = plays, 82 = the program makes no sense,
/// 100 and more = this column cannot be read.
#[no_mangle]
pub extern "C" fn stage() -> u32 {
    match the!(PLAYER).stage {
        Stage::Reading(c) => c as u32,
        Stage::Read(_) => 80,
        Stage::Playing if the!(PLAYER).chip.stop.is_some() => 82,
        Stage::Playing => 81,
        Stage::Broken(Fault::Column { column, .. } | Fault::Square { column, .. }) => 100 + column as u32,
    }
}
/// A register of the CHIP-8, for the page: 7 = bricks, 8 = balls.
#[no_mangle]
pub extern "C" fn register(n: usize) -> u8 {
    the!(PLAYER).chip.v[n & 15]
}

#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
