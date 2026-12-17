#!/usr/bin/env python3
"""Connect the Android settings screen to the native Vulkan renderer launch flags."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-vulkan-settings.py UPSTREAM_ROOT")

root = Path(sys.argv[1])
app = root / "tools/android/app/java/com/gtavrecomp/app"
settings_path = app / "SettingsActivity.java"
game_path = app / "GameActivity.java"

settings = settings_path.read_text(encoding="utf-8")
game = game_path.read_text(encoding="utf-8")

if "import android.widget.SeekBar;" not in settings:
    settings = settings.replace(
        "import android.widget.ScrollView;\n",
        "import android.widget.ScrollView;\nimport android.widget.SeekBar;\n", 1)

old_controls = '''        addSwitch(page, "Mostrar informações técnicas",
            "Exibe as mensagens técnicas da instalação e compilação na tela inicial.",
            "show_technical_log", false);
'''
new_controls = old_controls + '''        addSwitch(page, "Sincronização vertical (VSync)",
            "Sincroniza a apresentação Vulkan com a atualização da tela. Alteração aplicada ao abrir o jogo.",
            "vulkan_vsync", true);
        addSwitch(page, "Mostrar contador de FPS",
            "Exibe o contador de quadros por segundo do renderer Vulkan durante o jogo.",
            "vulkan_fps_counter", false);
        addTextureBudgetControl(page);
        addRenderScaleControl(page);
'''
if old_controls not in settings:
    raise SystemExit("SettingsActivity insertion point for Vulkan controls was not found")
if "addTextureBudgetControl(page);" not in settings:
    settings = settings.replace(old_controls, new_controls, 1)
elif "addRenderScaleControl(page);" not in settings:
    settings = settings.replace(
        "        addTextureBudgetControl(page);",
        "        addTextureBudgetControl(page);\\n        addRenderScaleControl(page);", 1)

method_marker = "    private void addSwitch(LinearLayout page, String title, String description,"
method = '''    private void addTextureBudgetControl(LinearLayout page) {
        final int[] values = {192, 256, 320, 384};
        TextView label = new TextView(this);
        label.setTextColor(0xffffffff);
        label.setTextSize(14);
        label.setPadding(0, 22, 0, 4);
        SeekBar slider = new SeekBar(this);
        slider.setMax(values.length - 1);
        int saved = prefs.getInt("vulkan_texture_budget_mb", 384);
        int selected = 3;
        for (int i = 0; i < values.length; i++) if (values[i] == saved) selected = i;
        slider.setProgress(selected);
        label.setText("Orçamento de texturas Vulkan: " + values[selected] + " MB");
        slider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                int value = values[Math.max(0, Math.min(values.length - 1, progress))];
                label.setText("Orçamento de texturas Vulkan: " + value + " MB");
                if (fromUser) prefs.edit().putInt("vulkan_texture_budget_mb", value).apply();
            }
            @Override public void onStartTrackingTouch(SeekBar seekBar) {}
            @Override public void onStopTrackingTouch(SeekBar seekBar) {}
        });
        page.addView(label);
        page.addView(slider);
    }

'''
if "private void addTextureBudgetControl(" not in settings:
    if method_marker not in settings:
        raise SystemExit("SettingsActivity helper insertion point was not found")
    settings = settings.replace(method_marker, method + method_marker, 1)

render_method = '''    private void addRenderScaleControl(LinearLayout page) {
        final float[] scales = {0.50f, 0.75f, 1.00f, 1.25f};
        final String[] labels = {"640×360", "960×540", "1280×720", "1600×900"};
        TextView label = new TextView(this);
        label.setTextColor(0xffffffff);
        label.setTextSize(14);
        label.setPadding(0, 22, 0, 4);
        SeekBar slider = new SeekBar(this);
        slider.setMax(scales.length - 1);
        float saved = prefs.getFloat("vulkan_render_scale", 0.75f);
        int selected = 1;
        for (int i = 0; i < scales.length; i++) {
            if (Math.abs(scales[i] - saved) < 0.001f) selected = i;
        }
        slider.setProgress(selected);
        label.setText("Resolução interna: " + scales[selected] + "x (" + labels[selected] + ")");
        slider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                int index = Math.max(0, Math.min(scales.length - 1, progress));
                label.setText("Resolução interna: " + scales[index] + "x (" + labels[index] + ")");
                if (fromUser) prefs.edit().putFloat("vulkan_render_scale", scales[index]).apply();
            }
            @Override public void onStartTrackingTouch(SeekBar seekBar) {}
            @Override public void onStopTrackingTouch(SeekBar seekBar) {}
        });
        page.addView(label);
        page.addView(slider);
    }

'''
if "private void addRenderScaleControl(" not in settings:
    if method_marker not in settings:
        raise SystemExit("SettingsActivity render-scale helper insertion point was not found")
    settings = settings.replace(method_marker, render_method + method_marker, 1)

old_note = 'note.setText("GRÁFICOS E DESEMPENHO\\nAs opções avançadas de Vulkan, resolução e limite de FPS serão adicionadas quando estiverem conectadas ao motor do jogo. Nenhum ajuste fictício será exibido.");'
new_note = 'note.setText("GRÁFICOS E DESEMPENHO\\nResolução interna, VSync, contador de FPS e orçamento de texturas são enviados ao renderer Vulkan na próxima inicialização do jogo.");'
if old_note in settings:
    settings = settings.replace(old_note, new_note, 1)

marker = "        // One value per flag, the last one winning (files/args.txt over the defaults):"
injection = '''        // Apply persisted UI preferences after defaults and user args. The final deduplication
        // below ensures CLI11 receives exactly one value for each option.
        android.content.SharedPreferences rendererPrefs = getSharedPreferences("setup", MODE_PRIVATE);
        args.add("--gtav_native_vsync=" + rendererPrefs.getBoolean("vulkan_vsync", true));
        args.add("--gtav_native_fps=" + rendererPrefs.getBoolean("vulkan_fps_counter", false));
        int textureBudget = rendererPrefs.getInt("vulkan_texture_budget_mb", 384);
        if (textureBudget != 192 && textureBudget != 256 && textureBudget != 320 && textureBudget != 384)
            textureBudget = 384;
        args.add("--gtav_native_texture_budget_mb=" + textureBudget);
        float renderScale = rendererPrefs.getFloat("vulkan_render_scale", 0.75f);
        if (renderScale != 0.50f && renderScale != 0.75f &&
            renderScale != 1.00f && renderScale != 1.25f) renderScale = 0.75f;
        args.add("--gtav_native_render_scale=" + Float.toString(renderScale));
'''
if injection.strip() not in game:
    if marker not in game:
        raise SystemExit("GameActivity argument deduplication insertion point was not found")
    game = game.replace(marker, injection + marker, 1)

settings_path.write_text(settings, encoding="utf-8")
game_path.write_text(game, encoding="utf-8")
print("Vulkan render scale, VSync, FPS counter and bounded texture-budget preferences connected to GameActivity arguments.")
