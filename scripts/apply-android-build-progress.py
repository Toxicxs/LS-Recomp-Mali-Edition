#!/usr/bin/env python3
"""Add truthful per-file progress, elapsed/ETA and stall diagnostics to the Android game build."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-build-progress.py UPSTREAM_ROOT")

root = Path(sys.argv[1])
setup = root / "tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
jni = root / "gtav/src/android_setup_jni.cpp"
install_h = root / "loader/src/install.h"
install_cpp = root / "loader/src/install.cpp"

for path in (setup, jni, install_h, install_cpp):
    if not path.is_file():
        raise SystemExit(f"required source is missing: {path}")

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one insertion point, found {count}")
    return source.replace(old, new, 1)

# Public callback with a default implementation keeps desktop/iOS InstallUi implementations source-compatible.
s = install_h.read_text(encoding="utf-8")
s = replace_once(
    s,
    '#include <filesystem>\n#include <string>\n',
    '#include <cstddef>\n#include <cstdint>\n#include <filesystem>\n#include <string>\n',
    "InstallUi includes",
)
s = replace_once(
    s,
    '  virtual void Progress(double fraction) = 0;         // 0..1 for the whole install\n',
    '  virtual void Progress(double fraction) = 0;         // 0..1 for the whole install\n'
    '  // C++ compile telemetry; elapsed_seconds is monotonic time since this compile stage began.\n'
    '  virtual void CompileProgress(std::size_t completed, std::size_t total, const std::wstring& current_file,\n'
    '                                std::uint64_t elapsed_seconds) {}\n',
    "InstallUi compile progress callback",
)
install_h.write_text(s, encoding="utf-8")

# Native Android bridge forwards compile telemetry to SetupActivity.
s = jni.read_text(encoding="utf-8")
s = replace_once(
    s,
    '    progress_ = env->GetMethodID(c, "onProgress", "(D)V");\n',
    '    progress_ = env->GetMethodID(c, "onProgress", "(D)V");\n'
    '    compile_ = env->GetMethodID(c, "onCompileProgress", "(IILjava/lang/String;J)V");\n',
    "JNI callback lookup",
)
s = replace_once(
    s,
    '  bool Cancelled() override { return env_->CallBooleanMethod(obj_, cancelled_); }\n',
    '  void CompileProgress(std::size_t completed, std::size_t total, const std::wstring& current_file,\n'
    '                       std::uint64_t elapsed_seconds) override {\n'
    '    jstring file = env_->NewStringUTF(N(current_file).c_str());\n'
    '    env_->CallVoidMethod(obj_, compile_, jint(completed), jint(total), file, jlong(elapsed_seconds));\n'
    '    env_->DeleteLocalRef(file);\n'
    '  }\n'
    '  bool Cancelled() override { return env_->CallBooleanMethod(obj_, cancelled_); }\n',
    "JNI compile progress forwarding",
)
s = replace_once(
    s,
    '  jmethodID stage_, log_, progress_, cancelled_, ask_;\n',
    '  jmethodID stage_, log_, progress_, compile_, cancelled_, ask_;\n',
    "JNI callback members",
)
jni.write_text(s, encoding="utf-8")

# Instrument the real Clang worker loop. The callback reports completed translation units,
# current source and a heartbeat every five seconds; it never invents progress within a file.
s = install_cpp.read_text(encoding="utf-8")
s = replace_once(
    s,
    '    auto t0 = std::chrono::steady_clock::now();\n    while (finished < sources.size()) {\n',
    '    auto t0 = std::chrono::steady_clock::now();\n'
    '    auto last_report = t0;\n'
    '    std::wstring current_file;\n'
    '    ui_.CompileProgress(0, sources.size(), current_file, 0);\n'
    '    while (finished < sources.size()) {\n',
    "compile telemetry initialization",
)
s = replace_once(
    s,
    '        const fs::path& src = sources[next++];\n'
    '        fs::path o = obj / (src.filename().wstring() + kObjExt);\n',
    '        const fs::path& src = sources[next++];\n'
    '        current_file = src.filename().wstring();\n'
    '        Log(L"Compiling source: " + current_file);\n'
    '        fs::path o = obj / (src.filename().wstring() + kObjExt);\n',
    "compile current source tracking",
)
s = replace_once(
    s,
    '        running.push_back(std::move(r));\n'
    '      }\n'
    '      for (size_t i = 0; i < running.size();) {\n',
    '        running.push_back(std::move(r));\n'
    '        const auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(\n'
    '            std::chrono::steady_clock::now() - t0).count();\n'
    '        ui_.CompileProgress(finished, sources.size(), current_file, uint64_t(elapsed));\n'
    '        last_report = std::chrono::steady_clock::now();\n'
    '      }\n'
    '      for (size_t i = 0; i < running.size();) {\n',
    "compile source start callback",
)
s = replace_once(
    s,
    '        fs::remove(running[i].log, ec);\n'
    '        running.erase(running.begin() + i);\n'
    '        ++finished;\n',
    '        const std::wstring completed_file = running[i].src.filename().wstring();\n'
    '        fs::remove(running[i].log, ec);\n'
    '        running.erase(running.begin() + i);\n'
    '        ++finished;\n'
    '        Log(L"Completed source (" + Num(finished) + L"/" + Num(sources.size()) + L"): " + completed_file);\n'
    '        current_file = running.empty() ? L"" : running.front().src.filename().wstring();\n'
    '        const auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(\n'
    '            std::chrono::steady_clock::now() - t0).count();\n'
    '        ui_.CompileProgress(finished, sources.size(), current_file, uint64_t(elapsed));\n'
    '        last_report = std::chrono::steady_clock::now();\n',
    "compile source completion callback",
)
s = replace_once(
    s,
    '      double f = double(finished) / double(sources.size());\n'
    '      ui_.Progress(kCheckEnd + f * (kCompileEnd - kCheckEnd));\n',
    '      const auto now = std::chrono::steady_clock::now();\n'
    '      if (now - last_report >= std::chrono::seconds(5)) {\n'
    '        const auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(now - t0).count();\n'
    '        current_file = running.empty() ? L"" : running.front().src.filename().wstring();\n'
    '        ui_.CompileProgress(finished, sources.size(), current_file, uint64_t(elapsed));\n'
    '        last_report = now;\n'
    '      }\n'
    '      double f = double(finished) / double(sources.size());\n'
    '      ui_.Progress(kCheckEnd + f * (kCompileEnd - kCheckEnd));\n',
    "compile heartbeat",
)
install_cpp.write_text(s, encoding="utf-8")

# A separate compile meter avoids presenting the overall installer fraction as a file percentage.
s = setup.read_text(encoding="utf-8")
s = replace_once(
    s,
    '    private TextView status, log;\n'
    '    private ProgressBar progress;\n',
    '    private TextView status, log, compilePercent, compileDetails;\n'
    '    private ProgressBar progress, compileProgress;\n'
    '    private int lastCompileFinished = -1;\n'
    '    private long lastCompileAdvanceSeconds;\n',
    "SetupActivity progress fields",
)
s = replace_once(
    s,
    '        progress.setMax(1000);\n        progress.setProgressTintList(ColorStateList.valueOf(Color.rgb(105, 255, 80)));\n        progress.setProgressBackgroundTintList(ColorStateList.valueOf(Color.rgb(37, 48, 43)));\n        LinearLayout.LayoutParams progressParams = new LinearLayout.LayoutParams(-1, dp(8));\n        progressParams.topMargin = dp(8);\n        box.addView(progress, progressParams);\n        status = text("AGUARDANDO ARQUIVOS", 14);\n',
    '        progress.setMax(1000);\n        box.addView(progress);\n'
    '        compileProgress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);\n'
    '        compileProgress.setMax(1000);\n        compileProgress.setProgressTintList(ColorStateList.valueOf(Color.rgb(105, 255, 80)));\n        compileProgress.setProgressBackgroundTintList(ColorStateList.valueOf(Color.rgb(37, 48, 43)));\n'
    '        compileProgress.setVisibility(View.GONE);\n'
    '        box.addView(compileProgress);\n'
    '        compilePercent = text("Aguardando compilação C++", 15);\n'
    '        compilePercent.setVisibility(View.GONE);\n'
    '        box.addView(compilePercent);\n'
    '        compileDetails = text("", 12);\n'
    '        compileDetails.setVisibility(View.GONE);\n'
    '        box.addView(compileDetails);\n'
    '        status = text("", 15);\n',
    "SetupActivity compile progress UI",
)
s = replace_once(
    s,
    '        box.addView(log);\n',
    '        Button logToggle = new Button(this);\n'
    '        logToggle.setText(log.getVisibility() == View.VISIBLE ? "OCULTAR LOG TÉCNICO" : "MOSTRAR LOG TÉCNICO");\n'
    '        logToggle.setOnClickListener(v -> {\n'
    '            boolean show = log.getVisibility() != View.VISIBLE;\n'
    '            log.setVisibility(show ? View.VISIBLE : View.GONE);\n'
    '            logToggle.setText(show ? "OCULTAR LOG TÉCNICO" : "MOSTRAR LOG TÉCNICO");\n'
    '            prefs.edit().putBoolean("show_technical_log", show).apply();\n'
    '        });\n'
    '        box.addView(log);\n'
    '        box.addView(logToggle);\n',
    "technical log visibility control",
)
# Keep a useful in-screen tail while the complete build.log remains in app-private data/logs.
s = replace_once(
    s,
    '            int from = Math.max(0, lines.length - 12);\n',
    '            int from = Math.max(0, lines.length - 40);\n',
    "technical log tail length",
)
# Add the JNI callback next to the existing stage/progress callbacks.
s = replace_once(
    s,
    '    boolean isCancelled() {\n',
    '    void onCompileProgress(int completed, int total, String currentFile, long elapsedSeconds) {\n'
    '        runOnUiThread(() -> {\n'
    '            if (compileProgress == null || compilePercent == null || compileDetails == null) return;\n'
    '            compileProgress.setVisibility(View.VISIBLE);\n'
    '            compilePercent.setVisibility(View.VISIBLE);\n'
    '            compileDetails.setVisibility(View.VISIBLE);\n'
    '            int safeTotal = Math.max(1, total);\n'
    '            int safeCompleted = Math.max(0, Math.min(completed, safeTotal));\n'
    '            int percent = (int) ((safeCompleted * 100L) / safeTotal);\n'
    '            compileProgress.setProgress((int) ((safeCompleted * 1000L) / safeTotal));\n'
    '            compilePercent.setText(percent + "%  •  " + safeCompleted + "/" + total + " arquivos C++");\n'
    '            if (lastCompileFinished < 0 || safeCompleted > lastCompileFinished) {\n'
    '                lastCompileFinished = safeCompleted;\n'
    '                lastCompileAdvanceSeconds = elapsedSeconds;\n'
    '            }\n'
    '            long waiting = Math.max(0, elapsedSeconds - lastCompileAdvanceSeconds);\n'
    '            String eta = safeCompleted >= 2\n'
    '                ? formatDuration((elapsedSeconds / safeCompleted) * (safeTotal - safeCompleted))\n'
    '                : "calculando após os primeiros arquivos";\n'
    '            String active = safeCompleted >= safeTotal ? "Compilação C++ concluída."\n'
    '                : (currentFile == null || currentFile.isEmpty())\n'
    '                    ? "Aguardando o próximo arquivo..." : "Arquivo atual: " + currentFile;\n'
    '            String detail = "Tempo decorrido: " + formatDuration(elapsedSeconds)\n'
    '                + "\\nTempo restante estimado: " + eta + "\\n" + active;\n'
    '            if (active.startsWith("Arquivo atual: ") && waiting >= 300) {\n'
    '                detail += "\\nATENÇÃO: este arquivo está em processamento há " + formatDuration(waiting)\n'
    '                    + ". Pode ser um arquivo grande; isso não confirma travamento.";\n'
    '            } else if (safeCompleted < safeTotal) {\n'
    '                detail += "\\nÚltima conclusão de arquivo: há " + formatDuration(waiting);\n'
    '            }\n'
    '            compileDetails.setText(detail);\n'
    '        });\n'
    '    }\n\n'
    '    private String formatDuration(long seconds) {\n'
    '        long h = seconds / 3600, m = (seconds % 3600) / 60, sec = seconds % 60;\n'
    '        return h > 0 ? String.format(java.util.Locale.ROOT, "%02d:%02d:%02d", h, m, sec)\n'
    '                     : String.format(java.util.Locale.ROOT, "%02d:%02d", m, sec);\n'
    '    }\n\n'
    '    boolean isCancelled() {\n',
    "SetupActivity compile telemetry renderer",
)
# Reset the compile panel when a new installation starts; keep selected disc URIs untouched.
s = replace_once(
    s,
    '        log.setText("");\n        refresh();\n',
    '        log.setText("");\n'
    '        lastCompileFinished = -1;\n'
    '        lastCompileAdvanceSeconds = 0;\n'
    '        compileProgress.setProgress(0);\n'
    '        compileProgress.setVisibility(View.GONE);\n'
    '        compilePercent.setText("Aguardando compilação C++");\n'
    '        compilePercent.setVisibility(View.GONE);\n'
    '        compileDetails.setText("");\n'
    '        compileDetails.setVisibility(View.GONE);\n'
    '        refresh();\n',
    "reset compile telemetry for new run",
)
setup.write_text(s, encoding="utf-8")

print("PASS: Android on-device compiler progress, ETA, per-file activity, stall warning and visible logs applied.")
