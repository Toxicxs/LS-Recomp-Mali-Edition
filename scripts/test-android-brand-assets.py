#!/usr/bin/env python3
"""Validate the crowned M/gamepad launcher identity and manifest wiring."""
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/apply-android-brand-assets.py"
ANDROID = "{http://schemas.android.com/apk/res/android}"

with tempfile.TemporaryDirectory(prefix="android-brand-assets-") as tmp:
    app = Path(tmp) / "tools/android/app"
    app.mkdir(parents=True)
    (app / "AndroidManifest.xml").write_text(
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:label="GTA V Recomp" /></manifest>',
        encoding="utf-8")
    subprocess.run([sys.executable, str(SCRIPT), tmp], check=True)
    root = ET.parse(app / "AndroidManifest.xml").getroot()
    application = root.find("application")
    assert application.attrib[ANDROID + "icon"] == "@mipmap/ic_launcher"
    assert application.attrib[ANDROID + "roundIcon"] == "@mipmap/ic_launcher"

    res = app / "res"
    files = [
        res / "drawable/ic_launcher_foreground.xml",
        res / "drawable/ic_mali_brand_mark.xml",
        res / "mipmap-anydpi/ic_launcher.xml",
        res / "mipmap-anydpi-v26/ic_launcher.xml",
        res / "values/premium_icon_colors.xml",
    ]
    for path in files:
        assert path.is_file() and path.stat().st_size > 0, f"missing {path}"
        ET.parse(path)
    adaptive = ET.parse(files[3]).getroot()
    assert adaptive.tag == "adaptive-icon"
    assert adaptive.find("background") is not None
    assert adaptive.find("foreground") is not None
    foreground = files[0].read_text(encoding="utf-8")
    mark = files[1].read_text(encoding="utf-8")
    assert "75FF4B" in foreground and "75FF4B" in mark
    # Validate vector structure, not implementation-specific path coordinates.
    foreground_root = ET.fromstring(foreground)
    mark_root = ET.fromstring(mark)
    assert foreground_root.tag == "vector" and mark_root.tag == "vector"
    assert len(foreground_root.findall("path")) >= 4
    assert len(mark_root.findall("path")) >= 3
    assert "android:pathData" in foreground and "android:pathData" in mark
    assert "M/crown/controller" in SCRIPT.read_text(encoding="utf-8")
    print("PASS: crowned M/gamepad legacy vector and adaptive launcher icon resources are valid.")
