"""O que os pacotes de Linux (.deb, .rpm, AUR e AppImage) têm em comum."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Sequence

from build_windows import ASSETS, ROOT

# Python de cada distribuição: 3.11 (Debian 12), 3.12 (Ubuntu 24.04), 3.13 (Debian 13) e 3.14.
# O miniaudio é compilado, então vai uma cópia para cada um.
PYTHONS = ("3.11", "3.12", "3.13", "3.14")
REQUIRED = ("3.11", "3.12")  # sem estes o .deb não é gerado
PURE_LIBRARIES = ("accessible_output3", "libloader", "platform_utils")  # iguais para qualquer Python
# Nome da arquitetura no Debian -> nome nos pacotes do pip.
ARCHITECTURES = {"amd64": "x86_64", "arm64": "aarch64"}
PLATFORMS = ("manylinux2014", "manylinux_2_17", "manylinux_2_28")

METAINFO = """<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>io.github.victorabda.mud4all</id>
  <name>MUD4all</name>
  <name xml:lang="pt">MUD para todos</name>
  <name xml:lang="es">MUD para todos</name>
  <summary>Accessible MUD client for screen readers</summary>
  <summary xml:lang="pt">Cliente de MUD acessível para leitores de tela</summary>
  <summary xml:lang="es">Cliente de MUD accesible para lectores de pantalla</summary>
  <metadata_license>CC0-1.0</metadata_license>
  <project_license>GPL-3.0-or-later</project_license>
  <developer_name>Victor Augusto Borges Dias de Almeida</developer_name>
  <developer id="io.github.victorabda">
    <name>Victor Augusto Borges Dias de Almeida</name>
  </developer>
  <description>
    <p>MUD4all is a MUD client built for people who play with a screen reader. It speaks the game text through the screen reader or the system voice, and everything works from the keyboard.</p>
    <p xml:lang="pt">O MUD4all é um cliente de MUD feito para quem joga com leitor de tela. Fala o texto do jogo pelo leitor de tela ou pela voz do sistema, e tudo funciona pelo teclado.</p>
    <p xml:lang="es">MUD4all es un cliente de MUD hecho para quien juega con lector de pantalla. Lee el texto del juego con el lector de pantalla o la voz del sistema, y todo funciona con el teclado.</p>
    <ul>
      <li>Saved worlds with automatic login, one tab for each</li>
      <li>Aliases, triggers, keys and speedwalk</li>
      <li>VipMud scripts, imported unchanged</li>
      <li>Sounds and music requested by the MUD, session logs</li>
      <li>Automatic reconnection, terminal mode for the console and SSH</li>
      <li>Portuguese, Spanish and English interface</li>
    </ul>
  </description>
  <launchable type="desktop-id">mud4all.desktop</launchable>
  <url type="homepage">https://github.com/victorabda/mud4all</url>
  <url type="bugtracker">https://github.com/victorabda/mud4all/issues</url>
  <url type="vcs-browser">https://github.com/victorabda/mud4all</url>
  <categories>
    <category>Game</category>
    <category>RolePlaying</category>
  </categories>
  <keywords>
    <keyword>mud</keyword>
    <keyword>telnet</keyword>
    <keyword>rpg</keyword>
    <keyword>screen reader</keyword>
    <keyword>accessibility</keyword>
  </keywords>
  <provides>
    <binary>mud4all</binary>
  </provides>
  <content_rating type="oars-1.1">
    <content_attribute id="social-chat">intense</content_attribute>
  </content_rating>
  <releases>
    <release version="{version}" date="{date}"/>
  </releases>
</component>
"""

# -P: não procura módulos na pasta de onde o comando foi chamado.
LAUNCHER = """#!/bin/sh
version=$(/usr/bin/python3 -c 'import sys; print("py%d%d" % sys.version_info[:2])')
PYTHONPATH="/usr/lib/mud4all:/usr/lib/mud4all/vendor/common:/usr/lib/mud4all/vendor/$version${PYTHONPATH:+:$PYTHONPATH}" \\
    exec /usr/bin/python3 -P -m mud4all "$@"
