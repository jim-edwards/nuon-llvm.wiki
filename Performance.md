# Compiler performance

How the code of nuon-llvm's clang compares with that of the VM Labs compiler in the last SDK, at each optimisation level: its speed in cycles of the NUON's MPE 3, and its size in bytes. The tests and the tools that run them are in the repository's [`perf/`](https://github.com/jim-edwards/nuon-llvm/tree/main/perf) directory; this page is generated from their results (`perf/nuon-perf.py report`).

Results of 2026-12-12, nuon-llvm `3bf79e7`.

![clang over the SDK's mgcc, speed and code size by level](images/perf/levels.svg)

| Level | Speed over the SDK | Code size over the SDK |
| --- | --- | --- |
| -O0 | 1.35× | 1.28× |
| -O1 | 1.68× | 1.13× |
| -O2 | 1.57× | 1.20× |
| -O3 | 1.44× | 1.16× |
| -Os | 1.51× | 1.23× |

Above 1×, clang's code is faster (the SDK's warm cycles over clang's) or smaller (the SDK's code bytes over clang's). Each figure is the geometric mean over the tests that both compilers build and run correctly at that level.

## Games

Real programs, built from source that the NUON homebrew collection has, with a harness of ours in place of their platform code (`perf/games`): the same build by each compiler at each level, a fixed workload, checksums that every build must match.

### Doom

VM Labs' port of Doom (shareware doom1.wad) playing demo1 with -timedemo: start-up, then 199 frames.

![doom by level](images/perf/game-doom.svg)

| Level | SDK frames | clang frames | Frames | Start-up | SDK bytes | clang bytes | Size | Frames, link orders |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| -O0 | 1211.4M | 943.5M | 1.28× | 1.10× | 393464 | 349502 | 1.13× | 0.94–1.57 |
| -O1 | 554.6M | 468.2M | 1.18× | 1.08× | 206180 | 194360 | 1.06× | 0.99–1.56 |
| -O2 | 508.2M | 451.9M | 1.12× | 1.05× | 193968 | 196374 | 0.99× | 0.87–1.49 |
| -O3 | 514.6M | 466.1M | 1.10× | 1.07× | 215716 | 204074 | 1.06× | 0.83–1.38 |
| -Os | 527.5M | 473.1M | 1.11× | 1.04× | 192324 | 185060 | 1.04× | 0.85–1.46 |

clang's Doom is faster at every level. Its code is smaller at every level but `-O2`, where it is 1% larger and GCC 2.95's own code is smaller than at its `-O1`. Inlining weighs the copies it makes (a function called from several places is inlined outside a busy loop only when it is small for the number of copies), which took Doom's code down 5 to 9% at `-O1` to `-O3` without changing its time. With `-mcache-line=64`, for programs that keep the BIOS's 64-byte instruction cache lines, Doom's code is about 4% smaller still. Fuller delay slots took a quarter off the cycles Doom's taken branches leave empty at `-O1`, `-O2` and `-Os`; its frame times moved by less than where its code lands moves them. Pads that fit their packets (before, pads for a cache line piled up into runs no packet may hold), packets split where that saves pads, and 16-bit products took 3 to 4% off Doom's code and 3 to 10% off its frames, and 3 to 11% off the other games' code.

A game's code is far larger than MPE 3's 4 KB direct-mapped instruction cache, so where each function lands matters: the same build runs up to a tenth faster or slower when its objects are linked in another order. Each build is linked in the makefile's order and in fixed shuffles of it, 32 orders in all, and its time is the mean (the last column has the range of the orders' ratios, the SDK's link order against clang's same order). A ratio of the means is good to about 3%: a change of a few bytes in cold code moves everything after it, and with it the mean, by as much as that even over 64 orders.

![Where the cycles go, Doom](images/perf/game-cycles.svg)

Most of a frame waits for the caches, the same for both compilers: the game walks far more data and code than the caches hold. clang issues fewer packets.

### Code size of other games

2D games, whose frames go to waiting for the display and to the SDK's libraries, which both builds share: the code their C compiles to, the SDK's bytes over clang's (above 1×, clang's is smaller).

