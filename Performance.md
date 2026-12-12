# Compiler performance

How the code of nuon-llvm's clang compares with that of the VM Labs compiler in the last SDK, at each optimisation level: its speed in cycles of the NUON's MPE 3, and its size in bytes. The tests and the tools that run them are in the repository's [`perf/`](https://github.com/jim-edwards/nuon-llvm/tree/main/perf) directory; this page is generated from their results (`perf/nuon-perf.py report`).

Results of 2026-12-12, nuon-llvm `73ee655-dirty`.

![clang over the SDK's mgcc, speed and code size by level](images/perf/levels.svg)

| Level | Speed over the SDK | Code size over the SDK |
| --- | --- | --- |
| -O0 | 1.33× | 1.24× |
| -O1 | 1.65× | 1.10× |
| -O2 | 1.55× | 1.16× |
| -O3 | 1.41× | 1.11× |
| -Os | 1.51× | 1.18× |

Above 1×, clang's code is faster (the SDK's warm cycles over clang's) or smaller (the SDK's code bytes over clang's). Each figure is the geometric mean over the tests that both compilers build and run correctly at that level.

## Games

Real programs, built from source that the NUON homebrew collection has, with a harness of ours in place of their platform code (`perf/games`): the same build by each compiler at each level, a fixed workload, checksums that every build must match.

### Doom

VM Labs' port of Doom (shareware doom1.wad) playing demo1 with -timedemo: start-up, then 199 frames.

![doom by level](images/perf/game-doom.svg)

| Level | SDK frames | clang frames | Frames | Start-up | SDK bytes | clang bytes | Size | Frames, link orders |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| -O0 | 1211.5M | 971.7M | 1.25× | 1.08× | 393464 | 360248 | 1.09× | 1.00–1.43 |
| -O1 | 554.7M | 481.4M | 1.15× | 1.07× | 206180 | 200492 | 1.03× | 0.90–1.56 |
| -O2 | 508.3M | 498.6M | 1.02× | 1.04× | 193968 | 203730 | 0.95× | 0.84–1.27 |
| -O3 | 514.7M | 501.2M | 1.03× | 1.04× | 215716 | 211156 | 1.02× | 0.78–1.36 |
| -Os | 527.5M | 487.1M | 1.08× | 1.07× | 192324 | 193234 | 1.00× | 0.80–1.43 |

clang's Doom is faster at every level. Its code is smaller at `-O0`, `-O1` and `-O3`, within 1% at `-Os`, and 5% larger at `-O2`, where GCC 2.95's own code is smaller than at its `-O1`. Inlining weighs the copies it makes (a function called from several places is inlined outside a busy loop only when it is small for the number of copies), which took Doom's code down 5 to 9% at `-O1` to `-O3` without changing its time. With `-mcache-line=64`, for programs that keep the BIOS's 64-byte instruction cache lines, Doom's code is about 4% smaller still. Fuller delay slots took a quarter off the cycles Doom's taken branches leave empty at `-O1`, `-O2` and `-Os`; its frame times moved by less than where its code lands moves them.

A game's code is far larger than MPE 3's 4 KB direct-mapped instruction cache, so where each function lands matters: the same build runs up to a tenth faster or slower when its objects are linked in another order. Each build is linked in the makefile's order and in fixed shuffles of it, 32 orders in all, and its time is the mean (the last column has the range of the orders' ratios, the SDK's link order against clang's same order). A ratio of the means is good to about 3%: a change of a few bytes in cold code moves everything after it, and with it the mean, by as much as that even over 64 orders.

![Where the cycles go, Doom](images/perf/game-cycles.svg)

Most of a frame waits for the caches, the same for both compilers: the game walks far more data and code than the caches hold. clang issues fewer packets.

### Code size of other games

2D games, whose frames go to waiting for the display and to the SDK's libraries, which both builds share: the code their C compiles to, the SDK's bytes over clang's (above 1×, clang's is smaller).

