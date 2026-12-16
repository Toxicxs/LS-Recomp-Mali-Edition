#!/usr/bin/env python3
"""Localize the upstream Android setup screen to Brazilian Portuguese."""
from pathlib import Path
import sys
import re


def translate_java_string_literals(source: str, translations: dict[str, str]) -> str:
    """Translate visible Java string contents without changing identifiers or code."""
    def replace_literal(match):
        literal = match.group(0)
        value = literal[1:-1]
        for old, new in translations.items():
            value = value.replace(old, new)
        return '"' + value + '"'

    return re.sub(r'"[^"\\]*(?:\\.[^"\\]*)*"', replace_literal, source)

if len(sys.argv) != 2:
    raise SystemExit("usage: apply-android-ptbr-ui.py SOURCE_ROOT")
app = Path(sys.argv[1]) / "tools/android/app"
setup = app / "java/com/gtavrecomp/app/SetupActivity.java"
service = app / "java/com/gtavrecomp/app/BuildService.java"
manifest = app / "AndroidManifest.xml"

s = setup.read_text(encoding="utf-8")
translations = {
    "GTA V (Xbox 360 recompilation)": "GTA V RECOMP — MALI EDITION",
    "This app contains no game. It installs your own copy, the same way the PC ": "Este aplicativo não inclui o jogo. Ele instala sua própria cópia, como na versão para PC: ",
    "version does: copy your disc images and title update to this phone (for example to ": "copie as imagens dos discos e a atualização para este celular (por exemplo, para a pasta ",
    "Download), choose them below and press Install. The game files are copied and checked ": "Download), selecione os arquivos abaixo e toque em Instalar. Os arquivos serão copiados e verificados ",
    "(about 16 GB), then the game is recompiled and built on this phone (about 30 to 60 ": "(cerca de 16 GB); depois, o jogo será recompilado no próprio celular (cerca de 30 a 60 ",
    "minutes: keep the phone plugged in; you can switch apps, the build carries on). The ": "minutos: mantenha o celular conectado ao carregador. Você pode alternar de aplicativo; a compilação continuará). ",
    "first minutes of play are slower while the shaders are translated.": "Os primeiros minutos de jogo podem apresentar lentidão enquanto os shaders são traduzidos.",
    "Short on space? Copy the game files from a PC install instead of the discs: open this ": "Pouco espaço? Em vez dos discos, copie os arquivos de uma instalação do PC: abra este ",
    "app once, then copy the folders game, update and user from the data folder of your PC ": "aplicativo uma vez e copie as pastas game, update e user da pasta data da instalação do PC ",
    "install into ": "para ",
    " (by USB) and press Install without choosing ": " (via USB). Depois, toque em Instalar sem selecionar ",
    "anything. That needs about 16 GB instead of about 40.": "nenhum arquivo. Assim, são necessários cerca de 16 GB em vez de 40 GB.",
    "Disc 1 (Install) image": "Disco 1 — Instalação (ISO)",
    "Disc 2 (Play) image": "Disco 2 — Jogo (ISO)",
    "Title Update 27 (tu00000009_00000000)": "Atualização 27 (TU27)",
    "Choose...": "Selecionar arquivo",
    "Install": "Instalar e compilar",
    "not chosen": "não selecionado",
    "(game files installed)": "(arquivos instalados)",
    "(not needed: copied game files found)": "(dispensável: arquivos do PC encontrados)",
    "Ready.": "Pronto para iniciar.",
    " Press Install.": " Toque em Instalar e compilar.",
    "Game files copied from a PC found: press Install to check them.": "Arquivos copiados do PC encontrados. Toque em Instalar e compilar para verificá-los.",
    "Game files not installed yet.": "Os arquivos do jogo ainda não foram instalados.",
    "Cancel": "Cancelar",
    "Cancelling...": "Cancelando...",
    "Cancelled. Install again to continue where it stopped.": "Operação cancelada. Toque em Instalar e compilar para continuar depois.",
    "Stopped.": "Processo interrompido.",
    "Setup stopped": "Configuração interrompida",
    "Choose ": "Selecione ",
    "Could not open ": "Não foi possível abrir ",
    "Unpacking the build tools...": "Preparando as ferramentas de compilação...",
    "Game built.": "Jogo compilado com sucesso.",
    "Run setup again": "Abrir configuração novamente",
    "Yes": "Sim",
    "No": "Não",
    "OK": "Entendi",
}
s = translate_java_string_literals(s, translations)
s = s.replace("box.setBackgroundColor(Color.rgb(16, 20, 24));",
              "box.setBackgroundColor(Color.rgb(8, 12, 22));")