| Game | -O0 | -O1 | -O2 | -O3 | -Os |
| --- | ---: | ---: | ---: | ---: | ---: |
| BOMB | 1.06× | 1.21× | 1.12× | 1.22× | 1.20× |
| Breakout | 1.15× | 1.25× | 1.20× | 0.97× | 1.21× |
| Chomp (SDK sample) | 1.24× | 1.06× | 1.03× | 1.04× | 1.01× |
| Chomp 14E | 1.15× | 1.14× | 1.07× | 1.07× | SDK fails |
| SameGame (SDK sample) | 1.01× | 1.20× | 1.18× | 1.18× | 1.18× |
| Snake | 0.97× | 1.17× | 1.12× | 1.11× | 1.03× |

SDK fails: the SDK's assembler rejects packets it formed itself (`mgcc -Os -mreopt`; see "Bugs in the original SDK" in the repository's README).

## How it is measured

![How a test is measured](images/perf/measure.svg)

- **The tests.** 27 small C programs of the kinds games and media code run: integer mixes, sorting, lists, strings, block copies, a bytecode interpreter, hashing, bit twiddling, recursion, 64-bit maths, division, pixel work, a bit stream reader, ADPCM, an IDCT, rasterising, particles, a tokenizer, structures by value, CORDIC, software floating point, and a game-like frame whose code is about the size of MPE 3's instruction cache. Each has a set-up and a timed part that returns a checksum of everything it computed.
- **The compilers.** SDK mgcc -mreopt, nuon-llvm clang. The SDK's compiler is mgcc (GCC 2.95.3) from SDK release 2, the last VM Labs published (cc1 of 13 August 2001, llama of 20 September 2001), run with Wine, with `-mreopt`, which has the assembler pack instructions into packets as the SDK's sample makefiles do. clang is nuon-llvm's (`clang version 23.1.7`).
- **Correctness.** Both runs of each program must return the checksum the same program computes on the host (for the floating-point test, the SDK's `-O0` build's: its software floating point truncates where the host rounds). A result that is wrong does not count. Random programs check the compiler further (`perf/nuon-fuzz.py`).
- **Speed** is the cycles of the second, warm run in Nuance's cycle model (`nuance-cli --perf`): a cycle per packet; two dead cycles for each taken branch, call or return of the `nop` form; and the caches as the player's BIOS sets them up for MPE 3 (a 4 KB direct-mapped instruction cache of 64-byte blocks, a 3 KB three-way data cache of 32-byte blocks searched a way per cycle from the last hit), with misses filled from the System Bus at about 74 cycles a block, as timed on a Samsung N501. It is a model: DMA and other MPEs do not compete for the bus.
- **Size** is the bytes of code in the test's object file (its text section; the harness and the libraries are left out).

## Test by test

![Speed, test by test](images/perf/speed.svg)

![Code size, test by test](images/perf/size.svg)

<details><summary>The numbers: warm cycles and code bytes</summary>

