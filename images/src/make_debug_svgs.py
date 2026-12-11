#!/usr/bin/env python3
"""Draws the Debugging page's diagrams: python3 images/src/make_debug_svgs.py
(writes images/debug-*.svg)."""

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent

SANS = "-apple-system, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

INK, MUTED, LINE, PAPER, PANEL = "#1f2328", "#59636e", "#d1d9e0", "#ffffff", "#f6f8fa"
BLUE, BLUE_BG = "#2563eb", "#dbeafe"
VIOLET, VIOLET_BG = "#7c3aed", "#f5f3ff"
ORANGE, ORANGE_BG = "#c2410c", "#fef3c7"
GREEN, GREEN_BG = "#1a7f37", "#dafbe1"
GREY = "#57606a"

# The wires of our cable; other cables differ
WIRE = {"GND": "#2563eb", "DATA": "#d4a72c", "CLOCK": "#1a7f37", "VCC": "#cf222e"}


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.parts, self.markers = [], set()

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill, stroke, r=8, dash=None, sw=1.5):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=13, fill=INK, weight=400, anchor="start", mono=False, italic=False):
        fam = MONO if mono else SANS
        st = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{fill}" '
                 f'font-weight="{weight}" text-anchor="{anchor}"{st}>{escape(s)}</text>')

    def _marker(self, color):
        self.markers.add(color)
        return f"arrow-{color[1:]}"

    def path(self, d, stroke=GREY, sw=1.5, dash=None, arrow=None, fill="none", cap="round"):
        a = ""
        if arrow in ("end", "both"):
            a += f' marker-end="url(#{self._marker(stroke)})"'
        if arrow in ("start", "both"):
            a += f' marker-start="url(#{self._marker(stroke)})"'
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                 f'stroke-linecap="{cap}" stroke-linejoin="round"{ds}{a}/>')

    def line(self, x1, y1, x2, y2, **kw):
        self.path(f"M{x1},{y1} L{x2},{y2}", **kw)

    def box(self, x, y, w, h, title, lines=(), fill=PAPER, stroke=GREY, tag=None, tag_fill=MUTED,
            mono_title=False):
        self.rect(x, y, w, h, fill, stroke)
        ty = y + 24
        if tag:
            self.text(x + 12, ty, tag, size=10.5, fill=tag_fill, weight=700, mono=True)
            ty += 19
        self.text(x + 12, ty, title, size=14.5, weight=700, mono=mono_title)
        for i, s in enumerate(lines):
            self.text(x + 12, ty + 20 + 17 * i, s, size=12, fill=MUTED)

    def header(self, title, sub):
        self.rect(0.5, 0.5, self.w - 1, self.h - 1, PAPER, LINE, r=12)
        self.text(28, 40, title, size=21, weight=700)
        self.text(28, 63, sub, size=13, fill=MUTED)

    def save(self, name):
        defs = "".join(
            f'<marker id="arrow-{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            f'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
            for c in sorted(self.markers))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">\n'
               f'<title>{escape(self.title)}</title>\n<defs>{defs}</defs>\n'
               + "\n".join(self.parts) + "\n</svg>\n")
        (OUT / name).write_text(svg)


def label_on(s, x, y, text, color=MUTED, anchor="middle", size=11.5):
    """A label with a white halo, so it reads over lines."""
    s.add(f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" fill="{color}" '
          f'font-weight="600" text-anchor="{anchor}" stroke="{PAPER}" stroke-width="4" '
          f'paint-order="stroke">{escape(text)}</text>')