s = s.replace("getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);",
              "if (prefs.getBoolean(\"keep_screen_on_menu\", true)) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);")
s = s.replace("        box.addView(log);",
              "        log.setVisibility(prefs.getBoolean(\"show_technical_log\", false) ? View.VISIBLE : View.GONE);\n        box.addView(log);")
resume = """    @Override
    protected void onResume() {
        super.onResume();
        if (prefs != null) {
            if (prefs.getBoolean(\"keep_screen_on_menu\", true))
                getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            else
                getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            if (log != null)
                log.setVisibility(prefs.getBoolean(\"show_technical_log\", false) ? View.VISIBLE : View.GONE);
        }
    }

"""
s = s.replace('    private static final String EXTRA_SETUP = \"com.gtavrecomp.app.SETUP\";',
              resume + '    private static final String EXTRA_SETUP = \"com.gtavrecomp.app.SETUP\";')

old_title = 'TextView title = text("GTA V RECOMP — MALI EDITION", 24);\n        box.addView(title);'
new_title = 'TextView title = text("GTA V RECOMP", 26);\n        title.setTextColor(Color.rgb(105, 255, 80));\n        box.addView(title);\n        Button settingsButton = new Button(this);\n        settingsButton.setText("Configurações");\n        settingsButton.setOnClickListener(v -> startActivity(new Intent(this, SettingsActivity.class)));\n        box.addView(settingsButton);\n        Button supportButton = new Button(this);\n        supportButton.setText("Suporte e comunidade");\n        supportButton.setOnClickListener(v -> startActivity(new Intent(this, SupportActivity.class)));\n        box.addView(supportButton);'
if old_title not in s:
    raise SystemExit("SetupActivity title insertion point was not found")
s = s.replace(old_title, new_title, 1)
s = s.replace('install.setText("Instalar e compilar");',
              'install.setText(busy ? "Cancelar" : "INSTALAR E COMPILAR");')
s = s.replace('pickedText[i] = text("", 13);',
              'pickedText[i] = text("Nenhum arquivo selecionado", 13);')
s = s.replace(
    "            sm.setDynamicShortcuts(java.util.Collections.singletonList(info));",
    """            Intent supportIntent = new Intent(this, SupportActivity.class);
            android.content.pm.ShortcutInfo supportInfo =
                new android.content.pm.ShortcutInfo.Builder(this, "support")
                    .setShortLabel("Suporte").setLongLabel("Suporte e comunidade")
                    .setIntent(supportIntent).build();
            android.content.pm.ShortcutInfo settingsInfo =
                new android.content.pm.ShortcutInfo.Builder(this, "settings")
                    .setShortLabel("Configurações").setLongLabel("Configurações do aplicativo")
                    .setIntent(new Intent(this, SettingsActivity.class)).build();
            sm.setDynamicShortcuts(java.util.Arrays.asList(info, supportInfo, settingsInfo));"""
)
setup.write_text(s, encoding="utf-8")

