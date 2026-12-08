# How the attenuator was reverse-engineered

This is the full record, dead ends included. Most of the time went into the wrong approaches, and that's where the lessons are.

## 1. What we started with

The device has two stacked boards:

- **RF board:** an STM32F103C8T6, a pSemi PE43703 step attenuator between two SMA connectors, an 8 MHz crystal, a small LDO, a 1×4 header (SWD) and a 2×5 socket.
- **Interface board:** a 128×64 OLED, five buttons, a CH340 USB-serial bridge, a micro-USB connector and a 2×5 header that plugs into the RF board.

![RF board, top, stitched from two microscope frames](images/rf-top-stitched.jpg)

What the stock firmware did, observed through the CH340 and a logic analyser on TXD/RXD:

- Bytes sent at 115200 8N1 reached the MCU intact. The analyser decoded them on the RX line.
- The device **never transmitted anything**, neither in reply to commands nor on button presses.
- A stored value only took effect at the next power-up.
- None of about 30 command formats we tried set a specific value.

So the stock firmware was not usable for automation, and the goal became a replacement.

## 2. Identifying the MCU and losing the stock firmware

We connected an SWD probe (a Pico running `debugprobe`, CMSIS-DAP) to the 1×4 header and ran OpenOCD.

- The probe read DPIDR `0x1ba01477` and IDCODE `0x20036410`, so the chip is a genuine STM32F103 medium-density part with 64 KB of flash.
- `FLASH_OBR` read `0x03FFFFFE`: **read-out protection was on**, so the stock firmware could not be dumped.
- On the STM32F1, removing read-out protection (`stm32f1x unlock 0`) mass-erases the flash. We did that knowingly. Afterwards `FLASH_OBR` read `0x03FFFFFC` and all 64 KB read back as `0xFF`.

From here on, every MCU pin was ours to drive from the debugger. The core stays halted while OpenOCD writes the GPIO registers through its Tcl port ([`tools/bench/gpio.py`](../tools/bench/gpio.py)). A blank, halted MCU becomes a 30-pin programmable test fixture, with no firmware needed.

## 3. Electrical survey of a blank MCU

**Pull test.** We set every pin to input with pull-up, read it, then set pull-down and read again. A pin that doesn't follow the internal pull is being held by something on the board.
- PA9 and PA10 stayed high: the CH340's UART, so USART1.
- PA1 stayed low: something pulls it down (later identified as the button ladder).
- Every other pin floated.

**Static drive test.** We drove each free pin high on its own, then all of them high, then all low, measuring |S21| through the attenuator on a calibrated VNA each time. Nothing moved the attenuation, which suggested the PE43703 was in **serial** mode rather than parallel.

## 4. The blind search, and why it misled us

The PE43703 serial interface has three lines (SI, CLK, LE). We tried to find them by brute force: pick a CLK pin and an LE pin, clock in 16 bits, pulse LE, then sweep the VNA and look for a change. There were 870 ordered pairs, at about 3 s per sweep.

One pair appeared to drop the attenuation from maximum to 0 dB. After that, some follow-up runs produced intermediate states and others produced none, and every theory built on the hits collapsed when re-tested.

The confounder was **state**:
- the PE43703 keeps its shift register and its latched value between experiments;
- the "data" line in those searches was really every other pin toggling together;
- the starting attenuation came from the stock firmware, because erasing the MCU doesn't power-cycle the attenuator.

Each result depended on all the experiments before it. A power cycle later showed that the attenuator powers up at 0 dB with the MCU blank, so the "maximum" we had started from was the stock firmware's last setting, not the chip's default.

**Lesson:** a search over a stateful device needs a known starting state before every trial, or it measures its own history. Once the search stopped converging, it was time to read the hardware rather than try more combinations.

## 5. Tracing the copper from photos

Both boards are two-layer, and the green solder mask is translucent enough that copper shows through. Traces and pours look lighter, and the clearance gaps between them look darker. We built a small pipeline to turn microscope stills into a connectivity map ([`tools/tracing/`](../tools/tracing/)):

1. **Stitch** (`stitch.py`, `mosaic.py`). We matched SIFT features between overlapping frames, fitted a similarity transform with RANSAC, chained frames along their strongest overlaps, and feathered the blend. The microscope's on-screen overlay is masked out of feature detection, and its 180° frame rotation is undone.
2. **Segment** (`seg.py`, `trace_generic.py`). Two approaches were needed:
   - On the RF board, a morphological black-hat filter on the green channel finds the thin dark clearance lines.
   - On the interface board, the gaps are wide, so a large-window adaptive threshold separates bright copper from dark gaps.
   - Chip bodies, holes and silkscreen are treated as barriers.
3. **Flood-fill from pins** (`follow.py`, `pins.py`). The LQFP-48 and QFN-32 pin positions are modelled from the detected pads. From a seed on a trace, the fill shows which pin toes the copper reaches. Silkscreen text cuts traces in the image, so fills were re-seeded on the far side of each label.
4. **Check by eye.** Each automatically traced net was confirmed in close-ups and by taking brightness profiles across the traces, because fills can merge through fine-pitch pad gaps.

