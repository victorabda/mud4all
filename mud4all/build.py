"""Qual das compilações do MUD4all está rodando.

O nome vai para o MUD (TTYPE e GMCP), aparece no Sobre e compõe o nome dos instaladores.
Ele vem do próprio programa em execução: o de Windows 7 e 8 é o único feito com Python 3.8,
e continua se identificando assim mesmo num Windows 10.
"""

from __future__ import annotations

import platform
import sys
from typing import Optional

from .i18n import _

CLIENT = "MUD4ALL"

# Compilação -> fim do nome do instalador. O nome enviado ao MUD é este em maiúsculas, depois de CLIENT.
SUFFIXES = {
    "win": "Win",
    "win-legacy": "Win-Legacy",
    "win-legacy-32": "Win-Legacy-32",
    "mac": "macOS",
    "mac-intel": "macOS-Intel",
    "linux": "Linux",
    "linux-arm": "Linux-ARM",
}


def build_key(system: Optional[str] = None, machine: Optional[str] = None,
              python: Optional[tuple] = None, bits: Optional[int] = None) -> str:
    """Uma chave de SUFFIXES, ou "" num sistema sem compilação própria. Sem argumentos, o programa atual."""
    system = sys.platform if system is None else system
    arm = (platform.machine() if machine is None else machine).lower().startswith(("arm", "aarch64"))
    if system == "win32":
        if (bits or (64 if sys.maxsize > 2 ** 32 else 32)) == 32:
            return "win-legacy-32"
        return "win-legacy" if tuple(python or sys.version_info)[:2] < (3, 9) else "win"
    if system == "darwin":
        return "mac" if arm else "mac-intel"
    if system.startswith("linux"):
        return "linux-arm" if arm else "linux"
    return ""


def client_id(key: Optional[str] = None) -> str:
    """O nome enviado ao MUD, como MUD4ALL-WIN-LEGACY-32; só MUD4ALL em outros sistemas."""
    suffix = SUFFIXES.get(build_key() if key is None else key)
    return f"{CLIENT}-{suffix.upper()}" if suffix else CLIENT


def installer_name(version: str, extension: str, key: Optional[str] = None) -> str:
    """O nome do arquivo de instalação, como MUD4all-0.1.0-Win.exe."""
    return f"MUD4all-{version}-{SUFFIXES[build_key() if key is None else key]}.{extension}"


def platform_label(key: Optional[str] = None) -> str:
    """O nome da compilação para o jogador, no idioma atual; "" em outros sistemas."""
    labels = {
        "win": "Windows",
        "win-legacy": _("Windows 7 e 8"),
        "win-legacy-32": _("Windows de 32 bits"),
        "mac": "macOS Apple Silicon",
        "mac-intel": "macOS Intel",
        "linux": "Linux",
        "linux-arm": "Linux ARM",
    }
    return labels.get(build_key() if key is None else key, "")


def version_text(version: str) -> str:
    """A versão com a compilação, como "0.1.0 (Linux ARM)"."""
    label = platform_label()
    return f"{version} ({label})" if label else version
