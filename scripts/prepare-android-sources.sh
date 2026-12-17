#!/usr/bin/env bash
# Prepare the exact, complete public source bundle used for upstream Android v0.5.0-android.
# The archive includes the matching ReXGlue, Plume, XenosRecomp and recursive submodule sources.
# This downloads source only; it never accesses, extracts, or packages game files.
set -euo pipefail
command -v spirv-dis >/dev/null || { echo 'Missing host dependency: spirv-dis (install spirv-tools)' >&2; exit 1; }
spirv-dis --version

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
WORKSPACE=${NATIVE_FIVE_WORKSPACE:-"$ROOT/../native-five-build"}
SOURCE_URL=https://github.com/andrewnakas/gtav-recomp/releases/download/v0.5.0/gtav-recomp-src-v0.5.0-android.tar.xz
SOURCE_SHA256=f0b17693a2d4e19db1f0dad0f5e18281e8c4ad0fd9aa95cfe44aaedf9ce1cc9e
ARCHIVE="$WORKSPACE/gtav-recomp-src-v0.5.0-android.tar.xz"
PARTIAL="$ARCHIVE.part"

if [[ -e "$WORKSPACE" ]]; then
  printf 'Workspace already exists; refusing to overwrite it: %s\n' "$WORKSPACE" >&2
  printf 'Choose a new path with NATIVE_FIVE_WORKSPACE=/path/to/new-folder\n' >&2
  exit 1
fi

mkdir -p "$WORKSPACE"
printf '\n==> Downloading upstream v0.5.0-android complete Android source bundle (127 MiB)\n'
# GitHub release downloads can reset long-lived runner connections. Retry all transient
# curl failures, keep the partial file between retries, then atomically publish the archive.
download_ok=0
for attempt in 1 2 3 4 5; do
  echo "Download attempt $attempt/5"
  if curl --fail --location --show-error --connect-timeout 30 --max-time 1800 \
      --retry 3 --retry-all-errors --retry-delay 2 --retry-max-time 300 \
      --continue-at - --output "$PARTIAL" "$SOURCE_URL"; then
    download_ok=1
    break
  fi
  echo "Download interrupted; will retry without discarding received bytes." >&2
  sleep $((attempt * 3))
done
if [[ "$download_ok" != 1 ]]; then
  echo "Unable to download upstream source archive after 5 attempts." >&2
  exit 1
fi
mv "$PARTIAL" "$ARCHIVE"
printf '%s  %s\n' "$SOURCE_SHA256" "$ARCHIVE" | sha256sum --check

tar -xJf "$ARCHIVE" -C "$WORKSPACE"
SOURCE_ROOT="$WORKSPACE/gtav-recomp-src"
UPSTREAM="$SOURCE_ROOT/gtav-recomp"
SDK="$SOURCE_ROOT/rexglue-sdk"
PLUME="$SOURCE_ROOT/plume"
XENOS="$SOURCE_ROOT/XenosRecomp"

for path in "$UPSTREAM" "$SDK" "$PLUME" "$XENOS"; do
  [[ -d "$path" ]] || { printf 'Required source tree missing from archive: %s\n' "$path" >&2; exit 1; }
done

# Reconstruct the working-tree layout expected by upstream build scripts.
mkdir -p "$UPSTREAM/thirdparty"
rm -rf "$UPSTREAM/rexglue-sdk" "$UPSTREAM/thirdparty/plume" "$UPSTREAM/thirdparty/XenosRecomp"
ln -sfn ../rexglue-sdk "$UPSTREAM/rexglue-sdk"
ln -sfn ../../plume "$UPSTREAM/thirdparty/plume"
ln -sfn ../../XenosRecomp "$UPSTREAM/thirdparty/XenosRecomp"

[[ "$(readlink -f "$UPSTREAM/rexglue-sdk")" == "$(readlink -f "$SDK")" ]]
[[ "$(readlink -f "$UPSTREAM/thirdparty/plume")" == "$(readlink -f "$PLUME")" ]]
[[ "$(readlink -f "$UPSTREAM/thirdparty/XenosRecomp")" == "$(readlink -f "$XENOS")" ]]

