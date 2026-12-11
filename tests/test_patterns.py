from mud4all.patterns import matches


def test_star_needs_explicit_edges():
    p = "Your blood freezes when you here the scream from *"
    assert matches(p, "Your blood freezes when you here the scream from the skunk.")
    assert not matches(p, "Yes, your blood freezes when you here the scream from the rat.", anycase=False)
    assert matches("*" + p, "Yes, your blood freezes when you here the scream from the rat.")


def test_case():
    assert not matches("your blood*", "YOUR blood freezes", anycase=False)
    assert matches("your blood*", "YOUR blood freezes")


def test_single_char_wildcards():
    assert matches("HP: ###", "HP: 123")
    assert not matches("HP: ###", "HP: 12a")
    assert matches("%%%", "Zé!"[:2] + "a")
    assert matches("a?c", "abc") and not matches("a?c", "ac")


def test_brackets():
    assert matches("[a-c]x", "bx") and not matches("[a-c]x", "dx")
    assert matches("[!x-z]", "a") and not matches("[!x-z]", "y")
    assert matches("quem[?]", "quem?") and not matches("quem[?]", "quemx")
    assert matches("[-abc]", "-")


def test_special_regex_chars_are_literal():
    assert matches("(ok) 1.5+2", "(ok) 1.5+2")
    assert not matches("1.5", "1x5")


def test_escape_makes_wildcards_literal():
    from mud4all.patterns import escape

    line = "Você tem 25% de vida [*] #1?"
    assert matches(escape(line), line)
    assert not matches(escape(line), "Você tem 25X de vida [*] #1?")
    assert not matches(escape("a*"), "abc")


def test_empty_brackets_are_text():
    assert matches("a[]b", "a[]b")
    assert not matches("a[]b", "ab")
