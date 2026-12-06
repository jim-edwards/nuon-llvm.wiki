# nuon-llvm

An open-source toolchain for the VM Labs NUON media processor (the MPE),
built on LLVM. Phase one is an assembler and disassembler that are compatible
with the VM Labs assembler (llama), plus `nuon-elf2cof`, which converts the
objects to the COFF used by the NUON SDK linker, the BIOS and Nuance.

- [Compatibility](Compatibility): how the disassembler and assembler do on
  commercial NUON software.
- [Building](Building): building the tools and running the tests.
- [Design](https://github.com/jim-edwards/nuon-llvm/blob/main/docs/design.md):
  how it fits together, the facts about the hardware and the VM Labs tools it
  relies on, and what is not supported yet.
- [Roadmap](https://github.com/jim-edwards/nuon-llvm/blob/main/docs/design.md#roadmap):
  a linker, a C compiler, libraries.

The design document lives in the repository so that it changes along with
the code. The wiki holds pages like the compatibility results, which are
regenerated as the tools change.
