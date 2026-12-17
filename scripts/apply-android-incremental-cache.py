#!/usr/bin/env python3
"""Preserve validated generated C++ between interrupted Android builds."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-incremental-cache.py UPSTREAM_ROOT")

root = Path(sys.argv[1])
install = root / "loader/src/install.cpp"
setup = root / "tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
for path in (install, setup):
    if not path.is_file():
        raise SystemExit(f"required source is missing: {path}")

def once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match, found {count}")
    return source.replace(old, new, 1)

s = install.read_text(encoding="utf-8")
s = once(
    s,
    "  bool Codegen() {\n",
    """  // A previous interrupted attempt may have completed codegen. Reuse it only when every
  // expected generated file still matches the release's SHA-256 manifest.
  bool GeneratedCacheValid() {
    fs::path gen = BuildDir() / L"generated" / L"default";
    std::error_code ec;
    if (!fs::is_directory(gen, ec) || ec) return false;
    for (const auto& [name, expected] : expected_.gen) {
      std::string sha;
      uint64_t size = 0;
      if (!HashFile(gen / Widen(name), &sha, &size) || sha != expected.sha256 ||
          size != expected.size) return false;
    }
    return !expected_.gen.empty();
  }

  bool Codegen() {
""",
    "generated cache validator",
)
s = once(
    s,
    """    std::error_code ec;
    fs::remove_all(build / L"generated", ec);
    fs::create_directories(gen, ec);
    fs::create_directories(build / L"assets", ec);
""",
    """    std::error_code ec;
    const bool reuse_generated = GeneratedCacheValid();
    if (reuse_generated) {
      Log(L"Incremental cache: reusing validated generated C++ files.");
      ui_.Stage(L"Reusing validated generated C++ files...");
    } else {
      Log(L"Incremental cache: generated C++ cache miss; running codegen.");
      fs::remove_all(build / L"generated", ec);
      fs::create_directories(gen, ec);
    }
    fs::create_directories(build / L"assets", ec);
""",
    "codegen cache selection",
)
s = once(
    s,
    """    ui_.Stage(L"Recompiling the game executable to C++ (several minutes)...");
    Log(L"Running codegen");
    fs::path log = data_ / L"logs" / L"codegen.log";
""",
    """    if (reuse_generated) {
      ui_.Progress(kCodegenEnd);
      return true;
    }

    ui_.Stage(L"Recompiling the game executable to C++ (several minutes)...");
    Log(L"Running codegen");
    fs::path log = data_ / L"logs" / L"codegen.log";
""",
    "skip codegen on validated cache hit",
)
s = once(
    s,
    """    fs::remove_all(BuildDir(), ec);
    fs::create_directories(BuildDir(), ec);
    if (!Codegen() || !CheckGenerated() || !Compile()) return Fail();
""",
    """    // Keep the private build workspace across failures/cancellation. Codegen() validates
    // any retained generated files before reusing them; invalid/partial output is discarded.
    fs::create_directories(BuildDir(), ec);
    if (!Codegen() || !CheckGenerated() || !Compile()) return Fail();
""",
    "retain build workspace on retry",
)
install.write_text(s, encoding="utf-8")

j = setup.read_text(encoding="utf-8")
j = once(
    j,
    """        deleteTree(build);
        if (e != null) return e;
""",
    """        // Retain the app-private build workspace after failure/cancellation so a retry can
        // validate and reuse completed codegen output. Successful builds still clean it up.
        if (e == null) deleteTree(build);
        if (e != null) return e;
""",
    "preserve build workspace after failure",
)
setup.write_text(j, encoding="utf-8")
print("PASS: validated generated-code cache and retry workspace retention applied.")
