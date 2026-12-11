# nuon-llvm

An open-source toolchain for the VM Labs NUON media processor (the MPE),
built on LLVM. So far it has a C compiler (clang) that is compatible with
the VM Labs compiler (mgcc) and links with the SDK's libraries, a C++
compiler with LLVM's C++ standard library, an assembler
and disassembler compatible with the VM Labs assembler (llama), a linker that
lays programs out as the VM Labs linker (vmld) does, converters between
ELF and the COFF used by the NUON SDK, the BIOS and Nuance, and replacements
for the SDK's tools that prepare programs for discs: `vmstrip`, `coffpack`,
`CreateNuonCD` (which needs Windows) and `vmmakeapp` (signing for DVD).

- [Compatibility](Compatibility): how the disassembler and assembler do on
  commercial NUON software, and the compiler and linker on the SDK's sample
  programs.
- [Performance](Performance): the speed and size of the compiler's code
  against the SDK's compiler at each optimisation level, test by test, and
  how they changed over the compiler work.
- [Building](Building): building the tools and running the tests.
- [Debugging](Debugging): LLDB and Visual Studio Code on programs in
  Nuance, and on a real NUON player through a USB adapter in controller
  port 1 (tested on the Samsung DVD-N501 only).
- [Design](https://github.com/jim-edwards/nuon-llvm/blob/main/docs/design.md):
  how it fits together, the facts about the hardware and the VM Labs tools it
  relies on, and what is not supported yet.
- [Roadmap](https://github.com/jim-edwards/nuon-llvm/blob/main/docs/design.md#roadmap):
  open libraries, the GCC 2.95 C++ ABI, upstreaming.

The design document lives in the repository so that it changes along with
the code. The wiki holds pages like the compatibility results, which are
regenerated as the tools change.