apply_patch() {
  local target=$1 patch_file=$2
  printf '\n==> Checking %s in %s\n' "$(basename "$patch_file")" "$target"
  (cd "$target" && git apply --ignore-whitespace --check "$patch_file" && git apply --ignore-whitespace "$patch_file")
}

printf '\n==> Applying upstream-maintained dependency patches\n'
apply_patch "$SDK" "$UPSTREAM/rexglue-sdk-gtav-linux.patch"
apply_patch "$PLUME" "$UPSTREAM/plume-gtav.patch"
apply_patch "$XENOS" "$UPSTREAM/xenosrecomp-gtav.patch"

printf '\n==> Applying downstream Android/Mali patches\n'
apply_patch "$UPSTREAM" "$ROOT/patches/0001-android-bc-texture-decode.patch"
apply_patch "$UPSTREAM" "$ROOT/patches/0002-portable-android-build-environment.patch"
apply_patch "$UPSTREAM" "$ROOT/patches/0003-android-mali-shader-compatibility.patch"

# The official source bundle contains the pinned submodule working trees but intentionally
# omits their per-checkout .git metadata. ReXGlue's upstream CMake guard checks for
# .git directories, which is invalid for this verified source archive. Validate that
# each required vendored source directory actually contains files instead.
python3 - "$SDK/thirdparty/CMakeLists.txt" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
old = 'if(NOT EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/${submodule}/.git")'
new = 'if(NOT IS_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/${submodule}")'
if old not in source:
    raise SystemExit("Expected ReXGlue submodule metadata guard was not found")
source = source.replace(old, new, 1)
old_end = '''    message(FATAL_ERROR
            "Git submodule '${submodule}' is not initialized.\\n"
            "Please run: git submodule update --init --recursive\\n"
            "from the repository root directory."
        )
    endif()'''
new_end = '''    message(FATAL_ERROR
            "Vendored dependency source '${submodule}' is missing from the verified source bundle."
        )
    endif()
    file(GLOB _rexglue_dependency_entries
        "${CMAKE_CURRENT_SOURCE_DIR}/${submodule}/*"
        "${CMAKE_CURRENT_SOURCE_DIR}/${submodule}/.[!.]*")
    if(NOT _rexglue_dependency_entries)
        message(FATAL_ERROR
            "Vendored dependency source '${submodule}' is empty in the verified source bundle."
        )
    endif()'''
if old_end not in source:
    raise SystemExit("Expected ReXGlue submodule validation block was not found")
source = source.replace(old_end, new_end, 1)
path.write_text(source, encoding="utf-8")
PY

python3 - "$UPSTREAM/tools/android/make_kit.sh" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
pattern = (r"(?m)^# device-address float2 loads are split into scalars "
           r"\(UboConstants maps scalar loads only\) and no\r?\n"
           r"# 64-bit shift \(the Adreno compiler asserts on it\)\.")
replacement = ("# device-address float2 loads are split into scalars (UboConstants maps scalar loads only); keep the\n"
               "# 64-bit shift (Mali-G57 exposes shaderInt64; Adreno-only lowering is disabled).")
source = re.sub(pattern, replacement, source, count=1)
path.write_text(source, encoding="utf-8")
PY

# Apply the Mali-G57 startup fallback to the exact ReXGlue v0.10.0 bundled
# by v0.5.0-android. The real unsupported feature bit is preserved and
# vertex-memexport draws remain fail-fast until a complete compute fallback exists.
python3 "$ROOT/scripts/apply-android-mali-runtime-fallbacks.py" "$SDK"

# Localize the Android setup experience and launcher label for Brazilian Portuguese.
# Apply persisted Android preferences to the native Vulkan renderer's launch arguments.
python3 "$ROOT/scripts/apply-android-ptbr-ui.py" "$UPSTREAM"
python3 "$ROOT/scripts/apply-android-install-premium.py" "$UPSTREAM"
python3 "$ROOT/scripts/apply-android-premium-ui.py" "$UPSTREAM"
python3 "$ROOT/scripts/apply-android-brand-assets.py" "$UPSTREAM"
python3 "$ROOT/scripts/apply-android-vulkan-settings.py" "$UPSTREAM"
python3 "$ROOT/scripts/apply-android-build-progress.py" "$UPSTREAM"
python3 "$ROOT/scripts/test-android-build-progress.py" "$UPSTREAM"

