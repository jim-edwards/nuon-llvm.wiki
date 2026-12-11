LLDB from nuon-llvm debugs NUON programs at source level: breakpoints by
function or line, stepping, backtraces, variables, registers and memory. It
talks the GDB remote protocol to one of two debug servers: Nuance's
headless runner on the PC, or a debug stub on a real NUON player, reached
through a small USB adapter in controller port 1.

> **Note: debugging on a real player has been tested only on the Samsung
> DVD-N501** (BIOS 1.3.52). The stub relies on addresses in that BIOS, so
> other players need those addresses found first; see
> [Other players](#other-players).

![Two ways to debug a NUON program](images/debug-overview.svg)

| | In Nuance | On a player (N501) |
|---|---|---|
| Debug server | `nuance-cli --gdb` | `nuonstub` on the player, `nuondbg.py` on the PC |
| What you need | Nuance | an RP2040-Zero, a controller cable, a CD-R |
| Breakpoints by function, file and line | yes | yes |
| Step, continue, backtrace, variables, memory | yes | yes (see [Limits](#limits)) |
| All four MPEs | yes, as threads | MPE3 only |
| Stop a running program (Ctrl-C) | yes | yes, in the program's own code |
| Start-up | instant | about 5 minutes to load the stub |

## Building a program for debugging

Build with `-g`, and link the program twice: COFF to run, ELF with the
debugging information for LLDB. Both have the same layout.

```sh
clang --target=nuon -g -O0 -c game.c -o game.o
clang --target=nuon -g -o game.cof game.o
clang --target=nuon -g -o game.elf game.o -Wl,--elf
```

Programs built by the VM Labs compiler (`mgcc`) can be debugged at the
instruction level: link their objects again with
`clang --target=nuon ... -Wl,--elf` for an ELF file with their symbols.
LLDB does not read `mgcc`'s own (stabs) debugging information.

## Debugging in Nuance

`nuance-cli --gdb PORT` runs the program, stops before its first
instruction and waits for LLDB. The JIT is off while debugging, breakpoints
are checked on every packet (the program's memory is never patched), and
the four MPEs are LLDB's threads 1 to 4.

```sh
nuance-cli --gdb 5555 game.cof &
lldb game.elf -o "gdb-remote 5555"
```

The debug server is in
[Nuance pull request #145](https://github.com/andkrau/NuanceResurrection/pull/145)
until it is merged.

A session on a small test program:

```text
(lldb) breakpoint set -n square
Breakpoint 1: where = hello.elf`square + 22 at hello.c:7:11, address = 0x80011096
(lldb) continue
Process 1 resuming
Process 1 stopped
* thread #1, stop reason = breakpoint 1.1
       frame #0: 0x80011096 hello.elf`square(v=1) at hello.c:7:11
   4
   5   	int square(int v)
   6   	{
-> 7   	  int r = v * v;
    	          ^
   8   	  return r;
   9   	}
(lldb) bt
* thread #1, stop reason = breakpoint 1.1
   * frame #0: 0x80011096 hello.elf`square(v=1) at hello.c:7:11
     frame #1: 0x80011138 hello.elf`sum_points(p=0x8075ffd4, n=3) at hello.c:15:14
     frame #2: 0x8001125a hello.elf`main at hello.c:22:11
(lldb) up
frame #1: 0x80011138 hello.elf`sum_points(p=0x8075ffd4, n=3) at hello.c:15:14
-> 15  	    total += square(p[i].x) + square(p[i].y);
(lldb) frame variable
(point *) p = 0x8075ffd4
(int) n = 3
(int) total = 0
(int) i = 0
(lldb) breakpoint set -f hello.c -l 23
Breakpoint 2: where = hello.elf`main + 164 at hello.c:23:23, address = 0x8001126a
(lldb) continue
* thread #1, stop reason = breakpoint 2.1
-> 23  	  kprintf("sum %d\n", s);
(lldb) frame variable s pts
(int) s = 91
(point[3]) pts = {
  [0] = (x = 1, y = 2)
  [1] = (x = 3, y = 4)
  [2] = (x = 5, y = 6)
}
(lldb) p pts[1].y * 10
(int) 40
```

## Debugging on a NUON player

Three pieces work together:

- **The nuonlink adapter**: an RP2040-Zero board on a cut controller cable,
  running the `nuonlink` app of [joypad-os](https://github.com/joypad-ai/joypad-os)
  (for now on the [`nuonlink` branch of a fork](https://github.com/jim-edwards/joypad-os/tree/nuonlink), on its way upstream).
  To the player it is a serial port (the BIOS's own `/dev/tty0` driver) and
  a gamepad. To the PC it is three USB serial ports: `Nuon tty0`,
  `Nuon bus log` and `Nuon debug link`.
- **The debug monitor disc**: a CD-R made for the program, carrying it and
  its data files. The monitor shows the program's name and waits: **A or
  START** on a controller runs the program as it is, and the PC connecting
  starts the debugger, with the program loaded and stopped at its entry
  point (see [The debug monitor disc](#the-debug-monitor-disc)).
- **linkboot**, for working on the stub itself: a boot monitor on a CD-R
  that loads code sent from the PC over `/dev/tty0` and runs it.
- **nuonstub and nuondbg.py**: the debug stub runs on MPE3 next to the
  BIOS, and `nuondbg.py` on the PC is the GDB server LLDB connects to. They
  talk over the *HAL link*: the stub calls the BIOS's own controller port
  routines to read and write registers of the adapter's, at about
  2.4 KB/s each way.

> The adapter firmware is on the [`nuonlink` branch](https://github.com/jim-edwards/joypad-os/tree/nuonlink) of a joypad-os
> fork until it is merged upstream: the app is `src/apps/nuonlink`, the
> device code `src/native/device/nuon/nuon_link_device.c`. The player-side
> code (linkboot, nuonstub, `nuondbg.py`) is not published yet; this page
> will link to it when it is.

### What you need

- A Waveshare **RP2040-Zero** (any RP2040 board works with a firmware build
  for it; the firmware also builds for the Raspberry Pi Pico and the
  Adafruit KB2040).
- A **NUON controller cable** to cut: an extension cable, or the cable of a
  broken controller.
- A **CD-R** and a burner, for the linkboot disc. One disc does for every
  debugging session.
- A **second controller** in port 2, or the IR remote, is handy but not
  needed: the adapter presses A for you.
- A PC with Python 3, the nuon-llvm tools (`clang`, `llvm-mc`, `lldb`) and
  the NUON SDK (`$VMLABS`), for building linkboot.

### Building the adapter

![Wiring an RP2040-Zero to a NUON controller cable](images/debug-cable.svg)

| Controller cable | RP2040-Zero | Notes |
|---|---|---|
| DATA | GP2 | the firmware reads and drives it |
| CLOCK | GP3 | must be GP3: the firmware's PIO program waits on GPIO 3 |
| GND | GND | |
| VCC | not connected | tape it off; the board runs from USB |

Wire colours are not standard. To find the wires:

1. With the cable plugged into the player and the player **off**, the wire
   with continuity to the outer shell of a video or audio jack is **GND**.
2. With the player **on**, measure each other wire against GND. The one at
   a steady 3.3 to 5 V is **VCC**: tape it off. (On our N501 it measured
   3.9 V.)
3. If a signal wire idles near 5 V, do not connect it to the RP2040 without
   a level shifter. On the N501 both connect directly.
4. Connect the remaining two to GP2 and GP3 either way round, open the bus
   log and send `ESC p`: it says whether the clock is on GP3 or whether to
   swap the two wires.

What the N501's controller port looks like from the adapter:

- The player clocks the bus continuously, at about **964 kHz**, from power
  on to power off.
- In a twisted cable every DATA edge puts a spike on CLOCK. The firmware
  ignores the clock for a short time after each DATA change, so no
  resistors or capacitors are needed.
- The adapter is powered by USB, so it outlives the player. The firmware
  notices the clock stopping when the player is switched off and forgets
  everything the BIOS had set up, ready for the next boot.

### Flashing the firmware

```sh
git clone -b nuonlink https://github.com/jim-edwards/joypad-os.git
cd joypad-os && make init
make nuonlink_rp2040zero        # or nuonlink_pico, nuonlink_kb2040
```

It needs the Arm GNU toolchain (`arm-none-eabi-gcc`) and CMake, as
joypad-os's other apps do.

Hold the board's BOOT button while plugging it in (or send `ESC B` to the
bus log port of a running adapter), then copy
`releases/joypad_os_<commit>_nuonlink_rp2040zero.uf2` to the `RPI-RP2`
drive that appears.

On Linux, let your user open the ports and keep ModemManager from probing
them (a probe's stray bytes reach the stub), with
`/etc/udev/rules.d/60-nuonlink.rules`:

```
SUBSYSTEM=="tty", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="10c9", TAG+="uaccess", MODE="0660", ENV{ID_MM_DEVICE_IGNORE}="1"
```

`host/nuonlink_ports.py` lists which `/dev/ttyACM*` is which port. Console
commands for the adapter go to the bus log port as ESC and a key:

| Keys | Does |
|---|---|
| `ESC A` | presses A on the adapter's gamepad (gets past the "not certified" warning) |
| `ESC s` | counters: frames seen, answered, logged |
| `ESC p` | pin check: which wire carries the clock |
| `ESC v` | every bus frame in the log, or only the interesting ones |
| `ESC B` | reboots the board into its USB bootloader, for flashing |
| `ESC i` | changes the adapter's identity. **Never while the player is on**: the BIOS stops part way through enumerating it, and the player needs a power cycle. |

### The debug monitor disc

Build the monitor once, then a disc for each program (its COFF file as
linked, or the `NUON.CD` it came in; `--data` copies the files that go
next to `NUON.CD` on the program's own disc):

```sh
make -C disc PROG=nuonmon
python3 host/mkdebugdisc.py prog.cof --data path/to/the/program/disc --iso debug.iso
```

Burn `debug.iso` at **8x** and boot it; get past the warning screen with
`ESC A` (or a controller). To debug, link the program a second time as ELF
for LLDB (`-Wl,--elf`, same layout), then:

```sh
python3 host/nuondbg.py --llvm-mc $NUON_LLVM/bin/llvm-mc serve --disc
lldb prog.elf -o "gdb-remote 5555"
```

The monitor loads the program from its copy in half a second.
`serve --disc --update newer.elf` sends only the 1 KB blocks of a newer
build that differ, so a small change does not need a new disc. A session
on the N501 with the mml2d `life` sample built by clang with `-g`:

```text
(lldb) breakpoint set -f life.c -l 262
Breakpoint 2: where = life.elf`main + 1242 at life.c:262:12, address = 0x80011a80
(lldb) continue
Process 1 resuming
Process 1 stopped
* thread #1, stop reason = breakpoint 2.1
       frame #0: 0x80011a80 life.elf`main at life.c:262:12
   259 			births = deaths = 0;
   260 			initGrid( X );
   261 			m2dFillColr( &gc, &screen, NULL, kGray );
-> 262 			object = rand( )%3;
    			         ^
   263 			while( births - deaths > 400 )
(lldb) frame variable births deaths
(int) births = 1197
(int) deaths = 0
(lldb) detach
Process 1 detached
```

The monitor lives in the 64 KB under the C stack (`0x80740000`): it lowers
the program's heap limit (the SDK C library's `__heap_max`) to stay clear
of it. A program with its own heap limit, or more than 64 KB of stack,
can still reach it. Sections for MPE local memory are not supported yet.

### Burning linkboot

```sh
make -C disc            # needs the VM Labs SDK; WINE for CreateNuonCD
make -C disc iso        # build/linkboot.iso, padded for the N501
```

Burn `build/linkboot.iso` at **8x**. The N501 boots it as an uncertified
disc, with the usual warning screen. linkboot is for loading code by hand
(the stub itself, while working on it); the session below uses it.

### A debugging session

```mermaid
sequenceDiagram
    autonumber
    participant PC
    participant A as nuonlink adapter
    participant N as DVD-N501
    Note over PC,N: Adapter in controller port 1 and on USB; linkboot CD-R in the drive
    N->>A: power on: the BIOS finds a serial port (0x3041) and a gamepad
    Note over N: "not certified" warning
    PC->>A: ESC A
    A->>N: the A button
    Note over N: linkboot: "waiting for the host"
    PC->>N: linkboot.py run nuonstub.o (over /dev/tty0, about 5 min)
    Note over N: nuonstub takes the exception interrupt and waits on the HAL link
    PC->>N: nuondbg.py serve --load prog.elf
    PC->>PC: lldb prog.elf, gdb-remote 5555
    PC->>N: breakpoints, steps, reads and writes (HAL link)
    N-->>PC: stops, registers, memory
```

1. Plug the adapter into the PC and into controller port 1, put the
   linkboot disc in, and switch the player on. Leave the adapter alone
   while the disc loads: the BIOS finds it by itself.
2. At the warning screen, press A from the PC:

   ```sh
   printf '\033A' > /dev/ttyACM1      # ESC A to the "Nuon bus log" port
   python3 host/linkboot.py version
   # LB1 linkboot 1 tty 2048 area 00000000 0 calls 0
   ```

3. Load the stub into the 64 KB at `0x80740000` (13 KB at about 40 bytes a
   second over the tty, so about 5 minutes):

   ```sh
   VMLABS=$SDK/vmlabs python3 host/linkboot.py --clang $NUON_LLVM/bin/clang \
       --area 80740000:10000 run nuonstub.o 1
   # nuonstub: waiting for the debugger on the HAL link
   ```

   The `1` is the device ID the BIOS gave the serial port.

4. Serve a program to LLDB. Link it outside `0x80740000`-`0x8074ffff`;
   `--sp` sets the stack pointer for code without a `crt0`:

   ```sh
   python3 host/nuondbg.py --llvm-mc $NUON_LLVM/bin/llvm-mc \
       serve --load prog.elf --sp 80720000 --listen 5555
   lldb prog.elf -o "gdb-remote 5555"
   ```

5. Debug as usual. A session on the N501 with a small test program
   (`tick()` counts its calls):

   ```text
   (lldb) breakpoint set -n tick
   Breakpoint 1: where = bptest-g.elf`tick at bptest.c:8:10, address = 0x80700000
   (lldb) continue
   Process 1 resuming
   Process 1 stopped
   * thread #1, stop reason = breakpoint 1.1
          frame #0: 0x80700000 bptest-g.elf`tick(x=589839) at bptest.c:8:10
      6   	__attribute__((noinline)) long tick(long x)
      7   	{
   -> 8   	    ticks++;
       	         ^
      9   	    return x + 3;
   (lldb) bt
   * thread #1, stop reason = breakpoint 1.1
      * frame #0: 0x80700000 bptest-g.elf`tick(x=589839) at bptest.c:8:10
        frame #1: 0x80700048 bptest-g.elf`test_main at bptest.c:15:19
   (lldb) register read pc rz r0
     pc = 0x80700000  bptest-g.elf`tick at bptest.c:8:10
     rz = 0x80700048  bptest-g.elf`test_main + 50 at bptest.c:15:17
     r0 = 0x0009000f
   (lldb) thread step-inst
   * thread #1, stop reason = instruction step into
          frame #0: 0x80700006 bptest-g.elf`tick(x=589839) at bptest.c:8:10
   (lldb) continue
   * thread #1, stop reason = breakpoint 1.1
          frame #0: 0x80700000 bptest-g.elf`tick(x=589842) at bptest.c:8:10
   (lldb) memory read -s4 -fx -c3 0x80700074
   0x80700074: 0x00030007 0x00090012 0x00000000
   (lldb) breakpoint delete -f
   (lldb) continue
   Process 1 resuming
   ^C
   Process 1 stopped
   * thread #1, stop reason = signal SIGINT
          frame #0: 0x80700014 bptest-g.elf`tick(x=<unavailable>) at bptest.c:9:5
      8   	    ticks++;
   -> 9   	    return x + 3;
   (lldb) bt
   * thread #1, stop reason = signal SIGINT
      * frame #0: 0x80700014 bptest-g.elf`tick(x=<unavailable>) at bptest.c:9:5
        frame #1: 0x80700048 bptest-g.elf`test_main at bptest.c:15:19
   (lldb) expression ticks
   (volatile long) $0 = 47529379
   ```

   Ctrl-C stops the running program about a tenth of a second later. After
   `detach` the program runs on, and the next `nuondbg.py` command or LLDB
   connection stops it again the same way.

`nuondbg.py version`, `nuondbg.py regs` and `nuondbg.py read ADDR LEN`
are quick checks without LLDB. The stub stays loaded while the player is
on, so one load serves any number of LLDB sessions.

### How the stub works

![How nuonstub stops and resumes a program](images/debug-stop.svg)

- **It shares MPE3 with the BIOS.** The BIOS has to keep running while the
  program is stopped: its HAL drives the controller port, and the link to
  the PC with it. So the stub does not halt MPE3; it takes over the
  level-1 interrupt vector (`intvec1`). An exception interrupt saves the
  program's registers and returns into the stub at base level, on the
  stub's own stack. Every other interrupt goes on to the BIOS. Two BIOS
  handlers store the BIOS's vector back into `intvec1` after they run; the
  stub patches those two stores.
- **Breakpoints** are trap packets the PC writes over the program's code,
  keeping the original. The trap is a branch to itself (`bra .,nop`): the
  program waits on it, and at the next video or timer interrupt the stub's
  vector sees the interrupted pc sitting on that branch and stops the
  program there, exactly at the breakpoint, a few milliseconds later. The
  interrupt itself goes on to the BIOS as soon as the stub runs.
- **Stepping** decodes the packet at the pc with `llvm-mc` and plants
  temporary traps on every way out of it (both delay slots of a branch),
  then resumes and removes them at the stop.
- **Resuming**: the stub raises the exception interrupt itself; the vector
  restores the program's registers and returns into it.
- **Break-in**: while the program runs, the HAL keeps reading the
  adapter's status in the background, each read started from the last
  one's callback. When the PC sends anything (`nuondbg.py` sends two zero
  bytes on Ctrl-C), the next interrupt that finds the program in its own
  code stops it there. It never stops the program inside a BIOS call,
  whose locks the stub may need.
- **Caches**: after writing code the stub flushes the data cache and clears
  the instruction cache tags.
- **Faults**: the BIOS sets every `excephalten` bit but the breakpoint's,
  so a fault halts MPE3. With a fault's bit cleared, the fault reaches the
  stub the same way as a trap, and LLDB sees the stop with the program's pc
  and `excepsrc` (tested with the register file port conflict below).

What the N501 taught us on the way, which Nuance did not:

- A load followed in the very next packet by a move into the register file
  through the memory unit (`mv_s`, `mv_v`, a move immediate) is a register
  file port conflict: `excepsrc` bit 4, and by default the MPE halts.
- The `breakpoint` instruction kills MPE3 even with its `excephalten` bit
  (bit 2) clear, while a port conflict with its bit cleared reaches the
  vector.
- A store to `intsrc` takes effect one packet late: the packet after it
  runs before the interrupt is taken. As a trap (`--trap intsrc`) it lets
  the program's next packet run before the stop, which is why the stub's
  trap is a branch to itself.
- `push r0,cc,rzi1,rz` stores the four words in operand order.

## Limits

- **MPE3 only**, the MPE the BIOS and programs share.
- **Break-in waits for the program's own code**: a program inside a long
  BIOS call stops when the call returns, and code running from MPE local
  memory is not stopped until it is back in main memory.
- **A program idling in `for (;;);`** stops there as if at a breakpoint: it
  is the same branch to itself as the trap.
- **2-byte packets**: the 4-byte trap covers the start of the next packet
  too, so a jump straight to that next packet while the breakpoint is set
  goes wrong.
- **Delay slots**: no breakpoints in delay slots, and no stepping through
  `rti`.
- Programs are loaded as ELF files. Small programs without a `crt0` are
  what has been tested; whole SDK programs, which set up their own memory,
  are not yet.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| The player sticks at the warning screen and the bus log shows the BIOS stuck after a `CHANNEL` write; `ESC p` shows DATA high 0% | The adapter changed identity while the BIOS knew it (an `ESC i`), or older firmware kept stale state from before a power cycle. Power cycle the player; update the firmware. |
| `linkboot.py version` gets no answer | linkboot is not running (press A at the warning screen), or the BIOS did not find the serial port. |
| A load stops with "no answer from the monitor" | A byte was lost on the tty; linkboot is still running. Run the load again. |
| The stub answers some commands but not others | A stray byte on the debug link port put the stub one byte out of step. Write a single zero byte to the `Nuon debug link` port; set up the udev rule above. |
| The adapter's ports vanish and come back | It was reflashed or reset; put the ports in raw mode again (`stty raw -echo`). |
| `nuondbg.py` says nuonstub 1 has no loop traps | An older stub is loaded: load the current one, or give `--trap intsrc`, whose stops come a packet late (see [How the stub works](#how-the-stub-works)). |
| After `detach` the stub never answers | An older stub (nuonstub 2 or earlier) has no break-in: restart the player and load the current one. |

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
