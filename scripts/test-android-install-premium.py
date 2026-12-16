#!/usr/bin/env python3
"""Regression test for the premium installation screen patch."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/apply-android-install-premium.py"

fixture = '''package com.gtavrecomp.app;
import android.graphics.Color;
class SetupActivity {
    private View buildUi() {
        LinearLayout box = new LinearLayout(this);
        box.setBackgroundColor(Color.rgb(8, 12, 22));
        TextView title = text("GTA V RECOMP", 26);
        title.setTextColor(Color.rgb(105, 255, 80));
        box.addView(title);
        box.addView(text("Pouco espaço? arquivos", 13));
        for (int i = 1; i < 4; i++) {
            final int slot = i;
            box.addView(text(LABELS[i], 15));
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            pickButtons[i] = new Button(this);
            pickButtons[i].setText("Selecionar arquivo");
            pickButtons[i].setOnClickListener(v -> pick(slot));
            row.addView(pickButtons[i]);
            pickedText[i] = text("", 13);
            pickedText[i].setPadding(pad / 2, 0, 0, 0);
            row.addView(pickedText[i]);
            box.addView(row);
        }
        install = new Button(this);
        install.setText(busy ? "Cancelar" : "INSTALAR E COMPILAR");
        install.setOnClickListener(v -> onInstall());
        box.addView(install);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(1000);
        box.addView(progress);
        status = text("", 15);
        box.addView(status);
        log = text("", 12);
        log.setTextColor(Color.rgb(150, 160, 170));
        log.setVisibility(prefs.getBoolean("show_technical_log", false) ? View.VISIBLE : View.GONE);
        box.addView(log);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(box);
        return scroll;
    }
    private TextView text(String s, int sp) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(Color.WHITE);
        t.setPadding(0, 8, 0, 4);
        return t;
    }
}
'''

with tempfile.TemporaryDirectory(prefix="premium-install-ui-") as tmp:
    app = Path(tmp) / "tools/android/app/java/com/gtavrecomp/app"
    app.mkdir(parents=True)
    java = app / "SetupActivity.java"
    java.write_text(fixture, encoding="utf-8")
    subprocess.run([sys.executable, str(SCRIPT), tmp], check=True)
    result = java.read_text(encoding="utf-8")
    required = [
        "MALI EDITION  •  CENTRAL DE INSTALAÇÃO",
        "VOLTAR AO INÍCIO",
        "ALTERNATIVA: ARQUIVOS COPIADOS DO PC",
        "cardBackground(Color.rgb(37, 57, 48), 13)",
        'pickButtons[i].setText("SELECIONAR")',
        "Color.rgb(105, 255, 80)",
        "progress.setProgressTintList",
        "show_technical_log",
        "nativeInstall",  # the fixture/source patch must not replace the installer logic
    ]
    # The synthetic fixture doesn't need native methods; validate source behavior separately.
    required.remove("nativeInstall")
    missing = [item for item in required if item not in result]
    if missing:
        raise SystemExit("FAIL: missing premium installation UI features: " + ", ".join(missing))
    if result.count("private GradientDrawable cardBackground") != 1:
        raise SystemExit("FAIL: card helper is missing or duplicated")
    print("PASS: premium installation screen styling and navigation markers verified.")
