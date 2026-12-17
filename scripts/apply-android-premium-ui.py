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

/** Branded launcher dashboard. Existing setup/build flows remain in SetupActivity. */
public class HomeActivity extends Activity {
    private static final int BG = Color.rgb(5, 9, 15);
    private static final int PANEL = Color.rgb(13, 21, 30);
    private static final int GREEN = Color.rgb(105, 255, 80);
    private static final int MUTED = Color.rgb(155, 174, 164);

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
        int pad = dp(20);
        page.setPadding(pad, dp(22), pad, dp(24));

        LinearLayout brand = new LinearLayout(this);
        brand.setOrientation(LinearLayout.HORIZONTAL);
        brand.setGravity(Gravity.CENTER_VERTICAL);
        ImageView mark = new ImageView(this);
        // The lightweight release packager invokes javac directly and does not generate
        // the Android R.java class. Resolve the compiled vector resource at runtime.
        int brandMarkId = getResources().getIdentifier(
            "ic_mali_brand_mark", "drawable", getPackageName());
        if (brandMarkId != 0) mark.setImageResource(brandMarkId);
        LinearLayout.LayoutParams markLp = new LinearLayout.LayoutParams(dp(54), dp(54));
        markLp.rightMargin = dp(13);
        brand.addView(mark, markLp);
        LinearLayout wordmark = new LinearLayout(this);
        wordmark.setOrientation(LinearLayout.VERTICAL);
        TextView eyebrow = text("NATIVE ANDROID EXPERIENCE", 9, GREEN, true);
        eyebrow.setLetterSpacing(0.15f);
        wordmark.addView(eyebrow);
        TextView title = text("GTA V RECOMP", 25, Color.WHITE, true);
        title.setTypeface(Typeface.create("sans-serif-black", Typeface.NORMAL));
        title.setPadding(0, dp(2), 0, 0);
        wordmark.addView(title);
        TextView edition = text("MALI EDITION  •  VULKAN", 11, GREEN, true);
        edition.setLetterSpacing(0.10f);
        edition.setPadding(0, dp(1), 0, 0);
        wordmark.addView(edition);
        brand.addView(wordmark, new LinearLayout.LayoutParams(0, -2, 1));
        page.addView(brand);
        TextView buildLine = text("ANDROID 15 READY  /  ARM64", 9, MUTED, true);
        buildLine.setLetterSpacing(0.10f);
        buildLine.setPadding(0, dp(12), 0, dp(17));
        page.addView(buildLine);

        LinearLayout hero = panel();
        hero.setOrientation(LinearLayout.VERTICAL);
        hero.setPadding(dp(18), dp(20), dp(18), dp(18));
        hero.setBackground(cardBackground(Color.rgb(67, 135, 67), 22));
        TextView status = text("CENTRAL DO PROJETO", 10, GREEN, true);
        status.setLetterSpacing(0.12f);
        status.setPadding(dp(10), dp(6), dp(10), dp(6));
        status.setBackground(cardBackground(Color.rgb(31, 74, 43), 8));
        hero.addView(status);
        TextView headline = text("Sua experiência começa aqui.", 22, Color.WHITE, true);
        headline.setLineSpacing(dp(3), 1.02f);
        headline.setPadding(0, dp(12), 0, dp(6));
        hero.addView(headline);
        TextView copy = text("Prepare seus arquivos, acompanhe a compilação local e ajuste as opções gráficas do seu dispositivo.", 13, MUTED, false);
        copy.setLineSpacing(dp(3), 1.05f);
        hero.addView(copy);
        TextView start = action("ABRIR CENTRAL DE INSTALAÇÃO", "Prepare e compile usando seus próprios arquivos.", GREEN);
        LinearLayout.LayoutParams startLp = new LinearLayout.LayoutParams(-1, -2);
        startLp.topMargin = dp(18);
        hero.addView(start, startLp);
        start.setOnClickListener(v -> open(SetupActivity.class));
        page.addView(hero);