# Preserve and validate generated C++ across interrupted on-device builds.
python3 "$ROOT/scripts/apply-android-incremental-cache.py" "$UPSTREAM"
python3 "$ROOT/scripts/test-android-incremental-cache.py" "$UPSTREAM"

# Make APK packaging failures observable and stop silently accepting Java compilation errors.
python3 - "$UPSTREAM/tools/android/make_shell.sh" "$UPSTREAM/tools/android/build_apk.sh" <<'PY'
from pathlib import Path
import sys

shell_path, apk_path = map(Path, sys.argv[1:])
shell = shell_path.read_text(encoding="utf-8")
apk = apk_path.read_text(encoding="utf-8")

old_guard = '''"$READELF" -d "$DLL/libgtav_fast.so" | grep -q "librexruntime.so" || { echo "no $DLL/libgtav_fast.so"; exit 1; }'''
new_guard = '''for required in "$DLL/libgtav_fast.so" "$DLL/libgtav_setup.so" "$DLL/libmain.so"; do
  if [ ! -s "$required" ]; then
    echo "ERROR: required native library is missing or empty: $required" >&2
    exit 1
  fi
done
needed="$("$READELF" -d "$DLL/libgtav_fast.so")"
if ! printf '%s\\n' "$needed" | grep -F "librexruntime.so" >/dev/null; then
  echo "ERROR: libgtav_fast.so does not declare the expected librexruntime.so dependency." >&2
  echo "Dynamic section follows:" >&2
  printf '%s\\n' "$needed" >&2
  exit 1
fi'''
if old_guard not in shell:
    raise SystemExit("make_shell.sh: expected runtime-dependency guard was not found")
shell = shell.replace(old_guard, new_guard, 1)

old_build = '''RELEASE=1 "$R/tools/android/build_apk.sh" >/dev/null'''
new_build = '''mkdir -p "$OUT"
echo "==> Building release-layout APK (full build output is preserved below)"
RELEASE=1 "$R/tools/android/build_apk.sh" 2>&1 | tee "$OUT/build-apk.log"'''
if old_build not in shell:
    raise SystemExit("make_shell.sh: expected silent APK build invocation was not found")
shell = shell.replace(old_build, new_build, 1)

new_javac = '''mapfile -d '' JAVA_SOURCES < <(find "$SDL_JAVA" "$APP/java" -name '*.java' -print0)
if [ "${#JAVA_SOURCES[@]}" -eq 0 ]; then
  echo "ERROR: no Android Java sources were found." >&2
  exit 1
fi
echo "==> Compiling ${#JAVA_SOURCES[@]} Android Java source files"
javac --release 17 -nowarn -Xdiags:verbose -classpath "$JAR" -d classes "${JAVA_SOURCES[@]}"'''
start_marker = 'javac --release 17 -nowarn -classpath "$JAR" -d classes'
end_marker = '\n"$BT/d8"'
javac_start = apk.find(start_marker)
javac_end = apk.find(end_marker, javac_start)
if javac_start < 0 or javac_end < 0:
    raise SystemExit("build_apk.sh: expected javac-to-d8 section was not found")
apk = apk[:javac_start] + new_javac + apk[javac_end:]

shell_path.write_text(shell, encoding="utf-8")
apk_path.write_text(apk, encoding="utf-8")

# aapt2 link does not consume raw res/ XML files. Compile the generated
# legacy/adaptive launcher vectors first, then pass the compiled archive to link.
old_resources = '''ASSETS=()
if [ "${RELEASE:-0}" = 1 ]; then'''
new_resources = '''ASSETS=()
RESOURCES=()
if [ -d "$APP/res" ] && find "$APP/res" -type f | grep -q .; then
  echo "==> Compiling Android launcher and UI resources"
  "$BT/aapt2" compile --dir "$APP/res" -o "$OUT/resources.zip"
  RESOURCES=(-R "$OUT/resources.zip")
fi
if [ "${RELEASE:-0}" = 1 ]; then'''
if old_resources not in apk:
    raise SystemExit("build_apk.sh: expected ASSETS initialization was not found")
