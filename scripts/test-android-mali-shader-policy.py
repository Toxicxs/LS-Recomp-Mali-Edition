#!/usr/bin/env python3
"""Verify that v0.5.0-android keeps Adreno-only shader workarounds off the Mali build."""
from pathlib import Path
import re
import sys

if len(sys.argv) != 6:
    raise SystemExit("usage: test-android-mali-shader-policy.py CMAKE INSTALL SHADER_COMPILER TEXTURES MAKE_KIT")

cmake, install, shader, textures, make_kit = [Path(p).read_text(encoding="utf-8") for p in sys.argv[1:]]


def require(source: str, pattern: str, label: str) -> None:
    if not re.search(pattern, source, re.S):
        raise SystemExit(f"FAIL: {label}")
    print(f"PASS: {label}")


require(cmake, r"target_compile_definitions\(gtav PRIVATE GTAV_ANDROID_MALI=1\)",
        "Mali macro is set on the runtime target")
require(cmake, r"target_compile_definitions\(gtav_setup PRIVATE GTAV_ANDROID_MALI=1\)",
        "Mali macro is set on the on-device setup/compiler target")
require(install, r"#if !defined\(GTAV_ANDROID_MALI\)\s*if \(android\).*?The Adreno compiler asserts on 64-bit shifts.*?common\.replace\(at, from\.size\(\),",
        "offline setup does not rewrite 64-bit shifts for Mali")
require(install, r"#if !defined\(GTAV_ANDROID_MALI\)\s*if \(android\).*?No shaderInt64 on Adreno.*?gtav::adreno::LowerInt64",
        "offline setup does not lower native 64-bit SPIR-V for Mali")
require(shader, r"#if defined\(__ANDROID__\) && !defined\(GTAV_ANDROID_MALI\).*?No shaderInt64 on Adreno.*?gtav::adreno::LowerInt64",
        "runtime shader compiler retains shaderInt64 on Mali")
require(install, r"if \(android \|\| !kNoUboIos\.count\(name\)\).*?gtav::adreno::UboConstants",
        "Android uniform-buffer shader rewrite remains enabled")
require(shader, r"#ifdef __ANDROID__.*?gtav::adreno::UboConstants",
        "runtime missing-shader compilation retains uniform-buffer rewrite")
require(textures, r"#if defined\(__ANDROID__\) && !defined\(GTAV_ANDROID_MALI\).*?R16G16B16A16_UNORM.*?R16G16B16A16_SNORM",
        "Mali preserves sampled R16G16B16A16_UNORM textures")
if 'assert s.count("(1ull << semanticIndex)") == 1' not in make_kit:
    raise SystemExit("FAIL: build kit no longer checks for the native 64-bit shader shift")
if 's = s.replace("(1ull << semanticIndex)", "(1u << semanticIndex)")' in make_kit:
    raise SystemExit("FAIL: Adreno-only 64-bit shift rewrite remains in make_kit.sh")
print("PASS: on-device build kit retains the native 64-bit shader shift")
print("Android Mali shader compatibility policy checks passed.")
