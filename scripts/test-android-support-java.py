#!/usr/bin/env python3
"""Compile generated SupportActivity.java against minimal Android API stubs."""
from pathlib import Path
import subprocess, sys, tempfile

if len(sys.argv) != 2:
    raise SystemExit("usage: test-android-support-java.py PATH_TO_SupportActivity.java")
source = Path(sys.argv[1]).resolve()
if not source.is_file():
    raise SystemExit(f"SupportActivity.java not found: {source}")

stubs = {
"android/content/Context.java": """package android.content; import android.content.pm.PackageManager; import java.io.File; public class Context { public static final String ACTIVITY_SERVICE="activity", CLIPBOARD_SERVICE="clipboard"; public Object getSystemService(String n){return null;} public PackageManager getPackageManager(){return null;} public String getPackageName(){return "";} public File getExternalFilesDir(String t){return null;} }""",
"android/app/Activity.java": """package android.app; import android.content.Context; import android.content.Intent; import android.os.Bundle; import android.view.Window; import android.view.View; public class Activity extends Context { public void onCreate(Bundle b){} public Window getWindow(){return null;} public void setContentView(View v){} public void startActivity(Intent intent){} }""",
"android/app/ActivityManager.java": """package android.app; public class ActivityManager { public static class MemoryInfo { public long availMem; public boolean lowMemory; } public void getMemoryInfo(MemoryInfo m){} }""",
"android/app/AlertDialog.java": """package android.app; import android.content.DialogInterface; import android.view.View; public class AlertDialog { public static class Builder { public Builder(android.content.Context c){} public Builder setTitle(String s){return this;} public Builder setMessage(String s){return this;} public Builder setView(View v){return this;} public Builder setPositiveButton(String s,DialogInterface.OnClickListener l){return this;} public Builder setNegativeButton(String s,DialogInterface.OnClickListener l){return this;} public Builder setNeutralButton(String s,DialogInterface.OnClickListener l){return this;} public AlertDialog show(){return null;} } }""",
"android/content/DialogInterface.java": """package android.content; public interface DialogInterface { interface OnClickListener { void onClick(DialogInterface d,int w); } }""",
"android/content/Intent.java": """package android.content; public class Intent { public static final String ACTION_SEND="send", EXTRA_SUBJECT="subject", EXTRA_TEXT="text"; public Intent(Context c,Class<?> k){} public Intent(String a){} public Intent setType(String s){return this;} public Intent putExtra(String k,String v){return this;} public static Intent createChooser(Intent i,String t){return i;} }""",
"android/content/ClipboardManager.java": """package android.content; public class ClipboardManager { public void setPrimaryClip(ClipData d){} }""",
"android/content/ClipData.java": """package android.content; public class ClipData { public static ClipData newPlainText(CharSequence l,CharSequence t){return null;} }""",
"android/content/pm/PackageInfo.java": """package android.content.pm; public class PackageInfo { public String versionName; }""",
"android/content/pm/PackageManager.java": """package android.content.pm; public class PackageManager { public PackageInfo getPackageInfo(String n,int f){return null;} public boolean hasSystemFeature(String f){return false;} }""",
"android/graphics/Color.java": """package android.graphics; public class Color { public static final int BLACK=0,WHITE=0,LTGRAY=0; public static int rgb(int r,int g,int b){return 0;} }""",
"android/os/Build.java": """package android.os; public class Build { public static String MANUFACTURER,MODEL; public static String[] SUPPORTED_ABIS; public static class VERSION { public static String RELEASE; public static int SDK_INT; } }""",
"android/os/Bundle.java": """package android.os; public class Bundle {}""",
"android/view/View.java": """package android.view; import android.content.Context; public class View { public View(Context c){} public interface OnClickListener { void onClick(View v); } public void setOnClickListener(OnClickListener l){} }""",
"android/view/Window.java": """package android.view; public class Window { public void setStatusBarColor(int c){} public void setNavigationBarColor(int c){} }""",
"android/widget/TextView.java": """package android.widget; import android.content.Context; import android.view.View; public class TextView extends View { public TextView(Context c){super(c);} public void setText(CharSequence s){} public void setTextColor(int c){} public void setTextSize(float s){} public void setPadding(int a,int b,int c,int d){} public void setHintTextColor(int c){} }""",
"android/widget/Button.java": """package android.widget; import android.content.Context; public class Button extends TextView { public Button(Context c){super(c);} }""",
"android/widget/EditText.java": """package android.widget; import android.content.Context; public class EditText extends TextView { public EditText(Context c){super(c);} public void setHint(CharSequence s){} public void setMinLines(int n){} public void setGravity(int g){} public CharSequence getText(){return "";} }""",
"android/widget/LinearLayout.java": """package android.widget; import android.content.Context; import android.view.View; public class LinearLayout extends View { public static final int VERTICAL=1; public LinearLayout(Context c){super(c);} public void setOrientation(int o){} public void setPadding(int a,int b,int c,int d){} public void setBackgroundColor(int c){} public void addView(View v){} }""",
"android/widget/ScrollView.java": """package android.widget; import android.content.Context; import android.view.View; public class ScrollView extends View { public ScrollView(Context c){super(c);} public void addView(View v){} }""",
}
with tempfile.TemporaryDirectory(prefix="support-java-check-") as tmp:
    root=Path(tmp); files=[]
    for rel, body in stubs.items():
        p=root/"stubs"/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(body,encoding="utf-8"); files.append(str(p))
    out=root/"classes"; out.mkdir()
    result=subprocess.run(["javac","-Xlint:all","-Werror","-d",str(out),*files,str(source)],text=True,capture_output=True)
    if result.stdout: print(result.stdout,end="")
    if result.returncode:
        print(result.stderr,file=sys.stderr,end=""); raise SystemExit(result.returncode)
    print("PASS: generated SupportActivity.java compiles against Android API test stubs.")
