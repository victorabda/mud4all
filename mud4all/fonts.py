"""Fontes monoespaçadas e tamanhos de texto que o usuário pode escolher.

A lista vem do sistema (wx.FontEnumerator, só largura fixa); aqui fica a parte
que não depende do wx.
"""

from __future__ import annotations

import sys
from typing import Iterable, List

FONT_SIZES = tuple(range(10, 25))  # 10 a 24 pontos: o máximo é 200% do padrão (WCAG 1.4.4)
DEFAULT_FONT_SIZE = 12


def usable_faces(names: Iterable[str]) -> List[str]:
    """Nomes em ordem alfabética, sem fontes escondidas.

    O macOS começa as fontes internas com ".", e o Windows usa "@" nas versões
    para escrita vertical.
    """
    return sorted({n for n in names if n and not n.startswith((".", "@"))}, key=str.lower)


def chosen_face(saved: object, available: Iterable[str]) -> str:
    """A fonte salva, se ainda estiver instalada; senão "" (a padrão do programa)."""
    return saved if isinstance(saved, str) and saved in set(available) else ""


# Fonte padrão por sistema; nos outros, o wx decide.
_DEFAULT_FACES = {"win32": "Consolas", "darwin": "Andale Mono"}


def default_face(available: Iterable[str], platform: str = sys.platform) -> str:
    """A fonte usada quando o usuário não escolheu uma; "" deixa o wx decidir.

    No Windows o wx escolheria a Courier New, de traço fino demais para ler no tema claro.
    """
    face = _DEFAULT_FACES.get(platform, "")
    return face if face in set(available) else ""