def overview():
    s = Svg(1000, 560, "How LLDB reaches a NUON program, in Nuance and on a player")
    s.header("Two ways to debug a NUON program",
             "The same LLDB and the same ELF file with DWARF; only the GDB remote protocol server differs.")

    # In the emulator
    s.rect(24, 88, 952, 132, PANEL, LINE, r=10)
    s.text(40, 112, "IN THE EMULATOR", size=11, fill=MUTED, weight=700, mono=True)
    s.box(48, 126, 220, 78, "lldb", ["nuon-llvm", "prog.elf: symbols, DWARF"], fill=BLUE_BG,
          stroke=BLUE, mono_title=True)
    s.box(470, 126, 300, 78, "nuance-cli --gdb 5555", ["Nuance runs prog.cof; the four MPEs",
          "are threads; stops before the first packet"], fill=VIOLET_BG, stroke=VIOLET, mono_title=True)
    s.line(270, 165, 466, 165, stroke=BLUE, arrow="both")
    label_on(s, 368, 158, "GDB remote protocol, TCP")

    # On a player
    s.rect(24, 240, 952, 296, PANEL, LINE, r=10)
    s.text(40, 264, "ON A NUON PLAYER  ·  TESTED ON THE SAMSUNG DVD-N501 ONLY", size=11, fill=MUTED,
           weight=700, mono=True)
    s.box(48, 300, 150, 78, "lldb", ["nuon-llvm", "prog.elf"], fill=BLUE_BG, stroke=BLUE, mono_title=True)
    s.box(250, 300, 190, 112, "nuondbg.py", ["GDB server on the PC:", "loads the program, plans",
          "breakpoints and steps", "(decodes with llvm-mc)"], fill=PAPER, stroke=BLUE, mono_title=True)
    s.box(492, 300, 176, 112, "nuonlink adapter", ["RP2040-Zero with the", "joypad-os nuonlink app:",
          "serial port, gamepad", "and HAL link"], fill=ORANGE_BG, stroke=ORANGE)
    s.line(200, 339, 246, 339, stroke=BLUE, arrow="both")
    label_on(s, 223, 330, "TCP")
    s.line(442, 356, 488, 356, stroke=ORANGE, arrow="both")
    label_on(s, 465, 347, "USB")
    s.text(442, 432, "USB ports: Nuon tty0, Nuon bus log,", size=11, fill=MUTED)
    s.text(442, 447, "Nuon debug link", size=11, fill=MUTED)

    # The player
    s.rect(730, 284, 230, 236, VIOLET_BG, VIOLET, r=10)
    s.text(744, 306, "DVD-N501", size=14.5, weight=700)
    s.text(744, 323, "MPE3", size=11, fill=VIOLET, weight=700, mono=True)
    inner = [("your program", "stopped and resumed by the stub", PAPER),
             ("nuonstub", "resident at 0x80740000", GREEN_BG),
             ("BIOS + HAL", "keep the controller port going", PAPER),
             ("debug monitor (CD-R)", "carries your program", PAPER)]
    for i, (t, sub, fill) in enumerate(inner):
        y = 332 + i * 46
        s.rect(744, y, 202, 40, fill, VIOLET if fill != GREEN_BG else GREEN, r=6, sw=1.2)
        s.text(754, y + 17, t, size=12.5, weight=700, mono=t in ("nuonstub",))
        s.text(754, y + 32, sub, size=10.5, fill=MUTED)
    s.line(670, 356, 726, 356, stroke=ORANGE, arrow="both", sw=2.5)
    label_on(s, 698, 347, "port 1")
    s.text(560, 500, "Controller port 1: Polyface bus, clocked", size=11, fill=MUTED, anchor="middle")
    s.text(560, 515, "by the player at about 1 MHz", size=11, fill=MUTED, anchor="middle")
    s.save("debug-overview.svg")


