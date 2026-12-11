import json

import pytest

from mud4all.telnet import (
    DO, IAC, OPT_GMCP, SB, SE, WILL, WONT,
    TelnetParser, TextDecoder, gmcp_message, normalize_encoding, parse_gmcp,
)


def test_normalize():
    assert normalize_encoding("ISO-8859-1") == "latin-1"
    assert normalize_encoding("UTF8") == "utf-8"
    with pytest.raises(ValueError):
        normalize_encoding("ebcdic")


def test_utf8_split_across_chunks():
    d = TextDecoder("utf-8")
    raw = "ação".encode("utf-8")
    assert d.decode(raw[:2]) + d.decode(raw[2:]) == "ação"


def test_auto_without_negotiation_is_utf8():
    d = TextDecoder("auto")
    assert d.decode("olá ".encode("utf-8")) == "olá "
    assert d.decode(b"\xe9!") == "\ufffd!"  # não troca sozinho para ISO-8859-1
    assert d.current == "utf-8"
    assert d.encode("é") == "é".encode("utf-8")


def test_auto_uses_negotiated_charset():
    d = TextDecoder("auto")
    d.lock("iso-8859-1")
    assert d.decode("coração".encode("latin-1")) == "coração"
    assert d.encode("é") == b"\xe9"


def test_fixed_latin1_and_cp1252():
    assert TextDecoder("iso-8859-1").decode(b"\xe7") == "ç"
    assert TextDecoder("cp1252").decode(b"\x93x\x94") == "“x”"


def test_gmcp_negotiation_sends_hello_once():
    p = TelnetParser()
    _, rep = p.feed(bytes([IAC, WILL, OPT_GMCP]))
    assert rep.startswith(bytes([IAC, DO, OPT_GMCP]))
    assert b"Core.Hello" in rep and b"Core.Supports.Set" in rep
    assert p.gmcp_enabled
    _, rep2 = p.feed(bytes([IAC, WILL, OPT_GMCP]))
    assert rep2 == bytes([IAC, DO, OPT_GMCP])
    p.feed(bytes([IAC, WONT, OPT_GMCP]))
    assert not p.gmcp_enabled


def test_gmcp_message_received():
    p = TelnetParser()
    body = 'Char.Vitals {"hp": 90, "maxhp": 100, "nome": "Zé"}'.encode("utf-8")
    data, _ = p.feed(b"x" + bytes([IAC, SB, OPT_GMCP]) + body + bytes([IAC, SE]) + b"y")
    assert data == b"xy"
    assert p.gmcp == [("Char.Vitals", {"hp": 90, "maxhp": 100, "nome": "Zé"})]


def test_gmcp_parse_variants():
    assert parse_gmcp(b"Core.Ping") == ("Core.Ping", None)
    assert parse_gmcp(b"Comm.Text texto solto") == ("Comm.Text", "texto solto")


def test_gmcp_message_encoding():
    msg = gmcp_message("Core.Supports.Set", ["Char 1"])
    assert msg[:3] == bytes([IAC, SB, OPT_GMCP]) and msg[-2:] == bytes([IAC, SE])
    assert json.loads(msg[3:-2].decode().split(" ", 1)[1]) == ["Char 1"]


def test_set_encoding_switches_decoder():
    from mud4all.telnet import TelnetConnection

    c = TelnetConnection(lambda line: None, lambda msg: None, encoding="utf-8")
    assert c._decoder.decode("é".encode("utf-8")) == "é"
    c.set_encoding("ISO-8859-1")
    assert c.encoding == "latin-1" and c._decoder.decode(b"\xe9") == "é"
