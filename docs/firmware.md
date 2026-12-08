# How the firmware is written

The whole firmware is one C file, [`firmware/main.c`](../firmware/main.c), plus generated bitmap headers. It uses no HAL, no CMSIS and no libc. It builds to about 6.8 KB of code and 3.3 KB of RAM. Everything is register-level on the STM32F103, so you can read it top to bottom and check each register write against the reference manual (RM0008).

## Boot order

1. **Clock.** The firmware starts the 8 MHz crystal (HSE) and runs the PLL ×9 to 72 MHz, with flash at 2 wait states, APB1 at ÷2 and the ADC at ÷6. If the crystal doesn't start, it stays on the internal 8 MHz oscillator and computes the UART divisor from whichever clock is running.
2. **GPIO.** It sets up the attenuator lines (PB11–13), the OLED lines (PA4–7), PA1 as a pulled-up input for the ADC, and the USART1 pins.
3. **Restore the attenuation.** It reads the last saved value from flash and writes it to the PE43703, before the display or anything else starts. The RF path is in its saved state within milliseconds of power-up.
4. **Serial.** It enables USART1 at 115200 with a receive interrupt and prints `JEANOKO ready`. Commands work from this point on, about 80 ms after reset.
5. **OLED and splash.** It initialises the display and starts the boot animation. The animation is non-blocking; see below.

## PE43703 driver

The attenuator runs in serial-addressable mode at address 000. A write is a 16-bit word clocked LSB first: data bits D0…D7, then address bits A0…A7. D0…D6 hold the attenuation in 0.25 dB units, and D7 must be 0. The data line (PB11) changes while the clock (PB12) is low, and the chip samples it on the rising edge. A high-low pulse on LE (PB13) then latches the word into the attenuator. The firmware bit-bangs this with a few NOPs per edge, well within the chip's 10 MHz limit.

## OLED driver

The panel is an SH1106-class 128×64 display on 4-wire SPI, write-only, with chip select tied low on the interface board.

- **Wiring:** SCK = PA6 and MOSI = PA7, both bit-banged. D/C = PA5 is low for commands and high for pixel data. RES = PA4.
- **Init:** a standard sequence: multiplex 64, a charge-pump command for each controller family, and a segment remap plus COM scan direction set for the mounting orientation.
- **Drawing:** a 1 KB framebuffer (8 pages × 128 columns) is drawn in RAM, then written page by page with page addressing. The SH1106 has 132 columns of RAM, so the visible window starts at column 2 (`OLED_COL_OFFSET`). The SH1106 ignores horizontal addressing mode, which is how we identified it.

## Fonts and the logo

- **Small text** (ID, labels) uses a hand-entered 5×7 bitmap font: digits, A–Z, a–z, and `.` `-` `_` `:` `*`.
- **The readout** uses **Onest SemiBold**. The atopile wordmark is outlines, so its typeface isn't recorded anywhere. A letter-by-letter shape match against 75 Google Fonts picked Onest as the closest: 0.891 overlap, with Barlow, the brand's display face, at 0.70. Digits are 24 px tall, and `dB` is 12 px.
  - [`tools/font_to_c.py`](../firmware/tools/font_to_c.py) renders the glyphs at 8× supersampling, box-filters them down, thresholds them, and packs them into the display's page format.
  - Each digit is centred in a fixed-width slot, so the number doesn't shift sideways while it's being edited.
- **The splash logo** is the atopile wordmark from the brand SVG. [`tools/logo_to_c.py`](../firmware/tools/logo_to_c.py) rasterises it at 124×29.
  - It thresholds on the SVG's **alpha channel**, not on brightness. The coloured monogram would otherwise vanish: at 50% brightness it drops out completely.

`make assets` regenerates all three headers.

## The splash and its LFSR dissolve

![Splash](images/splash-logo.jpg) ![Mid-dissolve](images/splash-dissolve.jpg)

The boot animation has four phases: the logo fades in, holds for 1.2 s, fades out, then the working screen fades in. Each fade lasts **0.5 s** and is **confined to the lit pixels** of the screen it belongs to, so the background stays black.

