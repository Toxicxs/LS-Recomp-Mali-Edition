#!/usr/bin/env python3
"""Apply premium styling to the Android on-device installation screen."""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-install-premium.py UPSTREAM_ROOT")

app = Path(sys.argv[1]) / "tools/android/app"
java = app / "java/com/gtavrecomp/app/SetupActivity.java"
if not java.is_file():
    raise SystemExit("SetupActivity.java is missing")

s = java.read_text(encoding="utf-8")

def once(old: str, new: str, label: str) -> None:
    global s
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one insertion point, found {count}")
    s = s.replace(old, new, 1)

once("import android.graphics.Color;\n",
     "import android.graphics.Color;\nimport android.graphics.Typeface;\n"
     "import android.graphics.drawable.GradientDrawable;\n"
     "import android.content.res.ColorStateList;\n",
     "Android styling imports")

once('''        TextView title = text("GTA V RECOMP", 26);
        title.setTextColor(Color.rgb(105, 255, 80));
        box.addView(title);''',
     '''        TextView title = text("GTA V RECOMP", 28);
        title.setTextColor(Color.rgb(105, 255, 80));
        title.setTypeface(Typeface.create("sans-serif-black", Typeface.NORMAL));
        title.setPadding(0, dp(4), 0, dp(2));
        box.addView(title);
        TextView brandLine = text("MALI EDITION  •  CENTRAL DE INSTALAÇÃO", 11);
        brandLine.setTextColor(Color.rgb(105, 255, 80));
        brandLine.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        brandLine.setLetterSpacing(0.08f);
        box.addView(brandLine);
        Button homeButton = new Button(this);
        homeButton.setText("VOLTAR AO INÍCIO");
        homeButton.setOnClickListener(v -> finish());
        homeButton.setBackgroundTintList(ColorStateList.valueOf(Color.rgb(25, 42, 34)));
        homeButton.setTextColor(Color.rgb(105, 255, 80));
        box.addView(homeButton);
        TextView introHeading = text("SOBRE A INSTALAÇÃO", 12);
        introHeading.setTextColor(Color.rgb(105, 255, 80));
        introHeading.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        box.addView(introHeading);''',
     "branded installation header")

# Add a section heading before the space-saving alternative paragraph.
once('''        box.addView(text("Pouco espaço?''',
     '''        TextView alternativeHeading = text("ALTERNATIVA: ARQUIVOS COPIADOS DO PC", 12);
        alternativeHeading.setTextColor(Color.rgb(105, 255, 80));
        alternativeHeading.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        alternativeHeading.setPadding(0, dp(18), 0, dp(2));
        box.addView(alternativeHeading);
        box.addView(text("Pouco espaço?''',
     "alternative install heading")

once('''            box.addView(text(LABELS[i], 15));
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);''',
     '''            TextView fileHeading = text(LABELS[i], 14);
            fileHeading.setTextColor(Color.rgb(105, 255, 80));
            fileHeading.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
            fileHeading.setPadding(0, dp(14), 0, dp(4));
            box.addView(fileHeading);
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(dp(9), dp(5), dp(9), dp(5));
            row.setBackground(cardBackground(Color.rgb(37, 57, 48), 13));''',
     "file picker cards")

once('''            pickButtons[i].setText("Selecionar arquivo");
            pickButtons[i].setOnClickListener(v -> pick(slot));
            row.addView(pickButtons[i]);''',
     '''            pickButtons[i].setText("SELECIONAR");
            pickButtons[i].setBackgroundTintList(ColorStateList.valueOf(Color.rgb(25, 42, 34)));
            pickButtons[i].setTextColor(Color.rgb(105, 255, 80));
            pickButtons[i].setOnClickListener(v -> pick(slot));
            row.addView(pickButtons[i]);''',
     "file picker button")

once('''            row.addView(pickedText[i]);
            box.addView(row);''',
     '''            pickedText[i].setTextColor(Color.rgb(210, 222, 214));
            pickedText[i].setMaxLines(2);
            row.addView(pickedText[i]);
            LinearLayout.LayoutParams rowParams = new LinearLayout.LayoutParams(-1, -2);
            rowParams.bottomMargin = dp(5);
            box.addView(row, rowParams);''',
     "file picker row layout")

once('''        install.setOnClickListener(v -> onInstall());
        box.addView(install);''',
     '''        install.setTextColor(Color.BLACK);
        install.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        install.setMinHeight(dp(54));
        install.setBackgroundTintList(ColorStateList.valueOf(Color.rgb(105, 255, 80)));
        install.setOnClickListener(v -> onInstall());
        LinearLayout.LayoutParams installParams = new LinearLayout.LayoutParams(-1, -2);
        installParams.topMargin = dp(18);
        installParams.bottomMargin = dp(10);
        box.addView(install, installParams);''',
     "primary install action")

once('''        progress.setMax(1000);
        box.addView(progress);
        status = text("", 15);
        box.addView(status);
        log = text("", 12);
        log.setTextColor(Color.rgb(150, 160, 170));
        log.setVisibility(prefs.getBoolean("show_technical_log", false) ? View.VISIBLE : View.GONE);
        box.addView(log);''',
     '''        progress.setMax(1000);
        progress.setProgressTintList(ColorStateList.valueOf(Color.rgb(105, 255, 80)));
        progress.setProgressBackgroundTintList(ColorStateList.valueOf(Color.rgb(37, 48, 43)));
        LinearLayout.LayoutParams progressParams = new LinearLayout.LayoutParams(-1, dp(8));
        progressParams.topMargin = dp(8);
        box.addView(progress, progressParams);
        status = text("AGUARDANDO ARQUIVOS", 14);
        status.setTextColor(Color.rgb(105, 255, 80));
        status.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        status.setPadding(0, dp(12), 0, dp(4));
        box.addView(status);
        log = text("", 12);
        log.setTextColor(Color.rgb(150, 170, 160));
        log.setBackground(cardBackground(Color.rgb(37, 48, 43), 12));
        log.setPadding(dp(10), dp(10), dp(10), dp(10));
        log.setVisibility(prefs.getBoolean("show_technical_log", false) ? View.VISIBLE : View.GONE);
        box.addView(log);''',
     "progress and status styling")

once('''        box.setBackgroundColor(Color.rgb(8, 12, 22));''',
     '''        box.setBackgroundColor(Color.rgb(8, 12, 22));''',
     "dark installation background")

once('''        ScrollView scroll = new ScrollView(this);
        scroll.addView(box);''',
     '''        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(Color.rgb(8, 12, 22));
        scroll.addView(box);''',
     "scroll container styling")

# Add shared card/dp helpers immediately before the existing text helper.
once('''    private TextView text(String s, int sp) {''',
     '''    private int dp(int value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private GradientDrawable cardBackground(int stroke, int radius) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(Color.rgb(13, 21, 30));
        shape.setCornerRadius(dp(radius));
        shape.setStroke(dp(1), stroke);
        return shape;
    }

    private TextView text(String s, int sp) {''',
     "shared styling helpers")

once('''        t.setTextColor(Color.WHITE);
        t.setPadding(0, 8, 0, 4);''',
     '''        t.setTextColor(Color.WHITE);
        t.setPadding(0, 8, 0, 4);
        t.setLineSpacing(dp(2), 1.04f);''',
     "readable text spacing")

java.write_text(s, encoding="utf-8")
print("Premium installation screen styling applied.")
