from mud4all.ansi import AnsiParser, Style, strip_ansi


def test_strip():
    assert strip_ansi("\x1b[1;31mOlá\x1b[0m mundo") == "Olá mundo"


def test_segments_and_state():
    p = AnsiParser()
    segs = p.parse("a\x1b[1;31mb\x1b[44mc\x1b[0md")
    assert [s.text for s in segs] == ["a", "b", "c", "d"]
    assert segs[0].style == Style()
    assert segs[1].style == Style("red", None, True)
    assert segs[2].style.describe() == "bright red on blue"
    assert segs[3].style == Style()


def test_state_crosses_calls():
    p = AnsiParser()
    p.parse("\x1b[32m")
    assert p.parse("verde")[0].style.fg == "green"


def test_bright_codes_and_256():
    p = AnsiParser()
    assert p.parse("\x1b[93mx")[0].style == Style("yellow", None, True)
    assert p.parse("\x1b[38;5;200;34my")[0].style.fg == "blue"
    p.reset()
    seg = p.parse("\x1b[38;5;208;48;5;17mlaranja")[0]
    assert seg.style.fg == 208 and seg.style.bg == 17
    assert seg.style.describe() == "color208 on color17"
    assert p.parse("\x1b[38;2;10;20;300mrgb")[0].style.fg == (10, 20, 255)


def test_other_escapes_removed():
    assert strip_ansi("\x1b[2J\x1b[Htopo\x1b7") == "topo"
