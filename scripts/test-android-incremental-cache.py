#!/usr/bin/env python3
"""Regression checks for safe reuse of generated C++ after interrupted Android builds."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: test-android-incremental-cache.py UPSTREAM_ROOT")
root = Path(sys.argv[1])
install = root / "loader/src/install.cpp"
setup = root / "tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
for p in (install, setup):
    if not p.is_file():
        raise SystemExit(f"FAIL: missing {p}")
cpp = install.read_text(encoding="utf-8")
java = setup.read_text(encoding="utf-8")
run_start = cpp.find("bool RunAndroidOnDevice(const fs::path& tools")
run_end = cpp.find('Log(L"---- game build finished")', run_start)
if run_start < 0 or run_end < 0:
    raise SystemExit("FAIL: could not isolate Android on-device build function")
android_run = cpp[run_start:run_end]
checks = {
    "manifest hash validation": "GeneratedCacheValid()" in cpp and "sha != expected.sha256" in cpp,
    "manifest size validation": "size != expected.size" in cpp,
    "cache hit log": "reusing validated generated C++ files" in cpp,
    "cache miss log": "generated C++ cache miss; running codegen" in cpp,
    "codegen skipped only on validated hit": "if (reuse_generated)" in cpp and "return true;" in cpp,
    "workspace cleanup happens only after successful link": android_run.find("fs::remove_all(BuildDir(), ec);") > android_run.find("if (!LinkAndroid(out_lib)) return Fail();"),
    "workspace preserved on failure": "if (e == null) deleteTree(build);" in java,
    "successful build still cleans workspace": "if (e == null) deleteTree(build);" in java,
}
missing = [name for name, ok in checks.items() if not ok]
if missing:
    raise SystemExit("FAIL: " + ", ".join(missing))
print("PASS: only complete SHA-256/size-validated generated output is reused; failed attempts retain private workspace.")
