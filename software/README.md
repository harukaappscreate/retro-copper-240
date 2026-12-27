# Reading the card, and CHIP-8

| Folder | |
|---|---|
| `game` | Rust, `no_std`. `card.rs`: millivolts go in, 240 bytes come out. `chip8.rs`: the interpreter. `player.rs`: from switching on to playing. It knows nothing of the ESP32 or the browser |
| `web`, `page` | The page. `gerber.js` reads the Gerber file and finds the card in it. The program gets only "copper here, none there" |

`build.sh` runs the tests, `build.sh web` also makes `../docs/index.html`. It needs Rust, and for the page a nightly Rust with its source, Python 3 and Node.
`page/make_images.py` cuts the board out of KiCad's 3D picture.

| Test in `game/tests/card.rs` | |
|---|---|
| `reads_what_is_there` | Weak and strong amplifiers, columns that are not alike, noise of up to 60 mV |
| `notices_a_dead_column`, `notices_half_a_square` | It says so, and does not guess |
| `starts_and_plays` | Two minutes with a player that sees only the lights |
| `a_knife_changes_the_game` | The four marked squares do what is written on the board |
| `no_cut_can_crash_it`, `nonsense_stops` | All 773 cuts and squares that are too many, and programs without sense |
| `does_not_flicker` | No light changes more than six times in a second, in the game and after every cut |

`page/test_page.mjs` reads the Gerber file with the code of the page, compares the 240 bytes with `game/bricks.bin`, and looks whether the game is hidden in the page.
