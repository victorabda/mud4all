"""Parser de sequências ANSI (SGR) vindas do MUD.

Separa o texto em trechos, cada um com a cor em vigor. A fase 1 usa só o
texto limpo; as cores ficam guardadas para triggers por cor e exibição.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Tuple, Union

COLOR_NAMES = ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")

# CSI ... letra final. Só SGR ("m") muda estilo; o resto é descartado.
_CSI = re.compile(r"\x1b\[([0-9;?]*)([@-~])")
# Outras sequências ESC de dois caracteres (ex.: ESC 7, ESC c).
_ESC_OTHER = re.compile(r"\x1b[^\[]")


# Uma cor é o nome de uma das 8 cores básicas, um índice da paleta de 256
# cores (int) ou um RGB (tupla) vindo de truecolor.
# (Union e Tuple porque o Windows 7 vai só até o Python 3.8.)
Color = Union[str, int, Tuple[int, int, int]]


def _color_name(c: Color) -> str:
    if isinstance(c, int):
        return f"color{c}"
    if isinstance(c, tuple):
        return "#%02x%02x%02x" % c
    return c


@dataclass(frozen=True)
class Style:
    """Aparência de um trecho de texto: cores e brilho."""

    fg: Color | None = None  # None = cor padrão
    bg: Color | None = None
    bright: bool = False

    def describe(self) -> str:
        """Descrição textual, no formato das tags de cor (ex.: 'bright red on blue')."""
        fg = _color_name(self.fg) if self.fg is not None else "default"
        text = f"bright {fg}" if self.bright else fg
        if self.bg is not None:
            text += f" on {_color_name(self.bg)}"
        return text


@dataclass
class Segment:
    """Um trecho de texto com um único estilo."""

    text: str
    style: Style = field(default_factory=Style)


class AnsiParser:
    """Mantém o estado de cor entre chamadas, pois o MUD pode quebrar
    sequências e cores entre pacotes e entre linhas."""

    def __init__(self) -> None:
        self.style = Style()

    def reset(self) -> None:
        """Volta ao estilo padrão, por exemplo ao reconectar."""
        self.style = Style()

    def _apply_sgr(self, params: str) -> None:
        codes = [int(p) if p.isdigit() else 0 for p in params.split(";")] if params else [0]
        fg, bg, bright = self.style.fg, self.style.bg, self.style.bright
        i = 0
        while i < len(codes):
            c = codes[i]
            if c == 0:
                fg, bg, bright = None, None, False
            elif c == 1:
                bright = True
            elif c == 22:
                bright = False
            elif 30 <= c <= 37:
                fg = COLOR_NAMES[c - 30]
            elif c == 39:
                fg = None
            elif 40 <= c <= 47:
                bg = COLOR_NAMES[c - 40]
            elif c == 49:
                bg = None
            elif 90 <= c <= 97:
                fg, bright = COLOR_NAMES[c - 90], True
            elif 100 <= c <= 107:
                bg = COLOR_NAMES[c - 100]
            elif c in (38, 48):
                color: Color | None = None
                if i + 2 < len(codes) and codes[i + 1] == 5:  # 256 cores
                    color = codes[i + 2] if codes[i + 2] < 256 else None
                    i += 2
                elif i + 4 < len(codes) and codes[i + 1] == 2:  # truecolor
                    color = tuple(min(255, v) for v in codes[i + 2:i + 5])  # type: ignore[assignment]
                    i += 4
                if color is not None:
                    if c == 38:
                        fg = color
                    else:
                        bg = color
            i += 1
        self.style = Style(fg, bg, bright)

    def parse(self, text: str) -> list[Segment]:
        """Converte texto com ANSI em trechos com estilo."""
        text = _ESC_OTHER.sub("", text)
        segments: list[Segment] = []
        pos = 0
        for m in _CSI.finditer(text):
            if m.start() > pos:
                segments.append(Segment(text[pos:m.start()], self.style))
            if m.group(2) == "m":
                self._apply_sgr(m.group(1))
            pos = m.end()
        if pos < len(text):
            segments.append(Segment(text[pos:], self.style))
        return segments


def strip_ansi(text: str) -> str:
    """Remove todas as sequências ANSI e devolve só o texto."""
    return _ESC_OTHER.sub("", _CSI.sub("", text))
