//! What is soldered around the ESP32-S3: three shift registers that move the
//! rows of copper, five switches that pick a column, one amplifier that shows
//! what arrives, two LED drivers, three buttons, the sounder. The names behind
//! the pins are the nets of the schematic (tools/check_pins.py compares them).
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use copper::card::{Copper, ONE, ROWS};
use copper::player::{LEFT, RIGHT, START};
use esp_hal::analog::adc::{Adc, AdcCalCurve, AdcConfig, AdcPin, Attenuation};
use esp_hal::delay::Delay;
use esp_hal::gpio::{Input, InputConfig, Level, Output, OutputConfig, Pull};
use esp_hal::i2c::master::{Config as I2cConfig, I2c, SoftwareTimeout};
use esp_hal::peripherals as p;
use esp_hal::rmt::{Channel, ContinuousTxTransaction, LoopMode, PulseCode, Rmt, Tx, TxChannelConfig, TxChannelCreator};
use esp_hal::time::{Duration, Rate};
use esp_hal::Blocking;

type Cal = AdcCalCurve<p::ADC1<'static>>;

pub struct CopperPins {
    pub adc: p::ADC1<'static>,
    pub read: p::GPIO4<'static>,      // READ
    pub sel0: p::GPIO6<'static>,      // SEL0
    pub sel1: p::GPIO7<'static>,      // SEL1
    pub sel2: p::GPIO15<'static>,     // SEL2
    pub sel3: p::GPIO16<'static>,     // SEL3
    pub en1: p::GPIO17<'static>,      // NEN1
    pub en2: p::GPIO18<'static>,      // NEN2
    pub en3: p::GPIO8<'static>,       // NEN3
    pub en4: p::GPIO9<'static>,       // NEN4
    pub en5: p::GPIO10<'static>,      // NEN5
    pub data: p::GPIO14<'static>,     // SR_DATA
    pub clock: p::GPIO21<'static>,    // SR_CLK
    pub latch: p::GPIO47<'static>,    // SR_LATCH
    pub one: p::GPIO48<'static>,      // DRV_ONE
    pub zero: p::GPIO38<'static>,     // DRV_ZERO
}

/// Which switch, and which of its 16 inputs, has a column (chip << 4 | input).
/// Made by hardware/tools/fab.py out of the board.
const PLACE: [u8; 80] = include!("columns.in");

