# Building

Every push is built and tested on Linux and Windows by GitHub Actions. The
`nuon-llvm-linux-x86_64` and `nuon-llvm-windows-x86_64` artifacts of a run
contain `clang` and `clang++` (with clang's headers and runtime library
under `lib/clang`, and the C++ runtime under `lib/nuon` and `include`),
`llc`, `llvm-ar`, `llvm-mc`, `llvm-objdump`, `llvm-readobj`, `ld.lld`,
`nuon-ld`, `nuon-elf2cof`, `nuon-cof2elf`, and the disc tools
`nuon-vmstrip`, `nuon-coffpack`, `nuon-createcd` and `nuon-makeapp`.

To build it yourself you need CMake, Ninja, Python 3.12 or later, git and a
C++17 compiler. The [README](https://github.com/jim-edwards/nuon-llvm#building)
has the commands. In short:

1. `python3 utils/setup-llvm.py` downloads the pinned LLVM release, checks
   its checksum, extracts LLVM, clang, lld and compiler-rt's builtins, applies `patches/llvm-nuon.patch` and
   adds the NUON sources.
   Add `--link` to link them instead of copying, so edits are picked up.
2. Configure with `-DLLVM_ENABLE_PROJECTS="clang;lld" -DLLVM_TARGETS_TO_BUILD="" -DLLVM_EXPERIMENTAL_TARGETS_TO_BUILD=NUON`.
3. Build `clang clang-resource-headers llc llvm-ar llvm-mc llvm-objdump llvm-readobj nuon-elf2cof nuon-cof2elf nuon-ld lld FileCheck not count`.
4. Build the runtime libraries with `utils/build-runtime.py`. Given the SDK
   (`--sdk`, for its C headers), it also builds the C++ runtime: libunwind,
   libc++abi, libc++ and the C99 additions in `runtime/c99`.
5. Run `lit` on `test` with `--param llvm_tools_dir=<build>/bin`.

Only the parts of LLVM these tools need are built; clang is most of the
build.

## Checking against the VM Labs tools

The tests carry results checked against llama, `vmdisasm` and `vmld`, so
they run without the SDK. To repeat those checks you need the SDK (for
example from <https://github.com/cubanismo/nuon-sdk>). `utils/nuon-roundtrip.py`
needs only these tools and the program files to check.
`utils/nuon-link-compare.py` relinks programs built with the SDK and compares
them with `vmld`'s output; its header explains how to record the links.
`utils/nuon-run-tests.py --mgcc` builds the C and C++ tests with `mgcc` and
`mg++` as well as clang and runs both in Nuance's `nuance-cli`.
