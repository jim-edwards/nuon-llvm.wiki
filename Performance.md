# Compiler performance

How the code of nuon-llvm's clang compares with that of the VM Labs compiler in the last SDK, at each optimisation level: its speed in cycles of the NUON's MPE 3, and its size in bytes. The tests and the tools that run them are in the repository's [`perf/`](https://github.com/jim-edwards/nuon-llvm/tree/main/perf) directory; this page is generated from their results (`perf/nuon-perf.py report`).

Results of 2026-12-11, nuon-llvm `899658e-dirty`.

![clang over the SDK's mgcc, speed and code size by level](images/perf/levels.svg)

| Level | Speed over the SDK | Code size over the SDK |
| --- | --- | --- |
| -O0 | 1.34× | 1.23× |
| -O1 | 1.59× | 1.07× |
| -O2 | 1.51× | 1.13× |
| -O3 | 1.38× | 1.08× |
| -Os | 1.50× | 1.17× |

Above 1×, clang's code is faster (the SDK's warm cycles over clang's) or smaller (the SDK's code bytes over clang's). Each figure is the geometric mean over the tests that both compilers build and run correctly at that level.

### Code for local memory

Code that runs from an MPE's local instruction memory (MPEs 1 and 2, which have no cache, or overlays on MPEs 0 and 3) needs no padding to keep packets off cache lines: `clang -mlocal` leaves it out, and calls within a file take the short `jsr`. The SDK's compiler always places code for the cache. Its size over clang's with `-mlocal`, by level (the same tests, built and checked the same way):

| Level | Code size over the SDK, `-mlocal` |
| --- | --- |
| -O0 | 1.34× |
| -O1 | 1.15× |
| -O2 | 1.21× |
| -O3 | 1.16× |
| -Os | 1.24× |

## Games

Real programs, built from source that the NUON homebrew collection has, with a harness of ours in place of their platform code (`perf/games`): the same build by each compiler at each level, a fixed workload, checksums that every build must match.

### Doom

VM Labs' port of Doom (shareware doom1.wad) playing demo1 with -timedemo: start-up, then 199 frames.

![doom by level](images/perf/game-doom.svg)

| Level | SDK frames | clang frames | Frames | Start-up | SDK bytes | clang bytes | Size | Frames, by link order |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| -O0 | 1181.6M | 1020.7M | 1.16× | 1.09× | 393464 | 363184 | 1.08× | 1.05 1.12 1.15 1.36 1.11 1.37 1.11 1.03 |
| -O1 | 553.9M | 446.5M | 1.24× | 1.02× | 206180 | 223098 | 0.92× | 1.25 1.27 1.33 1.02 1.11 1.33 1.38 1.30 |
| -O2 | 522.8M | 486.3M | 1.08× | 1.04× | 193968 | 228956 | 0.85× | 1.12 1.42 0.99 1.14 1.03 0.89 1.39 0.81 |
| -O3 | 503.8M | 477.4M | 1.06× | 1.06× | 215716 | 239676 | 0.90× | 1.09 1.03 1.17 0.98 0.83 1.09 0.95 1.41 |
| -Os | 522.6M | 462.9M | 1.13× | 1.01× | 192324 | 198002 | 0.97× | 1.07 1.17 1.06 1.17 1.09 1.13 1.12 1.21 |

clang's Doom is faster at every level. Its code is smaller at `-O0` and within 3% of the SDK's at `-Os`, but larger at `-O1` to `-O3`: there LLVM inlines functions that GCC 2.95 leaves as calls (a lower inlining limit shrinks Doom but makes the small tests bigger and slower). With `-mcache-line=64`, for programs that keep the BIOS's 64-byte instruction cache lines, Doom's code is about 4% smaller at `-O2` and `-Os`.

A game's code is far larger than MPE 3's 4 KB direct-mapped instruction cache, so where each function lands matters: the same build runs up to a tenth faster or slower when its objects are linked in another order. Each build is linked in the makefile's order and in seven fixed shuffles of it, and its time is the mean (the last column has each order's ratio, the SDK's link order against clang's same order). Even so a ratio is only good to about 5%.

![Where the cycles go, Doom](images/perf/game-cycles.svg)

Most of a frame waits for the caches, the same for both compilers: the game walks far more data and code than the caches hold. clang issues fewer packets.

### Code size of other games

2D games, whose frames go to waiting for the display and to the SDK's libraries, which both builds share: the code their C compiles to, the SDK's bytes over clang's (above 1×, clang's is smaller).

