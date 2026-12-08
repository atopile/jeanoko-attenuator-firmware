# Bench probes

These scripts drive a **blank, halted** STM32F1 through OpenOCD's Tcl port, so every MCU pin becomes a programmable test point with no firmware needed. Start OpenOCD first:

```sh
openocd -f interface/cmsis-dap.cfg -c "transport select swd; adapter speed 1000; tcl_port 6666" \
        -f target/stm32f1x.cfg -c "init; reset halt"
```

| Script | What it does | Needs |
|---|---|---|
| `gpio.py` | OpenOCD Tcl client plus helpers for STM32F1 GPIO registers. Everything else builds on it. | OpenOCD |
| `i2c_scan.py` | Bit-banged I²C address probe (0x3C/0x3D) on every pin pair, using open-drain signalling. | |
| `oled_probe.py` | Finds an SPI OLED's SCK, MOSI and RES pins by sending "display on" for each candidate set and checking whether the panel lights up in a camera frame. | camera |
| `adc_log.py` | Logs PA1 through ADC1 while you press buttons, to calibrate a resistor ladder. | |
| `btn_watch.py` | Watches every free pin under alternating pull-up and pull-down, to catch a button on any of them. | |
| `pe43703_check.py` | Writes PE43703 serial words on SI=PB11, CLK=PB12, LE=PB13 and measures the result. | VNA |
| `firmware_sweep.py` | Checks the flashed firmware over serial: save/restore across a reset, and all 128 attenuation steps. | VNA, serial |
| `vna.py` | **Stub:** implement `s21_db()` for your analyser. We used a SOLT-calibrated Siglent SNA5032A, taking the median \|S21\| from 1 to 2 GHz. | |
| `camera.py` | Grabs a JPEG snapshot from `CAMERA_URL` and measures the mean brightness of a box (`OLED_BOX=y0,y1,x0,x1`). | |

Environment variables:
- `OCD_HOST` and `OCD_TCL_PORT` (default `127.0.0.1:6666`)
- `PORT` (default `/dev/ttyUSB0`)
- `CAMERA_URL`
- `OLED_BOX`

**Watch out for state:** the PE43703 keeps its shift register and latched value between experiments. Power-cycle it, or write a known word, before each trial. See section 4 of the reverse-engineering notes.
