# Linux → Android ARM64 cross-compile smoke test

## Purpose

This test validates one narrow prerequisite for a possible private remote Game Pack
builder: a Linux x86_64 host can use the Android NDK Clang and LLD toolchain to
compile and link a tiny Android ARM64 shared library.

It mirrors the relevant upstream GTA V v0.5.0 compiler settings:

- Target: `aarch64-linux-android30`
- C++ mode: GNU C++23
- CPU flags: `armv8.2-a+lse+rcpc+dotprod`
- Linker: Android NDK `ld.lld`
- 16 KiB maximum page size

## What the test does

1. Compiles a small synthetic C++ function with the pinned Android NDK.
2. Links it into `libmali_cross_compile_probe.so` using LLD.
3. Verifies the ELF machine is AArch64, the expected SONAME exists, and the probe
   symbol is exported.
4. Deletes its temporary directory when the job exits.

The workflow uses only public source code and synthetic test input. It does not
receive, process, upload, cache, or publish game discs, title updates, generated
GTA V source files, shaders, or game libraries.

## What a passing result proves

A pass confirms the Linux-hosted NDK toolchain can produce a structurally valid
Android ARM64 shared object with the selected compiler and linker flags.

## What it does not prove

- It does not run the output on Android or on the Moto G35.
- It does not prove compatibility with the APK's `libgtav_fast.so`,
  `librexruntime.so`, symbol export map, or Mali patches.
- It does not run ReXGlue code generation.
- It does not compile or link GTA V generated code.
- It does not compile shaders or prove Vulkan/Mali rendering.
- It does not authorize uploading private game files to any cloud provider.

## Next gates

Only after this smoke test passes should we design a second synthetic test for the
exact Android interface and symbol map. A later private end-to-end experiment would
still require explicit approval of the hosting provider, cost, data handling, and
automatic deletion policy. The existing on-device Game Pack path remains the fallback.
