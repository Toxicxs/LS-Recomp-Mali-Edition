#!/usr/bin/env python3
"""Generate an Android JNI test from the exact pinned upstream BC decoder functions."""
from pathlib import Path
import sys

if len(sys.argv) != 3:
    raise SystemExit("usage: generate-bc-android-test.py UPSTREAM_TEXTURES_CPP OUTPUT_CPP")

source = Path(sys.argv[1]).read_text(encoding="utf-8")
start = source.find("uint8_t Expand(")
end = source.find("// Converts one row of guest texels", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate production BC decoder functions in textures.cpp")
decoder = source[start:end]

harness = r"""
#include <jni.h>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <sstream>
#include <string>

enum class Convert { kNone, k565, k1555, k4444, k2_10_10_10, kBC1, kBC2, kBC3, kBC4, kBC5 };

DECODER_BLOCK

namespace {
bool expect(const char* name, const uint8_t* actual, const uint8_t* expected,
            size_t count, std::ostringstream& report) {
  for (size_t i = 0; i < count; ++i) {
    if (actual[i] != expected[i]) {
      report << "FAIL " << name << " byte " << i << ": expected "
             << unsigned(expected[i]) << ", got " << unsigned(actual[i]) << "\n";
      return false;
    }
  }
  report << "PASS " << name << "\n";
  return true;
}

void set3BitIndices(uint8_t* block, uint8_t value) {
  uint64_t packed = 0;
  for (int i = 0; i < 16; ++i) packed |= uint64_t(value) << (3 * i);
  for (int i = 0; i < 6; ++i) block[2 + i] = uint8_t(packed >> (8 * i));
}

std::string runVectors() {
  std::ostringstream report;
  bool ok = true;
  uint8_t out[64] = {};

  uint8_t bc1[8] = {0x00,0xF8, 0xE0,0x07, 0,0,0,0};
  DecodeBCRow(Convert::kBC1, bc1, out, 1);
  uint8_t red[64];
  for (int i = 0; i < 16; ++i) {
    red[i*4]=255; red[i*4+1]=0; red[i*4+2]=0; red[i*4+3]=255;
  }
  ok &= expect("BC1 opaque endpoint", out, red, 64, report);

  uint8_t punch[8] = {0xE0,0x07, 0x00,0xF8, 0xFF,0xFF,0xFF,0xFF};
  std::memset(out, 0xCC, sizeof(out));
  DecodeBCRow(Convert::kBC1, punch, out, 1);
  uint8_t transparent[64] = {};
  ok &= expect("BC1 punch-through alpha", out, transparent, 64, report);

  uint8_t bc2[16] = {0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,
                     0x00,0xF8,0xE0,0x07,0,0,0,0};
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC2, bc2, out, 1);
  uint8_t bc2Expected[64];
  for (int i = 0; i < 16; ++i) {
    bc2Expected[i*4]=255; bc2Expected[i*4+1]=0;
    bc2Expected[i*4+2]=0; bc2Expected[i*4+3]=170;
  }
  ok &= expect("BC2 explicit alpha", out, bc2Expected, 64, report);

  uint8_t bc3[16] = {200,100,0,0,0,0,0,0,
                     0x00,0xF8,0xE0,0x07,0,0,0,0};
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC3, bc3, out, 1);
  uint8_t bc3Expected[64];
  for (int i = 0; i < 16; ++i) {
    bc3Expected[i*4]=255; bc3Expected[i*4+1]=0;
    bc3Expected[i*4+2]=0; bc3Expected[i*4+3]=200;
  }
  ok &= expect("BC3 interpolated alpha endpoint", out, bc3Expected, 64, report);

  uint8_t bc4[8] = {200,100,0,0,0,0,0,0};
  set3BitIndices(bc4, 0);
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC4, bc4, out, 1);
  uint8_t bc4Expected[16]; std::memset(bc4Expected, 200, sizeof(bc4Expected));
  ok &= expect("BC4 eight-step endpoint", out, bc4Expected, 16, report);

  uint8_t bc4Special[8] = {10,20,0,0,0,0,0,0};
  set3BitIndices(bc4Special, 6);
  std::memset(out, 0xCC, sizeof(out));
  DecodeBCRow(Convert::kBC4, bc4Special, out, 1);
  uint8_t zeros[16] = {};
  ok &= expect("BC4 six-step zero entry", out, zeros, 16, report);
  set3BitIndices(bc4Special, 7);
  DecodeBCRow(Convert::kBC4, bc4Special, out, 1);
  uint8_t full[16]; std::memset(full, 255, sizeof(full));
  ok &= expect("BC4 six-step 255 entry", out, full, 16, report);

  uint8_t bc5[16] = {200,100,0,0,0,0,0,0, 50,10,0,0,0,0,0,0};
  set3BitIndices(bc5, 0); set3BitIndices(bc5 + 8, 0);
  std::memset(out, 0, sizeof(out));
  DecodeBCRow(Convert::kBC5, bc5, out, 1);
  uint8_t bc5Expected[32];
  for (int i = 0; i < 16; ++i) {
    bc5Expected[i*2]=200; bc5Expected[i*2+1]=50;
  }
  ok &= expect("BC5 two-channel interleave", out, bc5Expected, 32, report);

  report << (ok ? "ALL 8 BC1-BC5 VECTORS PASSED" : "BC DECODER TEST FAILED");
  return report.str();
}
}  // namespace

extern "C" JNIEXPORT jstring JNICALL
Java_org_nativefive_vulkandiagnostic_BcDecoderProbe_runNative(JNIEnv* env, jclass) {
  const std::string result = runVectors();
  return env->NewStringUTF(result.c_str());
}
"""

harness += r"""
extern "C" void DecodeBCBlockToRGBA(uint32_t format, const uint8_t* src, uint8_t* rgba) {
  Convert c;
  switch (format) {
    case 1: c = Convert::kBC1; break;
    case 2: c = Convert::kBC2; break;
    case 3: c = Convert::kBC3; break;
    case 4: c = Convert::kBC4; break;
    case 5: c = Convert::kBC5; break;
    default: std::memset(rgba, 0, 64); return;
  }
  uint8_t decoded[64] = {};
  DecodeBCRow(c, src, decoded, 1);
  for (int i = 0; i < 16; ++i) {
    if (format == 4) {
      rgba[i * 4 + 0] = decoded[i];
      rgba[i * 4 + 1] = decoded[i];
      rgba[i * 4 + 2] = decoded[i];
      rgba[i * 4 + 3] = 255;
    } else if (format == 5) {
      rgba[i * 4 + 0] = decoded[i * 2 + 0];
      rgba[i * 4 + 1] = decoded[i * 2 + 1];
      rgba[i * 4 + 2] = 0;
      rgba[i * 4 + 3] = 255;
    } else {
      std::memcpy(rgba + i * 4, decoded + i * 4, 4);
    }
  }
}
"""

Path(sys.argv[2]).write_text(harness.replace("DECODER_BLOCK", decoder), encoding="utf-8")
print("Generated Android JNI test using the exact upstream decoder functions.")
