#!/usr/bin/env python3
"""Localize the upstream Android setup screen to Brazilian Portuguese."""
from pathlib import Path
import sys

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
for old, new in translations.items():
    s = s.replace(old, new)
s = s.replace("box.setBackgroundColor(Color.rgb(16, 20, 24));",
              "box.setBackgroundColor(Color.rgb(8, 12, 22));")
s = s.replace('TextView title = text("GTA V RECOMP — MALI EDITION", 24);',
              'TextView title = text("GTA V RECOMP", 26);\n        title.setTextColor(Color.rgb(105, 255, 80));')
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
            sm.setDynamicShortcuts(java.util.Arrays.asList(info, supportInfo));"""
)
setup.write_text(s, encoding="utf-8")

b = service.read_text(encoding="utf-8")
b = b.replace('NotificationChannel(CHANNEL, "Setup",', 'NotificationChannel(CHANNEL, "Configuração do jogo",')
b = b.replace('.setContentTitle("GTA V setup")', '.setContentTitle("GTA V Recomp — configuração")')
b = b.replace('.setContentText("Installing and building the game...")', '.setContentText("Instalando os arquivos e compilando o jogo...")')
service.write_text(b, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
m = m.replace('android:label="GTA V Recomp"', 'android:label="GTA V Recomp — Mali Edition"')
activity = """        <activity android:name="com.gtavrecomp.app.SupportActivity" android:exported="false" />
"""
if "com.gtavrecomp.app.SupportActivity" not in m:
    m = m.replace("        <service", activity + "        <service", 1)
manifest.write_text(m, encoding="utf-8")

support = app / "java/com/gtavrecomp/app/SupportActivity.java"
support.write_text(package com.gtavrecomp.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.ActivityManager;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;

/** Offline-first support hub: no data is uploaded without an explicit user share action. */
public class SupportActivity extends Activity {
    private static final int GREEN = Color.rgb(105, 255, 80);
    private File home() { return getExternalFilesDir(null); }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.BLACK);
        getWindow().setNavigationBarColor(Color.BLACK);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(24, 24, 24, 24);
        root.setBackgroundColor(Color.rgb(8, 12, 22));
        TextView title = new TextView(this);
        title.setText("SUPORTE E COMUNIDADE"); title.setTextColor(GREEN); title.setTextSize(22);
        root.addView(title);
        TextView intro = new TextView(this);
        intro.setText("Ajude a melhorar o GTA V Recomp — Mali Edition.");
        intro.setTextColor(Color.WHITE); intro.setTextSize(15); intro.setPadding(0, 12, 0, 18);
        root.addView(intro);
        add(root, "Guia rápido", () -> info("Guia rápido", "Mantenha espaço livre e o aparelho carregando durante a compilação. Use seus próprios arquivos do jogo."));
        add(root, "Tutoriais", () -> info("Tutoriais", "Os tutoriais serão publicados conforme os procedimentos forem validados."));
        add(root, "Enviar relatório de erro", () -> compose("Relatório de erro", "Descreva o erro, a etapa e o que você estava fazendo."));
        add(root, "Enviar dica ou sugestão", () -> compose("Dica ou sugestão", "Conte sua ideia para melhorar o aplicativo."));
        add(root, "Avaliar o projeto", () -> compose("Avaliação", "Dê uma nota de 1 a 5 e conte sua experiência."));
        add(root, "Compartilhar diagnóstico e logs", this::shareDiagnostics);
        TextView privacy = new TextView(this);
        privacy.setText("Privacidade: nada é enviado automaticamente. Você revisa o conteúdo antes de compartilhar. Remova informações pessoais, se houver.");
        privacy.setTextColor(Color.LTGRAY); privacy.setTextSize(12); privacy.setPadding(0, 20, 0, 0);
        root.addView(privacy);
        ScrollView scroll = new ScrollView(this); scroll.addView(root); setContentView(scroll);
    }
    private void add(LinearLayout root, String label, Runnable action) {
        Button b = new Button(this); b.setText(label); b.setOnClickListener(v -> action.run()); root.addView(b);
    }
    private void info(String title, String message) {
        new AlertDialog.Builder(this).setTitle(title).setMessage(message).setPositiveButton("Entendi", null).show();
    }
    private void compose(String title, String hint) {
        EditText input = new EditText(this); input.setHint(hint); input.setTextColor(Color.WHITE);
        input.setHintTextColor(Color.LTGRAY); input.setMinLines(4); input.setGravity(48);
        new AlertDialog.Builder(this).setTitle(title).setView(input).setNegativeButton("Cancelar", null)
            .setPositiveButton("Revisar e compartilhar", (d, w) -> previewAndShare(title, input.getText().toString(), false)).show();
    }
    private String deviceInfo() {
        String version = "desconhecida";
        try { PackageInfo p = getPackageManager().getPackageInfo(getPackageName(), 0); version = p.versionName; } catch (Exception ignored) { }
        ActivityManager.MemoryInfo mem = new ActivityManager.MemoryInfo();
        ((ActivityManager)getSystemService(ACTIVITY_SERVICE)).getMemoryInfo(mem);
        boolean vk = getPackageManager().hasSystemFeature("android.hardware.vulkan.version");
        return "=== DIAGNÓSTICO ===\nFabricante/modelo: " + Build.MANUFACTURER + " / " + Build.MODEL +
            "\nAndroid: " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")" +
            "\nABIs: " + java.util.Arrays.toString(Build.SUPPORTED_ABIS) +
            "\nMemória disponível: " + (mem.availMem / (1024 * 1024)) + " MB" +
            "\nMemória baixa: " + mem.lowMemory + "\nRecurso Vulkan declarado: " + vk +
            "\nVersão do app: " + version + "\n";
    }
    private String readTail(File file, int maxChars) {
        if (file == null || !file.isFile()) return "\n[Log não encontrado]\n";
        StringBuilder out = new StringBuilder();
        try (BufferedReader r = new BufferedReader(new FileReader(file))) {
            String line; while ((line = r.readLine()) != null) {
                out.append(line).append('\n');
                if (out.length() > maxChars) out.delete(0, out.length() - maxChars);
            }
        } catch (Exception e) { return "\n[Não foi possível ler " + file.getName() + "]\n"; }
        return "\n=== " + file.getName() + " (trecho final) ===\n" + out;
    }
    private void shareDiagnostics() {
        String report = deviceInfo() +
            readTail(new File(home(), "logs/gtav.log"), 40000) +
            readTail(new File(home(), "data/logs/install.log"), 16000) +
            readTail(new File(home(), "logs/install.log"), 16000);
        previewAndShare("Diagnóstico e logs", report, true);
    }
    private void previewAndShare(String title, String body, boolean diagnostics) {
        String content = "GTA V Recomp — Mali Edition\n" + title + "\n\n" + body;
        if (diagnostics) content += "\nAviso: os logs podem conter caminhos locais. Revise antes de compartilhar.";
        new AlertDialog.Builder(this).setTitle("Revisar antes de enviar").setMessage(content)
            .setNegativeButton("Voltar", null)
            .setNeutralButton("Copiar", (d, w) -> {
                android.content.ClipboardManager cb = (android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);
                cb.setPrimaryClip(android.content.ClipData.newPlainText(title, content));
                info("Copiado", "O conteúdo foi copiado.");
            })
            .setPositiveButton("Compartilhar", (d, w) -> {
                Intent send = new Intent(Intent.ACTION_SEND); send.setType("text/plain");
                send.putExtra(Intent.EXTRA_SUBJECT, "[GTA V Recomp Mali] " + title);
                send.putExtra(Intent.EXTRA_TEXT, content);
                startActivity(Intent.createChooser(send, "Compartilhar relatório"));
            }).show();
    }
support = app / "java/com/gtavrecomp/app/SupportActivity.java"
support.write_text("package com.gtavrecomp.app;\nimport android.app.Activity;\nimport android.app.AlertDialog;\nimport android.app.ActivityManager;\nimport android.content.Intent;\nimport android.content.pm.PackageInfo;\nimport android.graphics.Color;\nimport android.os.Build;\nimport android.os.Bundle;\nimport android.widget.Button;\nimport android.widget.EditText;\nimport android.widget.LinearLayout;\nimport android.widget.ScrollView;\nimport android.widget.TextView;\nimport java.io.BufferedReader;\nimport java.io.File;\nimport java.io.FileReader;\n\n/** Offline-first support hub: nothing is uploaded without an explicit share action. */\npublic class SupportActivity extends Activity {\n    private static final int GREEN = Color.rgb(105, 255, 80);\n    private File home() { return getExternalFilesDir(null); }\n    @Override public void onCreate(Bundle state) {\n        super.onCreate(state);\n        getWindow().setStatusBarColor(Color.BLACK);\n        getWindow().setNavigationBarColor(Color.BLACK);\n        LinearLayout root = new LinearLayout(this);\n        root.setOrientation(LinearLayout.VERTICAL); root.setPadding(24,24,24,24);\n        root.setBackgroundColor(Color.rgb(8,12,22));\n        TextView title = new TextView(this); title.setText(\"SUPORTE E COMUNIDADE\");\n        title.setTextColor(GREEN); title.setTextSize(22); root.addView(title);\n        TextView intro = new TextView(this); intro.setText(\"Ajude a melhorar o GTA V Recomp — Mali Edition.\");\n        intro.setTextColor(Color.WHITE); intro.setTextSize(15); intro.setPadding(0,12,0,18); root.addView(intro);\n        add(root,\"Guia rápido\",() -> info(\"Guia rápido\",\"Mantenha espaço livre e o aparelho carregando durante a compilação. Use seus próprios arquivos do jogo.\"));\n        add(root,\"Tutoriais\",() -> info(\"Tutoriais\",\"Os tutoriais serão publicados conforme os procedimentos forem validados.\"));\n        add(root,\"Enviar relatório de erro\",() -> compose(\"Relatório de erro\",\"Descreva o erro, a etapa e o que você estava fazendo.\"));\n        add(root,\"Enviar dica ou sugestão\",() -> compose(\"Dica ou sugestão\",\"Conte sua ideia para melhorar o aplicativo.\"));\n        add(root,\"Avaliar o projeto\",() -> compose(\"Avaliação\",\"Dê uma nota de 1 a 5 e conte sua experiência.\"));\n        add(root,\"Compartilhar diagnóstico e logs\",this::shareDiagnostics);\n        TextView privacy = new TextView(this);\n        privacy.setText(\"Privacidade: nada é enviado automaticamente. Você revisa o conteúdo antes de compartilhar. Remova informações pessoais, se houver.\");\n        privacy.setTextColor(Color.LTGRAY); privacy.setTextSize(12); privacy.setPadding(0,20,0,0); root.addView(privacy);\n        ScrollView scroll = new ScrollView(this); scroll.addView(root); setContentView(scroll);\n    }\n    private void add(LinearLayout root,String label,Runnable action) {\n        Button b = new Button(this); b.setText(label); b.setOnClickListener(v -> action.run()); root.addView(b);\n    }\n    private void info(String title,String message) {\n        new AlertDialog.Builder(this).setTitle(title).setMessage(message).setPositiveButton(\"Entendi\",null).show();\n    }\n    private void compose(String title,String hint) {\n        EditText input = new EditText(this); input.setHint(hint); input.setTextColor(Color.WHITE);\n        input.setHintTextColor(Color.LTGRAY); input.setMinLines(4); input.setGravity(48);\n        new AlertDialog.Builder(this).setTitle(title).setView(input).setNegativeButton(\"Cancelar\",null)\n            .setPositiveButton(\"Revisar e compartilhar\",(d,w) -> previewAndShare(title,input.getText().toString(),false)).show();\n    }\n    private String deviceInfo() {\n        String version=\"desconhecida\";\n        try { PackageInfo p=getPackageManager().getPackageInfo(getPackageName(),0); version=p.versionName; } catch(Exception ignored) {}\n        ActivityManager.MemoryInfo mem=new ActivityManager.MemoryInfo();\n        ((ActivityManager)getSystemService(ACTIVITY_SERVICE)).getMemoryInfo(mem);\n        boolean vk=getPackageManager().hasSystemFeature(\"android.hardware.vulkan.version\");\n        return \"=== DIAGNÓSTICO ===\\nFabricante/modelo: \"+Build.MANUFACTURER+\" / \"+Build.MODEL+\n            \"\\nAndroid: \"+Build.VERSION.RELEASE+\" (API \"+Build.VERSION.SDK_INT+\")\"+\n            \"\\nABIs: \"+java.util.Arrays.toString(Build.SUPPORTED_ABIS)+\n            \"\\nMemória disponível: \"+(mem.availMem/(1024*1024))+\" MB\"+\n            \"\\nMemória baixa: \"+mem.lowMemory+\"\\nRecurso Vulkan declarado: \"+vk+\n            \"\\nVersão do app: \"+version+\"\\n\";\n    }\n    private String readTail(File file,int maxChars) {\n        if(file==null || !file.isFile()) return \"\\n[Log não encontrado]\\n\";\n        StringBuilder out=new StringBuilder();\n        try(BufferedReader r=new BufferedReader(new FileReader(file))) {\n            String line; while((line=r.readLine())!=null) {\n                out.append(line).append('\\n');\n                if(out.length()>maxChars) out.delete(0,out.length()-maxChars);\n            }\n        } catch(Exception e) { return \"\\n[Não foi possível ler \"+file.getName()+\"]\\n\"; }\n        return \"\\n=== \"+file.getName()+\" (trecho final) ===\\n\"+out;\n    }\n    private void shareDiagnostics() {\n        String report=deviceInfo()+readTail(new File(home(),\"logs/gtav.log\"),40000)+\n            readTail(new File(home(),\"data/logs/install.log\"),16000)+\n            readTail(new File(home(),\"logs/install.log\"),16000);\n        previewAndShare(\"Diagnóstico e logs\",report,true);\n    }\n    private void previewAndShare(String title,String body,boolean diagnostics) {\n        String content=\"GTA V Recomp — Mali Edition\\n\"+title+\"\\n\\n\"+body;\n        if(diagnostics) content+=\"\\nAviso: logs podem conter caminhos locais. Revise antes de compartilhar.\";\n        new AlertDialog.Builder(this).setTitle(\"Revisar antes de enviar\").setMessage(content)\n            .setNegativeButton(\"Voltar\",null)\n            .setNeutralButton(\"Copiar\",(d,w) -> {\n                android.content.ClipboardManager cb=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);\n                cb.setPrimaryClip(android.content.ClipData.newPlainText(title,content)); info(\"Copiado\",\"O conteúdo foi copiado.\");\n            })\n            .setPositiveButton(\"Compartilhar\",(d,w) -> {\n                Intent send=new Intent(Intent.ACTION_SEND); send.setType(\"text/plain\");\n                send.putExtra(Intent.EXTRA_SUBJECT,\"[GTA V Recomp Mali] \"+title);\n                send.putExtra(Intent.EXTRA_TEXT,content);\n                startActivity(Intent.createChooser(send,\"Compartilhar relatório\"));\n            }).show();\n    }\n}", encoding="utf-8")
print("Brazilian Portuguese UI and offline support hub applied.")