        section(page, "ÁREAS DO APLICATIVO", "Acesse as ferramentas principais");
        addCard(page, "01", "Biblioteca e arquivos", "Verifique ou selecione os arquivos do jogo", "ABRIR", () -> open(SetupActivity.class));
        addCard(page, "02", "Instalação e compilação", "Acompanhe o fluxo de preparação no dispositivo", "ACESSAR", () -> open(SetupActivity.class));
        addCard(page, "03", "Configurações", "Preferências do app e parâmetros gráficos Vulkan", "CONFIGURAR", () -> open(SettingsActivity.class));
        addCard(page, "04", "Diagnóstico Mali", "Informações do Android e arquitetura do aparelho", "VER DADOS", this::showDeviceInfo);
        addCard(page, "05", "Suporte e comunidade", "Guias, sugestões e compartilhamento voluntário de logs", "ABRIR", () -> open(SupportActivity.class));

        TextView footer = text("MALI EDITION  •  VULKAN  •  ANDROID " + Build.VERSION.RELEASE, 10, MUTED, true);
        footer.setGravity(Gravity.CENTER);
        footer.setLetterSpacing(0.08f);
        footer.setPadding(0, dp(22), 0, dp(4));
        page.addView(footer);
        TextView disclaimer = text("O aplicativo não inclui arquivos do jogo. Use somente conteúdo obtido legalmente por você.", 11, MUTED, false);
        disclaimer.setGravity(Gravity.CENTER);
        disclaimer.setPadding(dp(8), 0, dp(8), 0);
        page.addView(disclaimer);

        scroll.addView(page);
        setContentView(scroll);
    }

    private void open(Class<?> target) {
        startActivity(new Intent(this, target));
    }

    private void section(LinearLayout page, String title, String subtitle) {
        TextView heading = text(title, 11, GREEN, true);
        heading.setLetterSpacing(0.12f);
        heading.setPadding(0, dp(24), 0, dp(3));
        page.addView(heading);
        TextView sub = text(subtitle, 13, MUTED, false);
        sub.setPadding(0, 0, 0, dp(10));
        page.addView(sub);
    }

    private void addCard(LinearLayout page, String number, String title, String detail,
                         String action, Runnable click) {
        LinearLayout card = panel();
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(16), dp(14), dp(16), dp(14));
        card.setBackground(cardBackground(Color.rgb(31, 45, 42), 16));
        TextView index = text(" / " + number, 10, GREEN, true);
        card.addView(index);
        TextView name = text(title, 17, Color.WHITE, true);
        name.setPadding(0, dp(3), 0, dp(2));
        card.addView(name);
        card.addView(text(detail, 12, MUTED, false));
        TextView cta = text(action + "   ›", 11, GREEN, true);
        cta.setGravity(Gravity.RIGHT);
        cta.setPadding(0, dp(10), 0, 0);
        card.addView(cta);
        card.setClickable(true);
        card.setFocusable(true);
        card.setOnClickListener(v -> click.run());
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.bottomMargin = dp(9);
        page.addView(card, lp);
    }

    private TextView action(String title, String detail, int accent) {
        TextView view = text(title + "\n" + detail, 12, Color.WHITE, true);
        view.setPadding(dp(14), dp(13), dp(14), dp(13));
        view.setBackground(cardBackground(accent, 14));
        view.setGravity(Gravity.CENTER_VERTICAL);
        return view;
    }

    private LinearLayout panel() {
        LinearLayout view = new LinearLayout(this);
        view.setBackground(cardBackground(Color.rgb(37, 57, 48), 18));
        return view;
    }

    private GradientDrawable cardBackground(int stroke, int radius) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(PANEL);
        shape.setCornerRadius(dp(radius));
        shape.setStroke(dp(1), stroke);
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
        new android.app.AlertDialog.Builder(this)
            .setTitle("Diagnóstico do dispositivo")
            .setMessage(info)
            .setPositiveButton("FECHAR", null)
            .show();
    }
}
''', encoding="utf-8")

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