apk = apk.replace(old_resources, new_resources, 1)
old_link = '''"$BT/aapt2" link -o base.apk --manifest "$MANIFEST" -I "$JAR" "${ASSETS[@]}" \\
  --min-sdk-version 30 --target-sdk-version 34'''
new_link = '''"$BT/aapt2" link -o base.apk --manifest "$MANIFEST" -I "$JAR" "${ASSETS[@]}" "${RESOURCES[@]}" \\
  --auto-add-overlay --min-sdk-version 30 --target-sdk-version 34'''
if old_link not in apk:
    raise SystemExit("build_apk.sh: expected aapt2 link invocation was not found")
apk = apk.replace(old_link, new_link, 1)
apk_path.write_text(apk, encoding="utf-8")
print("APK packaging diagnostics, strict Java compilation and Android resource packaging applied.")
PY

# Fail source preparation if any core Portuguese UI element was not applied.
grep -Fq "INSTALAR E COMPILAR" "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
grep -Fq "Disco 1 — Instalação (ISO)" "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
grep -Fq "Configuração do jogo" "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/BuildService.java"
grep -Fq 'GTA V Recomp — Mali Edition' "$UPSTREAM/tools/android/app/AndroidManifest.xml"
grep -Fq 'setShortLabel("Suporte")' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
test -s "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SettingsActivity.java"
grep -Fq 'Configurações' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
grep -Fq 'Manter tela ligada no menu' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SettingsActivity.java"
grep -Fq 'Mostrar informações técnicas' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SettingsActivity.java"
grep -Fq 'com.gtavrecomp.app.SettingsActivity' "$UPSTREAM/tools/android/app/AndroidManifest.xml"
grep -Fq 'vulkan_vsync' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SettingsActivity.java"
grep -Fq 'vulkan_fps_counter' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SettingsActivity.java"
grep -Fq 'Orçamento de texturas Vulkan' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SettingsActivity.java"
grep -Fq '"--gtav_native_vsync="' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/GameActivity.java"
grep -Fq '"--gtav_native_fps="' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/GameActivity.java"
grep -Fq '"--gtav_native_texture_budget_mb="' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/GameActivity.java"
grep -Fq 'supportButton.setText("Suporte e comunidade")' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
grep -Fq 'supportButton.setOnClickListener' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SetupActivity.java"
test -s "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SupportActivity.java"
grep -Fq 'Compartilhar diagnóstico e logs' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SupportActivity.java"
grep -Fq 'Revisar antes de enviar' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SupportActivity.java"
grep -Fq 'Intent.ACTION_SEND' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SupportActivity.java"
grep -Fq 'Intent.EXTRA_TEXT' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SupportActivity.java"
grep -Fq 'startActivity(Intent.createChooser' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SupportActivity.java"
! grep -Eq 'HttpURLConnection|OkHttpClient|URLConnection' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/SupportActivity.java"
grep -Fq 'com.gtavrecomp.app.SupportActivity' "$UPSTREAM/tools/android/app/AndroidManifest.xml"
test -s "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/HomeActivity.java"
grep -Fq 'CENTRAL DE CONTROLE' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/HomeActivity.java"
grep -Fq 'Biblioteca' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/HomeActivity.java"
grep -Fq 'Diagnóstico do dispositivo' "$UPSTREAM/tools/android/app/java/com/gtavrecomp/app/HomeActivity.java"
grep -Fq 'com.gtavrecomp.app.HomeActivity' "$UPSTREAM/tools/android/app/AndroidManifest.xml"
grep -Fq 'android:icon="@mipmap/ic_launcher"' "$UPSTREAM/tools/android/app/AndroidManifest.xml"
test -s "$UPSTREAM/tools/android/app/res/mipmap-anydpi-v26/ic_launcher.xml"
grep -Fq 'M/crown/controller' "$ROOT/scripts/apply-android-brand-assets.py"
printf 'Brazilian Portuguese Android UI, premium dashboard and support hub validation passed.\\n'

printf '\nSource preparation complete.\n'
printf 'Verified source archive SHA-256: %s\n' "$SOURCE_SHA256"
printf 'Upstream source: %s\n' "$UPSTREAM"
printf 'ReXGlue SDK:     %s\n' "$SDK"
printf 'Plume:           %s\n' "$PLUME"
printf 'XenosRecomp:     %s\n' "$XENOS"
