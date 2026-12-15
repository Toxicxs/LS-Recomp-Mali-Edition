#!/usr/bin/env python3
"""Compile and exercise the exact BC decoder functions from pinned upstream textures.cpp."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text(encoding="utf-8")
start = source.find("uint8_t Expand(")
end = source.find("// Converts one row of guest texels", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate the production BC decoder block in textures.cpp")
decoder = source[start:end]

harness = r"""
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <cstdio>
#ifdef __ANDROID__
#include <jni.h>
#endif

static char test_report[2048];
static size_t test_report_used = 0;
static void report(const char* text) {
  size_t remaining = sizeof(test_report) - test_report_used;
  if (remaining > 1) {
    int n = std::snprintf(test_report + test_report_used, remaining, "%s\n", text);
    if (n > 0) test_report_used += static_cast<size_t>(n) < remaining ? static_cast<size_t>(n) : remaining - 1;
  }
}

enum class Convert { kNone, k565, k1555, k4444, k2_10_10_10, kBC1, kBC2, kBC3, kBC4, kBC5 };

DECODER_BLOCK

static bool expect(const char* name, const uint8_t* actual,
                   const uint8_t* expected, size_t count) {
  for (size_t i = 0; i < count; ++i) {
    if (actual[i] != expected[i]) {
      char line[256];
      std::snprintf(line, sizeof(line), "FAIL %s: byte %zu expected %u got %u",
                    name, i, unsigned(expected[i]), unsigned(actual[i]));
      report(line);
      return false;
    }
  }
  char line[128];
  std::snprintf(line, sizeof(line), "PASS %s", name);
  report(line);
  return true;
}

static void set3BitIndices(uint8_t* block, uint8_t value) {
  uint64_t packed = 0;
  for (int i = 0; i < 16; ++i) packed |= uint64_t(value) << (3 * i);
  for (int i = 0; i < 6; ++i) block[2 + i] = uint8_t(packed >> (8 * i));
}

static int runTests() {
  bool ok = true;
  uint8_t out[64] = {};

  // BC1: opaque red endpoint selected for every texel.
  uint8_t bc1[8] = {0x00,0xF8, 0xE0,0x07, 0,0,0,0};
  DecodeBCRow(Convert::kBC1, bc1, out, 1);
  uint8_t red[64];
  for (int i = 0; i < 16; ++i) {
    red[i*4+0]=255; red[i*4+1]=0; red[i*4+2]=0; red[i*4+3]=255;
  }
  ok &= expect("BC1 opaque endpoint", out, red, 64);

  // BC1 punch-through: c0 <= c1 and index 3 means transparent black.
  uint8_t punch[8] = {0xE0,0x07, 0x00,0xF8, 0xFF,0xFF,0xFF,0xFF};
  std::memset(out, 0xCC, sizeof(out));
  DecodeBCRow(Convert::kBC1, punch, out, 1);
  uint8_t transparent[64] = {};
  ok &= expect("BC1 punch-through alpha", out, transparent, 64);

  // BC2: explicit 4-bit alpha 0xA expands to 170; RGB is red.
  uint8_t bc2[16] = {0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,
                     0x00,0xF8,0xE0,0x07,0,0,0,0};
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC2, bc2, out, 1);
  uint8_t bc2Expected[64];
  for (int i = 0; i < 16; ++i) {
    bc2Expected[i*4+0]=255; bc2Expected[i*4+1]=0;
    bc2Expected[i*4+2]=0; bc2Expected[i*4+3]=170;
  }
  ok &= expect("BC2 explicit alpha", out, bc2Expected, 64);

  // BC3: interpolated alpha block selects endpoint 200; RGB is red.
  uint8_t bc3[16] = {200,100,0,0,0,0,0,0,
                     0x00,0xF8,0xE0,0x07,0,0,0,0};
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC3, bc3, out, 1);
  uint8_t bc3Expected[64];
  for (int i = 0; i < 16; ++i) {
    bc3Expected[i*4+0]=255; bc3Expected[i*4+1]=0;
    bc3Expected[i*4+2]=0; bc3Expected[i*4+3]=200;
  }
  ok &= expect("BC3 interpolated alpha endpoint", out, bc3Expected, 64);

  // BC4: both interpolation modes, including the special 0 and 255 entries.
  uint8_t bc4[8] = {200,100,0,0,0,0,0,0};
  set3BitIndices(bc4, 0);
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC4, bc4, out, 1);
  uint8_t bc4Expected[16]; std::memset(bc4Expected, 200, sizeof(bc4Expected));
  ok &= expect("BC4 eight-step endpoint", out, bc4Expected, 16);

  uint8_t bc4Special[8] = {10,20,0,0,0,0,0,0};
  set3BitIndices(bc4Special, 6);
  std::memset(out, 0xCC, sizeof(out));
  DecodeBCRow(Convert::kBC4, bc4Special, out, 1);
  uint8_t zeros[16] = {};
  ok &= expect("BC4 six-step zero entry", out, zeros, 16);
  set3BitIndices(bc4Special, 7);
  DecodeBCRow(Convert::kBC4, bc4Special, out, 1);
  uint8_t full[16]; std::memset(full, 255, sizeof(full));
  ok &= expect("BC4 six-step 255 entry", out, full, 16);

  // BC5: two BC4 channels are interleaved into RG8.
  uint8_t bc5[16] = {200,100,0,0,0,0,0,0, 50,10,0,0,0,0,0,0};
  set3BitIndices(bc5, 0); set3BitIndices(bc5 + 8, 0);
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC5, bc5, out, 1);
  uint8_t bc5Expected[32];
  for (int i = 0; i < 16; ++i) { bc5Expected[i*2]=200; bc5Expected[i*2+1]=50; }
  ok &= expect("BC5 two-channel interleave", out, bc5Expected, 32);

  report(ok ? "All production BC1-BC5 decoder vectors passed." : "One or more BC decoder vectors failed.");
  return ok ? 0 : 1;
}

#ifdef __ANDROID__
extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_compilerselftest_MainActivity_runBcDecoderTests(JNIEnv* env, jclass) {
  int result = runTests();
  if (result != 0 && test_report_used < sizeof(test_report) - 1) report("BC decoder test suite FAILED.");
  return env->NewStringUTF(test_report);
}
#else
int main() { return runTests(); }
#endif
"""

cpp_text = harness.replace("DECODER_BLOCK", decoder)
if len(sys.argv) > 2:
    output = Path(sys.argv[2])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(cpp_text, encoding="utf-8")
    print(f"Exported production decoder test source: {output} ({output.stat().st_size} bytes)")

with tempfile.TemporaryDirectory(prefix="bc-decoder-test-") as tmp:
    tmp_path = Path(tmp)
    cpp = tmp_path / "bc_decoder_test.cpp"
    binary = tmp_path / "bc_decoder_test"
    cpp.write_text(cpp_text, encoding="utf-8")
    subprocess.run(["c++", "-std=c++17", "-O2", "-Wall", "-Wextra",
                    "-Werror", str(cpp), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
