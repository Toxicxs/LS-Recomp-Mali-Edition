#!/usr/bin/env python3
"""Regression test for Android settings -> Vulkan launch argument integration."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/apply-android-vulkan-settings.py"
if len(sys.argv) > 2:
    raise SystemExit("usage: test-android-vulkan-settings.py [UPSTREAM_ROOT]")
actual_settings = (Path(sys.argv[1]) / "tools/android/app/java/com/gtavrecomp/app/SettingsActivity.java") if len(sys.argv) == 2 else None

with tempfile.TemporaryDirectory(prefix="vulkan-settings-") as tmp:
    app = Path(tmp) / "tools/android/app/java/com/gtavrecomp/app"
    app.mkdir(parents=True)
    (app / "SettingsActivity.java").write_text("""package com.gtavrecomp.app;
import android.app.Activity;
import android.os.Build;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
public class SettingsActivity extends Activity {
    private android.content.SharedPreferences prefs;
    void build(LinearLayout page) {
        addSwitch(page, "Mostrar informações técnicas",
            "Exibe as mensagens técnicas da instalação e compilação na tela inicial.",
            "show_technical_log", false);
        TextView note = new TextView(this);
        note.setText("GRÁFICOS E DESEMPENHO\\nAs opções avançadas de Vulkan, resolução e limite de FPS serão adicionadas quando estiverem conectadas ao motor do jogo. Nenhum ajuste fictício será exibido.");
        page.addView(note);
    }
    private void addSwitch(LinearLayout page, String title, String description,
                           String key, boolean defaultValue) {}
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
        "addRenderScaleControl(page);",
        "Resolução interna:",
        'prefs.getFloat("vulkan_render_scale", 0.75f)',
    ]
    required_game = [
        'getSharedPreferences("setup", MODE_PRIVATE)',
        '"--gtav_native_vsync="',
        '"--gtav_native_fps="',
        '"--gtav_native_texture_budget_mb="',
        "textureBudget != 192",
        '"--gtav_native_render_scale="',
        'rendererPrefs.getFloat("vulkan_render_scale", 0.75f)',
        "renderScale != 1.25f",
    ]
    missing = [x for x in required_settings if x not in settings]
    missing += [x for x in required_game if x not in game]
    if missing:
        raise SystemExit("FAIL: missing Vulkan settings bridge elements: " + ", ".join(missing))
    stubs = {
        "android/content/Context.java": """package android.content; import android.content.res.Resources; public class Context { public static final int MODE_PRIVATE=0; public Resources getResources(){return new Resources();} public SharedPreferences getSharedPreferences(String n,int m){return null;} }""",
        "android/content/SharedPreferences.java": """package android.content; public interface SharedPreferences { boolean getBoolean(String k,boolean d); int getInt(String k,int d); float getFloat(String k,float d); Editor edit(); interface Editor { Editor putBoolean(String k,boolean v); Editor putInt(String k,int v); Editor putFloat(String k,float v); void apply(); } }""",
        "android/content/res/Resources.java": """package android.content.res; public class Resources { public DisplayMetrics getDisplayMetrics(){return new DisplayMetrics();} public static class DisplayMetrics { public float density=1.0f; } }""",
        "android/app/Activity.java": """package android.app; import android.content.Context; import android.os.Bundle; import android.view.View; public class Activity extends Context { protected void onCreate(Bundle b){} public void setContentView(View v){} public void finish(){} }""",
        "android/os/Bundle.java": """package android.os; public class Bundle {}""",
        "android/os/Build.java": """package android.os; public class Build { public static String MANUFACTURER,MODEL; public static String[] SUPPORTED_ABIS; public static class VERSION { public static String RELEASE; public static int SDK_INT; } }""",
        "android/view/View.java": """package android.view; import android.content.Context; public class View { public View(Context c){} public interface OnClickListener { void onClick(View v); } public void setOnClickListener(OnClickListener l){} }""",
        "android/widget/TextView.java": """package android.widget; import android.content.Context; import android.view.View; public class TextView extends View { public TextView(Context c){super(c);} public void setText(CharSequence s){} public void setTextSize(float s){} public void setTextColor(int c){} public void setPadding(int a,int b,int c,int d){} }""",
        "android/widget/Button.java": """package android.widget; import android.content.Context; public class Button extends TextView { public Button(Context c){super(c);} }""",
        "android/widget/LinearLayout.java": """package android.widget; import android.content.Context; import android.view.View; public class LinearLayout extends View { public static final int VERTICAL=1; public LinearLayout(Context c){super(c);} public void setOrientation(int o){} public void setPadding(int a,int b,int c,int d){} public void setBackgroundColor(int c){} public void addView(View v){} }""",
        "android/widget/ScrollView.java": """package android.widget; import android.content.Context; import android.view.View; public class ScrollView extends View { public ScrollView(Context c){super(c);} public void addView(View v){} }""",
        "android/widget/Switch.java": """package android.widget; import android.content.Context; public class Switch extends TextView { public Switch(Context c){super(c);} public void setChecked(boolean b){} public boolean isChecked(){return false;} public void setOnCheckedChangeListener(OnCheckedChangeListener l){} public interface OnCheckedChangeListener { void onCheckedChanged(Switch b,boolean checked); } }""",
        "android/widget/SeekBar.java": """package android.widget; import android.content.Context; public class SeekBar extends TextView { public SeekBar(Context c){super(c);} public void setMax(int m){} public void setProgress(int p){} public void setOnSeekBarChangeListener(OnSeekBarChangeListener l){} public interface OnSeekBarChangeListener { void onProgressChanged(SeekBar s,int p,boolean u); void onStartTrackingTouch(SeekBar s); void onStopTrackingTouch(SeekBar s); } }""",
    }
    files = []
    for rel, body in stubs.items():
        path = Path(tmp) / "stubs" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        files.append(str(path))
    classes = Path(tmp) / "classes"
    classes.mkdir()
    java = subprocess.run(["javac", "-Xlint:all", "-Werror", "-d", str(classes), *files,
                           str(app / "SettingsActivity.java")],
                          text=True, capture_output=True)
    if java.stdout:
        print(java.stdout, end="")
    if java.returncode:
        print(java.stderr, file=sys.stderr, end="")
        raise SystemExit(java.returncode)
    print("PASS: generated SettingsActivity.java compiles against Android API test stubs.")
    if actual_settings is not None:
        if not actual_settings.is_file():
            raise SystemExit(f"generated SettingsActivity.java not found: {actual_settings}")
        actual_result = subprocess.run(
            ["javac", "-Xlint:all", "-Werror", "-d", str(classes), *files, str(actual_settings)],
            text=True, capture_output=True)
        if actual_result.stdout:
            print(actual_result.stdout, end="")
        if actual_result.returncode:
            print(actual_result.stderr, file=sys.stderr, end="")
            raise SystemExit(actual_result.returncode)
        print("PASS: actual patched upstream SettingsActivity.java compiles against Android API test stubs.")


    print("PASS: persisted Vulkan preferences generate bounded runtime arguments.")
