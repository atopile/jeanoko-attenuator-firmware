"""Drive STM32F1 GPIO through a running OpenOCD's Tcl port (default 127.0.0.1:6666).

Start OpenOCD with the target halted, e.g.
  openocd -f interface/cmsis-dap.cfg -c "transport select swd; adapter speed 1000; tcl_port 6666" \
          -f target/stm32f1x.cfg -c "init; reset halt"
"""
import os
import socket


class OCD:
    def __init__(s, host=os.environ.get("OCD_HOST", "127.0.0.1"), port=int(os.environ.get("OCD_TCL_PORT", "6666"))):
        s.k = socket.create_connection((host, port))
        s.k.settimeout(10)

    def cmd(s, c):
        s.k.sendall(c.encode() + b"\x1a")
        buf = b""
        while not buf.endswith(b"\x1a"):
            buf += s.k.recv(4096)
        return buf[:-1].decode().strip()

    def rd(s, a):
        return int(s.cmd(f"read_memory {a:#x} 32 1"), 0)

    def wr(s, a, v):
        s.cmd(f"write_memory {a:#x} 32 {{{v:#x}}}")


BASE = {"A": 0x40010800, "B": 0x40010C00, "C": 0x40011000}


def setup(o):
    o.wr(0x40021018, o.rd(0x40021018) | 0x1D)  # AFIO, IOPA, IOPB, IOPC clocks
    o.wr(0x40010004, 0x02000000)  # SWJ_CFG=010: JTAG off, SWD on (frees PA15/PB3/PB4)


def set_mode(o, port, pin, nib):
    """nib: 0x0 analog, 0x4 floating in, 0x8 pull in (ODR picks up/down), 0x2/0x3 push-pull out, 0x6 open-drain out."""
    b = BASE[port]
    reg = b + (0 if pin < 8 else 4)
    sh = (pin % 8) * 4
    o.wr(reg, (o.rd(reg) & ~(0xF << sh)) | (nib << sh))


def set_out(o, port, pin, val):
    o.wr(BASE[port] + 0x10, (1 << pin) if val else (1 << (pin + 16)))


def idr(o, port):
    return o.rd(BASE[port] + 8)
