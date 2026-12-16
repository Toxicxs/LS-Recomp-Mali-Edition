#!/usr/bin/env python3
"""Regression test for Android settings -> Vulkan launch argument integration."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/apply-android-vulkan-settings.py"

with tempfile.TemporaryDirectory(prefix="vulkan-settings-") as tmp:
    app = Path(tmp) / "tools/android/app/java/com/gtavrecomp/app"
    app.mkdir(parents=True)
    (app / "SettingsActivity.java").write_text("""package com.gtavrecomp.app;
import android.widget.ScrollView;
public class SettingsActivity {
    private android.content.SharedPreferences prefs;
    void build(LinearLayout page) {
        addSwitch(page, "Mostrar informações técnicas",
            "Exibe as mensagens técnicas da instalação e compilação na tela inicial.",
            "show_technical_log", false);
    }
    private void addSwitch(LinearLayout page, String title, String description,
                           String key, boolean defaultValue) {}
    note.setText("GRÁFICOS E DESEMPENHO\\nAs opções avançadas de Vulkan, resolução e limite de FPS serão adicionadas quando estiverem conectadas ao motor do jogo. Nenhum ajuste fictício será exibido.");
}
""", encoding="utf-8")
    (app / "GameActivity.java").write_text("""package com.gtavrecomp.app;
class GameActivity {
    String[] getArguments() {
        ArrayList<String> args = new ArrayList<>();
        // One value per flag, the last one winning (files/args.txt over the defaults):
        return args.toArray(new String[0]);
    }
}
""", encoding="utf-8")
    subprocess.run([sys.executable, str(SCRIPT), tmp], check=True)
    settings = (app / "SettingsActivity.java").read_text(encoding="utf-8")
    game = (app / "GameActivity.java").read_text(encoding="utf-8")
    required_settings = [
        "import android.widget.SeekBar;",
        '"vulkan_vsync", true',
        '"vulkan_fps_counter", false',
        '"vulkan_texture_budget_mb"',
        "Orçamento de texturas Vulkan",
        "addTextureBudgetControl(page);",
    ]
    required_game = [
        'getSharedPreferences("setup", MODE_PRIVATE)',
        '"--gtav_native_vsync="',
        '"--gtav_native_fps="',
        '"--gtav_native_texture_budget_mb="',
        "textureBudget != 192",
    ]
    missing = [x for x in required_settings if x not in settings]
    missing += [x for x in required_game if x not in game]
    if missing:
        raise SystemExit("FAIL: missing Vulkan settings bridge elements: " + ", ".join(missing))
    print("PASS: persisted Vulkan preferences generate bounded runtime arguments.")
