CC      := arm-none-eabi-gcc
OBJCOPY := arm-none-eabi-objcopy
SIZE    := arm-none-eabi-size
OPENOCD ?= openocd
OCD_IF  ?= interface/cmsis-dap.cfg

CFLAGS  := -mcpu=cortex-m3 -mthumb -Os -g -Wall -Wextra -Wno-unused-parameter \
           -ffunction-sections -fdata-sections -ffreestanding -fno-builtin
LDFLAGS := -nostdlib -nostartfiles -T link.ld -Wl,--gc-sections -Wl,-Map=fw.map

all: fw.bin

fw.elf: main.c link.ld logo.h font_big.h font_unit.h
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ main.c -lgcc
	$(SIZE) $@

fw.bin: fw.elf
	$(OBJCOPY) -O binary $< $@

flash: fw.elf
	$(OPENOCD) -f $(OCD_IF) -c "transport select swd; adapter speed 1000" -f target/stm32f1x.cfg \
	  -c "program fw.elf verify reset exit"

clean:
	rm -f fw.elf fw.bin fw.map

.PHONY: all flash clean

# Regenerate the bitmaps (needs: pip install cairosvg pillow numpy opencv-python-headless).
# Onest is OFL-licensed; download Onest SemiBold (600) from Google Fonts to tools/Onest-600.ttf first.
assets:
	python3 tools/logo_to_c.py tools/atopile-wordmark-on-dark.svg --width 124 > logo.h
	python3 tools/font_to_c.py tools/Onest-600.ttf --chars "0123456789." --height 24 --name big > font_big.h
	python3 tools/font_to_c.py tools/Onest-600.ttf --chars "dB" --height 12 --name unit > font_unit.h

.PHONY: assets
