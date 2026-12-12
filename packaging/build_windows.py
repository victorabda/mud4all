"""Gera o instalador do Windows. Precisa rodar no Windows.

Uso, na pasta do projeto:
    .venv\\Scripts\\python packaging\\build_windows.py

Resultado: dist\\MUD4all\\MUD4all.exe e dist\\MUD4all-<versão>-Win.exe

Para Windows 7 e 8 (experimental), use um .venv com Python 3.8 e acrescente --legacy.
O instalador sai como MUD4all-<versão>-Win-Legacy.exe.

Com o Python 3.8 de 32 bits e --legacy, sai o MUD4all-<versão>-Win-Legacy-32.exe,
que atende o Windows de 32 bits do 7 ao 10.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGING = ROOT / "packaging"
ASSETS = ROOT / "mud4all" / "assets"
sys.path.insert(0, str(ROOT))  # o mud4all.build dá o nome dos instaladores, também ao macOS e ao .deb

from mud4all.build import build_key, installer_name  # noqa: E402


def read_version() -> str:
    text = (ROOT / "mud4all" / "__init__.py").read_text(encoding="utf-8")
    found = re.search(r'__version__ = "([^"]+)"', text)
    if not found:
        sys.exit("Versão não encontrada em mud4all/__init__.py")
    return found.group(1)


def find_iscc() -> str | None:
    """Procura o compilador do Inno Setup."""
    found = shutil.which("ISCC")
    if found:
        return found
    bases = [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        bases.append(os.path.join(local, "Programs"))
    for base in filter(None, bases):
        for folder in ("Inno Setup 7", "Inno Setup 6"):
            path = Path(base) / folder / "ISCC.exe"
            if path.exists():
                return str(path)
    return None


def build_program() -> None:
    subprocess.run(
        [
            sys.executable, "-m", "PyInstaller",
            "--noconfirm", "--clean", "--windowed",
            "--name", "MUD4all",
            "--icon", str(ASSETS / "icon.ico"),
            "--add-data", f"{ASSETS}{os.pathsep}mud4all/assets",
            # As DLLs dos leitores de tela (NVDA, System Access etc.)
            "--collect-all", "accessible_output3",
            # Traduções dos textos do próprio wxPython
            "--collect-data", "wx",
            # O miniaudio (sons) carrega estes módulos de um jeito que o PyInstaller não vê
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


def main() -> None:
    if sys.platform != "win32":
        sys.exit("Este script só funciona no Windows.")
    legacy = "--legacy" in sys.argv[1:]
    if legacy and sys.version_info[:2] != (3, 8):
        sys.exit("O instalador para Windows 7 e 8 precisa do Python 3.8, o último que roda neles.")
    x86 = sys.maxsize < 2 ** 32  # Python de 32 bits gera um programa de 32 bits
    if x86 and not legacy:
        sys.exit("O instalador de 32 bits precisa do Python 3.8 de 32 bits e da opção --legacy.")
    if not legacy and sys.version_info[:2] < (3, 9):
        sys.exit("Com o Python 3.8, use a opção --legacy.")
    version = read_version()
    target = "Windows de 32 bits" if x86 else "Windows 7 e 8" if legacy else "Windows 10 e 11"
    name = installer_name(version, "exe", build_key())
    print(f"MUD4all {version} para {target}, com Python {sys.version.split()[0]}", flush=True)
    print("Etapa 1 de 2: gerando o programa com o PyInstaller...", flush=True)
    build_program()

    iscc = find_iscc()
    if iscc is None:
        sys.exit(
            "O programa foi gerado em dist\\MUD4all, mas o Inno Setup não foi encontrado.\n"
            "Instale com: winget install JRSoftware.InnoSetup"
        )
    print(f"Etapa 2 de 2: criando o instalador com {iscc}...", flush=True)
    options = [f"/DAppVersion={version}"]
    if legacy:
        options.append("/DLegacy")
    if x86:
        options.append("/DX86")
    subprocess.run([iscc, *options, str(PACKAGING / "mud4all.iss")], check=True)
    print(f"Instalador criado em dist\\{name}")


if __name__ == "__main__":
    main()
