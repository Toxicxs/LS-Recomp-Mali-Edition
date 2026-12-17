#!/usr/bin/env python3
"""Regression checks for truthful Android on-device compiler progress instrumentation."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: test-android-build-progress.py UPSTREAM_ROOT")

root = Path(sys.argv[1])
files = {
    "ui": root / "tools/android/app/java/com/gtavrecomp/app/SetupActivity.java",
    "jni": root / "gtav/src/android_setup_jni.cpp",
    "api": root / "loader/src/install.h",
    "compiler": root / "loader/src/install.cpp",
}
for label, path in files.items():
    if not path.is_file():
        raise SystemExit(f"FAIL: missing {label} source: {path}")

text = {name: path.read_text(encoding="utf-8") for name, path in files.items()}
checks = {
    "api callback": ("CompileProgress(std::size_t completed, std::size_t total", "api"),
    "JNI callback registration": ('GetMethodID(c, "onCompileProgress"', "jni"),
    "JNI callback forwarding": ("env_->CallVoidMethod(obj_, compile_", "jni"),
    "real completed/total reporting": ("ui_.CompileProgress(finished, sources.size()", "compiler"),
    "active source reporting": ('Log(L"Compiling source: " + current_file)', "compiler"),
    "per-file completion log": ('Log(L"Completed source (" + Num(finished)', "compiler"),
    "periodic compiler heartbeat": ("std::chrono::seconds(5)", "compiler"),
    "numeric percentage": ('safeCompleted * 100L) / safeTotal', "ui"),
    "file counter": ('safeCompleted + "/" + total + " arquivos C++"', "ui"),
    "elapsed time": ('"Tempo decorrido: " + formatDuration(elapsedSeconds)', "ui"),
    "estimated remaining time": ("Tempo restante estimado: ", "ui"),
    "active file": ('"Arquivo atual: " + currentFile', "ui"),
    "completed state": ("Compilação C++ concluída.", "ui"),
    "long-file warning is qualified": ("isso não confirma travamento.", "ui"),
    "technical log toggle": ("MOSTRAR LOG TÉCNICO", "ui"),
    "larger visible log tail": ("lines.length - 40", "ui"),
}
missing = [label for label, (needle, source) in checks.items() if needle not in text[source]]
if missing:
    raise SystemExit("FAIL: missing compiler diagnostics: " + ", ".join(missing))

# Ensure the displayed percentage is tied to actual finished translation units,
# not an artificial timer or an auto-advancing progress animation.
if "safeCompleted * 100L" not in text["ui"] or "finished, sources.size()" not in text["compiler"]:
    raise SystemExit("FAIL: progress is not grounded in completed compiler files")
if "ObjectAnimator" in text["ui"] or "ValueAnimator" in text["ui"]:
    raise SystemExit("FAIL: artificial progress animation is not allowed")

print("PASS: real C++ file counts, percentage, elapsed/ETA, active-file heartbeat, long-file warning and technical logs.")