- **Settling order.** A 16-bit maximal Galois LFSR (`v >> 1 ^ (v & 1 ? 0xB400 : 0)`, taps 16, 14, 13, 11) visits every value from 1 to 65535 exactly once. Keeping only the values ≤ 8192 visits each of the 8192 pixels exactly once, in a scrambled order. That's the order in which lit pixels settle.
- **Noise.** A second LFSR supplies the sparkle on pixels that haven't settled yet. During a fade-in, the chance that an unsettled pixel is lit rises from 0 to 1. During a fade-out it falls.
- **Timing.** Each fade is time-based: on every frame, the number of settled pixels and the noise level are computed from the elapsed time on the SysTick clock. A fade lasts 0.5 s whatever the frame rate. On this board it draws about 67 frames, roughly 130 fps.
- **Never blocking.** The animation runs as a state machine, and the main loop draws one frame per pass. Between frames it keeps handling serial commands and buttons. A button press or a setting change cancels the splash and shows the working screen at once. Serial queries are answered without interrupting it.

## Buttons

The five buttons form one resistor ladder into PA1. The firmware reads it every 10 ms with ADC1 (239.5-cycle sample time) and the internal pull-up enabled, which is the only way the ▼ button shows up. Each reading is classified at the midpoints between the calibrated levels:

| Reading | idle | ▼ | − | OK | + | ▲ |
|---|---|---|---|---|---|---|
| ADC counts | 772 | 1333 | 1472 | 1708 | 2258 | 4095 |
| Classified as that button below | 1050 | 1400 | 1590 | 1980 | 3200 | — |

A press counts once three samples in a row agree. +/− auto-repeat every 120 ms after being held for 500 ms.

| Button | Action |
|---|---|
| ▲ / ▼ | Move the cursor left / right over the 10 dB, 1 dB and 0.25 dB positions |
| + / − | Change the value by the step at the cursor (10, 1 or 0.25 dB), clamped to 0–31.75 dB |
| OK | Save to flash now |

## Saving to flash

The last two 1 KB flash pages sit outside the linker's flash region:

- **0x0800FC00, attenuation log.** Each save appends one halfword, `0x5A00 | code`. At boot the last valid entry wins. When the page fills up (512 entries), it is erased and the log starts again. That spreads wear over 512 saves per erase cycle, so the page's rated 10k erases cover about 5 million saves. A save happens 1.5 s after the last change, or at once when OK is pressed.
- **0x0800F800, durable ID.** A halfword tag `0x1D00 | length`, followed by the ID's bytes. Setting an ID erases and rewrites this page, but only when the value actually changes. Reflashing the firmware with OpenOCD erases only the pages the image covers, so the ID survives firmware updates.

The STM32's factory 96-bit unique ID (at `0x1FFFF7E8`) is always available through `UID?`, and `*IDN?` falls back to it when no ID has been set. That matters for test rigs: the CH340 has no USB serial number, so with several attenuators connected, the `/dev/ttyUSB*` ports can't be told apart without asking each unit.

## Serial protocol

The protocol is described in the [README](../README.md#serial-protocol). Some implementation details:

- The receive interrupt fills a 64-byte line buffer. It hands over a line on CR or LF, and ignores new bytes until the main loop has dealt with the previous line.
- Before parsing, the firmware strips control characters and spaces at the start of the line, plus trailing spaces. A stray byte from opening the port therefore doesn't break the first command.
- Keywords are matched case-insensitively against an upper-cased copy, while arguments keep their case, so an ID like `att-bench-A` is stored as typed.
- `ATT` values are parsed as fixed-point (to 0.001 dB) and rounded to the nearest 0.25 dB step, so there's no floating point anywhere.
- `FADE?`, a debugging aid, reports how many frames the last fade drew.

## Verification

- **Accuracy:** a sweep of all 128 attenuation states against a SOLT-calibrated VNA, driven over serial ([`tools/bench/firmware_sweep.py`](../tools/bench/firmware_sweep.py)). The response is monotonic, with a worst error of 0.36 dB (see the plot in the README).
- **Save and restore:** a value set over serial was read back after a reset.
- **ID:** set, rejected for bad names, persisted across a reset, reported in `*IDN?`.
- **Splash:** time from reset to `ready` was 0.08 s, commands sent mid-splash were answered in 20 ms, and a setting change cancelled the splash.
- **Buttons:** cursor direction and +/− were confirmed by hand on the unit.