def cable():
    s = Svg(1000, 640, "Wiring an RP2040-Zero to a NUON controller cable")
    s.header("The nuonlink adapter: RP2040-Zero to controller port 1",
             "Three wires. The board runs from USB; the player's VCC wire is not connected.")

    # PC and USB cable
    s.rect(300, 88, 200, 54, BLUE_BG, BLUE)
    s.text(400, 111, "PC (USB)", size=14, weight=700, anchor="middle")
    s.text(400, 129, "power + three serial ports", size=11.5, fill=MUTED, anchor="middle")
    s.line(400, 142, 400, 178, stroke=GREY, sw=5)

    # The board: Waveshare RP2040-Zero, top view, USB-C up
    bx, by, bw, bh = 290, 186, 220, 372
    s.rect(bx, by, bw, bh, "#1f4e8c", "#0f2f5c", r=14, sw=2)
    s.rect(bx + 80, by - 10, 60, 30, "#c9cdd2", "#8c959f", r=6)          # USB-C
    s.text(bx + 110, by + 9, "USB-C", size=10, fill=INK, weight=700, anchor="middle")
    s.text(bx + 110, by + 150, "RP2040-Zero", size=17, fill="#ffffff", weight=700, anchor="middle")
    s.text(bx + 110, by + 170, "Waveshare · top view", size=11, fill="#c8d7ee", anchor="middle")
    s.rect(bx + 70, by + 190, 80, 80, "#2b2b2b", "#111111", r=4)          # the chip
    s.text(bx + 110, by + 234, "RP2040", size=11, fill="#d0d7de", weight=700, anchor="middle", mono=True)
    for lx, name in ((bx + 62, "BOOT"), (bx + 128, "RESET")):
        s.rect(lx, by + 300, 30, 22, "#e6e8eb", "#8c959f", r=4)
        s.text(lx + 15, by + 338, name, size=9, fill="#c8d7ee", anchor="middle", weight=700)

    left = ["5V", "GND", "3V3", "GP29", "GP28", "GP27", "GP26", "GP15", "GP14"]
    right = ["GP0", "GP1", "GP2", "GP3", "GP4", "GP5", "GP6", "GP7", "GP8"]
    bottom = ["GP13", "GP12", "GP11", "GP10", "GP9"]
    pitch, top = 34, by + 30
    pin_y = {}
    for i, name in enumerate(left):
        y = top + i * pitch
        used = name == "GND"
        s.add(f'<circle cx="{bx}" cy="{y}" r="7" fill="{"#f0c541" if used else "#d8b54a"}" '
              f'stroke="#7d5f00" stroke-width="1.2"/>')
        s.text(bx + 14, y + 4, name, size=10.5, fill="#ffffff" if used else "#c8d7ee",
               weight=700 if used else 400, mono=True)
        pin_y[name] = (bx, y)
    for i, name in enumerate(right):
        y = top + i * pitch
        used = name in ("GP2", "GP3")
        s.add(f'<circle cx="{bx + bw}" cy="{y}" r="7" fill="{"#f0c541" if used else "#d8b54a"}" '
              f'stroke="#7d5f00" stroke-width="1.2"/>')
        s.text(bx + bw - 14, y + 4, name, size=10.5, fill="#ffffff" if used else "#c8d7ee",
               weight=700 if used else 400, anchor="end", mono=True)
        pin_y[name] = (bx + bw, y)
    for i, name in enumerate(bottom):
        x = bx + 30 + i * 40
        s.add(f'<circle cx="{x}" cy="{by + bh}" r="7" fill="#d8b54a" stroke="#7d5f00" stroke-width="1.2"/>')
        s.text(x, by + bh - 14, name, size=9.5, fill="#c8d7ee", anchor="middle", mono=True)

    # The controller cable, cut, coming from the player on the right
    px = 820
    s.rect(px, 210, 150, 300, PANEL, GREY, r=10)
    s.text(px + 75, 236, "NUON controller", size=13, weight=700, anchor="middle")
    s.text(px + 75, 253, "cable, cut", size=13, weight=700, anchor="middle")
    s.text(px + 75, 272, "plug in controller", size=11, fill=MUTED, anchor="middle")
    s.text(px + 75, 287, "port 1 of the player", size=11, fill=MUTED, anchor="middle")
    s.line(px + 75, 510, px + 75, 560, stroke=GREY, sw=8)
    s.text(px + 75, 580, "to the player", size=11, fill=MUTED, anchor="middle")

    ends = {"VCC": 320, "DATA": 370, "CLOCK": 420, "GND": 470}
    for name, y in ends.items():
        s.add(f'<circle cx="{px}" cy="{y}" r="5" fill="{WIRE[name]}"/>')
        s.text(px + 14, y + 4, name, size=12.5, weight=700, mono=True)

    w = 4
    # DATA -> GP2, CLOCK -> GP3
    gx, gy = pin_y["GP2"]
    s.path(f"M{px},{ends['DATA']} L700,{ends['DATA']} L700,{gy} L{gx},{gy}", stroke=WIRE["DATA"], sw=w)
    gx, gy = pin_y["GP3"]
    s.path(f"M{px},{ends['CLOCK']} L680,{ends['CLOCK']} L680,{gy} L{gx},{gy}", stroke=WIRE["CLOCK"], sw=w)
    label_on(s, 600, pin_y["GP2"][1] - 8, "DATA → GP2", color=INK)
    label_on(s, 600, pin_y["GP3"][1] + 20, "CLOCK → GP3", color=INK)
    # GND around the bottom of the board to the left GND pin
    gx, gy = pin_y["GND"]
    s.path(f"M{px},{ends['GND']} L740,{ends['GND']} L740,600 L230,600 L230,{gy} L{gx},{gy}",
           stroke=WIRE["GND"], sw=w)
    label_on(s, 480, 596, "GND → GND", color=INK)
    # VCC: taped off
    s.path(f"M{px},{ends['VCC']} L740,{ends['VCC']}", stroke=WIRE["VCC"], sw=w)
    s.path("M728,308 L752,332 M752,308 L728,332", stroke=INK, sw=3)
    label_on(s, 762, 349, "VCC: not connected", color=WIRE["VCC"])

    s.text(28, 626, "Wire colours are those of the cable we used; check yours. The firmware's PIO program "
           "reads the clock on GP3 only.", size=11.5, fill=MUTED)
    s.save("debug-cable.svg")