| Test | Level | SDK cycles | clang cycles | Speed | SDK bytes | clang bytes | Size |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| adpcm | -O0 | 485914 | 449352 | 1.08 | 3000 | 2232 | 1.34 |
| adpcm | -O1 | 167656 | 150641 | 1.11 | 1016 | 710 | 1.43 |
| adpcm | -O2 | 160502 | 150641 | 1.07 | 964 | 710 | 1.36 |
| adpcm | -O3 | 160502 | 149773 | 1.07 | 972 | 742 | 1.31 |
| adpcm | -Os | 163748 | 151409 | 1.08 | 980 | 682 | 1.44 |
| bigcode | -O0 | 3715283 | 2544038 | 1.46 | 17044 | 10538 | 1.62 |
| bigcode | -O1 | 1031079 | 141472 | 7.29 | 6324 | 4156 | 1.52 |
| bigcode | -O2 | 996301 | 244490 | 4.08 | 6180 | 4398 | 1.41 |
| bigcode | -O3 | 996407 | 289914 | 3.44 | 6208 | 4526 | 1.37 |
| bigcode | -Os | 816881 | 336972 | 2.42 | 5784 | 4582 | 1.26 |
| bits | -O0 | 1511938 | 1147177 | 1.32 | 1468 | 1166 | 1.26 |
| bits | -O1 | 376322 | 237210 | 1.59 | 632 | 414 | 1.53 |
| bits | -O2 | 371828 | 237210 | 1.57 | 608 | 390 | 1.56 |
| bits | -O3 | 314812 | 237210 | 1.33 | 500 | 390 | 1.28 |
| bits | -Os | 379320 | 311829 | 1.22 | 600 | 364 | 1.65 |
| bitstream | -O0 | 1273845 | 1043560 | 1.22 | 1408 | 1290 | 1.09 |
| bitstream | -O1 | 433929 | 165779 | 2.62 | 676 | 796 | 0.85 |
| bitstream | -O2 | 431210 | 165504 | 2.61 | 680 | 666 | 1.02 |
| bitstream | -O3 | 306670 | 165504 | 1.85 | 1148 | 666 | 1.72 |
| bitstream | -Os | 418657 | 185944 | 2.25 | 640 | 652 | 0.98 |
| blend | -O0 | 666994 | 343954 | 1.94 | 2400 | 1518 | 1.58 |
| blend | -O1 | 343623 | 173445 | 1.98 | 1016 | 810 | 1.25 |
| blend | -O2 | 323068 | 171581 | 1.88 | 1036 | 788 | 1.31 |
| blend | -O3 | 322521 | 171581 | 1.88 | 1012 | 788 | 1.28 |
| blend | -Os | 325412 | 172593 | 1.89 | 996 | 788 | 1.26 |
| bomb | -O0 | | | not run | | | |
| bomb | -O1 | | | not run | | | |
| bomb | -O2 | | | not run | | | |
| bomb | -O3 | | | not run | | | |
| bomb | -Os | | | not run | | | |
| breakout | -O0 | | | not run | | | |
| breakout | -O1 | | | not run | | | |
| breakout | -O2 | | | not run | | | |
| breakout | -O3 | | | not run | | | |
| breakout | -Os | | | not run | | | |
| chomp | -O0 | | | not run | | | |
| chomp | -O1 | | | not run | | | |
| chomp | -O2 | | | not run | | | |
| chomp | -O3 | | | not run | | | |
| chomp | -Os | | | not run | | | |
| chomp14e | -O0 | | | not run | | | |
| chomp14e | -O1 | | | not run | | | |
| chomp14e | -O2 | | | not run | | | |
| chomp14e | -O3 | | | not run | | | |
| chomp14e | -Os | | | not run | | | |
| cordic | -O0 | 355184 | 281254 | 1.26 | 1624 | 1178 | 1.38 |
| cordic | -O1 | 109599 | 72685 | 1.51 | 596 | 368 | 1.62 |
| cordic | -O2 | 101731 | 72685 | 1.40 | 608 | 368 | 1.65 |
| cordic | -O3 | 97843 | 72621 | 1.35 | 492 | 386 | 1.27 |
| cordic | -Os | 105352 | 74224 | 1.42 | 596 | 368 | 1.62 |
| crc32 | -O0 | 1021640 | 791229 | 1.29 | 1252 | 942 | 1.33 |
| crc32 | -O1 | 387015 | 283226 | 1.37 | 492 | 282 | 1.74 |
| crc32 | -O2 | 370384 | 283226 | 1.31 | 496 | 282 | 1.76 |
| crc32 | -O3 | 371217 | 283226 | 1.31 | 380 | 282 | 1.35 |
| crc32 | -Os | 370347 | 295361 | 1.25 | 468 | 292 | 1.60 |
| dhry | -O0 | 864098 | 549865 | 1.57 | 2548 | 1918 | 1.33 |
| dhry | -O1 | 249997 | 140625 | 1.78 | 1068 | 706 | 1.51 |
| dhry | -O2 | 223210 | 145700 | 1.53 | 1088 | 688 | 1.58 |
| dhry | -O3 | 204431 | 146099 | 1.40 | 992 | 694 | 1.43 |
| dhry | -Os | 238146 | 140051 | 1.70 | 1008 | 698 | 1.44 |
| divide | -O0 | 1202794 | 241220 | 4.99 | 828 | 780 | 1.06 |
| divide | -O1 | 1124648 | 195053 | 5.77 | 356 | 410 | 0.87 |
| divide | -O2 | 1124852 | 195053 | 5.77 | 360 | 410 | 0.88 |
| divide | -O3 | 1124852 | 195053 | 5.77 | 368 | 410 | 0.90 |
| divide | -Os | 1124849 | 197550 | 5.69 | 364 | 408 | 0.89 |
| doom | -O0 | | | not run | | | |
| doom | -O1 | | | not run | | | |
| doom | -O2 | | | not run | | | |
| doom | -O3 | | | not run | | | |
| doom | -Os | | | not run | | | |
| fir | -O0 | 1582566 | 911038 | 1.74 | 1924 | 1330 | 1.45 |
| fir | -O1 | 518694 | 295581 | 1.75 | 632 | 492 | 1.28 |
| fir | -O2 | 344351 | 295581 | 1.16 | 620 | 492 | 1.26 |
| fir | -O3 | 351277 | 295581 | 1.19 | 544 | 492 | 1.11 |
| fir | -Os | 372777 | 295582 | 1.26 | 596 | 466 | 1.28 |
| hash | -O0 | 1387376 | 1124127 | 1.23 | 2164 | 1782 | 1.21 |
| hash | -O1 | 672206 | 541761 | 1.24 | 920 | 1216 | 0.76 |
| hash | -O2 | 652846 | 530287 | 1.23 | 960 | 1110 | 0.86 |
| hash | -O3 | 614555 | 530287 | 1.16 | 832 | 1110 | 0.75 |
| hash | -Os | 641941 | 530126 | 1.21 | 868 | 788 | 1.10 |
| idct | -O0 | 357502 | 284729 | 1.26 | 3220 | 1920 | 1.68 |
| idct | -O1 | 100838 | 79789 | 1.26 | 888 | 1098 | 0.81 |
| idct | -O2 | 101024 | 79789 | 1.27 | 924 | 1098 | 0.84 |
| idct | -O3 | 102418 | 79789 | 1.28 | 932 | 1098 | 0.85 |
| idct | -Os | 106255 | 91186 | 1.17 | 916 | 778 | 1.18 |
| int64 | -O0 | 163508 | 94671 | 1.73 | 1396 | 1090 | 1.28 |
| int64 | -O1 | 73774 | 32513 | 2.27 | 500 | 320 | 1.56 |
| int64 | -O2 | 76879 | 32513 | 2.36 | 536 | 320 | 1.68 |
| int64 | -O3 | 66780 | 32803 | 2.04 | 576 | 340 | 1.69 |
| int64 | -Os | 78386 | 34020 | 2.30 | 536 | 302 | 1.77 |
| interp | -O0 | 2795340 | 1840394 | 1.52 | 3752 | 2172 | 1.73 |
| interp | -O1 | 1210343 | 1006181 | 1.20 | 952 | 770 | 1.24 |
| interp | -O2 | 1034232 | 1006181 | 1.03 | 944 | 770 | 1.23 |
| interp | -O3 | 1034232 | 1006179 | 1.03 | 916 | 780 | 1.17 |
| interp | -Os | 1077584 | 1194590 | 0.90 | 916 | 730 | 1.25 |
| lexer | -O0 | 253077 | 235177 | 1.08 | 2784 | 2410 | 1.16 |
| lexer | -O1 | 94377 | 69782 | 1.35 | 1076 | 890 | 1.21 |
| lexer | -O2 | 92804 | 69182 | 1.34 | 1088 | 842 | 1.29 |
| lexer | -O3 | 77681 | 69554 | 1.12 | 1016 | 862 | 1.18 |
| lexer | -Os | 90062 | 73389 | 1.23 | 1124 | 922 | 1.22 |
| list | -O0 | 974543 | 968660 | 1.01 | 1748 | 1526 | 1.15 |
| list | -O1 | 580705 | 582801 | 1.00 | 632 | 626 | 1.01 |
| list | -O2 | 572162 | 582256 | 0.98 | 616 | 632 | 0.97 |
| list | -O3 | 581357 | 584056 | 1.00 | 656 | 646 | 1.02 |
| list | -Os | 578143 | 589308 | 0.98 | 616 | 614 | 1.00 |
| matmul | -O0 | 1743556 | 1634717 | 1.07 | 1396 | 984 | 1.42 |
| matmul | -O1 | 483445 | 345883 | 1.40 | 476 | 484 | 0.98 |
| matmul | -O2 | 350889 | 345883 | 1.01 | 524 | 484 | 1.08 |
| matmul | -O3 | 350639 | 345883 | 1.01 | 484 | 484 | 1.00 |
| matmul | -Os | 545802 | 345883 | 1.58 | 412 | 484 | 0.85 |
| memops | -O0 | 412896 | 341039 | 1.21 | 3012 | 2208 | 1.36 |
| memops | -O1 | 207733 | 128684 | 1.61 | 1156 | 1062 | 1.09 |
| memops | -O2 | 203714 | 128684 | 1.58 | 1132 | 1062 | 1.07 |
| memops | -O3 | 203300 | 128684 | 1.58 | 1068 | 1062 | 1.01 |
| memops | -Os | 214671 | 130740 | 1.64 | 1140 | 946 | 1.21 |
| particles | -O0 | 714285 | 534742 | 1.34 | 1984 | 1370 | 1.45 |
| particles | -O1 | 288759 | 142417 | 2.03 | 852 | 1110 | 0.77 |
| particles | -O2 | 267587 | 146160 | 1.83 | 852 | 1052 | 0.81 |
| particles | -O3 | 269371 | 146160 | 1.84 | 868 | 1052 | 0.83 |
| particles | -Os | 271598 | 183394 | 1.48 | 812 | 766 | 1.06 |
| raster | -O0 | 1118689 | 920511 | 1.22 | 3716 | 3354 | 1.11 |
| raster | -O1 | 393408 | 331965 | 1.19 | 972 | 1042 | 0.93 |
| raster | -O2 | 363966 | 331965 | 1.10 | 1024 | 1042 | 0.98 |
| raster | -O3 | 353675 | 333761 | 1.06 | 1048 | 1074 | 0.98 |
| raster | -Os | 379561 | 343350 | 1.11 | 996 | 1036 | 0.96 |
| recurse | -O0 | 3707995 | 3518194 | 1.05 | 1484 | 1450 | 1.02 |
| recurse | -O1 | 1242118 | 798392 | 1.56 | 664 | 636 | 1.04 |
| recurse | -O2 | 1149753 | 798544 | 1.44 | 644 | 652 | 0.99 |
| recurse | -O3 | 1056472 | 769114 | 1.37 | 916 | 684 | 1.34 |
| recurse | -Os | 1190709 | 813336 | 1.46 | 644 | 620 | 1.04 |
| samegame | -O0 | | | not run | | | |
| samegame | -O1 | | | not run | | | |
| samegame | -O2 | | | not run | | | |
| samegame | -O3 | | | not run | | | |
| samegame | -Os | | | not run | | | |
| sieve | -O0 | 4627645 | 3696121 | 1.25 | 948 | 618 | 1.53 |
| sieve | -O1 | 2107315 | 1783131 | 1.18 | 356 | 312 | 1.14 |
| sieve | -O2 | 2107376 | 1992749 | 1.06 | 380 | 326 | 1.17 |
| sieve | -O3 | 2107388 | 1992749 | 1.06 | 400 | 326 | 1.23 |
| sieve | -Os | 2107769 | 2041706 | 1.03 | 340 | 312 | 1.09 |
| snake | -O0 | | | not run | | | |
| snake | -O1 | | | not run | | | |
| snake | -O2 | | | not run | | | |
| snake | -O3 | | | not run | | | |
| snake | -Os | | | not run | | | |
| sort | -O0 | 1568939 | 1523731 | 1.03 | 2580 | 2464 | 1.05 |
| sort | -O1 | 522514 | 362946 | 1.44 | 892 | 902 | 0.99 |
| sort | -O2 | 447621 | 356621 | 1.26 | 928 | 884 | 1.05 |
| sort | -O3 | 457674 | 356621 | 1.28 | 1300 | 884 | 1.47 |
| sort | -Os | 424826 | 362225 | 1.17 | 924 | 832 | 1.11 |
| strings | -O0 | 893618 | 603834 | 1.48 | 3444 | 2892 | 1.19 |
| strings | -O1 | 404062 | 202037 | 2.00 | 1472 | 1278 | 1.15 |
| strings | -O2 | 395955 | 199997 | 1.98 | 1436 | 1208 | 1.19 |
| strings | -O3 | 393524 | 199997 | 1.97 | 1372 | 1208 | 1.14 |
| strings | -Os | 396788 | 219350 | 1.81 | 1372 | 1186 | 1.16 |
| structs | -O0 | 385594 | 338629 | 1.14 | 2412 | 2408 | 1.00 |
| structs | -O1 | | | the SDK's result is wrong | | | |
| structs | -O2 | 103794 | 30303 | 3.43 | 660 | 266 | 2.48 |
| structs | -O3 | 33561 | 31017 | 1.08 | 344 | 314 | 1.10 |
| structs | -Os | 102399 | 31893 | 3.21 | 692 | 242 | 2.86 |
| vecfloat | -O0 | 301504 | 294048 | 1.03 | 2468 | 2516 | 0.98 |
| vecfloat | -O1 | 268745 | 266297 | 1.01 | 1156 | 1260 | 0.92 |
| vecfloat | -O2 | 267389 | 266586 | 1.00 | 1172 | 1204 | 0.97 |
| vecfloat | -O3 | 266286 | 266586 | 1.00 | 1140 | 1204 | 0.95 |
| vecfloat | -Os | 269943 | 267355 | 1.01 | 1088 | 1132 | 0.96 |

