"""Cores ANSI para a janela de saída, ajustadas ao tema para manter o contraste."""

from __future__ import annotations

from functools import lru_cache
from typing import Tuple

from .ansi import COLOR_NAMES, Style

RGB = Tuple[int, int, int]  # Tuple, e não tuple[...], por causa do Python 3.8 (Windows 7)

NORMAL: dict[str, RGB] = {
    "black": (0, 0, 0), "red": (205, 49, 49), "green": (13, 188, 121), "yellow": (229, 229, 16),
    "blue": (36, 114, 200), "magenta": (188, 63, 188), "cyan": (17, 168, 205), "white": (229, 229, 229),
}
BRIGHT: dict[str, RGB] = {
    "black": (102, 102, 102), "red": (241, 76, 76), "green": (35, 209, 139), "yellow": (245, 245, 67),
    "blue": (59, 142, 234), "magenta": (214, 112, 214), "cyan": (41, 184, 219), "white": (255, 255, 255),
}
# Fundo e texto do tema claro: creme bem leve com texto quase preto.
LIGHT_BACKGROUND: RGB = (253, 250, 240)
LIGHT_TEXT: RGB = (28, 28, 28)
DARK_BACKGROUND: RGB = (0, 0, 0)

# Paleta própria do tema claro: as 16 cores ANSI em versões escuras,
# pensadas para fundo claro (amarelo vira mostarda, ciano vira azul-petróleo).
LIGHT_NORMAL: dict[str, RGB] = {
    "black": (28, 28, 28), "red": (145, 0, 0), "green": (0, 85, 25), "yellow": (100, 65, 0),
    "blue": (0, 45, 150), "magenta": (115, 0, 115), "cyan": (0, 75, 95), "white": (60, 60, 60),
}
LIGHT_BRIGHT: dict[str, RGB] = {
    "black": (75, 75, 75), "red": (165, 0, 0), "green": (0, 90, 15), "yellow": (115, 65, 0),
    "blue": (15, 55, 185), "magenta": (135, 0, 135), "cyan": (0, 80, 115), "white": (0, 0, 0),
}
# Borda em volta do campo que está com o foco (WCAG 2.4.7; pelo menos 3:1 com o fundo).
FOCUS_COLORS: dict[str, RGB] = {"dark": (90, 170, 255), "light": (0, 90, 200)}
# Contraste mínimo do texto com o fundo (WCAG AA para texto normal).
MIN_CONTRAST = 4.5
# No tema claro o mínimo é o da WCAG AAA: com 4,5:1 o texto colorido, em letra fina, ficava difícil de ler.
LIGHT_MIN_CONTRAST = 7.0
# No tema escuro, preto e azul escuro somem no fundo preto.
DARK_THEME_FIX: dict[str, RGB] = {"black": (128, 128, 128), "blue": (90, 150, 255)}

_CUBE = (0, 95, 135, 175, 215, 255)


def xterm256(n: int) -> RGB:
    """Cor RGB do índice n (0 a 255) da paleta xterm de 256 cores."""
    if n < 8:
        return NORMAL[COLOR_NAMES[n]]
    if n < 16:
        return BRIGHT[COLOR_NAMES[n - 8]]
    if n < 232:
        n -= 16
        return (_CUBE[n // 36], _CUBE[(n // 6) % 6], _CUBE[n % 6])
    level = 8 + (n - 232) * 10
    return (level, level, level)


def relative_luminance(rgb: RGB) -> float:
    """Luminância relativa da WCAG 2 (0 = preto, 1 = branco)."""
    def channel(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: RGB, b: RGB) -> float:
    """Contraste entre duas cores pela WCAG, de 1 (iguais) a 21 (preto e branco)."""
    la, lb = relative_luminance(a), relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


@lru_cache(maxsize=4096)
def ensure_contrast(rgb: RGB, background: RGB = LIGHT_BACKGROUND, minimum: float = MIN_CONTRAST) -> RGB:
    """Escurece a cor, mantendo o tom, até ter contraste suficiente com o fundo claro."""
    color = rgb
    factor = 1.0
    while contrast_ratio(color, background) < minimum and factor > 0:
        factor -= 0.05
        color = tuple(max(0, int(v * factor)) for v in rgb)  # type: ignore[assignment]
    return color


@lru_cache(maxsize=4096)
def lighten_to_contrast(rgb: RGB, background: RGB = DARK_BACKGROUND, minimum: float = MIN_CONTRAST) -> RGB:
    """Clareia a cor em direção ao branco até ter contraste suficiente com o fundo escuro."""
    color = rgb
    mix = 0.0
    while contrast_ratio(color, background) < minimum and mix < 1:
        mix = min(1.0, mix + 0.05)
        color = tuple(round(v + (255 - v) * mix) for v in rgb)  # type: ignore[assignment]
    return color


def _readable(rgb: RGB, theme: str) -> RGB:
    """Garante o contraste: escurece no tema claro (7:1), clareia no escuro (4,5:1)."""
    if theme == "light":
        return ensure_contrast(tuple(rgb), LIGHT_BACKGROUND, LIGHT_MIN_CONTRAST)  # type: ignore[arg-type]
    return lighten_to_contrast(tuple(rgb))  # type: ignore[arg-type]


def foreground(style: Style, theme: str) -> RGB | None:
    """Cor do texto para o trecho, ou None para usar a cor padrão do tema."""
    if style.fg is None:
        return None
    if isinstance(style.fg, int):
        n = style.fg + 8 if style.bright and style.fg < 8 else style.fg
        if theme == "light" and n < 16:
            return _readable(LIGHT_BRIGHT[COLOR_NAMES[n - 8]] if n >= 8 else LIGHT_NORMAL[COLOR_NAMES[n]], theme)
        return _readable(xterm256(n), theme)
    if isinstance(style.fg, tuple):
        return _readable(style.fg, theme)
    if theme == "light":
        return _readable((LIGHT_BRIGHT if style.bright else LIGHT_NORMAL)[style.fg], theme)
    if style.fg in DARK_THEME_FIX and not style.bright:
        return DARK_THEME_FIX[style.fg]
    return _readable((BRIGHT if style.bright else NORMAL)[style.fg], theme)
