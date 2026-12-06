# Building

Every push is built and tested on Linux and Windows by GitHub Actions. The
`nuon-llvm-linux-x86_64` and `nuon-llvm-windows-x86_64` artifacts of a run
contain `llvm-mc`, `llvm-objdump`, `llvm-readobj` and `nuon-elf2cof`.

To build it yourself you need CMake, Ninja, Python 3.12 or later, git and a
C++17 compiler. The [README](https://github.com/jim-edwards/nuon-llvm#building)
has the commands. In short:

1. `python3 utils/setup-llvm.py` downloads the pinned LLVM release, checks
   its checksum, applies `patches/llvm-nuon.patch` and adds the NUON sources.
   Add `--link` to link them instead of copying, so edits are picked up.
2. Configure with `-DLLVM_TARGETS_TO_BUILD="" -DLLVM_EXPERIMENTAL_TARGETS_TO_BUILD=NUON`.
3. Build `llvm-mc llvm-objdump llvm-readobj nuon-elf2cof FileCheck not count`.
4. Run `lit` on `test` with `--param llvm_tools_dir=<build>/bin`.

Only the parts of LLVM these tools need are built, which takes a few minutes
on a desktop machine.

## Checking against the VM Labs tools

The tests carry results checked against llama, `vmdisasm` and `vmld`, so
they run without the SDK. To repeat those checks you need the SDK (for
example from <https://github.com/cubanismo/nuon-sdk>). `utils/nuon-roundtrip.py`
needs only these tools and the program files to check.
