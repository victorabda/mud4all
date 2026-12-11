"""Gera o pacote .deb para Debian 12, Ubuntu 24.04 e mais novos (64 bits, Intel/AMD ou ARM).

Uso, num Linux com dpkg-deb e internet:
    python3 packaging/build_deb.py
    python3 packaging/build_deb.py --arch arm64

Resultado: dist/mud4all_<versão>_<arquitetura>.deb. Sem --arch, a da máquina em que roda.

O pacote leva o código do MUD4all e as bibliotecas que a distribuição não tem. O resto (Python,
wxPython e a fala) vem dos pacotes do sistema, instalados junto pelo apt.
Com --stage-only, só monta a pasta, sem precisar do dpkg-deb.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

from build_windows import ASSETS, ROOT, read_version

STAGE = ROOT / "build" / "deb"
# Python de cada distribuição: 3.11 (Debian 12), 3.12 (Ubuntu 24.04), 3.13 (Debian 13) e 3.14.
# O miniaudio é compilado, então vai uma cópia para cada um.
PYTHONS = ("3.11", "3.12", "3.13", "3.14")
REQUIRED = ("3.11", "3.12")  # sem estes o pacote não é gerado
PURE_LIBRARIES = ("accessible_output3", "libloader", "platform_utils")  # iguais para qualquer Python
# Nome da arquitetura no Debian -> nome nos pacotes do pip.
ARCHITECTURES = {"amd64": "x86_64", "arm64": "aarch64"}
PLATFORMS = ("manylinux2014", "manylinux_2_17", "manylinux_2_28")

CONTROL = """Package: mud4all
Version: {version}
Section: games
Priority: optional
Architecture: {arch}
Maintainer: Victor Augusto Borges Dias de Almeida <victorabda@users.noreply.github.com>
Installed-Size: {size}
Depends: python3 (>= 3.11), python3-wxgtk4.0 (>= 4.2), python3-speechd, speech-dispatcher, python3-cffi-backend, python3-platformdirs, xdg-utils
Homepage: https://github.com/victorabda/mud4all
Description: Cliente de MUD acessivel para leitores de tela
 MUD4all fala o texto do jogo pelo leitor de tela ou pela voz do sistema, com
 aliases, triggers, teclas e sons, em portugues, espanhol e ingles.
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
Categories=Game;
Keywords=mud;telnet;rpg;
"""


def pip_install(target: Path, *args: str) -> bool:
    command = [sys.executable, "-m", "pip", "install", "--no-deps", "--no-compile", "--target", str(target), *args]
    return subprocess.run(command).returncode == 0


def host_architecture() -> str:
    return "arm64" if platform.machine().lower() in ("aarch64", "arm64") else "amd64"


def read_architecture(args: list) -> str:
    if "--arch" not in args:
        return host_architecture()
    value = args[args.index("--arch") + 1:][:1]
    if not value or value[0] not in ARCHITECTURES:
        sys.exit("Use --arch amd64 ou --arch arm64.")
    return value[0]


def add_libraries(vendor: Path, arch: str) -> None:
    if not pip_install(vendor / "common", *PURE_LIBRARIES):
        sys.exit("Não foi possível baixar as bibliotecas de fala.")
    for python in PYTHONS:
        target = vendor / ("py" + python.replace(".", ""))
        options = ["--only-binary=:all:", "--python-version", python]
        for name in PLATFORMS:
            options += ["--platform", f"{name}_{ARCHITECTURES[arch]}"]
        if not pip_install(target, *options, "miniaudio"):
            if python in REQUIRED:
                sys.exit(f"Não foi possível baixar o miniaudio para o Python {python}.")
            print(f"Aviso: sem miniaudio para o Python {python}; nele o programa fica sem som.")
            shutil.rmtree(target, ignore_errors=True)


def write(path: Path, text: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(mode)


def stage(version: str, arch: str) -> None:
    """Monta a pasta com os arquivos nos lugares onde ficarão instalados."""
    shutil.rmtree(STAGE, ignore_errors=True)
    program = STAGE / "usr" / "lib" / "mud4all"
    shutil.copytree(ROOT / "mud4all", program / "mud4all", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    add_libraries(program / "vendor", arch)
    write(STAGE / "usr" / "bin" / "mud4all", LAUNCHER, 0o755)
    write(STAGE / "usr" / "share" / "applications" / "mud4all.desktop", DESKTOP)
    icon = STAGE / "usr" / "share" / "icons" / "hicolor" / "512x512" / "apps" / "mud4all.png"
    icon.parent.mkdir(parents=True)
    shutil.copyfile(ASSETS / "icon.png", icon)
    notice = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in ("EXCEPTION.md", "THIRD-PARTY.md", "LICENSE"))
    write(STAGE / "usr" / "share" / "doc" / "mud4all" / "copyright", notice)

    # Permissões iguais em qualquer máquina: pastas 755, arquivos 644 (o comando fica 755).
    for path in STAGE.rglob("*"):
        if path.is_dir():
            path.chmod(0o755)
        elif path.name != "mud4all" or path.parent.name != "bin":
            path.chmod(0o644)
    size = sum(p.stat().st_size for p in STAGE.rglob("*") if p.is_file()) // 1024
    write(STAGE / "DEBIAN" / "control", CONTROL.format(version=version, arch=arch, size=size))
    STAGE.chmod(0o755)


def main() -> None:
    stage_only = "--stage-only" in sys.argv[1:]
    if not stage_only and shutil.which("dpkg-deb") is None:
        sys.exit("O dpkg-deb não foi encontrado: gere o pacote num Debian ou Ubuntu.")
    arch = read_architecture(sys.argv[1:])
    version = read_version()
    print(f"MUD4all {version} para Debian e Ubuntu ({arch})", flush=True)
    print("Etapa 1 de 2: juntando o programa e as bibliotecas...", flush=True)
    stage(version, arch)
    if stage_only:
        print(f"Pasta montada em {STAGE.relative_to(ROOT)}")
        return
    target = ROOT / "dist" / f"mud4all_{version}_{arch}.deb"
    target.parent.mkdir(exist_ok=True)
    print("Etapa 2 de 2: criando o pacote...", flush=True)
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(STAGE), str(target)], check=True)
    print(f"Pacote criado em {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
