"""Gera o AppImage (64 bits, Intel/AMD). Precisa rodar num Ubuntu 20.04: veja packaging/appimage.sh.

Resultado: dist/MUD4all-<versão>-Linux.AppImage

A base é o Ubuntu mais antigo com pacote pronto do wxPython 4.2, para o arquivo abrir no maior número de
distribuições. Leva o Python, o wxWidgets, a fala (speechd) e os sons; o GTK, a glib e o resto da área de
trabalho são os do computador do jogador, para o tema e o leitor de tela funcionarem como nos outros programas.
"""

from __future__ import annotations

import fnmatch
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from build_windows import ASSETS, PACKAGING, ROOT, installer_name, read_version
from linux_common import DESKTOP, METAINFO, release_date, write

WORK = ROOT / "build" / "appimage"
# Ferramentas do projeto AppImage, em versões fixas e com a soma conferida.
TOOL = ("https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage",
        "ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0")
RUNTIME = ("https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64",
           "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d")
# Bibliotecas que vêm do computador do jogador, e não do AppImage.
FROM_HOST = (
    "libgtk-3.so*", "libgdk-3.so*", "libgdk_pixbuf-*", "libglib-*", "libgobject-*", "libgio-*", "libgmodule-*",
    "libgthread-*", "libatk*", "libatspi*", "libpango*", "libcairo*", "libharfbuzz*", "libfontconfig*",
    "libfreetype*", "libfribidi*", "libepoxy*", "libpixman*", "libdbus-*", "libxcb*", "libxkb*",
    # Do X, só as que o GTK já exige; outras, como a libXss, nem todo computador tem.
    "libX11*", "libXau*", "libXcomposite*", "libXcursor*", "libXdamage*", "libXdmcp*", "libXext.so*",
    "libXfixes*", "libXi.so*", "libXinerama*", "libXrandr*", "libXrender*",
    "libwayland-*", "libGL*", "libEGL*", "libdrm*", "libstdc++.so*", "libgcc_s.so*", "libz.so*",
    "libexpat*", "libsystemd*", "libselinux*", "libmount*", "libblkid*", "libasound*", "libpulse*",
)


def download(url: str, sha256: str, target: Path) -> Path:
    with urllib.request.urlopen(url, timeout=120) as answer:
        data = answer.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        sys.exit(f"A soma do arquivo baixado não confere: {url}")
    target.write_bytes(data)
    target.chmod(0o755)
    return target


def build_program() -> Path:
    subprocess.run(
        [
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
            "--name", "mud4all",
            "--strip",  # as bibliotecas do wxPython vêm com dados de depuração, que pesam mais de 100 MB
            "--add-data", f"{ASSETS}{os.pathsep}mud4all/assets",
            "--collect-all", "accessible_output3",
            "--collect-data", "wx",
            "--hidden-import", "speechd",
            "--hidden-import", "_miniaudio",
            "--hidden-import", "_cffi_backend",
            "--paths", str(ROOT),
            "--distpath", str(WORK / "dist"),
            "--workpath", str(WORK / "work"),
            "--specpath", str(WORK),
            str(PACKAGING / "launcher.py"),
        ],
        check=True,
    )
    return WORK / "dist" / "mud4all"


def check_libraries(folder: Path) -> None:
    """Para se alguma biblioteca do programa pedir outra que não vai junto nem existe no sistema que gera.

    O PyInstaller só avisa nesse caso, e o AppImage sairia sem abrir a janela em outras distribuições.
    """
    paths = [str(folder), str(folder / "_internal"), str(folder / "_internal" / "wx")]
    env = dict(os.environ, LD_LIBRARY_PATH=os.pathsep.join(paths))
    missing = set()
    for path in folder.rglob("*.so*"):
        result = subprocess.run(["ldd", str(path)], env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        missing.update(line.split()[0] for line in result.stdout.decode().splitlines() if "not found" in line)
    if missing:
        sys.exit("Faltam bibliotecas no sistema que gera: " + ", ".join(sorted(missing)))


def make_appdir(program: Path, version: str) -> Path:
    appdir = WORK / "MUD4all.AppDir"
    shutil.copytree(program, appdir / "usr" / "lib" / "mud4all", symlinks=True)
    removed = []
    for path in (appdir / "usr" / "lib" / "mud4all").rglob("*.so*"):
        if any(fnmatch.fnmatch(path.name, pattern) for pattern in FROM_HOST):
            path.unlink()
            removed.append(path.name)
    print(f"Deixadas para o sistema do jogador: {len(removed)} bibliotecas", flush=True)
    check_libraries(appdir / "usr" / "lib" / "mud4all")
    write(appdir / "AppRun", '#!/bin/sh\nexec "$(dirname "$(readlink -f "$0")")/usr/lib/mud4all/mud4all" "$@"\n', 0o755)
    write(appdir / "mud4all.desktop", DESKTOP)
    shutil.copyfile(ASSETS / "icon.png", appdir / "mud4all.png")
    write(appdir / "usr" / "share" / "metainfo" / "io.github.victorabda.mud4all.metainfo.xml",
          METAINFO.format(version=version, date=release_date(version)))
    for name in ("LICENSE", "EXCEPTION.md", "THIRD-PARTY.md"):
        write(appdir / "usr" / "share" / "doc" / "mud4all" / name, (ROOT / name).read_text(encoding="utf-8"))
    return appdir


def main() -> None:
    if not sys.platform.startswith("linux") or platform.machine() != "x86_64":
        sys.exit("Este script gera o AppImage só num Linux de 64 bits, Intel/AMD.")
    version = read_version()
    print(f"MUD4all {version}: AppImage, com Python {sys.version.split()[0]}", flush=True)
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    print("Etapa 1 de 2: gerando o programa com o PyInstaller...", flush=True)
    appdir = make_appdir(build_program(), version)
    print("Etapa 2 de 2: criando o AppImage...", flush=True)
    tool = download(*TOOL, WORK / "appimagetool")
    # Tira a marca de AppImage do cabeçalho da ferramenta, já conferida: com ela, a emulação de Intel num
    # processador ARM (Docker no macOS) não consegue executar o arquivo. Num Intel não muda nada.
    content = bytearray(tool.read_bytes())
    content[8:11] = bytes(3)
    tool.write_bytes(content)
    runtime = download(*RUNTIME, WORK / "runtime")
    target = ROOT / "dist" / installer_name(version, "AppImage", "linux")
    target.parent.mkdir(exist_ok=True)
    # APPIMAGE_EXTRACT_AND_RUN: o appimagetool também é um AppImage, e contêineres não têm FUSE.
    subprocess.run([str(tool), "--no-appstream", "--runtime-file", str(runtime), str(appdir), str(target)],
                   env=dict(os.environ, ARCH="x86_64", APPIMAGE_EXTRACT_AND_RUN="1"), check=True)
    print(f"AppImage criado em {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