def stop():
    s = Svg(1000, 500, "How nuonstub stops and resumes a program on MPE3")
    s.header("Stopping a program without stopping the player",
             "The stub shares MPE3 with the BIOS: it takes the level-1 interrupt vector, and the BIOS keeps "
             "running the controller port.")

    s.box(40, 100, 220, 92, "Your program", ["runs on MPE3 until it waits", "on a trap: bra .,nop"],
          fill=PAPER, stroke=VIOLET, tag="MPE3")
    s.box(390, 100, 230, 92, "The next interrupt", ["video or timer (level 1); a", "fault: the exception interrupt"],
          fill=ORANGE_BG, stroke=ORANGE, tag="HARDWARE")
    s.box(740, 100, 220, 92, "Stub vector", ["intvec1 = 0x80740000; is the", "pc on a trap? (BIOS patched)"],
          fill=GREEN_BG, stroke=GREEN, tag="NUONSTUB")
    s.line(262, 146, 386, 146, stroke=GREY, arrow="end")
    label_on(s, 324, 138, "waits")
    s.line(622, 146, 736, 146, stroke=GREY, arrow="end")

    s.box(740, 262, 220, 92, "Save the registers", ["r0-r31, cc, pc, rz and", "the control registers"],
          fill=GREEN_BG, stroke=GREEN)
    s.line(850, 194, 850, 258, stroke=GREEN, arrow="end")
    label_on(s, 850, 230, "stopped")

    s.box(390, 262, 230, 92, "nuonstub at base level", ["answers the PC over the", "HAL link; BIOS interrupts run"],
          fill=GREEN_BG, stroke=GREEN)
    s.line(738, 308, 624, 308, stroke=GREEN, arrow="end")
    label_on(s, 681, 300, "rti")

    s.box(40, 262, 220, 92, "Resume", ["the stub raises the exception;", "the vector restores, rti"],
          fill=GREEN_BG, stroke=GREEN)
    s.line(388, 308, 264, 308, stroke=GREEN, arrow="end")
    label_on(s, 326, 300, "continue / step")
    s.line(150, 260, 150, 196, stroke=GREEN, arrow="end")

    # Other interrupts
    s.box(740, 396, 220, 76, "BIOS dispatcher", ["0x8078c3e0 (BIOS 1.3.52)"], fill=PANEL, stroke=GREY)
    s.path("M962,146 L980,146 L980,434 L964,434", stroke=GREY, dash="5 4", arrow="end")
    label_on(s, 972, 380, "other interrupts", anchor="end")

    s.text(40, 410, "A trap is a branch to itself the PC writes over the program's", size=12.5, fill=MUTED)
    s.text(40, 428, "code, keeping the original; stepping plants temporary traps on", size=12.5, fill=MUTED)
    s.text(40, 446, "every way out of the packet at the pc (decoded with llvm-mc).", size=12.5, fill=MUTED)
    s.save("debug-stop.svg")