| Game | -O0 | -O1 | -O2 | -O3 | -Os |
| --- | ---: | ---: | ---: | ---: | ---: |
| BOMB | 0.95× | 1.03× | 0.97× | 1.11× | 1.08× |
| Breakout | 1.06× | 0.99× | 0.94× | 0.86× | 1.13× |
| Chomp (SDK sample) | 1.16× | 0.91× | 0.90× | 0.88× | 0.98× |
| Chomp 14E | 1.07× | 0.99× | 0.95× | 0.90× | SDK fails |
| SameGame (SDK sample) | 0.90× | 1.07× | 1.05× | 1.05× | 1.05× |
| Snake | 0.89× | 1.08× | 1.03× | 1.05× | 0.98× |

SDK fails: the SDK's assembler rejects packets it formed itself (`mgcc -Os -mreopt`; see "Bugs in the original SDK" in the repository's README).

## How it is measured

![How a test is measured](images/perf/measure.svg)

- **The tests.** 27 small C programs of the kinds games and media code run: integer mixes, sorting, lists, strings, block copies, a bytecode interpreter, hashing, bit twiddling, recursion, 64-bit maths, division, pixel work, a bit stream reader, ADPCM, an IDCT, rasterising, particles, a tokenizer, structures by value, CORDIC, software floating point, and a game-like frame whose code is about the size of MPE 3's instruction cache. Each has a set-up and a timed part that returns a checksum of everything it computed.
- **The compilers.** SDK mgcc -mreopt, nuon-llvm clang, nuon-llvm clang -mlocal. The SDK's compiler is mgcc (GCC 2.95.3) from SDK release 2, the last VM Labs published (cc1 of 13 August 2001, llama of 20 September 2001), run with Wine, with `-mreopt`, which has the assembler pack instructions into packets as the SDK's sample makefiles do. clang is nuon-llvm's (`clang version 23.1.7`).
- **Correctness.** Both runs of each program must return the checksum the same program computes on the host (for the floating-point test, the SDK's `-O0` build's: its software floating point truncates where the host rounds). A result that is wrong does not count. Random programs check the compiler further (`perf/nuon-fuzz.py`).
- **Speed** is the cycles of the second, warm run in Nuance's cycle model (`nuance-cli --perf`): a cycle per packet; two dead cycles for each taken branch, call or return of the `nop` form; and the caches as the player's BIOS sets them up for MPE 3 (a 4 KB direct-mapped instruction cache of 64-byte blocks, a 3 KB three-way data cache of 32-byte blocks searched a way per cycle from the last hit), with misses filled from the System Bus at about 74 cycles a block, as timed on a Samsung N501. It is a model: DMA and other MPEs do not compete for the bus.
- **Size** is the bytes of code in the test's object file (its text section; the harness and the libraries are left out).

## Test by test

![Speed, test by test](images/perf/speed.svg)

![Code size, test by test](images/perf/size.svg)

<details><summary>The numbers: warm cycles and code bytes</summary>

