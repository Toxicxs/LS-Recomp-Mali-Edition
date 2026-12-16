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
setup.write_text(s, encoding="utf-8")

b = service.read_text(encoding="utf-8")
b = b.replace('NotificationChannel(CHANNEL, "Setup",', 'NotificationChannel(CHANNEL, "Configuração do jogo",')
b = b.replace('.setContentTitle("GTA V setup")', '.setContentTitle("GTA V Recomp — configuração")')
b = b.replace('.setContentText("Installing and building the game...")', '.setContentText("Instalando os arquivos e compilando o jogo...")')
service.write_text(b, encoding="utf-8")

m = manifest.read_text(encoding="utf-8")
m = m.replace('android:label="GTA V Recomp"', 'android:label="GTA V Recomp — Mali Edition"')
manifest.write_text(m, encoding="utf-8")
print("Brazilian Portuguese UI localization applied.")