/// The copper on the back.
pub struct Card {
    adc: Adc<'static, p::ADC1<'static>, Blocking>,
    read: AdcPin<p::GPIO4<'static>, p::ADC1<'static>, Cal>,
    sel: [Output<'static>; 4],
    en: [Output<'static>; 5],
    data: Output<'static>,
    clock: Output<'static>,
    latch: Output<'static>,
    one: Output<'static>,
    zero: Output<'static>,
    column: usize,
}

impl Card {
    pub fn new(w: CopperPins) -> Self {
        let mut c = AdcConfig::new();
        let read = c.enable_pin_with_cal::<_, Cal>(w.read, Attenuation::_11dB);
        let o = OutputConfig::default;
        let low = Level::Low;
        let mut me = Card {
            adc: Adc::new(w.adc, c),
            read,
            sel: [Output::new(w.sel0, low, o()), Output::new(w.sel1, low, o()), Output::new(w.sel2, low, o()), Output::new(w.sel3, low, o())],
            en: [
                Output::new(w.en1, Level::High, o()),
                Output::new(w.en2, Level::High, o()),
                Output::new(w.en3, Level::High, o()),
                Output::new(w.en4, Level::High, o()),
                Output::new(w.en5, Level::High, o()),
            ],
            data: Output::new(w.data, low, o()),
            clock: Output::new(w.clock, low, o()),
            latch: Output::new(w.latch, low, o()),
            one: Output::new(w.one, low, o()),
            zero: Output::new(w.zero, low, o()),
            column: usize::MAX,
        };
        me.shift(0);
        me.show();
        me
    }

    /// 24 bits into the registers. Bit r is row r. Nothing changes on the rows yet.
    fn shift(&mut self, rows: u32) {
        // The first register has rows 1 to 8, QA is its last row. What goes in first ends in the third one.
        for j in (0..3).rev() {
            for k in 0..8 {
                // out of QA, QB ... QH: rows 8, 7 ... 1 of the eight. QH is filled first.
                self.data.set_level(if rows >> (8 * j + k) & 1 != 0 { Level::High } else { Level::Low });
                self.clock.set_high();
                self.clock.set_low();
            }
        }
    }
    fn show(&mut self) {
        self.latch.set_high();
        self.latch.set_low();
    }

    fn millivolts(&mut self) -> i32 {
        self.adc.read_blocking(&mut self.read) as i32
    }

    fn choose(&mut self, column: usize) {
        let (chip, input) = (PLACE[column] >> 4, PLACE[column] & 15);
        for e in &mut self.en {
            e.set_high();
        }
        for (k, s) in self.sel.iter_mut().enumerate() {
            s.set_level(if input >> k & 1 != 0 { Level::High } else { Level::Low });
        }
        self.en[chip as usize].set_low();
        self.column = column;
        // The line comes to rest: five times 22 microseconds.
        Delay::new().delay(Duration::from_micros(120));
    }
}

impl Copper for Card {
    /// The row goes up, then down again. The amplifier turns both round, and lets go within 22 microseconds.
    fn look(&mut self, row: usize, column: usize) -> i32 {
        if column != self.column {
            self.choose(column);
        }
        let mut seen = [0; 2];
        for (k, level) in [Level::High, Level::Low].into_iter().enumerate() {
            if row < ROWS {
                self.shift(if level == Level::High { 1 << row } else { 0 });
                self.show();
            } else if row == ONE {
                self.one.set_level(level);
            } else {
                self.zero.set_level(level);
            }
            Delay::new().delay(Duration::from_micros(2));
            seen[k] = self.millivolts();
            Delay::new().delay(Duration::from_micros(60));
        }
        seen[1] - seen[0]
    }
}

pub struct LedPins {
    pub i2c: p::I2C0<'static>,
    pub sda: p::GPIO11<'static>, // I2C_SDA
    pub scl: p::GPIO12<'static>, // I2C_SCL
    pub on: p::GPIO13<'static>,  // LED_SDB
}

/// Two IS31FL3733. Register numbers: datasheet, rev. B.
pub struct Lights {
    i2c: I2c<'static, Blocking>,
    _on: Output<'static>,
    shown: Option<[u16; 16]>,
    pub alive: [bool; 2],
}
const CHIPS: [u8; 2] = [0x50, 0x51];
/// All 16 LEDs of a line together take at most 16 x 840 / 68 mA x CURRENT / 256.
const CURRENT: u8 = 128;
const DOT: u8 = 255;

impl Lights {
    pub fn new(w: LedPins) -> Self {
        let on = Output::new(w.on, Level::High, OutputConfig::default());
        Delay::new().delay(Duration::from_millis(2));
        let c = I2cConfig::default().with_frequency(Rate::from_khz(400)).with_software_timeout(SoftwareTimeout::Transaction(Duration::from_millis(20)));
        let i2c = I2c::new(w.i2c, c).unwrap().with_sda(w.sda).with_scl(w.scl);
        let mut me = Lights { i2c, _on: on, shown: None, alive: [false; 2] };
        me.alive = CHIPS.map(|c| me.start(c));
        me
    }
    fn page(&mut self, chip: u8, n: u8) -> bool {
        self.i2c.write(chip, &[0xFE, 0xC5]).is_ok() && self.i2c.write(chip, &[0xFD, n]).is_ok()
    }
    /// The LEDs of SW1 to SW8 are switched on, with a brightness of 0.
    fn start(&mut self, chip: u8) -> bool {
        let mut on = [0u8; 25];
        on[1..17].fill(0xFF);
        self.page(chip, 0)
            && self.i2c.write(chip, &on).is_ok()
            && self.page(chip, 1)
            && self.i2c.write(chip, &[0u8; 193]).is_ok()
            && self.page(chip, 3)
            && self.i2c.write(chip, &[0x0F, 0x07]).is_ok() // 32 k pull-up on SW, against ghosts
            && self.i2c.write(chip, &[0x10, 0x07]).is_ok() // 32 k pull-down on CS
            && self.i2c.write(chip, &[0x01, CURRENT]).is_ok()
            && self.i2c.write(chip, &[0x00, 0x01]).is_ok() // no longer asleep
            && self.page(chip, 1)
    }
    /// Bit 15 of a row is the left end.
    pub fn show(&mut self, rows: &[u16; 16]) {
        if self.shown.as_ref() == Some(rows) {
            return;
        }
        self.shown = Some(*rows);
        for (k, chip) in CHIPS.into_iter().enumerate() {
            if !self.alive[k] {
                continue;
            }
            let mut out = [0u8; 129];
            for (y, r) in rows.iter().enumerate() {
                for x in 0..8 {
                    if r >> (15 - (8 * k + x)) & 1 != 0 {
                        out[1 + register(k, x, y)] = DOT;
                    }
                }
            }
            self.alive[k] = self.i2c.write(chip, &out).is_ok();
        }
    }
}

/// The number of a light in its chip: 16 for each SW, one for each CS. The left
/// chip lies upright on the board, the right one upside down.
const fn register(chip: usize, x: usize, y: usize) -> usize {
    if chip == 0 { (7 - x) * 16 + 15 - y } else { x * 16 + y }
}

/// LEFT, RIGHT, START: pressed = low.
pub struct Buttons(pub [Input<'static>; 3]);
impl Buttons {
    pub fn new(left: p::GPIO5<'static> /* BTN_LEFT */, right: p::GPIO40<'static> /* BTN_RIGHT */, start: p::GPIO39<'static> /* BTN_START */) -> Self {
        let up = InputConfig::default().with_pull(Pull::Up);
        Buttons([Input::new(left, up), Input::new(right, up), Input::new(start, up)])
    }
    pub fn pressed(&self) -> u8 {
        self.0.iter().zip([LEFT, RIGHT, START]).filter(|(i, _)| i.is_low()).map(|(_, b)| b).sum()
    }
}

enum Voice {
    Quiet(Channel<'static, Blocking, Tx>),
    Loud(ContinuousTxTransaction<'static>),
    Gone,
}

/// The piezo sounder between two pins that always move against each other.
/// In silence both are low, so that no voltage stays on it.
pub struct Sounder {
    voices: [Voice; 2],
    tone: u16,
}

/// 80 MHz / 80
const TICKS: u32 = 1_000_000;

impl Sounder {
    pub fn new(rmt: p::RMT<'static>, a: p::GPIO41<'static>, /* BUZ_A */ b: p::GPIO42<'static> /* BUZ_B */) -> Self {
        let rmt = Rmt::new(rmt, Rate::from_mhz(80)).unwrap();
        let c = TxChannelConfig::default().with_clk_divider(80).with_idle_output_level(Level::Low).with_idle_output(true);
        let a = rmt.channel0.configure_tx(&c).unwrap().with_pin(a);
        let b = rmt.channel1.configure_tx(&c).unwrap().with_pin(b);
        Sounder { voices: [Voice::Quiet(a), Voice::Quiet(b)], tone: 0 }
    }

    /// In hertz, 0 = silence.
    pub fn play(&mut self, tone: u16) {
        if tone == self.tone {
            return;
        }
        self.tone = tone;
        for v in &mut self.voices {
            *v = match core::mem::replace(v, Voice::Gone) {
                Voice::Loud(t) => match t.stop() {
                    Ok(c) | Err((_, c)) => Voice::Quiet(c),
                },
                same => same,
            };
        }
        if tone == 0 {
            return;
        }
        let half = (TICKS / 2 / tone as u32) as u16;
        for (v, first) in self.voices.iter_mut().zip([Level::High, Level::Low]) {
            if let Voice::Quiet(c) = core::mem::replace(v, Voice::Gone) {
                let wave = [PulseCode::new(first, half, !first, half), PulseCode::end_marker()];
                *v = match c.transmit_continuously(&wave, LoopMode::Infinite) {
                    Ok(t) => Voice::Loud(t),
                    Err((_, c)) => Voice::Quiet(c),
                };
            }
        }
    }
}
