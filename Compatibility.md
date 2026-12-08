# Compatibility

How nuon-llvm's tools do on existing NUON software: the disassembler and
assembler on commercial games, and the compiler, linker and assembler on the
NUON SDK's sample programs.

## Commercial software: disassembling and reassembling

How the NUON disassembler and assembler do on commercial NUON software.
Each program's code was disassembled with `llvm-objdump`, reassembled
with `llvm-mc -nuon-exact-encoding` at its original address, and compared
byte for byte with the original. The tool is `utils/nuon-roundtrip.py`.

Tested: nuon-llvm [140c546](https://github.com/jim-edwards/nuon-llvm/commit/140c546) on 2026-12-06, eight commercial discs.

### Results

| Program | Code bytes | Packets | Reassembled identically | Size markers | Not decoded (bytes) |
|---|---:|---:|---:|---:|---:|
| Ballistic * | 3561056 | 1292551 | 1292551 (100.00%) | 1346 | 684004 |
| Crayon Shin-chan 3 (Korea) | 290604 | 73828 | 73828 (100.00%) | 21 | 32 |
| Freefall 3050 A.D. | 798032 | 228297 | 228297 (100.00%) | 92 | 286 |
| Iron Soldier 3 * | 61212 | 17734 | 17734 (100.00%) | 47 | 2542 |
| Merlin Racing | 497696 | 110170 | 110170 (100.00%) | 34 | 204 |
| Space Invaders XL | 474212 | 123064 | 123064 (100.00%) | 44 | 1074 |
| Tempest 3000 | 261084 | 73137 | 73137 (100.00%) | 36 | 306 |
| The Next Tetris (Toshiba sampler) | 835644 | 249801 | 249801 (100.00%) | 16 | 202 |
| **All** | 6779540 | 2168582 | 2168582 (100.00%) | 1636 | 688650 |

\* Linked into a single section of code and data, so all of it was
disassembled; some of the packets are data that happens to decode.

### What the columns mean

- **Packets**: instruction packets the disassembler decoded.
- **Reassembled identically**: packets whose reassembled bytes equal the
  original.
- **Size markers**: instructions printed with `.l`, `.x` or `.s` because
  their encoding is longer than the assembler would pick for the same text.
  llama produced these when an operand was a symbol it could not see the
  value of, such as a `mv_s #label` or `jsr label` resolved by the
  linker. llama itself does not accept the markers. Without them these
  instructions would reassemble shorter.
- **Not decoded**: bytes in code sections that are not valid packets
  (data, mostly). They are reassembled as `.dc.b` and also come out
  identical.

### Gaps

None found: every decoded packet reassembles to the original bytes.

## SDK samples: linking

Every sample program in the NUON SDK that builds on Linux was built with the
SDK as usual, recording each `vmld` command. Each was then linked again by
`nuon-ld` with the same options, objects and libraries, and the two
executables compared: every section's load address, run address, size and
contents, and the value of every global symbol. The tool is
`utils/nuon-link-compare.py`.

Tested: nuon-llvm [140c546](https://github.com/jim-edwards/nuon-llvm/commit/140c546) on 2026-12-06.
**55 of 55 identical.** VMBalls3, VMBalls4 and showjpeg were also run in
Nuance: the screenshots from both builds are identical.

<details>
<summary>All 55 programs</summary>

| Sample | Program | Result |
|---|---|---|
| AGL/Demo1 | `sample.cof` | Identical |
| Audio/MIDI-Custom-Bank | `banktest.cof` | Identical |
| Audio/MIDI-Direct-API | `apitest.cof` | Identical |
| Audio/MIDI-Parser | `play.cof` | Identical |
| Audio/Mixer | `mixer.cof` | Identical |
| Audio/NISE-Streaming | `stream.cof` | Identical |
| Audio/NISE-Streaming-Jukebox | `stream.cof` | Identical |
| Audio/PCMPlaySample | `pcm1.cof` | Identical |
| Audio/PCMPlaySample-SDRAM | `pcm.cof` | Identical |
| Audio/PCMSetPitch | `pcm3.cof` | Identical |
| Audio/PCMVoiceOn | `pcm2.cof` | Identical |
| Audio/PlayWav | `wave.cof` | Identical |
| BIOS-Stuff/LoadGame | `loadgame.cof` | Identical |
| BIOS-Stuff/TimerTest | `timertest.cof` | Identical |
| Diagnostics/sysinfo | `sysinfo.cof` | Identical |
| Diagnostics/version | `version.cof` | Identical |
| Game-Controllers/DeadZone | `deadzone.cof` | Identical |
| Games/Open_SameGame | `sg.cof` | Identical |
| Games/SameGame | `SameGame.cof` | Identical |
| Graphics/raydemo | `demo.cof` | Identical |
| Hello-World | `hello.cof` | Identical |
| Impulse/Demo1 | `sample.cof` | Identical |
| Jpeg/showjpeg | `showjpeg.cof` | Identical |
| m3dl/2d-Balls | `2dballs.cof` | Identical |
| m3dl/3d-Object | `3dobject.cof` | Identical |
| m3dl/Alpha-Blending | `transparency.cof` | Identical |
| m3dl/Background | `bground.cof` | Identical |
| m3dl/Transparency | `transparency.cof` | Identical |
| Media-Access/deviceinfo | `deviceinfo.cof` | Identical |
| Media-Access/N50x-CD-Reading | `playmidi.cof` | Identical |
| Media-Access/Read-Callback | `dataread.cof` | Identical |
| Media-Access/readtest | `dataread.cof` | Identical |
| mgl/blend | `blend.cof` | Identical |
| mgl/room | `room.cof` | Identical |
| mgl/simple | `simple.cof` | Identical |
| Miscellaneous/VMBalls3 | `vmballs.cof` | Identical |
| Miscellaneous/Ycrcb | `ycrcb.cof` | Identical |
| mml2d/demo2d | `demo2d.cof` | Identical |
| mml2d/life | `life.cof` | Identical |
| mml2d/speedclut | `speedclut.cof` | Identical |
| mml2d/test | `sample2d.cof` | Identical |
| Mml3d/Cubes | `test3d.cof` | Identical |
| Mml3d/Mixed2d | `mixed.cof` | Identical |
| Multi-Processor/mpethread | `fractal.cof` | Identical |
| Multi-Processor/startmpe | `multi.cof` | Identical |
| NUON-Programming-Series/DMA-Sample/Assembly | `showpic.cof` | Identical |
| NUON-Programming-Series/DMA-Sample/C | `showpic.cof` | Identical |
| NUON-Programming-Series/mml2d/Rectangle | `rectangle.cof` | Identical |
| NUON-Programming-Series/mml2d/Rectangle2 | `rectangle2.cof` | Identical |
| Sprites/VMBalls4 | `vmballs.cof` | Identical |
| Terminal-Emulator/Hello-World | `hello.cof` | Identical |
| Terminal-Emulator/Sky | `term-emulator.cof` | Identical |
| Video/Overlay | `vidoverlay.cof` | Identical |
| Video/safearea | `safearea.cof` | Identical |
| Video/Screensaver | `saver.cof` | Identical |

</details>

The samples that did not build on Linux need tools the SDK only has for
Windows, so they had no `vmld` output to compare with.

## SDK samples: compiling with clang

Every C sample in the SDK was built with `clang --target=nuon` standing in
for `mgcc` (through a wrapper script named `mgcc`, with the SDK's own
makefiles), and run in Nuance's headless runner next to the `mgcc` build.
Screenshots were taken at frames 100, 200 and 300 and compared.

Tested: nuon-llvm [4f8a306](https://github.com/jim-edwards/nuon-llvm/commit/4f8a306) on 2026-12-07, and again with
[14a6002](https://github.com/jim-edwards/nuon-llvm/commit/14a6002) (the C++
compiler, which changed startup and stores) with the same results.

| Result | Programs |
|---|---|
| Identical screenshots | 37 |
| Different only in timing (checked by eye) | 15 |
| No screen in either build | 1 |

The programs whose screens depend on timing show a clock, an animation or a
random sequence. clang's code takes a different number of cycles from
`mgcc`'s, so they are caught at a different moment; the screens show the
same things. All the C samples that `mgcc` builds on Linux also build with
clang.

The two C++ samples, AGL/Demo1 and Impulse/Demo1, are not in the table. They
use the SDK's C++ libraries (AGL and Impulse), which `mg++` built with the
GCC 2.95 C++ ABI; clang++ uses the current C++ ABI, so they still need
`mg++`.

<details>
<summary>All 53 programs</summary>

| Sample | Program | Result |
|---|---|---|
| Audio/MIDI-Custom-Bank | `banktest.cof` | Identical |
| Audio/MIDI-Direct-API | `apitest.cof` | Identical |
| Audio/MIDI-Parser | `play.cof` | Identical |
| Audio/Mixer | `mixer.cof` | Identical |
| Audio/NISE-Streaming-Jukebox | `stream.cof` | Identical |
| Audio/NISE-Streaming | `stream.cof` | Identical |
| Audio/PCMPlaySample-SDRAM | `pcm.cof` | Identical |
| Audio/PCMPlaySample | `pcm1.cof` | Identical |
| Audio/PCMSetPitch | `pcm3.cof` | Identical |
| Audio/PCMVoiceOn | `pcm2.cof` | Identical |
| Audio/PlayWav | `wave.cof` | Identical |
| BIOS-Stuff/LoadGame | `loadgame.cof` | No screen in either build (it starts another program) |
| BIOS-Stuff/TimerTest | `timertest.cof` | Timing: prints a running clock (one microsecond apart) |
| Diagnostics/sysinfo | `sysinfo.cof` | Identical |
| Diagnostics/version | `version.cof` | Identical |
| Game-Controllers/DeadZone | `deadzone.cof` | Identical |
| Games/Open_SameGame | `sg.cof` | Timing: scrolling title screen at a different scroll position |
| Games/SameGame | `SameGame.cof` | Timing: starts a few frames later; identical by frame 300 |
| Graphics/raydemo | `demo.cof` | Timing: renders at a different speed; identical by frame 300 |
| Hello-World | `hello.cof` | Identical |
| Jpeg/showjpeg | `showjpeg.cof` | Identical |
| m3dl/2d-Balls | `2dballs.cof` | Identical |
| m3dl/3d-Object | `3dobject.cof` | Identical |
| m3dl/Alpha-Blending | `transparency.cof` | Identical |
| m3dl/Background | `bground.cof` | Timing: frame counter |
| m3dl/Transparency | `transparency.cof` | Timing: moving sprites |
| Media-Access/deviceinfo | `deviceinfo.cof` | Identical |
| Media-Access/N50x-CD-Reading | `playmidi.cof` | Identical |
| Media-Access/Read-Callback | `dataread.cof` | Identical |
| Media-Access/readtest | `dataread.cof` | Identical |
| mgl/blend | `blend.cof` | Identical |
| mgl/room | `room.cof` | Timing: frame counter shown at a different moment |
| mgl/simple | `simple.cof` | Identical |
| Miscellaneous/VMBalls3 | `vmballs.cof` | Timing: moving sprites |
| Miscellaneous/Ycrcb | `ycrcb.cof` | Timing: automatic brightness cycle at a different step |
| mml2d/demo2d | `demo2d.cof` | Identical |
| mml2d/life | `life.cof` | Timing: random start |
| mml2d/speedclut | `speedclut.cof` | Identical |
| mml2d/test | `sample2d.cof` | Timing: rotating circle |
| Mml3d/Cubes | `test3d.cof` | Identical |
| Mml3d/Mixed2d | `mixed.cof` | Timing: rotating cubes |
| Multi-Processor/mpethread | `fractal.cof` | Identical |
| Multi-Processor/startmpe | `multi.cof` | Timing: scrolling bars |
| NUON-Programming-Series/DMA-Sample/Assembly | `showpic.cof` | Identical |
| NUON-Programming-Series/DMA-Sample/C | `showpic.cof` | Identical |
| NUON-Programming-Series/mml2d/Rectangle | `rectangle.cof` | Identical |
| NUON-Programming-Series/mml2d/Rectangle2 | `rectangle2.cof` | Identical |
| Sprites/VMBalls4 | `vmballs.cof` | Identical |
| Terminal-Emulator/Hello-World | `hello.cof` | Identical |
| Terminal-Emulator/Sky | `term-emulator.cof` | Identical |
| Video/Overlay | `vidoverlay.cof` | Timing: text fade at a different step |
| Video/safearea | `safearea.cof` | Identical |
| Video/Screensaver | `saver.cof` | Timing: random colours |

</details>

### Gaps found

- Variadic calls, found by this comparison and fixed before the results
  above: `mgcc` passes the named arguments before the last one in
  registers. Until clang matched that, every `sprintf` into a buffer
  printed garbage.

## SDK samples: assembling with llvm-mc

The same links again, with every object whose source is hand-written llama
assembly in the sample (data files, MPE code) assembled by `llvm-mc
-nuon-cache` instead of llama. (`mgcc`'s output is left alone: it relies on
llama's optimizer, `-O`, which the assembler does not have.)

| Result | Samples |
|---|---|
| Identical | 20 |
| Different | 1: DMA-Sample/Assembly |
| Not assembled | 2: Graphics/raydemo and Terminal-Emulator/Sky (the same `sky.s`) |

### Gaps

- **DMA-Sample/Assembly**: with `-c`, llama adds padding around stores to
  absolute addresses (`st_s r0,odmacptr`) in a way that depends on the packets
  that follow. The rule isn't known yet.
- **sky.s** uses `.while`, vector element operands (`pixel0[3]`) and the
  two-operand forms of `add_p`, `sub_p`, `addm` and `subm`.

The other known gaps in the assembler's support for llama source are listed
in the [design document](https://github.com/jim-edwards/nuon-llvm/blob/main/docs/design.md#llama-syntax).
