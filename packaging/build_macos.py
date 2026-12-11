"""Gera o MUD4all.app e o .dmg. Precisa rodar no macOS.

Uso, na pasta do projeto:
    .venv/bin/python packaging/build_macos.py

Resultado: dist/MUD4all.app e dist/MUD4all-<versão>-macOS-AppleSilicon.dmg
(ou -Intel, conforme o processador do Mac que gera).

O programa recebe só uma assinatura local ("ad hoc"), sem a conta de desenvolvedor da Apple:
na primeira abertura o macOS bloqueia, e o jogador libera em Ajustes do Sistema.
"""

from __future__ import annotations

import os
import platform
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

from build_windows import ASSETS, PACKAGING, ROOT, read_version

BUNDLE_ID = "br.com.brmud.mud4all"
APP = ROOT / "dist" / "MUD4all.app"

# Vai dentro do .dmg, ao lado do programa.
README = """MUD4all

PORTUGUÊS
1. Arraste o MUD4all para a pasta Aplicativos (Applications).
2. Abra o MUD4all. O macOS vai avisar que não pôde verificar o programa. Feche o aviso.
3. Abra Ajustes do Sistema > Privacidade e Segurança, desça até o aviso sobre o MUD4all e
   escolha "Abrir Mesmo Assim".
4. Para falar pelo VoiceOver, abra o Utilitário do VoiceOver, vá em Geral e marque
   "Permitir que o VoiceOver seja controlado com AppleScript".

ENGLISH
1. Drag MUD4all to the Applications folder.
2. Open MUD4all. macOS will say it could not verify the program. Close the warning.
3. Open System Settings > Privacy & Security, scroll to the message about MUD4all and
   choose "Open Anyway".
4. To speak through VoiceOver, open VoiceOver Utility, go to General and check
   "Allow VoiceOver to be controlled with AppleScript".

ESPAÑOL
1. Arrastre MUD4all a la carpeta Aplicaciones (Applications).
2. Abra MUD4all. macOS avisará de que no pudo verificar el programa. Cierre el aviso.
3. Abra Ajustes del Sistema > Privacidad y seguridad, baje hasta el aviso sobre MUD4all y
   elija "Abrir igualmente".
4. Para hablar con VoiceOver, abra la Utilidad VoiceOver, vaya a General y marque
   "Permitir que VoiceOver se controle con AppleScript".
"""


def build_program() -> None:
    subprocess.run(
        [
            sys.executable, "-m", "PyInstaller",
            "--noconfirm", "--clean", "--windowed",
            "--name", "MUD4all",
            "--icon", str(ASSETS / "icon.icns"),
            "--osx-bundle-identifier", BUNDLE_ID,
            "--add-data", f"{ASSETS}{os.pathsep}mud4all/assets",
            "--collect-all", "accessible_output3",
            # O appscript (controle do VoiceOver) carrega partes de si em tempo de execução
            "--collect-all", "appscript",
            "--collect-all", "aem",
            "--collect-data", "wx",
            "--hidden-import", "_miniaudio",
            "--hidden-import", "_cffi_backend",
            "--paths", str(ROOT),
            "--distpath", str(ROOT / "dist"),
            "--workpath", str(ROOT / "build"),
            "--specpath", str(ROOT / "build"),
            str(PACKAGING / "launcher.py"),
        ],
        check=True,
    )


def update_info(version: str) -> None:
    """Completa o Info.plist: versão, idiomas e o motivo de pedir para controlar o VoiceOver."""
    path = APP / "Contents" / "Info.plist"
    with path.open("rb") as f:
        info = plistlib.load(f)
    info.update({
        "CFBundleDisplayName": "MUD4all",
        "CFBundleName": "MUD4all",
        "CFBundleShortVersionString": version,
        "CFBundleVersion": version,
        "CFBundleDevelopmentRegion": "pt_BR",
        "CFBundleLocalizations": ["pt_BR", "es", "en"],
        "NSHighResolutionCapable": True,
        # Sem este texto o macOS nega o controle do VoiceOver, e o programa não fala por ele.
        "NSAppleEventsUsageDescription": "O MUD4all usa o VoiceOver para falar o texto do jogo.",
    })
    with path.open("wb") as f:
        plistlib.dump(info, f)


def sign() -> None:
    """Assinatura local. Precisa ser refeita depois de mudar o Info.plist."""
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(APP)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(APP)], check=True)


def make_dmg(version: str) -> Path:
    chip = "AppleSilicon" if platform.machine() == "arm64" else "Intel"
    target = ROOT / "dist" / f"MUD4all-{version}-macOS-{chip}.dmg"
    stage = ROOT / "build" / "dmg"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    shutil.copytree(APP, stage / APP.name, symlinks=True)  # os atalhos internos fazem parte do app
    os.symlink("/Applications", stage / "Applications")
    (stage / "LEIA-ME - READ ME.txt").write_text(README, encoding="utf-8")
    shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE.txt")  # a GPL pede que a licença acompanhe o programa
    shutil.copyfile(ROOT / "EXCEPTION.md", stage / "EXCEPTION.md")
    shutil.copyfile(ROOT / "THIRD-PARTY.md", stage / "THIRD-PARTY.md")
    subprocess.run(
        ["hdiutil", "create", "-volname", "MUD4all", "-srcfolder", str(stage), "-ov", "-format", "UDZO",
         str(target)],
        check=True,
    )
    return target


def main() -> None:
    if sys.platform != "darwin":
        sys.exit("Este script só funciona no macOS.")
    version = read_version()
    print(f"MUD4all {version} para macOS ({platform.machine()}), com Python {sys.version.split()[0]}", flush=True)
    print("Etapa 1 de 3: gerando o MUD4all.app com o PyInstaller...", flush=True)
    build_program()
    print("Etapa 2 de 3: completando as informações e assinando...", flush=True)
    update_info(version)
    sign()
    print("Etapa 3 de 3: criando o .dmg...", flush=True)
    print(f"Instalador criado em {make_dmg(version).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