"""

DESKTOP = """[Desktop Entry]
Type=Application
Name=MUD4all
Comment=Cliente de MUD acessível
Comment[es]=Cliente de MUD accesible
Comment[en]=Accessible MUD client
Exec=mud4all
Icon=mud4all
Terminal=false
GenericName=Cliente de MUD
GenericName[es]=Cliente de MUD
GenericName[en]=MUD client
Categories=Game;RolePlaying;
Keywords=mud;telnet;rpg;leitor de tela;screen reader;
"""


def pip_install(target: Path, *args: str) -> bool:
    command = [sys.executable, "-m", "pip", "install", "--no-deps", "--no-compile", "--target", str(target), *args]
    return subprocess.run(command).returncode == 0


def add_libraries(vendor: Path, arch: str, pythons: Sequence[str] = PYTHONS,
                  required: Sequence[str] = REQUIRED) -> None:
    if not pip_install(vendor / "common", *PURE_LIBRARIES):
        sys.exit("Não foi possível baixar as bibliotecas de fala.")
    for python in pythons:
        target = vendor / ("py" + python.replace(".", ""))
        options = ["--only-binary=:all:", "--python-version", python]
        for name in PLATFORMS:
            options += ["--platform", f"{name}_{ARCHITECTURES[arch]}"]
        if not pip_install(target, *options, "miniaudio"):
            if python in required:
                sys.exit(f"Não foi possível baixar o miniaudio para o Python {python}.")
            print(f"Aviso: sem miniaudio para o Python {python}; nele o programa fica sem som.")
            shutil.rmtree(target, ignore_errors=True)


def write(path: Path, text: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as file:  # o write_text só aceita newline no 3.10
        file.write(text)
    path.chmod(mode)


def release_date(version: str) -> str:
    """A data da versão no CHANGELOG.md ("## 0.1.0 (11/12/2026)"), como AAAA-MM-DD; sem ela, a de hoje."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    found = re.search(r"^## " + re.escape(version) + r" \((\d+)/(\d+)/(\d+)\)", text, re.M)
    if found:
        day, month, year = found.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    return date.today().isoformat()


def set_permissions(folder: Path, command: Path) -> None:
    """Permissões iguais em qualquer máquina: pastas 755, arquivos 644 (o comando fica 755)."""
    for path in folder.rglob("*"):
        if path.is_dir():
            path.chmod(0o755)
        elif path != command:
            path.chmod(0o644)
    command.chmod(0o755)
    folder.chmod(0o755)


def stage_files(root: Path, version: str, libraries: Path | None) -> None:
    """Põe em `root` o programa, o comando, o menu, o ícone, as licenças e os dados para as lojas.

    Os caminhos são os do sistema instalado (usr/...). `libraries` é a pasta já baixada das
    bibliotecas que a distribuição não tem; sem ela, quem chama baixa em usr/lib/mud4all/vendor.
    """
    program = root / "usr" / "lib" / "mud4all"
    shutil.copytree(ROOT / "mud4all", program / "mud4all", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if libraries is not None:
        shutil.copytree(libraries, program / "vendor")
    write(root / "usr" / "bin" / "mud4all", LAUNCHER, 0o755)
    write(root / "usr" / "share" / "applications" / "mud4all.desktop", DESKTOP)
    icon = root / "usr" / "share" / "icons" / "hicolor" / "512x512" / "apps" / "mud4all.png"
    icon.parent.mkdir(parents=True)
    shutil.copyfile(ASSETS / "icon.png", icon)
    write(root / "usr" / "share" / "metainfo" / "io.github.victorabda.mud4all.metainfo.xml",
          METAINFO.format(version=version, date=release_date(version)))
