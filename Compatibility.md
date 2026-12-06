# Assembler compatibility

How the NUON disassembler and assembler do on commercial NUON software.
Each program's code was disassembled with `llvm-objdump`, reassembled
with `llvm-mc -nuon-exact-encoding` at its original address, and compared
byte for byte with the original. The tool is `utils/nuon-roundtrip.py`.

Tested: nuon-llvm [88f7609](https://github.com/jim-edwards/nuon-llvm/commit/88f7609) on 2026-12-06, eight commercial discs.

## Results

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

## What the columns mean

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

## Gaps

None found: every decoded packet reassembles to the original bytes.

Gaps in the assembler's support for llama *source*, which these
results don't exercise, are listed in the
[design document](https://github.com/jim-edwards/nuon-llvm/blob/main/docs/design.md#llama-syntax).