</details>

## Where the cycles go

![Where the cycles go](images/perf/cycles.svg)

| Build | packets issued | dead branch cycles | instruction cache | data cache |
| --- | ---: | ---: | ---: | ---: |
| SDK mgcc -O2 | 8066618 | 915214 | 837294 | 2816302 |
| clang -O2 | 5515584 | 497610 | 99428 | 2746749 |
| SDK mgcc -Os | 8514925 | 814152 | 659214 | 2803635 |
| clang -Os | 5607293 | 741702 | 175748 | 2888623 |

## Over the work

Each step is a commit of the compiler work, run on the same tests (the first is the compiler before it began).

![Speed over the work](images/perf/history-speed.svg)

![Code size over the work](images/perf/history-size.svg)

| Step | Commit | What changed | -O0 speed / size | -O1 speed / size | -O2 speed / size | -O3 speed / size | -Os speed / size |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | `8a2bd19` | The compiler before this work: one instruction per packet, nops after loads | 0.87 / 1.03 | 0.96 / 0.85 | 0.93 / 0.69 | 0.91 / 0.55 | 0.92 / 0.88 |
| 1 | `6113629` | Packets, delay slots, short encodings | 1.08 / 1.11 | 1.16 / 0.96 | 1.15 / 0.82 | 1.08 / 0.63 | 1.17 / 1.04 |
| 2 | `357236e` | Cost model (less unrolling), stack slots from r31 | 1.13 / 1.14 | 1.16 / 0.98 | 1.14 / 0.96 | 1.05 / 0.91 | 1.17 / 1.04 |
| 3 | `cf6ec55` | Byte stores in a known lane, fused shifts and rotates | 1.15 / 1.14 | 1.19 / 0.99 | 1.16 / 0.98 | 1.07 / 0.92 | 1.20 / 1.06 |
| 4 | `6549efc` | Jump tables; no unrolling of loops that call | 1.18 / 1.15 | 1.20 / 1.00 | 1.18 / 1.04 | 1.08 / 0.98 | 1.21 / 1.07 |
| 5 | `f430177` | Small inlining bonus for the last call of a static function | 1.18 / 1.15 | 1.26 / 1.03 | 1.20 / 1.06 | 1.10 / 1.00 | 1.26 / 1.09 |
| 6 | `fbb3eb6` | Rematerialised constants, multiply by an immediate | 1.17 / 1.16 | 1.28 / 1.06 | 1.22 / 1.08 | 1.11 / 1.03 | 1.25 / 1.13 |
| 7 | `d940e1f` | Loops counted in rc0, high multiply without a call | 1.28 / 1.17 | 1.44 / 1.03 | 1.37 / 1.07 | 1.25 / 1.02 | 1.40 / 1.11 |
| 8 | `c24dd04` | ALU copies, no counted loop needing a division | 1.30 / 1.19 | 1.48 / 1.04 | 1.40 / 1.07 | 1.28 / 1.02 | 1.44 / 1.12 |
| 9 | `f512706` | sat, abs, one branch for selects on one compare | 1.30 / 1.19 | 1.49 / 1.05 | 1.45 / 1.11 | 1.29 / 1.04 | 1.45 / 1.12 |
| 10 | `bd9bc58` | Narrow loads, byte lanes from sibling accesses | 1.30 / 1.19 | 1.50 / 1.06 | 1.46 / 1.11 | 1.30 / 1.04 | 1.46 / 1.13 |
| 11 | `03349df` | Legal addressing modes, a scheduling model | 1.30 / 1.19 | 1.55 / 1.07 | 1.47 / 1.12 | 1.32 / 1.05 | 1.47 / 1.15 |
| 12 | `307ccc7` | Compares dropped, loop branches filled from the loop top | 1.30 / 1.19 | 1.57 / 1.06 | 1.50 / 1.12 | 1.34 / 1.06 | 1.49 / 1.15 |
| 13 | `1e98def` | `-mlocal`, code for an MPE's local memory | 1.30 / 1.19 | 1.57 / 1.06 | 1.50 / 1.12 | 1.34 / 1.06 | 1.49 / 1.15 |
| 14 | `1931e06` | One full-unroll threshold for every level | 1.30 / 1.19 | 1.57 / 1.06 | 1.50 / 1.12 | 1.37 / 1.08 | 1.49 / 1.15 |
| 15 | `48ed70f` | Fixed-point products in one mul; comparisons and 64-bit sums from the carry | 1.34 / 1.23 | 1.59 / 1.07 | 1.51 / 1.13 | 1.38 / 1.08 | 1.50 / 1.17 |
| 16 | `bf5ac39` | Inlining that counts copies, word loads, llama's short immediates, calls through a register | 1.33 / 1.24 | 1.60 / 1.09 | 1.51 / 1.15 | 1.37 / 1.10 | 1.49 / 1.18 |
| 17 | `73ee655` | Fuller delay slots, shared selects, stack addresses computed again | 1.33 / 1.24 | 1.65 / 1.10 | 1.55 / 1.16 | 1.41 / 1.11 | 1.51 / 1.18 |
| 18 | `3bf79e7` | Products by acshift, split packets, pads that fit their packets | 1.35 / 1.28 | 1.68 / 1.13 | 1.57 / 1.20 | 1.44 / 1.16 | 1.51 / 1.23 |

## Running the tests

With the SDK (`$VMLABS`), Wine, nuon-llvm built and a Nuance headless runner with the cycle model:

```sh
perf/nuon-perf.py run --tools build/bin --nuance-cli /path/to/nuance-cli
perf/nuon-perf.py report perf-build/results.json --wiki ../nuon-llvm.wiki --history perf/results
perf/nuon-perf.py profile crc32 --compiler clang --level O2
perf/nuon-fuzz.py --count 200 --tools build/bin
```

`perf/README.md` has the details: the options, adding a test, and the cycle model's parameters.
