#!/usr/bin/env python3
"""Generate the original Mali Edition M/crown/controller Android launcher identity."""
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
for folder in ("drawable", "mipmap-anydpi", "mipmap-anydpi-v26", "values"):
    (res / folder).mkdir(parents=True, exist_ok=True)

# The mark is deliberately bold and low-detail so the M/crown/gamepad reads at launcher size.
foreground = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#05090C" android:pathData="M0,0h108v108h-108z"/>
    <path android:fillColor="#0B1710" android:pathData="M54,7 L97,31 L97,77 L54,101 L11,77 L11,31 Z"/>
    <path android:fillColor="#00000000" android:strokeColor="#75FF4B" android:strokeWidth="3"
        android:pathData="M54,13 L91,34 L91,74 L54,95 L17,74 L17,34 Z"/>
    <path android:fillColor="#75FF4B" android:pathData="M29,42 L39,42 L54,60 L69,42 L79,42 L79,76 L68,76 L68,59 L54,75 L40,59 L40,76 L29,76 Z"/>
    <path android:fillColor="#D9FFCF" android:pathData="M23,28 L27,17 L37,25 L54,20 L71,25 L81,17 L85,28 L74,34 L34,34 Z"/>
    <path android:fillColor="#75FF4B" android:pathData="M50,13h8v5h-8z"/>
    <path android:fillColor="#05090C" android:pathData="M39,80h30c5,0 8,4 8,8v3c0,3 -3,5 -6,4l-8,-5h-18l-8,5c-3,1 -6,-1 -6,-4v-3c0,-4 3,-8 8,-8z"/>
    <path android:fillColor="#75FF4B" android:pathData="M43,82h4v12h-4z M39,86h12v4h-12z M65,84a2.5,2.5 0,1 0,0.1 0z M72,90a2.5,2.5 0,1 0,0.1 0z"/>
</vector>
"""
(res / "drawable/ic_launcher_foreground.xml").write_text(foreground, encoding="utf-8")

brand_mark = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="72dp" android:height="72dp" android:viewportWidth="72" android:viewportHeight="72">
    <path android:fillColor="#07100C" android:pathData="M36,2 L67,20 L67,52 L36,70 L5,52 L5,20 Z"/>
    <path android:fillColor="#00000000" android:strokeColor="#75FF4B" android:strokeWidth="2"
        android:pathData="M36,8 L61,23 L61,49 L36,64 L11,49 L11,23 Z"/>
    <path android:fillColor="#75FF4B" android:pathData="M17,29h7l12,14l12,-14h7v27h-8v-14l-11,12l-11,-12v14h-8z"/>
    <path android:fillColor="#D9FFCF" android:pathData="M15,21l4,-9l8,6l9,-4l9,4l8,-6l4,9l-8,5h-34z"/>
    <path android:fillColor="#07100C" android:pathData="M25,57h22c3,0 5,2 5,5v2l-7,-3h-18l-7,3v-2c0,-3 2,-5 5,-5z"/>
    <path android:fillColor="#75FF4B" android:pathData="M28,58h3v7h-3z M26,60h7v3h-7z M43,59a1.7,1.7 0,1 0,0.1 0z M48,63a1.7,1.7 0,1 0,0.1 0z"/>
</vector>
"""
(res / "drawable/ic_mali_brand_mark.xml").write_text(brand_mark, encoding="utf-8")

(res / "values/premium_icon_colors.xml").write_text("""<?xml version="1.0" encoding="utf-8"?>
<resources><color name="gtav_mali_icon_background">#05090C</color></resources>
""", encoding="utf-8")

legacy = foreground.replace('android:width="108dp" android:height="108dp"', 'android:width="108dp" android:height="108dp"')
(res / "mipmap-anydpi/ic_launcher.xml").write_text(legacy, encoding="utf-8")
adaptive = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/gtav_mali_icon_background"/>
    <foreground android:drawable="@drawable/ic_launcher_foreground"/>
</adaptive-icon>
"""
(res / "mipmap-anydpi-v26/ic_launcher.xml").write_text(adaptive, encoding="utf-8")

tree = ET.parse(manifest)
application = tree.getroot().find("application")
if application is None:
    raise SystemExit("AndroidManifest.xml has no application element")
application.set(ANDROID + "icon", "@mipmap/ic_launcher")
application.set(ANDROID + "roundIcon", "@mipmap/ic_launcher")
ET.indent(tree, space="    ")
tree.write(manifest, encoding="utf-8", xml_declaration=True)
print("Original Mali Edition M/crown/controller launcher identity generated.")