def session():
    lanes = [("PC", 170, BLUE, BLUE_BG), ("nuonlink adapter", 500, ORANGE, ORANGE_BG),
             ("DVD-N501", 830, VIOLET, VIOLET_BG)]
    steps = [
        (2, 2, "power on with the debug CD-R in", None),
        (2, 1, "the BIOS finds a serial port and a gamepad", "enumeration"),
        (2, 2, "\u201cnot certified\u201d warning screen", None),
        (0, 1, "ESC A in a terminal on the bus log port", None),
        (1, 2, "the gamepad presses A", None),
        (2, 2, "the monitor shows the program and waits", None),
        (0, 2, "nuondbg.py serve --disc", "HAL link"),
        (2, 2, "the monitor loads the program, stopped at its entry", None),
        (0, 0, "lldb prog.elf, then gdb-remote 5555", None),
        (0, 2, "breakpoints, steps, reads, Ctrl-C", "HAL link"),
        (2, 0, "stops, registers, memory", "HAL link"),
    ]
    top, pitch = 128, 44
    h = top + pitch * len(steps) + 40
    s = Svg(1000, h, "A debugging session with the debug monitor disc")
    s.header("A debugging session on the player",
             "With a controller instead of the PC, A or START at the monitor runs the program without the debugger.")
    for name, x, stroke, fill in lanes:
        s.rect(x - 90, 82, 180, 32, fill, stroke, r=8)
        s.text(x, 103, name, size=13.5, weight=700, anchor="middle")
        s.line(x, 114, x, h - 24, stroke=LINE, sw=2, dash="4 4")
    for i, (a, b, text, via) in enumerate(steps):
        y = top + pitch * i + 14
        xa, xb = lanes[a][1], lanes[b][1]
        s.add(f'<circle cx="24" cy="{y - 4}" r="11" fill="{PANEL}" stroke="{GREY}" stroke-width="1.2"/>')
        s.text(24, y, str(i + 1), size=11, weight=700, anchor="middle")
        if a == b:
            s.rect(xa - 8, y - 14, 8 + 16, 20, lanes[a][3], lanes[a][2], r=4, sw=1)
            anchor, tx = ("start", xa + 24) if a < 2 else ("end", xa - 16)
            s.text(tx, y, text, size=12.5, anchor=anchor)
        else:
            color = lanes[a][2]
            s.line(xa, y - 4, xb + (-8 if xb > xa else 8), y - 4, stroke=color, sw=1.8, arrow="end")
            label_on(s, (xa + xb) / 2, y - 10, text, color=INK, size=12)
            if via:
                label_on(s, (xa + xb) / 2, y + 10, via, color=MUTED, size=10.5)
    s.save("debug-session.svg")


if __name__ == "__main__":
    overview()
    cable()
    stop()
    session()
