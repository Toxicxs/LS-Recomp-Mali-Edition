#!/usr/bin/env python3
"""Generate a branded Android home screen and promote it to the launcher."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-premium-ui.py UPSTREAM_ROOT")

app = Path(sys.argv[1]) / "tools/android/app"
java = app / "java/com/gtavrecomp/app"
manifest = app / "AndroidManifest.xml"
if not java.is_dir() or not manifest.is_file():
    raise SystemExit("Android app source tree or manifest is missing")

home = java / "HomeActivity.java"
home.write_text(r'''package com.gtavrecomp.app;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** Mali Edition's refreshed, premium launcher dashboard. */
public class HomeActivity extends Activity {
    private static final int BG = Color.rgb(5, 8, 12);
    private static final int PANEL = Color.rgb(14, 20, 27);
    private static final int PANEL_ALT = Color.rgb(18, 29, 31);
    private static final int GREEN = Color.rgb(117, 255, 75);
    private static final int WHITE = Color.rgb(244, 248, 245);
    private static final int MUTED = Color.rgb(143, 160, 153);

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        getWindow().getDecorView().setSystemUiVisibility(0);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(BG);
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(20), dp(22), dp(20), dp(28));

        LinearLayout top = new LinearLayout(this);
        top.setGravity(Gravity.CENTER_VERTICAL);
        ImageView mark = new ImageView(this);
        int markId = getResources().getIdentifier("ic_mali_brand_mark", "drawable", getPackageName());
        if (markId != 0) mark.setImageResource(markId);
        LinearLayout.LayoutParams markLp = new LinearLayout.LayoutParams(dp(58), dp(58));
        markLp.rightMargin = dp(13);
        top.addView(mark, markLp);
        LinearLayout brand = new LinearLayout(this);
        brand.setOrientation(LinearLayout.VERTICAL);
        TextView overline = text("PLATAFORMA ANDROID  •  ARM64", 9, GREEN, true);
        overline.setLetterSpacing(0.12f);
        brand.addView(overline);
        TextView name = text("MALI EDITION", 23, WHITE, true);
        name.setTypeface(Typeface.create("sans-serif-black", Typeface.NORMAL));
        brand.addView(name);
        TextView sub = text("GTA V RECOMP  /  VULKAN", 10, MUTED, true);
        sub.setLetterSpacing(0.10f);
        brand.addView(sub);
        top.addView(brand, new LinearLayout.LayoutParams(0, -2, 1));
        page.addView(top);

        LinearLayout statusLine = new LinearLayout(this);
        statusLine.setGravity(Gravity.CENTER_VERTICAL);
        statusLine.setPadding(0, dp(17), 0, dp(15));
        TextView ready = pill("●  AMBIENTE PREPARADO", GREEN, Color.rgb(21, 47, 29));
        statusLine.addView(ready);
        TextView version = text("ANDROID " + Build.VERSION.RELEASE, 9, MUTED, true);
        version.setGravity(Gravity.RIGHT | Gravity.CENTER_VERTICAL);
        statusLine.addView(version, new LinearLayout.LayoutParams(0, -2, 1));
        page.addView(statusLine);

        LinearLayout hero = new LinearLayout(this);
        hero.setOrientation(LinearLayout.VERTICAL);
        hero.setPadding(dp(19), dp(20), dp(19), dp(19));
        hero.setBackground(gradient(new int[]{Color.rgb(21, 48, 35), Color.rgb(12, 22, 26)}, 22, GREEN, 1));
        TextView eyebrow = text("CENTRAL DE CONTROLE", 10, GREEN, true);
        eyebrow.setLetterSpacing(0.16f);
        hero.addView(eyebrow);
        TextView headline = text("Seu próximo nível\ncomeça no setup.", 27, WHITE, true);
        headline.setTypeface(Typeface.create("sans-serif-black", Typeface.NORMAL));
        headline.setLineSpacing(dp(2), 1.0f);
        headline.setPadding(0, dp(11), 0, dp(8));
        hero.addView(headline);
        TextView description = text("Prepare os arquivos do jogo e gere o ambiente local de execução. Tudo organizado em um só lugar.", 13, MUTED, false);
        description.setLineSpacing(dp(3), 1.0f);
        hero.addView(description);
        TextView start = action("INICIAR INSTALAÇÃO", "Abrir central de preparação   ›", GREEN);
        LinearLayout.LayoutParams startLp = new LinearLayout.LayoutParams(-1, -2);
        startLp.topMargin = dp(19);
        hero.addView(start, startLp);
        start.setOnClickListener(v -> open(SetupActivity.class));
        page.addView(hero);

        section(page, "ACESSO RÁPIDO", "Ferramentas e áreas do projeto");
        addFeature(page, "01", "Biblioteca", "Arquivos e conteúdo do jogo", "›", PANEL_ALT, () -> open(SetupActivity.class));
        addFeature(page, "02", "Instalação e compilação", "Preparação do Game Pack no dispositivo", "›", PANEL, () -> open(SetupActivity.class));
        addFeature(page, "03", "Configurações gráficas", "Vulkan, resolução interna e desempenho", "›", PANEL_ALT, () -> open(SettingsActivity.class));
        addFeature(page, "04", "Diagnóstico do dispositivo", "Android, arquitetura e informações Mali", "›", PANEL, this::showDeviceInfo);
        addFeature(page, "05", "Suporte", "Ajuda e compartilhamento voluntário de logs", "›", PANEL_ALT, () -> open(SupportActivity.class));

        LinearLayout footer = new LinearLayout(this);
        footer.setOrientation(LinearLayout.VERTICAL);
        footer.setGravity(Gravity.CENTER);
        footer.setPadding(0, dp(24), 0, 0);
        TextView footerName = text("MALI EDITION", 10, GREEN, true);
        footerName.setLetterSpacing(0.18f);
        footerName.setGravity(Gravity.CENTER);
        footer.addView(footerName);
        TextView footerCopy = text("VULKAN  •  ARM64  •  ANDROID", 9, MUTED, true);
        footerCopy.setGravity(Gravity.CENTER);
        footerCopy.setPadding(0, dp(5), 0, dp(9));
        footer.addView(footerCopy);
        TextView legal = text("O aplicativo não inclui arquivos do jogo. Utilize somente conteúdo obtido legalmente por você.", 10, MUTED, false);
        legal.setGravity(Gravity.CENTER);
        footer.addView(legal);
        page.addView(footer);

        scroll.addView(page);
        setContentView(scroll);
    }

    private void open(Class<?> target) { startActivity(new Intent(this, target)); }

    private void section(LinearLayout page, String heading, String detail) {
        TextView title = text(heading, 10, GREEN, true);
        title.setLetterSpacing(0.15f);
        title.setPadding(0, dp(25), 0, dp(4));
        page.addView(title);
        TextView sub = text(detail, 12, MUTED, false);
        sub.setPadding(0, 0, 0, dp(12));
        page.addView(sub);
    }

    private void addFeature(LinearLayout page, String number, String title, String detail,
                            String arrow, int color, Runnable click) {
        LinearLayout card = new LinearLayout(this);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(dp(14), dp(14), dp(13), dp(14));
        card.setBackground(gradient(new int[]{color, PANEL}, 16, Color.rgb(36, 54, 46), 1));
        TextView index = text(number, 11, GREEN, true);
        index.setGravity(Gravity.CENTER);
        index.setBackground(gradient(new int[]{Color.rgb(25, 55, 37), Color.rgb(16, 34, 28)}, 10, Color.rgb(44, 91, 54), 1));
        card.addView(index, new LinearLayout.LayoutParams(dp(39), dp(39)));
        LinearLayout copy = new LinearLayout(this);
        copy.setOrientation(LinearLayout.VERTICAL);
        copy.setPadding(dp(12), 0, dp(5), 0);
        copy.addView(text(title, 15, WHITE, true));
        TextView detailView = text(detail, 11, MUTED, false);
        detailView.setPadding(0, dp(3), 0, 0);
        copy.addView(detailView);
        card.addView(copy, new LinearLayout.LayoutParams(0, -2, 1));
        TextView chevron = text(arrow, 24, GREEN, true);
        card.addView(chevron);
        card.setClickable(true);
        card.setFocusable(true);
        card.setOnClickListener(v -> click.run());
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = dp(9);
        page.addView(card, lp);
    }

    private TextView pill(String value, int foreground, int background) {
        TextView view = text(value, 9, foreground, true);
        view.setPadding(dp(10), dp(7), dp(10), dp(7));
        view.setBackground(gradient(new int[]{background, background}, 20, background, 1));
        return view;
    }

    private TextView action(String title, String detail, int accent) {
        TextView view = text(title + "\n" + detail, 12, WHITE, true);
        view.setPadding(dp(15), dp(13), dp(15), dp(13));
        view.setBackground(gradient(new int[]{Color.rgb(35, 91, 43), Color.rgb(18, 55, 34)}, 14, accent, 1));
        view.setGravity(Gravity.CENTER_VERTICAL);
        return view;
    }

    private GradientDrawable gradient(int[] colors, int radius, int stroke, int strokeWidth) {
        GradientDrawable shape = new GradientDrawable(GradientDrawable.Orientation.TL_BR, colors);
        shape.setCornerRadius(dp(radius));
        shape.setStroke(dp(strokeWidth), stroke);
        return shape;
    }

    private TextView text(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) view.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        view.setGravity(Gravity.CENTER_VERTICAL);
        return view;
    }

    private int dp(int value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private void showDeviceInfo() {
        String info = "Fabricante: " + Build.MANUFACTURER
            + "\nModelo: " + Build.MODEL
            + "\nAndroid: " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")"
            + "\nABIs: " + java.util.Arrays.toString(Build.SUPPORTED_ABIS)
            + "\n\nA detecção e o teste efetivo do renderer Vulkan devem ser confirmados nos logs do motor.";
        new android.app.AlertDialog.Builder(this).setTitle("Diagnóstico do dispositivo")
            .setMessage(info).setPositiveButton("FECHAR", null).show();
    }
}''', encoding="utf-8")

tree = ET.parse(manifest)
root = tree.getroot()
application = root.find("application")
if application is None:
    raise SystemExit("AndroidManifest.xml has no application element")

launcher_filters = []
for activity in application.findall("activity"):
    for intent_filter in activity.findall("intent-filter"):
        actions = {node.attrib.get(ANDROID + "name") for node in intent_filter.findall("action")}
        categories = {node.attrib.get(ANDROID + "name") for node in intent_filter.findall("category")}
        if "android.intent.action.MAIN" in actions and "android.intent.category.LAUNCHER" in categories:
            launcher_filters.append((activity, intent_filter))

if len(launcher_filters) != 1:
    raise SystemExit(f"Expected exactly one MAIN/LAUNCHER activity, found {len(launcher_filters)}")

old_activity, launcher_filter = launcher_filters[0]
old_activity.remove(launcher_filter)
old_activity_name = old_activity.attrib.get(ANDROID + "name", "")
if old_activity_name.startswith("."):
    setup_class = "com.gtavrecomp.app" + old_activity_name
else:
    setup_class = old_activity_name
if setup_class != "com.gtavrecomp.app.SetupActivity":
    raise SystemExit("Unexpected launcher activity; refusing to replace: " + setup_class)

home_name = "com.gtavrecomp.app.HomeActivity"
existing = [a for a in application.findall("activity") if a.attrib.get(ANDROID + "name") == home_name]
if existing:
    raise SystemExit("HomeActivity is already registered; refusing duplicate manifest entry")

launcher = ET.SubElement(application, "activity", {
    ANDROID + "name": home_name,
    ANDROID + "exported": "true",
})
launcher.append(launcher_filter)
ET.indent(tree, space="    ")
tree.write(manifest, encoding="utf-8", xml_declaration=True)

print("Premium Android home screen generated and registered as the launcher.")
