"""Fontes monoespaçadas e tamanhos de texto que o usuário pode escolher.

A lista vem do sistema (wx.FontEnumerator, só largura fixa); aqui fica a parte
que não depende do wx.
"""

from __future__ import annotations

import sys
from typing import Iterable, List

FONT_SIZES = tuple(range(10, 25))  # 10 a 24 pontos: o máximo é 200% do padrão (WCAG 1.4.4)
DEFAULT_FONT_SIZE = 12


# Fontes que o sistema chama de monoespaçadas, mas que não servem para ler o jogo (só desenham
# emojis ou uma escrita de sinais).
EXCLUDED_FACES = frozenset({"noto color emoji", "noto sans signwriting"})


def usable_faces(names: Iterable[str]) -> List[str]:
    """Nomes em ordem alfabética, sem fontes escondidas nem as de `EXCLUDED_FACES`.

    O macOS começa as fontes internas com ".", e o Windows usa "@" nas versões
    para escrita vertical.
    """
    return sorted({n for n in names if n and not n.startswith((".", "@")) and n.lower() not in EXCLUDED_FACES},
                  key=str.lower)


def chosen_face(saved: object, available: Iterable[str]) -> str:
    """A fonte salva, se ainda estiver instalada; senão "" (a padrão do programa)."""
    return saved if isinstance(saved, str) and saved in set(available) else ""


# Fonte padrão por sistema; nos outros, o wx decide.
_DEFAULT_FACES = {"win32": "Consolas", "darwin": "Andale Mono"}
# No Linux, "Monospace" é um apelido do fontconfig que sempre existe e vale a monoespaçada do sistema.
LINUX_DEFAULT_FACE = "Monospace"


def default_face(available: Iterable[str], platform: str = sys.platform) -> str:
    """A fonte usada quando o usuário não escolheu uma; "" deixa o wx decidir.

    No Windows o wx escolheria a Courier New, de traço fino demais para ler no tema claro.
    No Linux é sempre a Monospace, esteja ou não na lista.
    """
    if platform.startswith("linux"):
        return LINUX_DEFAULT_FACE
    face = _DEFAULT_FACES.get(platform, "")
    return face if face in set(available) else ""
