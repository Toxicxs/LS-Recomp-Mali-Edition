#!/usr/bin/env python3
"""Regression checks for the branded Android launcher and navigation."""
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/apply-android-premium-ui.py"
ANDROID = "{http://schemas.android.com/apk/res/android}"

with tempfile.TemporaryDirectory(prefix="premium-android-ui-") as tmp:
    app = Path(tmp) / "tools/android/app"
    java = app / "java/com/gtavrecomp/app"
    java.mkdir(parents=True)
    (java / "SetupActivity.java").write_text("package com.gtavrecomp.app; class SetupActivity {}", encoding="utf-8")
    (java / "SettingsActivity.java").write_text("package com.gtavrecomp.app; class SettingsActivity {}", encoding="utf-8")
    (java / "SupportActivity.java").write_text("package com.gtavrecomp.app; class SupportActivity {}", encoding="utf-8")
    (app / "AndroidManifest.xml").write_text("""<manifest xmlns:android="http://schemas.android.com/apk/res/android">
      <application android:label="GTA V Recomp">
        <activity android:name="com.gtavrecomp.app.SetupActivity" android:exported="true">
          <intent-filter>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
          </intent-filter>
        </activity>
        <activity android:name="com.gtavrecomp.app.SettingsActivity" android:exported="false" />
        <activity android:name="com.gtavrecomp.app.SupportActivity" android:exported="false" />
      </application>
    </manifest>""", encoding="utf-8")

    subprocess.run([sys.executable, str(SCRIPT), tmp], check=True)
    home = (java / "HomeActivity.java").read_text(encoding="utf-8")
    required = [
        "GTA V RECOMP", "MALI EDITION", "NATIVE ANDROID EXPERIENCE",
        "getIdentifier(", '"ic_mali_brand_mark"', '"drawable"', "getPackageName())",
        "CENTRAL DE CONTROLE", "Seu próximo nível", "ACESSO RÁPIDO", "Configurações gráficas",
        'TextView status = text("CENTRAL DO PROJETO", 10, GREEN, true)',
        "Biblioteca e arquivos", "Instalação e compilação", "Configurações",
        "Diagnóstico Mali", "Suporte e comunidade",
        "open(SetupActivity.class)", "open(SettingsActivity.class)",
        "open(SupportActivity.class)", "gradient(", "showDeviceInfo", "PLATAFORMA ANDROID", "INICIAR INSTALAÇÃO",
    ]
    missing = [value for value in required if value not in home]
    if missing:
        raise SystemExit("FAIL: premium home screen missing elements: " + ", ".join(missing))

    root = ET.parse(app / "AndroidManifest.xml").getroot()
    application = root.find("application")
    launchers = []
    for activity in application.findall("activity"):
        for intent in activity.findall("intent-filter"):
            actions = {x.attrib.get(ANDROID + "name") for x in intent.findall("action")}
            categories = {x.attrib.get(ANDROID + "name") for x in intent.findall("category")}
            if "android.intent.action.MAIN" in actions and "android.intent.category.LAUNCHER" in categories:
                launchers.append(activity.attrib.get(ANDROID + "name"))
    if launchers != ["com.gtavrecomp.app.HomeActivity"]:
        raise SystemExit("FAIL: HomeActivity is not the unique launcher: " + repr(launchers))
    if not any(a.attrib.get(ANDROID + "name") == "com.gtavrecomp.app.SetupActivity"
               for a in application.findall("activity")):
        raise SystemExit("FAIL: original SetupActivity was removed")
    print("PASS: premium home dashboard navigation and unique launcher registration verified.")
