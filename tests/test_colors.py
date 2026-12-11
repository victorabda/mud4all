from mud4all.ansi import Style
from mud4all.colors import BRIGHT, NORMAL, foreground


def test_default_color_is_none():
    assert foreground(Style(), "dark") is None


def test_normal_and_bright():
    assert foreground(Style("green"), "dark") == NORMAL["green"]
    assert foreground(Style("red", None, True), "dark") == BRIGHT["red"]


def test_contrast_fixes():
    assert foreground(Style("black"), "dark") != (0, 0, 0)
    assert foreground(Style("white"), "light") != NORMAL["white"]
    assert foreground(Style("yellow", None, True), "light") != BRIGHT["yellow"]


def test_xterm256_palette():
    from mud4all.colors import xterm256

    assert xterm256(1) == NORMAL["red"] and xterm256(9) == BRIGHT["red"]
    assert xterm256(16) == (0, 0, 0) and xterm256(231) == (255, 255, 255)
    assert xterm256(196) == (255, 0, 0)
    assert xterm256(232) == (8, 8, 8) and xterm256(255) == (238, 238, 238)


def test_256_and_truecolor_foreground_readable():
    assert foreground(Style(196), "dark") == (255, 0, 0)
    dark_blue = foreground(Style(17), "dark")  # (0, 0, 95) é escuro demais no fundo preto
    assert sum(dark_blue) > 95
    assert foreground(Style((250, 250, 250)), "light") != (250, 250, 250)
    assert foreground(Style((10, 200, 10)), "dark") == (10, 200, 10)


def test_light_theme_palette_has_contrast():
    from mud4all.colors import LIGHT_BACKGROUND, contrast_ratio

    for name in ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"):
        for bright in (False, True):
            fg = foreground(Style(name, None, bright), "light")
            assert contrast_ratio(fg, LIGHT_BACKGROUND) >= 7, (name, bright, fg)
    for n in range(256):
        assert contrast_ratio(foreground(Style(n), "light"), LIGHT_BACKGROUND) >= 7, n


def test_light_theme_truecolor_contrast_keeps_hue():
    from mud4all.colors import LIGHT_BACKGROUND, contrast_ratio

    fg = foreground(Style((255, 255, 0)), "light")
    assert contrast_ratio(fg, LIGHT_BACKGROUND) >= 4.5
    assert fg[0] == fg[1] and fg[2] == 0  # continua amarelo, só mais escuro
    assert foreground(Style((20, 20, 120)), "light") == (20, 20, 120)  # já legível


def test_dark_theme_has_contrast_for_every_color():
    from mud4all.colors import DARK_BACKGROUND, contrast_ratio

    styles = [Style(name, None, bright) for name in
              ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white") for bright in (False, True)]
    styles += [Style(n) for n in range(256)]
    styles += [Style((r, g, b)) for r in range(0, 256, 51) for g in range(0, 256, 51) for b in range(0, 256, 51)]
    for style in styles:
        assert contrast_ratio(foreground(style, "dark"), DARK_BACKGROUND) >= 4.5, style


def test_dark_red_stays_red():
    r, g, b = foreground(Style("red"), "dark")
    assert r > g and r > b and g == b


def test_focus_border_contrasts_with_the_background():
    from mud4all.colors import DARK_BACKGROUND, FOCUS_COLORS, LIGHT_BACKGROUND, contrast_ratio

    assert contrast_ratio(FOCUS_COLORS["dark"], DARK_BACKGROUND) >= 3
    assert contrast_ratio(FOCUS_COLORS["light"], LIGHT_BACKGROUND) >= 3
