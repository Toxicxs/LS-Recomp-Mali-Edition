#!/usr/bin/env python3
"""Regression test: pt-BR localization must only modify Java string literals."""
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/apply-android-ptbr-ui.py"

with tempfile.TemporaryDirectory(prefix="ptbr-ui-regression-") as tmp:
    app = Path(tmp) / "tools/android/app"
    java = app / "java/com/gtavrecomp/app"
    java.mkdir(parents=True)
    setup = java / "SetupActivity.java"
    setup.write_text('''class SetupActivity {
    private native String nativeInstall(String home, String expected, String disc1, String disc2, String tu);
    private static native boolean nativeIsDataInstalled(String home);
    private void onInstall() {}
    private String runInstall() { return "Install"; }
    void build() {
        if (!nativeIsDataInstalled(home())) {}
        install.setOnClickListener(v -> onInstall());
        TextView title = text("GTA V (Xbox 360 recompilation)", 24);
        box.addView(title);
    }
}
''', encoding="utf-8")
    (java / "BuildService.java").write_text('class BuildService { String title = "GTA V setup"; String status = "Installing and building the game..."; }', encoding="utf-8")
    (app / "AndroidManifest.xml").write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:label="GTA V Recomp"><service android:name="BuildService"/></application></manifest>', encoding="utf-8")

    subprocess.run([sys.executable, str(SCRIPT), tmp], check=True)
    result = setup.read_text(encoding="utf-8")
    required = [
        "nativeInstall(", "nativeIsDataInstalled(", "onInstall()", "runInstall()",
        'return "Instalar e compilar";',
        'TextView title = text("GTA V RECOMP", 26);',
        'supportButton.setText("Suporte e comunidade");',
    ]
    missing = [item for item in required if item not in result]
    if missing:
        raise SystemExit("FAIL: localization changed or lost Java source tokens: " + ", ".join(missing))
    manifest = app / "AndroidManifest.xml"
    xml_root = ET.parse(manifest).getroot()
    application = xml_root.find("application")
    if application is None:
        raise SystemExit("FAIL: AndroidManifest.xml has no application element")
    activities = [node.attrib.get("{http://schemas.android.com/apk/res/android}name")
                  for node in application.findall("activity")]
    expected_activities = [
        "com.gtavrecomp.app.SettingsActivity",
        "com.gtavrecomp.app.SupportActivity",
    ]
    if any(name not in activities for name in expected_activities):
        raise SystemExit("FAIL: generated settings/support activities are missing from a valid manifest")
    print("PASS: generated Android manifest is valid and registers both activities.")
    print("PASS: pt-BR localization changes visible strings and preserves Java identifiers.")