| Game | -O0 | -O1 | -O2 | -O3 | -Os |
| --- | ---: | ---: | ---: | ---: | ---: |
| BOMB | 0.97× | 1.16× | 1.08× | 1.17× | 1.13× |
| Breakout | 1.06× | 1.18× | 1.14× | 0.93× | 1.17× |
| Chomp (SDK sample) | 1.16× | 0.96× | 0.94× | 0.98× | 0.98× |
| Chomp 14E | 1.07× | 1.06× | 1.01× | 1.01× | SDK fails |
| SameGame (SDK sample) | 0.91× | 1.13× | 1.11× | 1.10× | 1.11× |
| Snake | 0.90× | 1.12× | 1.08× | 1.08× | 1.00× |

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
| adpcm | -O0 | 485914 | 449350 | 1.08 | 3000 | 2232 | 1.34 |
| adpcm | -O1 | 167656 | 150641 | 1.11 | 1016 | 712 | 1.43 |
| adpcm | -O2 | 160502 | 150641 | 1.07 | 964 | 712 | 1.35 |
| adpcm | -O3 | 160502 | 149773 | 1.07 | 972 | 744 | 1.31 |
| adpcm | -Os | 163748 | 149008 | 1.10 | 980 | 702 | 1.40 |
| bigcode | -O0 | 3715283 | 2574690 | 1.44 | 17044 | 10794 | 1.58 |
| bigcode | -O1 | 1031079 | 213521 | 4.83 | 6324 | 4324 | 1.46 |
| bigcode | -O2 | 996301 | 342782 | 2.91 | 6180 | 4670 | 1.32 |
| bigcode | -O3 | 996407 | 413814 | 2.41 | 6208 | 4818 | 1.29 |
| bigcode | -Os | 816881 | 460811 | 1.77 | 5784 | 4870 | 1.19 |
| bits | -O0 | 1511938 | 1147176 | 1.32 | 1468 | 1216 | 1.21 |
| bits | -O1 | 376322 | 237210 | 1.59 | 632 | 430 | 1.47 |
| bits | -O2 | 371828 | 237210 | 1.57 | 608 | 402 | 1.51 |
| bits | -O3 | 314812 | 237210 | 1.33 | 500 | 402 | 1.24 |
| bits | -Os | 379320 | 311829 | 1.22 | 600 | 376 | 1.60 |
| bitstream | -O0 | 1273845 | 1032973 | 1.23 | 1408 | 1304 | 1.08 |
| bitstream | -O1 | 433929 | 165779 | 2.62 | 676 | 818 | 0.83 |
| bitstream | -O2 | 431210 | 165504 | 2.61 | 680 | 666 | 1.02 |
| bitstream | -O3 | 306670 | 165504 | 1.85 | 1148 | 666 | 1.72 |
| bitstream | -Os | 418657 | 185944 | 2.25 | 640 | 664 | 0.96 |
| blend | -O0 | 666994 | 343712 | 1.94 | 2400 | 1572 | 1.53 |
| blend | -O1 | 343623 | 173445 | 1.98 | 1016 | 822 | 1.24 |
| blend | -O2 | 323068 | 171421 | 1.88 | 1036 | 816 | 1.27 |
| blend | -O3 | 322521 | 171421 | 1.88 | 1012 | 816 | 1.24 |
| blend | -Os | 325412 | 171421 | 1.90 | 996 | 816 | 1.22 |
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
| cordic | -O0 | 355184 | 281253 | 1.26 | 1624 | 1178 | 1.38 |
| cordic | -O1 | 109599 | 72685 | 1.51 | 596 | 394 | 1.51 |
| cordic | -O2 | 101731 | 72685 | 1.40 | 608 | 394 | 1.54 |
| cordic | -O3 | 97843 | 72621 | 1.35 | 492 | 464 | 1.06 |
| cordic | -Os | 105352 | 69350 | 1.52 | 596 | 432 | 1.38 |
| crc32 | -O0 | 1021640 | 791224 | 1.29 | 1252 | 944 | 1.33 |
| crc32 | -O1 | 387015 | 283226 | 1.37 | 492 | 286 | 1.72 |
| crc32 | -O2 | 370384 | 283226 | 1.31 | 496 | 286 | 1.73 |
| crc32 | -O3 | 371217 | 283226 | 1.31 | 380 | 286 | 1.33 |
| crc32 | -Os | 370347 | 295360 | 1.25 | 468 | 298 | 1.57 |
| dhry | -O0 | 864098 | 652192 | 1.32 | 2548 | 1966 | 1.30 |
| dhry | -O1 | 249997 | 140625 | 1.78 | 1068 | 734 | 1.46 |
| dhry | -O2 | 223210 | 146599 | 1.52 | 1088 | 712 | 1.53 |
| dhry | -O3 | 204431 | 146999 | 1.39 | 992 | 716 | 1.39 |
| dhry | -Os | 238146 | 140627 | 1.69 | 1008 | 732 | 1.38 |
| divide | -O0 | 1202794 | 241218 | 4.99 | 828 | 824 | 1.00 |
| divide | -O1 | 1124648 | 195052 | 5.77 | 356 | 418 | 0.85 |
| divide | -O2 | 1124852 | 195052 | 5.77 | 360 | 418 | 0.86 |
| divide | -O3 | 1124852 | 195052 | 5.77 | 368 | 418 | 0.88 |
| divide | -Os | 1124849 | 195950 | 5.74 | 364 | 408 | 0.89 |
| doom | -O0 | | | not run | | | |
| doom | -O1 | | | not run | | | |
| doom | -O2 | | | not run | | | |
| doom | -O3 | | | not run | | | |
| doom | -Os | | | not run | | | |
| fir | -O0 | 1582566 | 911032 | 1.74 | 1924 | 1394 | 1.38 |
| fir | -O1 | 518694 | 295581 | 1.75 | 632 | 500 | 1.26 |
| fir | -O2 | 344351 | 295581 | 1.16 | 620 | 500 | 1.24 |
| fir | -O3 | 351277 | 295581 | 1.19 | 544 | 500 | 1.09 |
| fir | -Os | 372777 | 295582 | 1.26 | 596 | 486 | 1.23 |
| hash | -O0 | 1387376 | 1147694 | 1.21 | 2164 | 1802 | 1.20 |
| hash | -O1 | 672206 | 545141 | 1.23 | 920 | 1254 | 0.73 |
| hash | -O2 | 652846 | 533736 | 1.22 | 960 | 1148 | 0.84 |
| hash | -O3 | 614555 | 533736 | 1.15 | 832 | 1148 | 0.72 |
| hash | -Os | 641941 | 532083 | 1.21 | 868 | 816 | 1.06 |
| idct | -O0 | 357502 | 282676 | 1.26 | 3220 | 1984 | 1.62 |
| idct | -O1 | 100838 | 79731 | 1.26 | 888 | 1244 | 0.71 |
| idct | -O2 | 101024 | 79731 | 1.27 | 924 | 1244 | 0.74 |
| idct | -O3 | 102418 | 79731 | 1.28 | 932 | 1244 | 0.75 |
| idct | -Os | 106255 | 87895 | 1.21 | 916 | 842 | 1.09 |
| int64 | -O0 | 163508 | 94070 | 1.74 | 1396 | 1122 | 1.24 |
| int64 | -O1 | 73774 | 32513 | 2.27 | 500 | 320 | 1.56 |
| int64 | -O2 | 76879 | 32513 | 2.36 | 536 | 320 | 1.68 |
| int64 | -O3 | 66780 | 32803 | 2.04 | 576 | 352 | 1.64 |
| int64 | -Os | 78386 | 33420 | 2.35 | 536 | 320 | 1.68 |
| interp | -O0 | 2795340 | 1840391 | 1.52 | 3752 | 2204 | 1.70 |
| interp | -O1 | 1210343 | 1006180 | 1.20 | 952 | 770 | 1.24 |
| interp | -O2 | 1034232 | 1006180 | 1.03 | 944 | 770 | 1.23 |
| interp | -O3 | 1034232 | 1006178 | 1.03 | 916 | 780 | 1.17 |
| interp | -Os | 1077584 | 1043384 | 1.03 | 916 | 752 | 1.22 |
| lexer | -O0 | 253077 | 234318 | 1.08 | 2784 | 2558 | 1.09 |
| lexer | -O1 | 94377 | 69565 | 1.36 | 1076 | 922 | 1.17 |
| lexer | -O2 | 92804 | 69181 | 1.34 | 1088 | 858 | 1.27 |
| lexer | -O3 | 77681 | 69553 | 1.12 | 1016 | 862 | 1.18 |
| lexer | -Os | 90062 | 73388 | 1.23 | 1124 | 922 | 1.22 |
| list | -O0 | 974543 | 968650 | 1.01 | 1748 | 1526 | 1.15 |
| list | -O1 | 580705 | 581748 | 1.00 | 632 | 646 | 0.98 |
| list | -O2 | 572162 | 581133 | 0.98 | 616 | 652 | 0.94 |
| list | -O3 | 581357 | 583088 | 1.00 | 656 | 664 | 0.99 |
| list | -Os | 578143 | 583152 | 0.99 | 616 | 646 | 0.95 |
| matmul | -O0 | 1743556 | 1634713 | 1.07 | 1396 | 990 | 1.41 |
| matmul | -O1 | 483445 | 345883 | 1.40 | 476 | 490 | 0.97 |
| matmul | -O2 | 350889 | 345883 | 1.01 | 524 | 490 | 1.07 |
| matmul | -O3 | 350639 | 345883 | 1.01 | 484 | 490 | 0.99 |
| matmul | -Os | 545802 | 345883 | 1.58 | 412 | 490 | 0.84 |
| memops | -O0 | 412896 | 340502 | 1.21 | 3012 | 2410 | 1.25 |
| memops | -O1 | 207733 | 128669 | 1.61 | 1156 | 1112 | 1.04 |
| memops | -O2 | 203714 | 128669 | 1.58 | 1132 | 1112 | 1.02 |
| memops | -O3 | 203300 | 128669 | 1.58 | 1068 | 1112 | 0.96 |
| memops | -Os | 214671 | 130696 | 1.64 | 1140 | 998 | 1.14 |
| particles | -O0 | 714285 | 534707 | 1.34 | 1984 | 1436 | 1.38 |
| particles | -O1 | 288759 | 141066 | 2.05 | 852 | 1154 | 0.74 |
| particles | -O2 | 267587 | 147491 | 1.81 | 852 | 1130 | 0.75 |
| particles | -O3 | 269371 | 147491 | 1.83 | 868 | 1130 | 0.77 |
| particles | -Os | 271598 | 184001 | 1.48 | 812 | 824 | 0.99 |
| raster | -O0 | 1118689 | 929323 | 1.20 | 3716 | 3698 | 1.00 |
| raster | -O1 | 393408 | 331930 | 1.19 | 972 | 1074 | 0.91 |
| raster | -O2 | 363966 | 331930 | 1.10 | 1024 | 1074 | 0.95 |
| raster | -O3 | 353675 | 333664 | 1.06 | 1048 | 1106 | 0.95 |
| raster | -Os | 379561 | 335829 | 1.13 | 996 | 1074 | 0.93 |
| recurse | -O0 | 3707995 | 3512480 | 1.06 | 1484 | 1506 | 0.99 |
| recurse | -O1 | 1242118 | 798444 | 1.56 | 664 | 658 | 1.01 |
| recurse | -O2 | 1149753 | 796376 | 1.44 | 644 | 672 | 0.96 |
| recurse | -O3 | 1056472 | 772271 | 1.37 | 916 | 724 | 1.27 |
| recurse | -Os | 1190709 | 810912 | 1.47 | 644 | 658 | 0.98 |
| samegame | -O0 | | | not run | | | |
| samegame | -O1 | | | not run | | | |
| samegame | -O2 | | | not run | | | |
| samegame | -O3 | | | not run | | | |
| samegame | -Os | | | not run | | | |
| sieve | -O0 | 4627645 | 3696121 | 1.25 | 948 | 628 | 1.51 |
| sieve | -O1 | 2107315 | 1783131 | 1.18 | 356 | 318 | 1.12 |
| sieve | -O2 | 2107376 | 1992748 | 1.06 | 380 | 344 | 1.10 |
| sieve | -O3 | 2107388 | 1992748 | 1.06 | 400 | 344 | 1.16 |
| sieve | -Os | 2107769 | 2041634 | 1.03 | 340 | 318 | 1.07 |
| snake | -O0 | | | not run | | | |
| snake | -O1 | | | not run | | | |
| snake | -O2 | | | not run | | | |
| snake | -O3 | | | not run | | | |
| snake | -Os | | | not run | | | |
| sort | -O0 | 1568939 | 1520936 | 1.03 | 2580 | 2528 | 1.02 |
| sort | -O1 | 522514 | 362949 | 1.44 | 892 | 920 | 0.97 |
| sort | -O2 | 447621 | 357745 | 1.25 | 928 | 934 | 0.99 |
| sort | -O3 | 457674 | 357745 | 1.28 | 1300 | 934 | 1.39 |
| sort | -Os | 424826 | 361360 | 1.18 | 924 | 844 | 1.09 |
| strings | -O0 | 893618 | 603352 | 1.48 | 3444 | 2996 | 1.15 |
| strings | -O1 | 404062 | 201855 | 2.00 | 1472 | 1304 | 1.13 |
| strings | -O2 | 395955 | 200220 | 1.98 | 1436 | 1278 | 1.12 |
| strings | -O3 | 393524 | 200220 | 1.97 | 1372 | 1278 | 1.07 |
| strings | -Os | 396788 | 211646 | 1.87 | 1372 | 1234 | 1.11 |
| structs | -O0 | 385594 | 372943 | 1.03 | 2412 | 2658 | 0.91 |
| structs | -O1 | | | the SDK's result is wrong | | | |
| structs | -O2 | 103794 | 31003 | 3.35 | 660 | 280 | 2.36 |
| structs | -O3 | 33561 | 31717 | 1.06 | 344 | 328 | 1.05 |
| structs | -Os | 102399 | 31893 | 3.21 | 692 | 252 | 2.75 |
| vecfloat | -O0 | 301504 | 293999 | 1.03 | 2468 | 2764 | 0.89 |
| vecfloat | -O1 | 268745 | 266296 | 1.01 | 1156 | 1266 | 0.91 |
| vecfloat | -O2 | 267389 | 266296 | 1.00 | 1172 | 1202 | 0.98 |
| vecfloat | -O3 | 266286 | 266296 | 1.00 | 1140 | 1202 | 0.95 |
| vecfloat | -Os | 269943 | 266919 | 1.01 | 1088 | 1346 | 0.81 |

</details>

## Where the cycles go

![Where the cycles go](images/perf/cycles.svg)

| Build | packets issued | dead branch cycles | instruction cache | data cache |
| --- | ---: | ---: | ---: | ---: |
| SDK mgcc -O2 | 8066618 | 915214 | 837294 | 2816302 |
| clang -O2 | 5511334 | 497726 | 201188 | 2751288 |
| SDK mgcc -Os | 8514925 | 814152 | 659214 | 2803635 |
| clang -Os | 5556619 | 741702 | 302948 | 2748708 |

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

## Running the tests

With the SDK (`$VMLABS`), Wine, nuon-llvm built and a Nuance headless runner with the cycle model:

```sh
perf/nuon-perf.py run --tools build/bin --nuance-cli /path/to/nuance-cli
perf/nuon-perf.py report perf-build/results.json --wiki ../nuon-llvm.wiki --history perf/results
perf/nuon-perf.py profile crc32 --compiler clang --level O2
perf/nuon-fuzz.py --count 200 --tools build/bin
```

`perf/README.md` has the details: the options, adding a test, and the cycle model's parameters.
