# Jeanoko programmable attenuator: open replacement firmware

Replacement firmware for the low-cost "Jeanoko" programmable RF step attenuator: a pSemi **PE43703** (0 to 31.75 dB in 0.25 dB steps, 9 kHz to 6 GHz) driven by an **STM32F103C8T6**, with a small OLED, five buttons and a CH340 USB serial port.

The stock firmware could not be scripted. It accepted serial bytes but never answered, and a stored value only took effect after a power cycle. This firmware makes the attenuator remote-controllable:
- the front panel keeps working, with a cursor-based editor on the OLED;
- the last setting comes back at power-up;
- each unit can carry a durable ID, so a test rig can tell several attenuators apart.

How it was done: [reverse engineering](docs/reverse-engineering.md) · [firmware internals](docs/firmware.md).

![Firmware running on the attenuator](docs/images/firmware-running.jpg)

## Serial protocol

USB serial (CH340), **115200 8N1**. Lines end with CR, LF or CRLF, and commands are case-insensitive.

| Command | Reply | Notes |
|---|---|---|
| `ATT 12.25` | `OK 12.25` | Sets the attenuation and applies it immediately. Values are rounded to the nearest 0.25 dB step, and the reply shows what was applied (`ATT 3.1` gives `OK 3.00`). |
| `ATT?` | `12.25` | Returns the current setting. |
| `*IDN?` | `JEANOKO,PE43703 ATTENUATOR,att-bench-A,atopile fw 1.1` | The third field is the unit's ID, or its chip UID if no ID is set. |
| `ID att-bench-A` | `OK att-bench-A` | Assigns a durable ID: 1–16 of `A-Z a-z 0-9 - _ .`, case kept. It survives power cycles and firmware updates. |
| `ID?` | `att-bench-A` | Returns `NONE` if no ID is set. |
| `ID CLEAR` | `OK` | Removes the ID. |
| `UID?` | `066DFF575475495067201637` | The STM32's factory 96-bit unique ID. Always present, no setup. |
| anything else | `ERR ...` | `ERR value must be 0 to 31.75 dB` or `ERR unknown command ...` |

The firmware saves a new value to flash after 1.5 s without further changes, and restores it at power-up before anything else runs. If nothing has been saved yet, it starts at 31.75 dB, the safe maximum. Serial commands work about 80 ms after power-up, including while the boot splash is playing.

**Several attenuators on one rig:** the CH340 has no USB serial number, so `/dev/ttyUSB*` names can't tell units apart. Give each unit an ID once (`ID att-bench-A`), then send `*IDN?` or `ID?` to every port to find the one you want.

```python
import serial
att = serial.Serial("/dev/ttyUSB0", 115200, timeout=1)
att.write(b"ATT 12.25\r\n"); print(att.readline())   # b'OK 12.25\r\n'
```

## Front panel

| Button | Action |
|---|---|
| ▲ / ▼ | Move the cursor left / right over the 10 dB, 1 dB and 0.25 dB positions |
| + / − | Change the value at the cursor (holding repeats after 0.5 s) |
| OK | Save to flash now |

The OLED shows the unit's ID at the top, the value in Onest SemiBold (the closest match to the atopile wordmark's lettering), and an underline under the selected position. `*` means the value isn't saved yet. At power-up, the atopile wordmark fades in and out through LFSR noise confined to its own pixels, 0.5 s per fade. The splash never blocks anything: a button press or setting change skips it, and serial works throughout.

## Accuracy

The firmware was checked against a SOLT-calibrated Siglent SNA5032A at every one of the 128 states. The response is monotonic. The worst error is −0.36 dB, at the 31.25 dB setting. Each 0.25 dB step measures between 0.11 and 0.35 dB, using the median |S21| from 1 to 2 GHz relative to the 0 dB state. Raw data: [`docs/sweep-2026-12-08.json`](docs/sweep-2026-12-08.json).

![Measured attenuation against the setting](docs/images/sweep.png)

## Hardware map

These connections were traced from photos and confirmed on the bench. The full story is in [`docs/reverse-engineering.md`](docs/reverse-engineering.md).

| Function | STM32 pin | Notes |
|---|---|---|
| PE43703 SI | PB11 | Serial-addressable mode, chip address 000, 16-bit word sent LSB first |
| PE43703 CLK | PB12 | |
| PE43703 LE | PB13 | |
| OLED SCK | PA6 | 128×64, SH1106-class controller, 4-wire SPI with CS tied low; page addressing only |
| OLED MOSI | PA7 | |
| OLED RES | PA4 | |
| OLED D/C | PA5 | |
| Buttons | PA1 (ADC1 ch1) | One resistor ladder, read with the internal pull-up enabled |
| UART TX / RX | PA9 / PA10 | USART1, to the CH340 on the interface board |
| Settings | flash 0x0800FC00 / 0x0800F800 | Attenuation log and durable ID, kept outside the firmware image |
| SWD | PA13 / PA14 | 1×4 header on the RF board: 3V3, SWDIO, SWCLK, GND |
| Crystal | 8 MHz HSE | The PLL runs the core at 72 MHz |

## Build and flash

**Warning: flashing this firmware permanently deletes the original vendor firmware.** The stock chip ships with read-out protection on, so the vendor image cannot be backed up. Removing that protection forces a full mass erase. Only do this if you accept losing the stock firmware for good.

You need `arm-none-eabi-gcc`, OpenOCD, and an SWD probe on the RF board's 1×4 header. Any CMSIS-DAP probe works; we used a Raspberry Pi Pico running debugprobe.

```sh
cd firmware
make                      # builds fw.elf / fw.bin (about 3 KB)

# One time only, if the chip still has the vendor firmware: remove read-out protection.
# THIS MASS-ERASES THE WHOLE CHIP. Power-cycle the board afterwards.
openocd -f interface/cmsis-dap.cfg -c "transport select swd" -f target/stm32f1x.cfg \
        -c "init; reset halt; stm32f1x unlock 0; reset halt; exit"

make flash                # program, verify and reset through OpenOCD
```

With Nix: `nix shell nixpkgs#gcc-arm-embedded nixpkgs#openocd -c make flash`.

The board-to-board header and the populated SWD header don't fit together in the stock case. To test the assembled unit, use wires soldered flat to the SWD pads or a pogo-pin adapter.

## Repository layout

```
firmware/        main.c (the whole firmware, no libraries), link.ld, Makefile,
                 generated logo/font headers and the tools/ that generate them (make assets)
docs/            reverse-engineering.md, firmware.md, images, sweep data
tools/tracing/   photo stitching and copper-tracing scripts used to map the boards (worked example)
tools/bench/     OpenOCD-driven probes used on the bench (pin searches, OLED finder, ADC logger, sweeps)
```

## Known issues

- On our unit, the ▼ button registered only intermittently. It sits on the resistor ladder (it reads exactly where the fifth step should), so a reflow of that switch or its resistor is the likely fix.
- The firmware does not use the PE43703's address pins. If your board straps them differently, change the address byte in `att_write()`.

## License

MIT. See [LICENSE](LICENSE). This is independent work and has no connection to the device's manufacturer.
