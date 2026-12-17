#!/usr/bin/env python3
"""Generate original GTA V Recomp Mali Edition launcher icon resources."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-brand-assets.py UPSTREAM_ROOT")

app = Path(sys.argv[1]) / "tools/android/app"
manifest = app / "AndroidManifest.xml"
if not manifest.is_file():
    raise SystemExit("AndroidManifest.xml is missing")

res = app / "res"
(res / "drawable").mkdir(parents=True, exist_ok=True)
(res / "mipmap-anydpi").mkdir(parents=True, exist_ok=True)
(res / "mipmap-anydpi-v26").mkdir(parents=True, exist_ok=True)
(res / "values").mkdir(parents=True, exist_ok=True)

# Original geometric mark: neon-green angular V/processor motif on a near-black field.
foreground = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#00000000" android:strokeColor="#69FF50" android:strokeWidth="5"
        android:strokeLineCap="round" android:strokeLineJoin="round"
        android:pathData="M29,28 L45,75 L54,87 L63,75 L79,28" />
    <path android:fillColor="#69FF50"
        android:pathData="M25,24 L34,24 L45,56 L39,69 Z M74,24 L83,24 L69,69 L63,56 Z" />
    <path android:fillColor="#69FF50"
        android:pathData="M49,15 L59,15 L59,25 L49,25 Z M49,83 L59,83 L59,93 L49,93 Z" />
    <path android:fillColor="#69FF50"
        android:pathData="M18,48 L28,48 L28,53 L18,53 Z M80,48 L90,48 L90,53 L80,53 Z" />
    <path android:fillColor="#69FF50"
        android:pathData="M20,46 L24,42 L28,46 L24,50 Z M80,46 L84,42 L88,46 L84,50 Z" />
</vector>
"""
(res / "drawable" / "ic_launcher_foreground.xml").write_text(foreground, encoding="utf-8")

# Reusable in-app brand mark: a crisp V-shaped GPU/chip monogram.
brand_mark = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="72dp" android:height="72dp" android:viewportWidth="72" android:viewportHeight="72">
    <path android:fillColor="#0D151E" android:pathData="M8,8h56v56h-56z" />
    <path android:fillColor="#69FF50" android:pathData="M16,18h8l12,31l12,-31h8L39,57h-6z" />
    <path android:fillColor="#69FF50" android:pathData="M9,28h8v5H9z M55,28h8v5h-8z M33,8h6v7h-6z M33,57h6v7h-6z" />
    <path android:fillColor="#0D151E" android:pathData="M29,31h14v5H29z" />
</vector>
"""
(res / "drawable" / "ic_mali_brand_mark.xml").write_text(brand_mark, encoding="utf-8")

colors = res / "values" / "premium_icon_colors.xml"
colors.write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="gtav_mali_icon_background">#05090F</color>
</resources>
""", encoding="utf-8")

legacy = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#05090F" android:pathData="M0,0h108v108h-108z" />
    <path android:fillColor="#00000000" android:strokeColor="#69FF50" android:strokeWidth="4"
        android:strokeLineCap="round" android:strokeLineJoin="round"
        android:pathData="M29,28 L45,75 L54,87 L63,75 L79,28" />
    <path android:fillColor="#69FF50"
        android:pathData="M25,24 L34,24 L45,56 L39,69 Z M74,24 L83,24 L69,69 L63,56 Z" />
    <path android:fillColor="#69FF50"
        android:pathData="M49,15 L59,15 L59,25 L49,25 Z M49,83 L59,83 L59,93 L49,93 Z M18,48h10v5h-10z M80,48h10v5h-10z" />
</vector>
"""
(res / "mipmap-anydpi" / "ic_launcher.xml").write_text(legacy, encoding="utf-8")

adaptive = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/gtav_mali_icon_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
"""
(res / "mipmap-anydpi-v26" / "ic_launcher.xml").write_text(adaptive, encoding="utf-8")

tree = ET.parse(manifest)
root = tree.getroot()
application = root.find("application")
if application is None:
    raise SystemExit("AndroidManifest.xml has no application element")
application.set(ANDROID + "icon", "@mipmap/ic_launcher")
application.set(ANDROID + "roundIcon", "@mipmap/ic_launcher")
ET.indent(tree, space="    ")
tree.write(manifest, encoding="utf-8", xml_declaration=True)
print("Original Mali Edition legacy and adaptive launcher icons generated.")