![Traced nets on the RF board](images/rf-top-traced.jpg)

The pinout came from the datasheet of the PE43713, which is pin-compatible with the PE43703. With that, the RF board read cleanly:

| PE43703 pin | STM32 |
|---|---|
| 25 SI | **PB11** (pin 22) |
| 24 CLK | **PB12** (pin 25) |
| 23 LE | **PB13** (pin 26) |
| 2 VDD | the 3.3 V / VDDA net |
| 3 P/S | next to VDD, high: serial mode |
| 4 A0, A1 | ground pour: address 000 |
| 26–32 C16…C0.25 | one shared copper area, unused, as the datasheet requires in serial mode |

![The three serial lines, flood-filled](images/rf-serial-bus-trace.jpg)

Two of the three pins were already in our search's candidate set, but the search never tried the right roles together with the right data line. The tracer settled it in minutes. Clocking a 16-bit word (D0…D7, then A0…A7, LSB first) into PB11 on PB12 and pulsing PB13 worked on the first try:

| Set | Measured |
|---|---|
| 16 dB | 15.54 dB |
| 12.25 dB | 11.99 dB |
| 31.75 dB | 30.81 dB |
| 0.25 dB | 0.22 dB |

## 6. The OLED and the board-to-board connector

On the RF board's 2×5 socket, the bottom-row pads route on the top layer:

| Socket pin | Net |
|---|---|
| 1 | PA10 |
| 2 | PA9 |
| 3 | LDO input (5 V) |
| 4 | ground |
| 5 | LDO output (3.3 V) |

![Socket bottom row traced to PA9/PA10 and the LDO](images/rf-socket-bottom-row.jpg)

Each top-row pad drops into a via. The back of the RF board is mostly ground, but we stitched it, mirrored it, and registered it onto the top using the five mounting holes (residual under a pixel on three of them). That showed five traces running from those vias to a cluster of vias **under the MCU body**, close to PA1 and PA4–PA7.

![Back of the RF board](images/rf-back-stitched.jpg)
![Back-side vias registered under the MCU](images/rf-back-vias-under-mcu.jpg)

We stitched the interface board as well, front and back, and photographed it once more with the display lifted to see the routing underneath.

![Interface board, back, with numbered traces](images/oled-board-back-traced.jpg)

The OLED pins were then found **electrically, using the display as the sensor**:
- An I²C scan at 0x3C/0x3D over every pin pair found nothing, so the panel uses SPI.
- For candidate clock, data and reset pins among PA0–PA7, the bench script held reset low (display off), released it, sent the SSD1306 power-up commands plus "entire display on", and measured the panel's brightness in a camera frame ([`tools/bench/oled_probe.py`](../tools/bench/oled_probe.py)). The first trial that lit the panel identified **SCK = PA6, MOSI = PA7, RES = PA4**.
- Holding each remaining pin high while sending "display off" found the one pin that blocks commands: **PA5**.
- Five socket lines (PA1, PA4–PA7) leave no room for a chip-select line, and writing pixel data with PA5 high worked, so PA5 is D/C and CS is tied low on the interface board.
- Horizontal addressing (`0x20 0x00`) had no effect, and data only landed one 8-pixel page at a time. That behaviour matches an SH1106 rather than an SSD1306, so the firmware uses page addressing.

![First pixels: page 0 solid, page 7 two lines](images/oled-first-pixels.jpg)

**One debugging note:** at first the camera check reported "never lit" even though the panel was on. The board had moved in the camera frame, so the script was measuring brightness over bare PCB. Check the region of interest against a fresh frame before trusting a negative result.

## 7. The buttons

PA1 is the fifth socket line. With PA1 read through the ADC while each button was pressed:

| Button | ADC, no pull | ADC, internal pull-up on |
|---|---|---|
| idle | 0 | 772 |
| ▲ | 4080 | 4095 |
| + | 2042 (½) | 2258 |
| OK | 1360 (⅓) | 1708 |
| − | 1022 (¼) | 1472 |
| ▼ | not seen | 1333 |

With no pull-up, the values fit a ladder of equal resistors exactly: ▲ ties PA1 to 3.3 V, and each further button adds one more series resistor against a pull-down of the same value. A simple model of the internal pull-up predicts the pull-up column to within 20 counts, and it puts ▼ at the ladder's fifth step, 1328. That matches the reading it gave when it registered. ▼ registered only intermittently on our unit, which points to a marginal switch contact or joint rather than a different circuit. The firmware reads the ladder with the pull-up on and classifies at the midpoints between these levels.

Which arrow moves the cursor which way was settled by pressing them, not by inference: the board is read rotated 90° from how it was photographed, and our first guess was backwards.

## 8. Tools that made the difference

- **OpenOCD's Tcl port as a GPIO server.** A blank, halted MCU is a programmable test fixture.
- **A calibrated VNA as the attenuator's "logic analyser".** Every attenuator experiment was judged by measured |S21|, not by assumption.
- **A camera as the OLED's "logic analyser".** An SPI panel can't acknowledge anything, so lighting it up is the only feedback available.
- **Photos plus flood fill**, for wiring the debugger alone couldn't settle. The datasheet pin table turned traced copper into named signals.