b = service.read_text(encoding="utf-8")
b = b.replace('NotificationChannel(CHANNEL, "Setup",', 'NotificationChannel(CHANNEL, "Configuração do jogo",')
b = b.replace('.setContentTitle("GTA V setup")', '.setContentTitle("GTA V Recomp — configuração")')
b = b.replace('.setContentText("Installing and building the game...")', '.setContentText("Instalando os arquivos e compilando o jogo...")')
service.write_text(b, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
m = m.replace('android:label="GTA V Recomp"', 'android:label="GTA V Recomp — Mali Edition"')
activity = """        <activity android:name="com.gtavrecomp.app.SettingsActivity" android:exported="false" />
        <activity android:name="com.gtavrecomp.app.SupportActivity" android:exported="false" />
"""
# Register each generated screen independently. Checking only SupportActivity
# could silently omit SettingsActivity when support was already present upstream.
if "com.gtavrecomp.app.SettingsActivity" not in m:
    settings_activity = '        <activity android:name="com.gtavrecomp.app.SettingsActivity" android:exported="false" />\\n'
    if "        <service" not in m:
        raise SystemExit("Manifest service insertion point was not found")
    m = m.replace("        <service", settings_activity + "        <service", 1)
if "com.gtavrecomp.app.SupportActivity" not in m:
    support_activity = '        <activity android:name="com.gtavrecomp.app.SupportActivity" android:exported="false" />\\n'
    if "        <service" not in m:
        raise SystemExit("Manifest service insertion point was not found")
    m = m.replace("        <service", support_activity + "        <service", 1)
manifest.write_text(m, encoding="utf-8")

support = app / "java/com/gtavrecomp/app/SupportActivity.java"
support.write_text("package com.gtavrecomp.app;\nimport android.app.Activity;\nimport android.app.AlertDialog;\nimport android.app.ActivityManager;\nimport android.content.Intent;\nimport android.content.pm.PackageInfo;\nimport android.graphics.Color;\nimport android.os.Build;\nimport android.os.Bundle;\nimport android.widget.Button;\nimport android.widget.EditText;\nimport android.widget.LinearLayout;\nimport android.widget.ScrollView;\nimport android.widget.TextView;\nimport java.io.File;\nimport java.io.RandomAccessFile;\nimport java.nio.charset.StandardCharsets;\n\n/** Offline-first support hub: nothing is uploaded without an explicit share action. */\npublic class SupportActivity extends Activity {\n    private static final int GREEN = Color.rgb(105, 255, 80);\n    private File home() { return getExternalFilesDir(null); }\n    @Override public void onCreate(Bundle state) {\n        super.onCreate(state);\n        getWindow().setStatusBarColor(Color.BLACK);\n        getWindow().setNavigationBarColor(Color.BLACK);\n        LinearLayout root = new LinearLayout(this);\n        root.setOrientation(LinearLayout.VERTICAL); root.setPadding(24,24,24,24);\n        root.setBackgroundColor(Color.rgb(8,12,22));\n        TextView title = new TextView(this); title.setText(\"SUPORTE E COMUNIDADE\");\n        title.setTextColor(GREEN); title.setTextSize(22); root.addView(title);\n        TextView intro = new TextView(this); intro.setText(\"Ajude a melhorar o GTA V Recomp — Mali Edition.\");\n        intro.setTextColor(Color.WHITE); intro.setTextSize(15); intro.setPadding(0,12,0,18); root.addView(intro);\n        add(root,\"Guia rápido\",() -> info(\"Guia rápido\",\"Mantenha espaço livre e o aparelho carregando durante a compilação. Use seus próprios arquivos do jogo.\"));\n        add(root,\"Tutoriais\",() -> info(\"Tutoriais\",\"Os tutoriais serão publicados conforme os procedimentos forem validados.\"));\n        add(root,\"Enviar relatório de erro\",() -> compose(\"Relatório de erro\",\"Descreva o erro, a etapa e o que você estava fazendo.\"));\n        add(root,\"Enviar dica ou sugestão\",() -> compose(\"Dica ou sugestão\",\"Conte sua ideia para melhorar o aplicativo.\"));\n        add(root,\"Avaliar o projeto\",() -> compose(\"Avaliação\",\"Dê uma nota de 1 a 5 e conte sua experiência.\"));\n        add(root,\"Compartilhar diagnóstico e logs\",this::shareDiagnostics);\n        TextView privacy = new TextView(this);\n        privacy.setText(\"Privacidade: nada é enviado automaticamente. Você revisa o conteúdo antes de compartilhar. Remova informações pessoais, se houver.\");\n        privacy.setTextColor(Color.LTGRAY); privacy.setTextSize(12); privacy.setPadding(0,20,0,0); root.addView(privacy);\n        ScrollView scroll = new ScrollView(this); scroll.addView(root); setContentView(scroll);\n    }\n    private void add(LinearLayout root,String label,Runnable action) {\n        Button b = new Button(this); b.setText(label); b.setOnClickListener(v -> action.run()); root.addView(b);\n    }\n    private void info(String title,String message) {\n        new AlertDialog.Builder(this).setTitle(title).setMessage(message).setPositiveButton(\"Entendi\",null).show();\n    }\n    private void compose(String title,String hint) {\n        EditText input = new EditText(this); input.setHint(hint); input.setTextColor(Color.WHITE);\n        input.setHintTextColor(Color.LTGRAY); input.setMinLines(4); input.setGravity(48);\n        new AlertDialog.Builder(this).setTitle(title).setView(input).setNegativeButton(\"Cancelar\",null)\n            .setPositiveButton(\"Revisar e compartilhar\",(d,w) -> previewAndShare(title,input.getText().toString(),false)).show();\n    }\n    private String deviceInfo() {\n        String version=\"desconhecida\";\n        try { PackageInfo p=getPackageManager().getPackageInfo(getPackageName(),0); version=p.versionName; } catch(Exception ignored) {}\n        ActivityManager.MemoryInfo mem=new ActivityManager.MemoryInfo();\n        ((ActivityManager)getSystemService(ACTIVITY_SERVICE)).getMemoryInfo(mem);\n        boolean vk=getPackageManager().hasSystemFeature(\"android.hardware.vulkan.version\");\n        return \"=== DIAGNÓSTICO ===\\nFabricante/modelo: \"+Build.MANUFACTURER+\" / \"+Build.MODEL+\n            \"\\nAndroid: \"+Build.VERSION.RELEASE+\" (API \"+Build.VERSION.SDK_INT+\")\"+\n            \"\\nABIs: \"+java.util.Arrays.toString(Build.SUPPORTED_ABIS)+\n            \"\\nMemória disponível: \"+(mem.availMem/(1024*1024))+\" MB\"+\n            \"\\nMemória baixa: \"+mem.lowMemory+\"\\nRecurso Vulkan declarado: \"+vk+\n            \"\\nVersão do app: \"+version+\"\\n\";\n    }\n    private String readTail(File file,int maxChars) {\n        if(file==null || !file.isFile()) return \"\\n[Log não encontrado]\\n\";\n        try(RandomAccessFile r=new RandomAccessFile(file,\"r\")) {\n            long length=r.length();\n            long byteLimit=Math.max(4096L,(long)maxChars*4L);\n            long start=Math.max(0L,length-byteLimit);\n            r.seek(start);\n            int count=(int)(length-start);\n            byte[] bytes=new byte[count];\n            r.readFully(bytes);\n            String tail=new String(bytes,StandardCharsets.UTF_8);\n            if(start>0) {\n                int newline=tail.indexOf('\\n');\n                if(newline>=0) tail=tail.substring(newline+1);\n            }\n            if(tail.length()>maxChars) tail=tail.substring(tail.length()-maxChars);\n            return \"\\n=== \"+file.getName()+\" (trecho final) ===\\n\"+tail;\n        } catch(Exception e) { return \"\\n[Não foi possível ler \"+file.getName()+\"]\\n\"; }\n    }\n    private void shareDiagnostics() {\n        String report=deviceInfo()+readTail(new File(home(),\"logs/gtav.log\"),40000)+\n            readTail(new File(home(),\"data/logs/install.log\"),16000)+\n            readTail(new File(home(),\"logs/install.log\"),16000);\n        previewAndShare(\"Diagnóstico e logs\",report,true);\n    }\n    private void previewAndShare(String title,String body,boolean diagnostics) {\n        String contentDraft=\"GTA V Recomp — Mali Edition\\n\"+title+\"\\n\\n\"+body;\n        final String content=diagnostics\n            ? contentDraft+\"\\nAviso: logs podem conter caminhos locais. Revise antes de compartilhar.\"\n            : contentDraft;\n        new AlertDialog.Builder(this).setTitle(\"Revisar antes de enviar\").setMessage(content)\n            .setNegativeButton(\"Voltar\",null)\n            .setNeutralButton(\"Copiar\",(d,w) -> {\n                android.content.ClipboardManager cb=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);\n                cb.setPrimaryClip(android.content.ClipData.newPlainText(title,content)); info(\"Copiado\",\"O conteúdo foi copiado.\");\n            })\n            .setPositiveButton(\"Compartilhar\",(d,w) -> {\n                Intent send=new Intent(Intent.ACTION_SEND); send.setType(\"text/plain\");\n                send.putExtra(Intent.EXTRA_SUBJECT,\"[GTA V Recomp Mali] \"+title);\n                send.putExtra(Intent.EXTRA_TEXT,content);\n                startActivity(Intent.createChooser(send,\"Compartilhar relatório\"));\n            }).show();\n    }\n}", encoding="utf-8")

settings = app / "java/com/gtavrecomp/app/SettingsActivity.java"
settings.write_text("""package com.gtavrecomp.app;
import android.app.Activity;
import android.os.Build;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;

/** Persisted app settings; renderer controls are omitted until connected to Vulkan. */
public class SettingsActivity extends Activity {
    private android.content.SharedPreferences prefs;
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("setup", MODE_PRIVATE);
        int pad = (int)(18 * getResources().getDisplayMetrics().density);
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(pad, pad, pad, pad);
        page.setBackgroundColor(0xff080c16);
        TextView title = new TextView(this);
        title.setText("CONFIGURAÇÕES");
        title.setTextSize(25);
        title.setTextColor(0xff69ff50);
        page.addView(title);
        TextView subtitle = new TextView(this);
        subtitle.setText("Personalize o comportamento do aplicativo.");
        subtitle.setTextColor(0xffffffff);
        page.addView(subtitle);
        addSwitch(page, "Manter tela ligada no menu",
            "Evita que a tela apague enquanto você estiver nesta área do aplicativo.",
            "keep_screen_on_menu", true);
        addSwitch(page, "Mostrar informações técnicas",
            "Exibe as mensagens técnicas da instalação e compilação na tela inicial.",
            "show_technical_log", false);
        TextView device = new TextView(this);
        device.setText("\\nINFORMAÇÕES DO DISPOSITIVO\\nFabricante: " + Build.MANUFACTURER
            + "\\nModelo: " + Build.MODEL + "\\nAndroid: " + Build.VERSION.RELEASE
            + " (API " + Build.VERSION.SDK_INT + ")\\nArquiteturas: "
            + java.util.Arrays.toString(Build.SUPPORTED_ABIS));
        device.setTextColor(0xffd7e2d4);
        device.setTextSize(13);
        device.setPadding(0, pad, 0, pad);
        page.addView(device);
        TextView note = new TextView(this);
        note.setText("GRÁFICOS E DESEMPENHO\\nAs opções avançadas de Vulkan, resolução e limite de FPS serão adicionadas quando estiverem conectadas ao motor do jogo. Nenhum ajuste fictício será exibido.");
        note.setTextColor(0xffb8c5b5);
        note.setTextSize(13);
        page.addView(note);
        Button back = new Button(this);
        back.setText("VOLTAR");
        back.setOnClickListener(v -> finish());
        page.addView(back);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(page);
        setContentView(scroll);
    }
    private void addSwitch(LinearLayout page, String title, String description,
                           String key, boolean defaultValue) {
        TextView label = new TextView(this);
        label.setText(title + "\\n" + description);
        label.setTextColor(0xffffffff);
        label.setTextSize(14);
        label.setPadding(0, 22, 0, 4);
        page.addView(label);
        Switch toggle = new Switch(this);
        toggle.setText("Ativado");
        toggle.setTextColor(0xff69ff50);
        toggle.setChecked(prefs.getBoolean(key, defaultValue));
        toggle.setOnCheckedChangeListener((button, checked) -> {
            prefs.edit().putBoolean(key, checked).apply();
            toggle.setText(checked ? "Ativado" : "Desativado");
        });
        toggle.setText(toggle.isChecked() ? "Ativado" : "Desativado");
        page.addView(toggle);
    }
}
""", encoding="utf-8")

print("Brazilian Portuguese UI and offline support hub applied.")