| Test | Level | SDK cycles | clang cycles | Speed | SDK bytes | clang bytes | Size |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| adpcm | -O0 | 515549 | 463881 | 1.11 | 3000 | 2264 | 1.33 |
| adpcm | -O1 | 170253 | 155532 | 1.09 | 1016 | 728 | 1.40 |
| adpcm | -O2 | 164537 | 155532 | 1.06 | 964 | 728 | 1.32 |
| adpcm | -O3 | 164537 | 154605 | 1.06 | 972 | 744 | 1.31 |
| adpcm | -Os | 167783 | 153513 | 1.09 | 980 | 712 | 1.38 |
| bigcode | -O0 | 3766955 | 2666856 | 1.41 | 17044 | 10910 | 1.56 |
| bigcode | -O1 | 1031079 | 240931 | 4.28 | 6324 | 4324 | 1.46 |
| bigcode | -O2 | 994141 | 369555 | 2.69 | 6180 | 4670 | 1.32 |
| bigcode | -O3 | 994247 | 414787 | 2.40 | 6208 | 4818 | 1.29 |
| bigcode | -Os | 822644 | 458295 | 1.80 | 5784 | 4870 | 1.19 |
| bits | -O0 | 1511938 | 1147176 | 1.32 | 1468 | 1238 | 1.19 |
| bits | -O1 | 376322 | 277968 | 1.35 | 632 | 428 | 1.48 |
| bits | -O2 | 371828 | 276468 | 1.34 | 608 | 396 | 1.54 |
| bits | -O3 | 314812 | 276468 | 1.14 | 500 | 396 | 1.26 |
| bits | -Os | 379320 | 310435 | 1.22 | 600 | 376 | 1.60 |
| bitstream | -O0 | 1273653 | 1033674 | 1.23 | 1408 | 1304 | 1.08 |
| bitstream | -O1 | 434023 | 165875 | 2.62 | 676 | 818 | 0.83 |
| bitstream | -O2 | 431304 | 164025 | 2.63 | 680 | 766 | 0.89 |
| bitstream | -O3 | 295975 | 164025 | 1.80 | 1148 | 766 | 1.50 |
| bitstream | -Os | 418561 | 186158 | 2.25 | 640 | 664 | 0.96 |
| blend | -O0 | 662769 | 342071 | 1.94 | 2400 | 1572 | 1.53 |
| blend | -O1 | 342965 | 174366 | 1.97 | 1016 | 828 | 1.23 |
| blend | -O2 | 322784 | 172342 | 1.87 | 1036 | 822 | 1.26 |
| blend | -O3 | 321348 | 172342 | 1.86 | 1012 | 822 | 1.23 |
| blend | -Os | 324118 | 172342 | 1.88 | 996 | 822 | 1.21 |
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
| cordic | -O0 | 363145 | 281253 | 1.29 | 1624 | 1178 | 1.38 |
| cordic | -O1 | 110367 | 87149 | 1.27 | 596 | 470 | 1.27 |
| cordic | -O2 | 102694 | 87149 | 1.18 | 608 | 470 | 1.29 |
| cordic | -O3 | 98227 | 88993 | 1.10 | 492 | 470 | 1.05 |
| cordic | -Os | 106120 | 83814 | 1.27 | 596 | 384 | 1.55 |
| crc32 | -O0 | 1020395 | 782923 | 1.30 | 1252 | 944 | 1.33 |
| crc32 | -O1 | 388617 | 285065 | 1.36 | 492 | 294 | 1.67 |
| crc32 | -O2 | 371986 | 285065 | 1.30 | 496 | 294 | 1.69 |
| crc32 | -O3 | 373139 | 285065 | 1.31 | 380 | 294 | 1.29 |
| crc32 | -Os | 371984 | 297299 | 1.25 | 468 | 298 | 1.57 |
| dhry | -O0 | 898998 | 650861 | 1.38 | 2548 | 1998 | 1.28 |
| dhry | -O1 | 257572 | 162871 | 1.58 | 1068 | 766 | 1.39 |
| dhry | -O2 | 224010 | 168394 | 1.33 | 1088 | 748 | 1.45 |
| dhry | -O3 | 205481 | 168794 | 1.22 | 992 | 748 | 1.33 |
| dhry | -Os | 245196 | 162873 | 1.51 | 1008 | 764 | 1.32 |
| divide | -O0 | 1202794 | 241219 | 4.99 | 828 | 824 | 1.00 |
| divide | -O1 | 1124648 | 195158 | 5.76 | 356 | 418 | 0.85 |
| divide | -O2 | 1124852 | 195158 | 5.76 | 360 | 418 | 0.86 |
| divide | -O3 | 1124852 | 195158 | 5.76 | 368 | 418 | 0.88 |
| divide | -Os | 1124849 | 196056 | 5.74 | 364 | 408 | 0.89 |
| doom | -O0 | | | not run | | | |
| doom | -O1 | | | not run | | | |
| doom | -O2 | | | not run | | | |
| doom | -O3 | | | not run | | | |
| doom | -Os | | | not run | | | |
| fir | -O0 | 1434611 | 910989 | 1.57 | 1924 | 1394 | 1.38 |
| fir | -O1 | 519905 | 294668 | 1.76 | 632 | 500 | 1.26 |
| fir | -O2 | 347048 | 294668 | 1.18 | 620 | 500 | 1.24 |
| fir | -O3 | 350279 | 294668 | 1.19 | 544 | 500 | 1.09 |
| fir | -Os | 374420 | 294669 | 1.27 | 596 | 486 | 1.23 |
| hash | -O0 | 1388589 | 1124952 | 1.23 | 2164 | 1834 | 1.18 |
| hash | -O1 | 673068 | 545285 | 1.23 | 920 | 1382 | 0.67 |
| hash | -O2 | 653045 | 534205 | 1.22 | 960 | 1308 | 0.73 |
| hash | -O3 | 614688 | 534205 | 1.15 | 832 | 1308 | 0.64 |
| hash | -Os | 642347 | 532614 | 1.21 | 868 | 892 | 0.97 |
| idct | -O0 | 349700 | 266774 | 1.31 | 3220 | 2016 | 1.60 |
| idct | -O1 | 103728 | 81124 | 1.28 | 888 | 1276 | 0.70 |
| idct | -O2 | 100398 | 81124 | 1.24 | 924 | 1276 | 0.72 |
| idct | -O3 | 101951 | 81124 | 1.26 | 932 | 1276 | 0.73 |
| idct | -Os | 105917 | 90888 | 1.17 | 916 | 874 | 1.05 |
| int64 | -O0 | 163508 | 94070 | 1.74 | 1396 | 1122 | 1.24 |
| int64 | -O1 | 73774 | 32619 | 2.26 | 500 | 320 | 1.56 |
| int64 | -O2 | 76879 | 32619 | 2.36 | 536 | 320 | 1.68 |
| int64 | -O3 | 68880 | 32909 | 2.09 | 576 | 352 | 1.64 |
| int64 | -Os | 78386 | 33526 | 2.34 | 536 | 320 | 1.68 |
| interp | -O0 | 3175614 | 1840391 | 1.73 | 3752 | 2204 | 1.70 |
| interp | -O1 | 1071296 | 1006286 | 1.06 | 952 | 782 | 1.22 |
| interp | -O2 | 1173297 | 1006286 | 1.17 | 944 | 782 | 1.21 |
| interp | -O3 | 1173297 | 1006284 | 1.17 | 916 | 792 | 1.16 |
| interp | -Os | 1216649 | 1043490 | 1.17 | 916 | 762 | 1.20 |
| lexer | -O0 | 275435 | 240180 | 1.15 | 2784 | 2538 | 1.10 |
| lexer | -O1 | 94917 | 68298 | 1.39 | 1076 | 938 | 1.15 |
| lexer | -O2 | 93308 | 66341 | 1.41 | 1088 | 858 | 1.27 |
| lexer | -O3 | 81098 | 67163 | 1.21 | 1016 | 894 | 1.14 |
| lexer | -Os | 91016 | 70345 | 1.29 | 1124 | 954 | 1.18 |
| list | -O0 | 991647 | 977304 | 1.01 | 1748 | 1526 | 1.15 |
| list | -O1 | 582862 | 585914 | 0.99 | 632 | 646 | 0.98 |
| list | -O2 | 574321 | 585279 | 0.98 | 616 | 652 | 0.94 |
| list | -O3 | 584730 | 587234 | 1.00 | 656 | 664 | 0.99 |
| list | -Os | 580300 | 587294 | 0.99 | 616 | 664 | 0.93 |
| matmul | -O0 | 1744700 | 1530549 | 1.14 | 1396 | 990 | 1.41 |
| matmul | -O1 | 485819 | 347498 | 1.40 | 476 | 490 | 0.97 |
| matmul | -O2 | 354077 | 347498 | 1.02 | 524 | 490 | 1.07 |
| matmul | -O3 | 353441 | 347498 | 1.02 | 484 | 490 | 0.99 |
| matmul | -Os | 550415 | 347498 | 1.58 | 412 | 490 | 0.84 |
| memops | -O0 | 412782 | 340859 | 1.21 | 3012 | 2474 | 1.22 |
| memops | -O1 | 207816 | 129121 | 1.61 | 1156 | 1094 | 1.06 |
| memops | -O2 | 203767 | 129121 | 1.58 | 1132 | 1094 | 1.03 |
| memops | -O3 | 203269 | 129121 | 1.57 | 1068 | 1094 | 0.98 |
| memops | -Os | 214724 | 130923 | 1.64 | 1140 | 998 | 1.14 |
| particles | -O0 | 679901 | 534095 | 1.27 | 1984 | 1474 | 1.35 |
| particles | -O1 | 267282 | 137158 | 1.95 | 852 | 1212 | 0.70 |
| particles | -O2 | 245738 | 141395 | 1.74 | 852 | 1154 | 0.74 |
| particles | -O3 | 245185 | 141395 | 1.73 | 868 | 1154 | 0.75 |
| particles | -Os | 264065 | 179538 | 1.47 | 812 | 850 | 0.96 |
| raster | -O0 | 1119578 | 946496 | 1.18 | 3716 | 3706 | 1.00 |
| raster | -O1 | 396531 | 372838 | 1.06 | 972 | 1182 | 0.82 |
| raster | -O2 | 367371 | 372838 | 0.99 | 1024 | 1182 | 0.87 |
| raster | -O3 | 355910 | 375630 | 0.95 | 1048 | 1228 | 0.85 |
| raster | -Os | 383557 | 345467 | 1.11 | 996 | 1106 | 0.90 |
| recurse | -O0 | 3729721 | 3655067 | 1.02 | 1484 | 1506 | 0.99 |
| recurse | -O1 | 1270273 | 866669 | 1.47 | 664 | 658 | 1.01 |
| recurse | -O2 | 1177908 | 864722 | 1.36 | 644 | 674 | 0.96 |
| recurse | -O3 | 1040071 | 832889 | 1.25 | 916 | 732 | 1.25 |
| recurse | -Os | 1218864 | 818078 | 1.49 | 644 | 658 | 0.98 |
| samegame | -O0 | | | not run | | | |
| samegame | -O1 | | | not run | | | |
| samegame | -O2 | | | not run | | | |
| samegame | -O3 | | | not run | | | |
| samegame | -Os | | | not run | | | |
| sieve | -O0 | 4630482 | 3741812 | 1.24 | 948 | 634 | 1.50 |
| sieve | -O1 | 2107327 | 1821204 | 1.16 | 356 | 328 | 1.09 |
| sieve | -O2 | 2107391 | 2030890 | 1.04 | 380 | 370 | 1.03 |
| sieve | -O3 | 2107409 | 2030890 | 1.04 | 400 | 370 | 1.08 |
| sieve | -Os | 2107844 | 2079821 | 1.01 | 340 | 338 | 1.01 |
| snake | -O0 | | | not run | | | |
| snake | -O1 | | | not run | | | |
| snake | -O2 | | | not run | | | |
| snake | -O3 | | | not run | | | |
| snake | -Os | | | not run | | | |
| sort | -O0 | 1591984 | 1697585 | 0.94 | 2580 | 2528 | 1.02 |
| sort | -O1 | 521790 | 381193 | 1.37 | 892 | 920 | 0.97 |
| sort | -O2 | 446907 | 376591 | 1.19 | 928 | 934 | 0.99 |
| sort | -O3 | 458596 | 376591 | 1.22 | 1300 | 934 | 1.39 |
| sort | -Os | 424557 | 362725 | 1.17 | 924 | 844 | 1.09 |
| strings | -O0 | 895067 | 603552 | 1.48 | 3444 | 2996 | 1.15 |
| strings | -O1 | 401792 | 203352 | 1.98 | 1472 | 1400 | 1.05 |
| strings | -O2 | 393570 | 200337 | 1.96 | 1436 | 1330 | 1.08 |
| strings | -O3 | 392169 | 200337 | 1.96 | 1372 | 1330 | 1.03 |
| strings | -Os | 397683 | 211911 | 1.88 | 1372 | 1298 | 1.06 |
| structs | -O0 | 383494 | 400258 | 0.96 | 2412 | 2658 | 0.91 |
| structs | -O1 | | | the SDK's result is wrong | | | |
| structs | -O2 | 103794 | 31109 | 3.34 | 660 | 280 | 2.36 |
| structs | -O3 | 33561 | 31823 | 1.05 | 344 | 328 | 1.05 |
| structs | -Os | 104499 | 31999 | 3.27 | 692 | 252 | 2.75 |
| vecfloat | -O0 | 301600 | 290843 | 1.04 | 2468 | 2764 | 0.89 |
| vecfloat | -O1 | 269051 | 266417 | 1.01 | 1156 | 1266 | 0.91 |
| vecfloat | -O2 | 267389 | 266417 | 1.00 | 1172 | 1202 | 0.98 |
| vecfloat | -O3 | 266247 | 266417 | 1.00 | 1140 | 1202 | 0.95 |
| vecfloat | -Os | 270180 | 267040 | 1.01 | 1088 | 1250 | 0.87 |

</details>

## Where the cycles go

![Where the cycles go](images/perf/cycles.svg)

| Build | packets issued | dead branch cycles | instruction cache | data cache |
| --- | ---: | ---: | ---: | ---: |
| SDK mgcc -O2 | 8066618 | 915214 | 837294 | 2975218 |
| clang -O2 | 5481511 | 763442 | 229278 | 2760897 |
| SDK mgcc -Os | 8514925 | 814152 | 659214 | 2997707 |
| clang -Os | 5537877 | 846916 | 305598 | 2758220 |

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

## Running the tests

With the SDK (`$VMLABS`), Wine, nuon-llvm built and a Nuance headless runner with the cycle model:

```sh
perf/nuon-perf.py run --tools build/bin --nuance-cli /path/to/nuance-cli
perf/nuon-perf.py report perf-build/results.json --wiki ../nuon-llvm.wiki --history perf/results
perf/nuon-perf.py profile crc32 --compiler clang --level O2
perf/nuon-fuzz.py --count 200 --tools build/bin
```

`perf/README.md` has the details: the options, adding a test, and the cycle model's parameters.
