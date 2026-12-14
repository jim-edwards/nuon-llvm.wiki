LLDB from nuon-llvm debugs NUON programs at source level: breakpoints by
function or line, stepping, backtraces, variables, registers and memory. It
talks the GDB remote protocol to one of two debug servers: Nuance, the
emulator, on the PC, or a debug stub on a real NUON player, reached
through a small USB adapter in controller port 1. Both work from the
command line and from Visual Studio Code
([below](#visual-studio-code)).

> **Note: debugging on a real player has been tested only on the Samsung
> DVD-N501** (BIOS 1.3.52). The stub relies on addresses in that BIOS, so
> other players need those addresses found first; see
> [Other players](#other-players).

![Two ways to debug a NUON program](images/debug-overview.svg)

| | In Nuance | On a player (N501) |
|---|---|---|
| Debug server | `nuance --gdb` (Linux), `Nuance.exe --gdb` (Windows), `nuance-cli --gdb`, the libretro core (#154) | the debug monitor on the player, `nuondbg.py` on the PC |
| What you need | Nuance | an RP2040 board, a controller cable, a CD-R per program |
| Breakpoints by function, file and line | yes | yes |
| Step, continue, backtrace, variables, memory | yes | yes (see [Limits](#limits)) |
| All four MPEs | yes, as threads MPE0 to MPE3 | MPE3, and the MPEs the program takes (nuonstub 18) |
| Stop a running program (Ctrl-C) | yes | yes |
| A crash stops in the debugger | yes (#154: `halt`, `breakpoint`, `excepsrc` errors) | yes (address errors, register file conflicts, `halt`) |
| Watchpoints | yes (#154: writes) | no |
| Stop at BIOS calls, interrupts, comm bus packets, DMA, video fields | yes (#154) | no |
| The program's `kprintf` output in the debugger | yes (#154) | no |

## Building a program for debugging

Build with `-g`, and link the program twice: COFF to run, ELF with the
debugging information for LLDB. Both have the same layout.

```sh
clang --target=nuon -g -O0 -c game.c -o game.o
clang --target=nuon -g -o game.cof game.o
clang --target=nuon -g -o game.elf game.o -Wl,--elf
```

Programs built with the VM Labs SDK (`mgcc`, linked by `vmld`) need no
relinking: `nuon-cof2elf` makes the ELF file from the linked COFF program,
and turns `mgcc -g`'s COFF debugging information into DWARF. LLDB then has
the functions, parameters and locals, types, globals and line numbers, of
the program and of the SDK libraries that were built with `-g`:

```sh
nuon-cof2elf game.cof -o game.elf      # sources next to game.cof, or --source-dir DIR
```

`mgcc`'s information says where a variable is for its whole block: at a
function's first line its arguments may not be in their registers yet
(`mgcc` schedules the copies later; `next` once), and in optimized code a
register variable shows the register's value even after `mgcc` reused it.
Globals are always right.

## Debugging in Nuance

Nuance has the debug server built in. Start it with `--gdb PORT`, in the
Windows and Linux builds or in the headless runner (or, in the libretro
core, with the core option *GDB debug server*; see
[More than breakpoints](#more-than-breakpoints)):

```text
nuance --gdb 5555 game.cof          Linux
Nuance.exe --gdb 5555 game.cof      Windows (--gdb goes before the file name)
nuance-cli --gdb 5555 game.cof      headless, no window
```

Nuance loads the program, stops before its first instruction and waits for
a debugger on `127.0.0.1:5555`. The Windows build says so in its title bar,
the Linux build on the terminal:

![Nuance on Windows waiting for a debugger](images/nuance-windows-waiting.png)

- A program loaded later (Load File, F2, drag and drop) waits for the
  debugger the same way.
- A debugger can also attach to a program that is already running, which
  stops it.
- The four MPEs are the debugger's threads 1 to 4, named MPE0 to MPE3, and
  all of them stop together.
- Breakpoints are kept by Nuance and checked before every packet, so the
  program's memory is never patched: they work in ROM and in MPE local
  memory too.
- The JIT is off while a debugger is connected, so games run slower. It
  comes back when the debugger leaves.
- When the debugger detaches or quits, the program runs on, and a debugger
  can attach again later. `kill` quits Nuance. One debugger at a time.

The debug server is in
[Nuance pull request #145](https://github.com/andkrau/NuanceResurrection/pull/145)
until it is merged.

### Example: Breakout

The examples below debug Stephen Anderson's homebrew *Breakout*, built from
its source release (`Breakout - Source Code.zip` in the NUON homebrew
collections) with nuon-llvm. `$VMLABS` names the SDK, for its headers and
libraries.

```sh
unzip "Breakout - Source Code.zip" && cd breakout
sed -i 's#\\#/#g' data.s        # its .binclude paths have Windows backslashes

clang --target=nuon -g -O0 -std=gnu89 -c breakout.c -o breakout.o
clang --target=nuon -g -O0 -std=gnu89 -c wave.c -o wave.o
clang --target=nuon -c data.s -o data.o

LIBS="-lmml2d -lmutil -lsprite -lnise -lmltxt"
clang --target=nuon -g -o breakout.cof breakout.o data.o wave.o $LIBS
clang --target=nuon -g -o breakout.elf breakout.o data.o wave.o $LIBS -Wl,--elf

nuance --gdb 5555 breakout.cof
```

`-std=gnu89` lets the 2002 code's implicit declarations through; what is
left are warnings, one of them a real bug (`Credits()` writes
`txt_pos[3]` of a three-element array). `-O0` keeps every variable where
the debugger can see it; optimized code works too, with some variables
"optimized out".

### LLDB on the command line

Attach with the ELF file:

```sh
lldb breakout.elf -o "gdb-remote 5555"
```

A session on Breakout (output shortened), attached while the menu was
showing. Break when a ball is served, send it up at the bricks, then break when it hits one:

```text
(lldb) gdb-remote 5555
Process 1 stopped
* thread #1, name = 'MPE3', stop reason = signal SIGINT
       frame #0: 0x80014154 breakout.elf`VideoSync at breakout.c:1229:5
-> 1229	    while (ret == 0) {
(lldb) breakpoint set -n ball_serve
Breakpoint 1: where = breakout.elf`ball_serve + 26 at breakout.c:298:6, address = 0x80012860
(lldb) continue
         (Start Game in Nuance, then press A to serve)
* thread #1, name = 'MPE3', stop reason = breakpoint 1.1
       frame #0: 0x80012860 breakout.elf`ball_serve(a=0) at breakout.c:298:6
-> 298 		if (level >= 1 && level <=3) xdif = 0;
(lldb) bt
* thread #1, name = 'MPE3', stop reason = breakpoint 1.1
   * frame #0: 0x80012860 breakout.elf`ball_serve(a=0) at breakout.c:298:6
     frame #1: 0x8001186a breakout.elf`main at breakout.c:171:5
(lldb) finish
* thread #1, name = 'MPE3', stop reason = step out
       frame #0: 0x8001186a breakout.elf`main at breakout.c:172:4
(lldb) p theball[0]
(BALL) {
  BallSpr = 0x800b5f28
  Ball = (img = 0x40115a00, dmaflags = 518208, width = 60, height = 60)
  xpos = 119
  ypos = 56
  dx = 2
  dy = 2
  active = 1
  collision = 0
}
(lldb) p theball[0].dy = -2
(int) -2
(lldb) breakpoint set -n remove_brick
Breakpoint 2: where = breakout.elf`remove_brick + 70 at breakout.c:323:26, address = 0x800142e0
(lldb) continue
* thread #1, name = 'MPE3', stop reason = breakpoint 2.1
       frame #0: 0x800142e0 breakout.elf`remove_brick(brk=5, value=3, a=0) at breakout.c:323:26
   322 	void remove_brick (int brk, int value, int a){
-> 323 		SPRRemoveSprite (bricks[brk].BrickSpr);
   324 		bricks[brk].visible = 0;
(lldb) bt
* thread #1, name = 'MPE3', stop reason = breakpoint 2.1
   * frame #0: 0x800142e0 breakout.elf`remove_brick(brk=5, value=3, a=0) at breakout.c:323:26
     frame #1: 0x800155f0 breakout.elf`check_bricks at breakout.c:505:8
     frame #2: 0x80012d40 breakout.elf`move_ball at breakout.c:562:4
     frame #3: 0x800118a8 breakout.elf`main at breakout.c:176:4
(lldb) p bricks[brk]
(BRICK) {
  BrickSpr = 0x800b6108
  x = 154
  y = 50
  visible = 1
}
(lldb) next
-> 324 		bricks[brk].visible = 0;
(lldb) thread list
* thread #1: tid = 0x0004, 0x80014314 breakout.elf`remove_brick(brk=5, value=3, a=0) at breakout.c:324:9, name = 'MPE3', stop reason = step over
  thread #2: tid = 0x0001, 0x20301e42, name = 'MPE0'
  thread #3: tid = 0x0002, 0x2030010e, name = 'MPE1'
  thread #4: tid = 0x0003, 0x20300106, name = 'MPE2'
(lldb) breakpoint delete --force
(lldb) detach
```

MPE0 to MPE2 are running the sprite library's renderer from their local
memory (`0x2030xxxx`), so they have no source lines. Useful commands:

| Command | Does |
|---|---|
| `b remove_brick`, `b breakout.c:323` | breakpoint on a function, or a line |
| `c`, Ctrl-C | continue; stop the running program |
| `n`, `s`, `finish`, `si` | step over, into, out of; one packet |
| `bt`, `up`, `down`, `frame variable` | the call stack and the frame's variables |
| `p expr`, `p var = value` | evaluate C, or change a variable |
| `register read`, `memory read -c 64 addr` | registers (all MPE registers, `register read -a`) and memory |
| `disassemble -f`, `disassemble -s addr` | the code as packets |
| `thread list`, `thread select 2` | the MPEs; look at another one |
| `detach`, `kill` | leave the program running; quit Nuance |

### Visual Studio Code

The [LLDB DAP](https://marketplace.visualstudio.com/items?itemName=llvm-vs-code-extensions.lldb-dap)
extension debugs in VS Code with LLDB's debug adapter, `lldb-dap`, which
comes with nuon-llvm.

1. Install the **LLDB DAP** extension (`llvm-vs-code-extensions.lldb-dap`).
2. In the VS Code settings, set **Lldb-dap: Executable-path**
   (`lldb-dap.executable-path`) to nuon-llvm's `bin/lldb-dap`
   (`bin\lldb-dap.exe` on Windows).
3. Add an attach configuration to the project's `.vscode/launch.json`:

   ```json
   {
     "version": "0.2.0",
     "configurations": [
       {
         "name": "Nuance",
         "type": "lldb-dap",
         "request": "attach",
         "program": "${workspaceFolder}/breakout.elf",
         "gdb-remote-port": 5555
       }
     ]
   }
   ```

4. Start Nuance with `--gdb 5555` and the program, then start debugging
   (F5).

The extension lets the program run once it has attached, so set the
breakpoints you want first (one on `main` stops it at the start). From
there it is the usual VS Code debugger:

**Breakpoints** are set in the margin (F9). When one is hit, the line is
highlighted and the Variables pane shows the function's locals. Nuance's
window shows the frame as it was when the program stopped.

![VS Code stopped at a breakpoint in Breakout's ball_serve, with Nuance beside it](images/vscode-breakpoint.png)

**Stepping**: F10 steps over a line, F11 into a call, Shift+F11 out of the
function. The **Debug Console** evaluates C expressions in the current
frame: `theball[a]` prints the struct, and `theball[a].dy = -2` changes it
(here, sending the ball up at the bricks).

**Call stack**: each MPE is a thread. When a breakpoint in `remove_brick`
is hit, MPE3 shows the whole chain `remove_brick` ← `check_bricks` ←
`move_ball` ← `main`; the other MPEs are paused with it. Click a frame to
see its source and variables.

![The call stack of MPE3 at a breakpoint in remove_brick, with its arguments](images/vscode-call-stack.png)

**Watch** expressions are evaluated at every stop. Here `score` and
`numbricks` after the ball took out two bricks; stepping over a call in
`check_bricks` stopped again at the `remove_brick` breakpoint for the second
brick, and Breakout's own score line agrees:

![Watch expressions for score and numbricks while stepping through remove_brick](images/vscode-watch.png)

**Disassembly and registers**: *Open Disassembly View* (the command
palette, or right-click in the editor) shows the packets with the source
lines between them, and steps one packet at a time while it has the focus.
The Variables pane has the MPE's registers under **Registers**: `general`
(r0 to r31, pc, cc, rz and the rest) and `control` (mpectl, intsrc and the
other control registers).

![The disassembly view: NUON packets with the C source lines between them](images/vscode-disassembly.png)

**Pause** (F6) stops the program wherever it is. In library code without
debug information, such as the sprite library's `_SPRWait` here, VS Code
shows the disassembly, with `main` below it on the stack:

![Paused inside _SPRWait, called from main](images/vscode-pause.png)

**Stop** (Shift+F5) detaches: the game runs on, and F5 attaches again.

### More than breakpoints

[Nuance pull request #154](https://github.com/andkrau/NuanceResurrection/pull/154),
which builds on #145, makes the program stop for more than breakpoints and
steps, sends its `kprintf` output to the debugger, and adds monitor
commands for what a debugger cannot do by itself. The libretro core gets
the debug server too, as the core option *GDB debug server*.

#### Crashes

An exception that an MPE raises stops the program, with what it was as the
stop reason: MPE3's `halt`, a `breakpoint` instruction on any MPE, or an
error bit in `excepsrc`. The signals are the stub's on a real player
(SIGABRT for `halt`, SIGTRAP, SIGILL, SIGSEGV). MPE0 to MPE2 end their work
with `halt`, so their halts do not count. When every MPE has halted, the
program has ended and the debugger says so.

```text
* thread #1, name = 'MPE3', stop reason = halt (excepsrc 0x1)
    frame #0: 0x80011200 feat.elf`main at feat.c:27:3
(lldb) c
Process 1 exited with status = 0 (0x00000000)
```

#### Watchpoints

`watchpoint set variable score` in LLDB (in VS Code's Debug Console, with
a backquote in front) stops the program after the packet that changed the
value, on the MPE that ran it. Here the watchpoint on Breakout's `score`
stops in `remove_brick`, right after the line that added a brick's points;
the call stack shows how it got there, the Debug Console the old and new
values:

![A watchpoint on score stops in remove_brick after the score changed](images/vscode-watchpoint.png)

Watchpoints are for writes, and a write that leaves the value as it was
does not stop.

#### Event breakpoints

Monitor commands set breakpoints on things that happen in the hardware:

| Command | Stops |
|---|---|
| `break bios [NAME...]` | at every BIOS call, or at these (`MemAlloc`, `VidSync`, ...), before the call runs: the arguments are still in `r0` to `r5`, the caller in `rz` |
| `break interrupt [NAME...]` | when an MPE takes an interrupt (`commrecv`, `audio`, `systimer1`, ...) |
| `break comm` | when an MPE sends a comm bus packet |
| `break dma` | when an MPE starts a DMA transfer |
| `break field [N]` | after N video fields (1 if no N): one frame at a time |
| `break`, `break clear [KIND]` | list them; remove them |

In LLDB a monitor command is `process plugin packet monitor COMMAND`
(`command alias mon process plugin packet monitor` makes that `mon
COMMAND`); in VS Code's Debug Console it is the same with a backquote in
front. The stop reason says what happened (`BIOS call _VidSync`,
`level 1 interrupt: audio`, `linear DMA reading 0x8074f420 ...`). With the
BIOS's symbols loaded (below), a stop at a BIOS call shows the whole way
there, here from Breakout's menu:

![Stopped at the BIOS call _VidSync, called from VideoSync, menu, title and main](images/vscode-bios-call.png)

The threads are named after the overlay they run, if any (`MPE1 spritec`
above: the sprite library's renderer).

#### Monitor commands

| Command | Does |
|---|---|
| `status` | the MPEs: pc, interrupt and exception registers, comm bus, the overlay each runs |
| `bios-symbols [FILE]` | write a symbol file of the BIOS for LLDB, and print the two commands that load it |
| `overlays` | the overlays (sections of the program that run from MPE local memory) each MPE holds, and which one runs |
| `screenshot [FILE]` | save the picture as a PNG file |
| `dump [MPE] [FILE]` | save an MPE's local memory (`mpe0.bin` ... `mpe3.bin`) |
| `reset` | load the program again at the next continue; it stops at its entry point |
| `jit [on\|off]` | the JIT: on to run fast to a point (breakpoints and steps can be missed), then off again |
| `help` | the list |

![status and overlays in VS Code's Debug Console](images/vscode-monitor.png)

`bios-symbols` writes LLDB's JSON symbol file format: the routines of
Nuance's BIOS (`bios.cof`) and the name of every BIOS call at the address
its handler runs from. Load it once per session:

```text
(lldb) mon bios-symbols /tmp/nuance-bios.json
(lldb) target modules add /tmp/nuance-bios.json
(lldb) target modules load --file nuance-bios.json --slide 0
```

In VS Code the three lines can go in the launch configuration, so that
every session has the symbols:

```json
"postRunCommands": [
  "process plugin packet monitor bios-symbols /tmp/nuance-bios.json",
  "target modules add /tmp/nuance-bios.json",
  "target modules load --file nuance-bios.json --slide 0"
]
```

#### kprintf

What the program prints with `kprintf` appears in LLDB's terminal and in
VS Code's Debug Console while it runs.

### Nuance on another machine

The debug server listens on `127.0.0.1`. To debug Nuance running on
another machine (or in a virtual machine), forward the port over SSH and
attach to the local end:

```sh
ssh -N -L 5555:127.0.0.1:5555 user@other-machine
```

This is how LLDB on a Linux PC debugged the Windows build in a VM, with the
same commands as above. With #154, `--gdb HOST:PORT` listens on another
address instead (`--gdb 0.0.0.0:5555` on every one): anyone who can reach
it can control the emulator and read its memory, so keep it to networks
you trust.

## Debugging on a NUON player

Three pieces work together:

- **The nuonlink adapter**: an RP2040 board on a cut controller cable in
  controller port 1, running the `nuonlink` app of
  [joypad-os](https://github.com/joypad-ai/joypad-os). To the player it is
  a serial port (the BIOS's own `/dev/tty0` driver) and a gamepad. To the
  PC it is three USB serial ports.
- **The debug monitor disc**: a CD-R made for the program, carrying it and
  its data files. The monitor shows the program's name and waits: **A or
  START** on a controller runs the program as it is, and the PC connecting
  starts the debugger, with the program loaded and stopped at its entry
  point.
- **`nuondbg.py`** on the PC: the GDB server LLDB connects to. It talks to
  the monitor's debug stub over the *HAL link*: the stub calls the BIOS's
  own controller port routines to read and write registers of the
  adapter's.

> **Where the code is.** The player-side code (the debug monitor and
> stub) and the PC tools (`nuondbg.py`, `mkdebugdisc.py`) are in nuon-llvm's
> [`debugger`](https://github.com/jim-edwards/nuon-llvm/tree/main/debugger)
> directory; the commands below run from there. The adapter firmware is on
> the [`nuonlink-pr` branch](https://github.com/jim-edwards/joypad-os/tree/nuonlink-pr)
> of a joypad-os fork until it is merged upstream.

### What you need

Hardware:

- An **RP2040 board**: the Waveshare RP2040-Zero (used here), a Raspberry
  Pi Pico or an Adafruit KB2040.
- A **NUON controller cable** to cut: an extension cable, or the cable of a
  broken controller.
- A **CD burner** and CD-Rs.
- A **controller in port 2**, or the IR remote, is handy but not needed:
  the adapter presses A for you.

Software on the PC:

- **nuon-llvm**, built as described on [Building](Building): `clang`,
  `llvm-mc`, `lldb` and the disc tools (`nuon-createcd`). Put its `bin`
  directory on your `PATH`: the tools below look for them there.
- The **VM Labs NUON SDK**, with `VMLABS` set to its `vmlabs` directory:
  the monitor is built with its compiler and libraries, and
  `nuon-createcd` takes the signed CD loader from it.
- **Python 3**, and `genisoimage` for the disc image.
- A **serial terminal** for the adapter's console: `picocom`, `minicom` or
  `screen` on Linux and macOS, PuTTY on Windows.
- For the adapter's firmware: the Arm GNU toolchain (`arm-none-eabi-gcc`)
  and CMake.

### Building the adapter

![Wiring an RP2040-Zero to a NUON controller cable](images/debug-cable.svg)

| Controller cable | RP2040 board | Notes |
|---|---|---|
| DATA | GP2 | the firmware reads and drives it |
| CLOCK | GP3 | must be GP3: the firmware's PIO program waits on GPIO 3 |
| GND | GND | |
| VCC | not connected | tape it off; the board runs from USB |

Wire colours are not standard. To find the wires:

1. With the cable plugged into the player and the player **off**, the wire
   with continuity to the outer shell of a video or audio jack is **GND**.
2. With the player **on**, measure each other wire against GND. The one at
   a steady 3.3 to 5 V is **VCC**: tape it off.
3. If a signal wire idles near 5 V, do not connect it to the RP2040 without
   a level shifter. On the N501 both connect directly.
4. Connect the remaining two to GP2 and GP3 either way round. Once the
   firmware is on the board, the `ESC p` console command says whether the
   clock is on GP3 or the two wires need swapping.

The player clocks the bus all the time it is on, at about 1 MHz. In a
twisted cable every DATA edge puts a spike on CLOCK; the firmware ignores
the clock for a moment after each DATA change, so no resistors or
capacitors are needed.

### Flashing the firmware

```sh
git clone -b nuonlink-pr https://github.com/jim-edwards/joypad-os.git
cd joypad-os && make init
make nuonlink_rp2040zero        # or nuonlink_pico, nuonlink_kb2040
```

Hold the board's BOOT button while plugging it into USB, and copy
`releases/joypad_os_<commit>_nuonlink_rp2040zero.uf2` to the `RPI-RP2`
drive that appears. Later updates can skip the button: `ESC B` on the
console reboots the board into the same drive.

### Connecting the adapter to the PC

The adapter is one USB device with three serial ports, always in this
order:

| Interface | Port | Used for |
|---|---|---|
| 0 | `Nuon tty0` | what programs on the player read and write on `/dev/tty0` |
| 2 | `Nuon bus log` | the adapter's console, and a log of the player's bus frames |
| 4 | `Nuon debug link` | the HAL link, for `nuondbg.py` |

Finding them:

- **Linux**: `ls -l /dev/serial/by-id/` shows
  `usb-Joypad_Nuon_Link_Adapter_<serial>-if00`, `-if02` and `-if04`,
  linked to the `/dev/ttyACM*` they are. `nuondbg.py` finds the debug link
  by itself.
- **macOS**: three `/dev/cu.usbmodem…` ports, in interface order.
- **Windows**: three COM ports in Device Manager, in interface order.

Elsewhere than Linux, give `nuondbg.py` the debug link port with `--port`.

On Linux, let your user open the ports and keep ModemManager away from them
(its probing writes stray bytes that confuse the stub): create
`/etc/udev/rules.d/60-nuonlink.rules` with

```
SUBSYSTEM=="tty", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="10c9", TAG+="uaccess", MODE="0660", ENV{ID_MM_DEVICE_IGNORE}="1"
```

and run `sudo udevadm control --reload` before plugging the adapter in.

**The console.** Open the bus log port in your terminal, for example
`picocom -q /dev/serial/by-id/usb-Joypad_Nuon_Link_Adapter_*-if02`. It
prints the player's bus traffic. A command is the **ESC** key followed by
one key:

| Keys | Does |
|---|---|
| `ESC h` | lists the commands |
| `ESC A` | presses A on the adapter's gamepad (gets past the "not certified" warning); `ESC X` presses START |
| `ESC p` | pin check: which wire carries the clock |
| `ESC s` | counters: frames seen and answered |
| `ESC v` | logs every bus frame, or only the unusual ones |
| `ESC B` | reboots the board into its USB bootloader, for flashing |
| `ESC i` | changes the adapter's identity. **Never while the player is on**: the BIOS stops part way through enumerating it, holds DATA low, and needs a power cycle. |

### Making a debug disc

Build the monitor once:

```sh
make -C disc PROG=nuonmon
```

Then a disc for each program. Give it the program's COFF file as linked
(or the `NUON.CD` it came in), and with `--data` the directory of files
that go next to `NUON.CD` on the program's own disc:

```sh
python3 host/mkdebugdisc.py game.cof --data path/to/game/disc --iso debug.iso
```

Burn `debug.iso` with any burning program at **8x**, for example
`cdrecord -v speed=8 -dao debug.iso`. The image has about 400 MB of filler
around `NUON.CD`: without it the N501 ejected the disc.

The monitor carries up to 5 MB of program. It loads the COFF file as the
BIOS does, sections for MPE local memory included.

### A debugging session

![A debugging session with the debug monitor disc](images/debug-session.svg)

1. Plug the adapter into controller port 1 and into the PC, open the
   console in your terminal, put the debug disc in and switch the player
   on. Leave the adapter alone while the disc loads: the BIOS finds it by
   itself.
2. At the "not certified" warning screen, press **ESC A** in the console
   (or A on a controller in port 2).
3. The monitor shows the program's name. To run it without the debugger,
   press A or START on a controller. To debug it, start the debug server:

   ```sh
   python3 host/nuondbg.py serve --disc
   ```

   It prints `the monitor loaded the disc's program` and waits for LLDB on
   port 5555 (`--listen` for another).
4. Start LLDB with the program's ELF file:

   ```sh
   lldb game.elf -o "gdb-remote 5555"
   ```

   The program is stopped at its entry point. Debug as usual: Ctrl-C stops
   it while it runs.

A session on the N501 with the mml2d `life` sample from the SDK, built with
clang `-g`:

```text
(lldb) gdb-remote 5555
Process 1 stopped
* thread #1, stop reason = signal SIGTRAP
       frame #0: 0x80010000 life.elf`__start
(lldb) breakpoint set -n main
Breakpoint 1: 2 locations.
(lldb) continue
Process 1 resuming
Process 1 stopped
* thread #1, stop reason = breakpoint 1.1
       frame #0: 0x800115f0 life.elf`main at life.c:174:2
   173 	/* Initialize the system resources and graphics context to a default state. */
-> 174 		mmlPowerUpGraphics( &sysRes );
   175 		mmlInitGC( &gc, &sysRes );
(lldb) next
Process 1 stopped
* thread #1, stop reason = step over
       frame #0: 0x80011608 life.elf`main at life.c:175:2
-> 175 		mmlInitGC( &gc, &sysRes );
(lldb) breakpoint set -f life.c -l 262
Breakpoint 2: where = life.elf`main + 1242 at life.c:262:12, address = 0x80011a80
(lldb) continue
Process 1 resuming
Process 1 stopped
* thread #1, stop reason = breakpoint 2.1
       frame #0: 0x80011a80 life.elf`main at life.c:262:12
   260 			initGrid( X );
   261 			m2dFillColr( &gc, &screen, NULL, kGray );
-> 262 			object = rand( )%3;
   263 			while( births - deaths > 400 )
(lldb) frame variable births deaths
(int) births = 1197
(int) deaths = 0
(lldb) breakpoint delete -f
(lldb) detach
Process 1 detached
```

After `detach` the program runs on. Starting `nuondbg.py serve` again (no
`--disc`: the program is already loaded) stops it wherever it is, and LLDB
can connect again.

**Code on other MPEs.** With nuonstub 18, an MPE the program has started
with `_MPEAlloc` and `_MPERun` is a thread of its own. Here a test program
runs a counting loop on MPE1, with a breakpoint at its subroutine in
MPE1's instruction RAM:

```
(lldb) breakpoint set -a 0x20300410
Breakpoint 2: address = 0x20300410
(lldb) continue
Process 1 resuming
Process 1 stopped
* thread #2, stop reason = breakpoint 2.1
       frame #0: 0x20300410
->  0x20300410: add    #1,r0
(lldb) thread list
Process 1 stopped
  thread #1: tid = 0x0004, 0x800110f4 mpetest.elf`tick at mpetest.c:13:10
* thread #2: tid = 0x0002, 0x20300410, stop reason = breakpoint 2.1
(lldb) si
* thread #2, stop reason = instruction step into
       frame #0: 0x20300412
(lldb) register read pc r0
  pc = 0x20300412
  r0 = 0x028fa2bf
```

Thread ids are the MPE number plus one (tid 4 is MPE3). `memory read` of a
local address (`0x20000000` to `0x207FFFFF`) reads the selected thread's
MPE. For symbols, add the ELF file the MPE's code was linked from with
`target modules add`.

**A newer build without a new disc.** `serve --disc --update newer.elf`
loads the program from the disc, then compares each 1 KB block with the
newer build and sends only the blocks that differ (about 17 KB a second), so
a small change does not need a new CD-R.

**Quick checks** without LLDB: `python3 host/nuondbg.py version`, `regs`,
and `read ADDR LEN` (hex address).

**Monitor commands on a player** (`process plugin packet monitor ...`):

| Command | Does |
|---|---|
| `break-in [on\|off]` | whether Ctrl-C can stop the running program; off for programs that drive the HAL hard themselves (nuonstub 19) |
| `all-stop [on\|off]` | on (the default): a stop halts all the program's MPEs. Off: only the MPEs with breakpoints; the others run on, and a step on their threads is refused |
| `write ADDR FILE` | write a file into the program's memory (hex address), checked by CRC; about 4 KB a second |

**Program output.** What the program prints with `kprintf`, or writes to
stdout and stderr (`printf`), appears in LLDB's terminal each time the
program stops (nuonstub 20; 21 for more than one line per stream: a
player's BIOS has no console and fails those writes, and the C library then
gives up on the stream). The stub keeps the last 2 KB between two stops.

### Example: Doom

A real game on the N501: Andreas Binner's open-platform port of VM Labs'
Doom (`Doom - Source Code.zip` in the NUON homebrew collections), built with
the VM Labs SDK. It is an SDK program debugged through `nuon-cof2elf`, it
reads the shareware `doom1.wad` (4 MB) from the CD with a CD library of its
own, and it runs code on every MPE: sound on MPE0, the blitters on MPEs 1
and 2, the game on MPE3. It needs nuonstub 21 (`nuondbg.py version`): with
an older one, a `continue` from a stop in the middle of the game loses the
stub.

**Build it** in the port's `doom` directory. The Makefile already compiles
with `mgcc -g -Os`; with the SDK's tools on `PATH` and `VMLABS` set:

```sh
mkdir -p merlin
make merldoom.cof
nuon-vmstrip -F -o doom.cof merldoom.cof     # for the disc
nuon-cof2elf merldoom.cof -o doom.elf         # for LLDB: the sources are next to it
```

**Make the disc**, with the WAD file next to `NUON.CD` where the game looks
for it, and burn it at 8x:

```sh
mkdir data && cp doom1.wad data/
python3 host/mkdebugdisc.py --name "Doom (mgcc -g)" doom.cof --data data --iso debug-doom.iso
```

**Start the session** as above: switch the player on with the disc in,
**ESC A** at the warning screen, and the monitor shows the program:

![The debug monitor with Doom on the disc](images/debug-doom-monitor.png)

```sh
python3 host/nuondbg.py serve --disc
lldb doom.elf -o "gdb-remote 5555"
```

The server says that the program's heap (older SDK library) stops at the
stub: it found the limit in the old C library's `sbrk` and capped it under
the monitor.

**Turn break-in off while the WAD loads.** Doom's CD library takes over MPE1
and works the DVD drive through the HAL, the same HAL that the stub uses to
read the adapter in the background while the program runs (that is what
lets Ctrl-C stop it). With both going on, the game read nothing on two
boots of three, and `iso_read` still reported no error; Doom then stops in
`I_Error` ("doesn't have IWAD or PWAD id"). With break-in off, only a
breakpoint stops the program, so set one past the load first:

```text
(lldb) gdb-remote 5555
Process 1 stopped
* thread #1, stop reason = signal SIGTRAP
       frame #0: 0x80010000 doom.elf`__start
(lldb) process plugin packet monitor break-in off
break-in is off: only a breakpoint stops the running program
(lldb) breakpoint set -n G_DoLoadLevel
Breakpoint 1: where = doom.elf`G_DoLoadLevel + 22 at g_game.c:457, address = 0x8001b660
(lldb) continue
Process 1 resuming
```

"loading doom..." stays on the screen for 20 to 30 seconds while the WAD
comes off the CD. Then the first demo starts a level, and the title screen
stays up while the game is stopped:

![Doom stopped at G_DoLoadLevel, its title screen on the TV](images/debug-doom-title.jpg)

```text
Process 1 stopped
* thread #1, stop reason = breakpoint 1.1
       frame #0: 0x8001b660 doom.elf`G_DoLoadLevel at g_game.c:457
   456 	    //  setting one.
-> 457 	    skyflatnum = R_FlatNumForName ( SKYFLATNAME );
(lldb) bt
* thread #1, stop reason = breakpoint 1.1
   * frame #0: 0x8001b660 doom.elf`G_DoLoadLevel at g_game.c:457
     frame #1: 0x8001d4d8 doom.elf`G_InitNew(skill=sk_medium, episode=1, map=5) at g_game.c:1484
     frame #2: 0x8001da60 doom.elf`G_DoPlayDemo at g_game.c:1620
     frame #3: 0x8001bc2e doom.elf`G_Ticker at g_game.c:637
     frame #4: 0x8001ad38 doom.elf`TryRunTics at d_net.c:748
     frame #5: 0x80018320 doom.elf`D_DoomLoop at d_main.c:400
     frame #6: 0x80019630 doom.elf`D_DoomMain at d_main.c:1228
     frame #7: 0x80041f38 doom.elf`main(argc=1, argv=0x800abb24) at i_main.c:79
(lldb) p gameskill
(skill_t) sk_medium
(lldb) p numlumps
(int) 1264
(lldb) p lumpinfo[0]
(lumpinfo_t)  (name = "PLAYPAL", handle = 0, position = 12, size = 10752)
(lldb) memory read -c 16 0x40300000
0x40300000: 49 57 41 44 f0 04 00 00 b4 b7 3f 00 00 00 00 1f  IWAD......?.....
```

The WAD is in SDRAM at `0x40300000`, where the port reads it, and the
game's index of it has all 1264 lumps.

**Or leave the CD alone.** The CD phase does not always work under the
debugger, and a flaky drive makes it worse. The debugger can put the WAD
where the CD library would, and the game can jump over the CD code. It
takes 17 minutes over the link, so raise LLDB's packet timeout first:

```text
(lldb) settings set plugin.process.gdb-remote.packet-timeout 1500
(lldb) gdb-remote 5555
(lldb) breakpoint set -f d_main.c -l 600
Breakpoint 1: where = doom.elf`IdentifyVersion + 44 at d_main.c:600, address = 0x800186c8
(lldb) continue
Process 1 stopped
* thread #1, stop reason = breakpoint 1.1
       frame #0: 0x800186c8 doom.elf`IdentifyVersion at d_main.c:600
-> 600 		CDInit();
(lldb) process plugin packet monitor write 40300000 doom1.wad
wrote 4196020 bytes at 40300000 in 1003 s
(lldb) thread jump -f d_main.c -l 614
(lldb) breakpoint set -n G_DoLoadLevel
(lldb) continue
Process 1 resuming
                            DOOM Shareware Startup v1.10
V_Init: allocate screens.
M_LoadDefaults: Load system defaults.
Z_Init: Init zone memory allocation daemon.
W_Init: Init WADfiles.
 adding doom1.wad
===========================================================================
                                Shareware!
===========================================================================
M_Init: Init miscellaneous info.
R_Init: Init DOOM refresh daemon - [                   ]..
...
S_Init: Setting up sound.
S_Init: default sfx volume 8
HU_Init: Setting up heads up display.
ST_Init: Init status bar.
Process 1 stopped
* thread #1, stop reason = breakpoint 2.1
       frame #0: 0x8001b660 doom.elf`G_DoLoadLevel at g_game.c:457
```

Line 614 is the first line after the CD code. The startup log is Doom's
`printf` and `fprintf(stderr, ...)`, which the stub passes on at the stop.
Break-in can stay on all the way, since nothing else uses the HAL.

**Turn break-in back on** and stop where something takes damage in the
demo:

```text
(lldb) process plugin packet monitor break-in on
break-in is on: Ctrl-C stops the running program
(lldb) breakpoint set -n P_DamageMobj
Breakpoint 2: where = doom.elf`P_DamageMobj + 24 at p_inter.c:790, address = 0x80029456
(lldb) continue
Process 1 resuming
Process 1 stopped
* thread #1, stop reason = breakpoint 2.1
       frame #0: 0x80029456 doom.elf`P_DamageMobj(target=0x803b4eb8, inflictor=0x803b4eb8, source=0x800acefc, damage=0) at p_inter.c:790
-> 790 	    if ( !(target->flags & MF_SHOOTABLE) )
(lldb) bt 4
* thread #1, stop reason = breakpoint 2.1
   * frame #0: 0x80029456 doom.elf`P_DamageMobj(target=0x803b4eb8, inflictor=0x803b4eb8, source=0x800acefc, damage=0) at p_inter.c:790
     frame #1: 0x8002b6f8 doom.elf`PTR_ShootTraverse(in=0x00002444) at p_map.c:1014
     frame #2: 0x8002c902 doom.elf`P_TraverseIntercepts(func=(doom.elf`PTR_ShootTraverse at p_map.c:903), maxfrac=65536) at p_maputl.c:726
     frame #3: 0x8002cb70 doom.elf`P_PathTraverse(x1=28, y1=115584, x2=22, y2=1945310, flags=3, trav=(doom.elf`PTR_ShootTraverse at p_map.c:903)) at p_maputl.c:882
(lldb) p target->health
(int) 30
(lldb) p target->type
(mobjtype_t) MT_SHOTGUY
(lldb) p *target->info
(mobjinfo_t) {
  doomednum = 9
  spawnstate = 207
  spawnhealth = 30
  ...
  painchance = 170
  ...
}
(lldb) thread list
Process 1 stopped
* thread #1: tid = 0x0004, 0x80029456 doom.elf`P_DamageMobj(target=0x803b4eb8, inflictor=0x803b4eb8, source=0x800acefc, damage=0) at p_inter.c:790, stop reason = breakpoint 2.1
  thread #2: tid = 0x0002, 0x20300058 doom.elf
  thread #3: tid = 0x0003, 0x2030005a doom.elf
```

![Doom stopped in P_DamageMobj, a shotgun guy about to be hit](images/debug-doom-damage.jpg)

A hitscan attack (`PTR_ShootTraverse`) has hit the shotgun guy in the
middle of the screen, who still has all of his 30 health. At the
function's first line,
`inflictor` and `damage` show what their registers held before `mgcc`'s
copies (see [Building a program for debugging](#building-a-program-for-debugging)):
`next` once. Threads 2 and 3 are the blitters on MPEs 1 and 2, halted while
MPE3 is stopped. MPE0 is not listed: on the N501 the BIOS owns it.

**Continue, and stop again.** The demo plays on from there, and Ctrl-C
stops it wherever it is drawing:

```text
(lldb) breakpoint disable 2
(lldb) continue
Process 1 resuming
(lldb) process interrupt
Process 1 stopped
* thread #1, stop reason = signal SIGINT
       frame #0: 0x8003d860 doom.elf`V_DrawPatch(x=284, y=179, scrn=0, patch=0x80358ea8) at v_video.c:272
-> 272 			BlitToVideo(source, 1, 0, 0, 1, count, x, y+column->topdelta);
(lldb) thread list
Process 1 stopped
* thread #1: tid = 0x0004, 0x8003d860 doom.elf`V_DrawPatch(x=284, y=179, scrn=0, patch=0x80358ea8) at v_video.c:272, stop reason = signal SIGINT
  thread #2: tid = 0x0002, 0x20300058 doom.elf
  thread #3: tid = 0x0003, 0x20300054 doom.elf
(lldb) continue
Process 1 resuming
```

![Doom's demo playing on after stops in the middle of it](images/debug-doom-continued.jpg)

Before nuonstub 21, a `continue` from a stop like this lost the stub:
LLDB, unwinding the blitters' threads, read where their `r30` pointed
(`0x10000`, where the N501 has no memory), and the stub's load from there
never finished. `nuondbg.py` now refuses addresses outside the player's
memory map.

### How the stub works

![How nuonstub stops and resumes a program](images/debug-stop.svg)

- **It shares MPE3 with the BIOS.** The BIOS has to keep running while the
  program is stopped: its HAL drives the controller port, and the link to
  the PC with it. So the stub does not halt MPE3; it takes over the
  level-1 interrupt vector (`intvec1`). Every interrupt that is not for the
  stub goes on to the BIOS. Two BIOS handlers store the BIOS's vector back
  into `intvec1` after they run; the stub patches those two stores.
- **Where it lives.** The monitor copies the stub to `0x80740000`, the
  64 KB under the C stack, and lowers the program's heap limit (the SDK C
  library's `__heap_max`) to stay clear of it. It has to be in system RAM:
  run from SDRAM, the HAL link lost and garbled data.
- **Breakpoints** are trap packets written over the program's code,
  keeping the original. The trap is a branch to itself (`bra .,nop`): the
  program waits on it, and at the next video or timer interrupt the stub's
  vector sees the interrupted pc sitting on that branch and stops the
  program there, exactly at the breakpoint, a few milliseconds later.
- **Stepping** decodes the packet at the pc with `llvm-mc` and plants
  temporary traps on every way out of it (both delay slots of a branch),
  then resumes and removes them at the stop.
- **Resuming**: the stub raises the exception interrupt itself; the vector
  restores the program's registers and returns into it.
- **Break-in**: while the program runs, the HAL keeps reading the
  adapter's status in the background. When the PC sends anything
  (`nuondbg.py` sends two zero bytes on Ctrl-C), the next interrupt that
  finds the program in its own code stops it there, about 0.1 s later. It
  never stops the program inside a BIOS call, whose locks the stub may
  need.
- **Other MPEs** (nuonstub 18): the MPEs among 0 to 2 that the program
  has allocated are threads too, thread n + 1 for MPE n. The stub reads
  and writes them with the BIOS's `_MPEReadRegister` and
  `_MPEWriteRegister`, a one-word DMA into the MPE's window on the main
  bus, for both their local memory and their registers. A breakpoint at a
  local address (`0x20000000` to `0x207FFFFF`) goes into each of those
  MPEs as the `breakpoint` instruction, which halts that MPE alone. When
  the program stops, its other MPEs are halted too, and continue runs them
  all again. While such breakpoints are set, `nuondbg.py` stops the
  program for a moment three times a second to see whether one was hit. A
  step on an MPE's thread runs that MPE alone, with the MPE's own single
  step: one packet, a branch together with its delay slots, and `rti` to
  where it returns.
- **Program output** (nuonstub 20): the stub points two entries of the
  BIOS's jump table at itself, `kprintf` (an empty routine on the N501)
  and `_FileWrite`, and keeps what goes to `kprintf`, stdout and stderr in
  a 2 KB ring that `nuondbg.py` reads at each stop.
- **Faults**: while the program runs, the stub clears the halt bits of the
  `halt` instruction and of the error exceptions (`excephalten`), so a
  fault raises the exception interrupt instead of halting MPE3. LLDB shows
  it as SIGILL (a register file conflict), SIGSEGV (an address or DMA
  error) or SIGABRT (`halt`), at the faulting packet.

What the N501 taught us on the way, which Nuance did not:

- A load followed in the very next packet by a move into the register file
  through the memory unit (`mv_s`, `mv_v`, a move immediate) is a register
  file port conflict: `excepsrc` bit 4, and by default the MPE halts.
- The `breakpoint` instruction kills MPE3 even with its `excephalten` bit
  (bit 2) clear, while a port conflict with its bit cleared reaches the
  vector.
- A store to `intsrc` takes effect one packet late: the packet after it
  runs before the interrupt is taken. That is why the stub's trap is a
  branch to itself.
- MPE3 runs code from SDRAM, but the HAL's callbacks then misbehave.
- An MPE's pipeline holds two packets that run when it goes again,
  whatever is written to its pc registers. After a `breakpoint` the
  breakpoint is one of them, so writing 2 (go) to `mpectl` only stops it
  again. Writing `0x09800002`, as the BIOS's `_MPERun` does, empties the
  pipeline and starts at `pcfetch`.
- The BIOS's `_MPEReadRegister` and `_MPEWriteRegister` move an aligned
  pair of words, so a one-word write into an MPE's local memory also
  writes a stale word next to it. The debugger writes whole pairs.
- Never DMA from MPE3 into MPE3's own window (`0x21800000`): it locks the
  bus until the player is switched off.
- A load from an address with no memory behind it (`0x10000`) never
  finishes: no exception, MPE3 just stops, and the stub with it.

## Limits

### In Nuance

- **Crashes are the ones Nuance raises**: `halt`, `breakpoint` and a
  program's own writes to `excepsrc`. Nuance does not emulate address
  errors or register file conflicts, so a program that makes one runs on
  where the hardware would stop. Without #154 nothing stops at a crash:
  stop with Ctrl-C to look.
- **Watchpoints** (#154) are for writes only, and compare the value: a
  write of the same value does not stop. Without #154, `watchpoint set`
  fails.
- **Overlays that share an address**: LLDB keeps one section per address,
  the first the ELF file has there; code that runs from the others shows
  without symbols.
- **LLDB's batch mode** (`lldb -b`) stops running its commands at a stop
  that is not a breakpoint or a step: a crash, an event breakpoint or a
  pause. Its `-k` commands run then; or use LLDB interactively.
- **Speed**: the JIT is off while a debugger is connected.
- **Stepping is by packet**: `si` and the disassembly view step one
  packet, which may hold several instructions.

### On a player

- **MPEs 0 to 2 only once the program allocates them**, and only with
  nuonstub 18 (`nuondbg.py version`). MPE0 belongs to the BIOS on the N501.
  A breakpoint hit on them is noticed within a third of a second, so MPE3
  runs on a little after it.
- **Memory**: the monitor takes the 64 KB at `0x80740000`. A program with
  its own heap limit (not the SDK C library's), or with more than 64 KB of
  stack, can run over it.
- **Break-in waits for the program's own code**: a program inside a long
  BIOS call stops when the call returns, and code running from MPE local
  memory is not stopped until it is back in main memory.
- **Programs that use the HAL themselves** (a CD library such as Doom's)
  can fail while the stub reads the adapter in the background for
  break-in: `process plugin packet monitor break-in off` stops those reads
  (nuonstub 19), and only breakpoints stop the program then. `detach`
  turns them back on.
- **Stops while a CD library works the drive**: a second stop while
  Doom's CD library had MPE1 lost the stub once, before nuonstub 21 (so
  maybe the same bad read as above). `monitor write` avoids the CD phase.
- **`monitor write` is slow**: about 4 KB a second, a quarter of what the
  link carries.
- **2-byte packets**: on MPE3 the 4-byte trap covers the start of the next
  packet too, so a jump straight to that next packet while the breakpoint
  is set goes wrong, and a breakpoint on that next packet is refused (LLDB
  warns that it could not set it).
- **Delay slots**: a breakpoint in a branch's delay slots stops at the
  branch instead, before its slots run.
- **Interrupt handlers on MPE3**: the stub finds its stops at that
  interrupt level, so it cannot stop there, and the trap would spin with
  interrupts held off. `nuondbg.py` refuses a breakpoint in code that
  returns with `rti (rzi1)` (LLDB says it could not set it). Callbacks the
  BIOS runs from its interrupt end with `rts` like any function, so keep
  breakpoints out of those yourself.
- **More than 128 breakpoints** (32 before nuonstub 18): a branch to
  itself in the program stops it too.
- **Speed**: the HAL link moves about 17 KB a second each way with
  nuonstub 17 and adapter firmware from the `nuonlink-pr` branch
  (`nuondbg.py version` says "fast link"). Older firmware still works, at
  about 4 KB a second from the player and under 1 KB a second to it.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `gdb-remote 5555` says the connection was refused | Nuance is not running with `--gdb 5555`, or another program has the port (Nuance says "cannot listen on port"). On Windows, `--gdb PORT` has to come before the file name. |
| A second debugger is disconnected at once | Nuance serves one debugger at a time: detach the first. |
| VS Code does not start the debug session | Set `lldb-dap.executable-path` to nuon-llvm's `lldb-dap`; another LLDB's `lldb-dap` does not know the NUON. |
| Breakpoints stay grey (unverified), or stop on the wrong line | The ELF file is not the one the COFF file was linked with: link both from the same objects. |
| Variables show as "optimized out" | The code was built with optimization: build with `-O0` while debugging. |
| The player stays at the warning screen and `ESC p` shows DATA high 0% of the time | The BIOS lost track of the adapter part way through: after an `ESC i`, or with old firmware that took a pause of the bus clock for the player switching off. Power cycle the player; update the firmware. |
| `ESC A` does nothing at the warning screen | The BIOS did not find the gamepad: check `ESC p`, and that the adapter is in port 1. If the player was off for less than 3 seconds, the adapter kept the IDs of the last boot and the new BIOS never asks for the gamepad: switch the player off for at least 5 seconds. |
| A program that reads files from the CD itself finds nothing under the debugger, but works when started with A or START | The stub's background reads for break-in get in the way of its HAL calls: `process plugin packet monitor break-in off` before `continue`, with a breakpoint past the loading (see [Example: Doom](#example-doom)). |
| The program's `printf` output stops after its first line | nuonstub 20: the BIOS fails the write and the C library gives up on the stream. Make the disc again with the current monitor (nuonstub 21). |
| LLDB loses the connection during `monitor write` | The write took longer than LLDB's packet timeout: `settings set plugin.process.gdb-remote.packet-timeout 1500` before `gdb-remote`. Start LLDB again, connect (the program is still stopped) and write again. |
| `nuondbg.py` gets no answer | The monitor is not running (it shows the program's name once past the warning screen), or the debug link port is not the right one (`--port`). |
| The stub answers some commands but not others | A stray byte on the debug link port (a modem probe) put it one byte out of step. Set up the udev rule; write a single zero byte to the debug link port to put it back in step. |
| The adapter's ports vanish and come back | It was reflashed or reset; open the console again. |

## Working on the stub

The stub can also be loaded by hand, for trying new versions of it without
a new disc: the `linkboot` disc (`make -C disc iso`) is a boot monitor that
loads code sent over `/dev/tty0` and runs it, and `host/linkboot.py` sends
it. See
[`debugger/docs/debugger.md`](https://github.com/jim-edwards/nuon-llvm/blob/main/debugger/docs/debugger.md).

## Other players

The stub and the HAL link use these addresses in the N501's BIOS 1.3.52:

| Address | What |
|---|---|
| `0x80006248`, `0x80006250`, `0x80006258` | HAL jump table: controller port read, multi-byte write, write |
| `0x8078c3e0` | the BIOS's level-1 interrupt dispatcher |
| `0x8078a6d2`, `0x807917c0` | the two stores that put the BIOS's vector back in `intvec1` |

The first three are a jump table and may well be the same on other
players; the others are inside the BIOS's code and will differ between
BIOS builds. Porting the stub to another player means finding them in its
firmware.
