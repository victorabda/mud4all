from mud4all.telnet import (
    CHARSET_ACCEPTED, CHARSET_REJECTED, CHARSET_REQUEST, DO, IAC, OPT_CHARSET, SB, SE, WILL,
    TelnetParser, TextDecoder, choose_charset,
)


def request(*names: str, sep: bytes = b";") -> bytes:
    body = sep + sep.join(n.encode() for n in names)
    return bytes([IAC, SB, OPT_CHARSET, CHARSET_REQUEST]) + body + bytes([IAC, SE])


def test_accepts_charset_option():
    p = TelnetParser()
    _, replies = p.feed(bytes([IAC, WILL, OPT_CHARSET, IAC, DO, OPT_CHARSET]))
    assert bytes([IAC, DO, OPT_CHARSET]) in replies
    assert bytes([IAC, WILL, OPT_CHARSET]) in replies


def test_auto_prefers_utf8():
    p = TelnetParser("auto")
    _, replies = p.feed(request("ISO-8859-1", "UTF-8"))
    assert replies == bytes([IAC, SB, OPT_CHARSET, CHARSET_ACCEPTED]) + b"UTF-8" + bytes([IAC, SE])
    assert p.charset == "utf-8"


def test_auto_takes_latin1_when_only_option():
    p = TelnetParser("auto")
    _, replies = p.feed(request("US-ASCII", "iso-8859-1", sep=b" "))
    assert b"iso-8859-1" in replies and p.charset == "latin-1"


def test_manual_choice_rejects_other_charsets():
    p = TelnetParser("utf-8")
    _, replies = p.feed(request("ISO-8859-1"))
    assert replies == bytes([IAC, SB, OPT_CHARSET, CHARSET_REJECTED, IAC, SE])
    assert p.charset is None


def test_choose_charset_aliases():
    assert choose_charset(["latin1"]) == ("latin1", "latin-1")
    assert choose_charset(["KOI8-R"]) is None
    assert choose_charset(["UTF-8", "ISO-8859-1"], "iso-8859-1") == ("ISO-8859-1", "latin-1")


def test_locked_decoder_does_not_switch():
    d = TextDecoder("auto")
    d.lock("utf-8")
    assert d.decode(b"ol\xe1!") == "ol\ufffd!"
    assert d.current == "utf-8"
