import asyncio
import errno
import socket

import pytest

from mud4all.build import client_id
from mud4all.telnet import (
    DO, DONT, IAC, SB, SE, WILL, WONT, GA, OPT_ECHO, OPT_TTYPE,
    LineBuffer, TelnetConnection, TelnetParser, connect_problem, escape_iac,
)


def test_data_passthrough_and_iac_escape():
    p = TelnetParser()
    data, rep = p.feed(b"ab" + bytes([IAC, IAC]) + b"c")
    assert data == b"ab\xffc" and rep == b""


def test_negotiation_replies():
    p = TelnetParser()
    _, rep = p.feed(bytes([IAC, WILL, OPT_ECHO, IAC, DO, 31, IAC, WILL, 86]))
    assert rep == bytes([IAC, DO, OPT_ECHO, IAC, WONT, 31, IAC, DONT, 86])
    assert p.server_echo
    p.feed(bytes([IAC, WONT, OPT_ECHO]))
    assert not p.server_echo


def test_ttype_subnegotiation_cycles_mtts():
    p = TelnetParser()
    _, rep = p.feed(bytes([IAC, DO, OPT_TTYPE, IAC, SB, OPT_TTYPE, 1, IAC, SE]))
    assert rep == bytes([IAC, WILL, OPT_TTYPE, IAC, SB, OPT_TTYPE, 0]) + client_id().encode() + bytes([IAC, SE])
    send = bytes([IAC, SB, OPT_TTYPE, 1, IAC, SE])
    names = [p.feed(send)[1][4:-2] for _ in range(3)]
    assert names == [b"XTERM-256COLOR", b"MTTS 13", b"MTTS 13"]


def test_split_across_chunks():
    p = TelnetParser()
    d1, _ = p.feed(b"x" + bytes([IAC]))
    d2, rep = p.feed(bytes([WILL, OPT_ECHO]) + b"y")
    assert d1 + d2 == b"xy" and rep == bytes([IAC, DO, OPT_ECHO])


def test_ga_counts_prompt():
    p = TelnetParser()
    p.feed(b"HP:10>" + bytes([IAC, GA]))
    assert p.prompt_marks == 1


def test_escape_iac():
    assert escape_iac(b"a\xffb") == b"a\xff\xffb"


def test_line_buffer():
    lb = LineBuffer()
    assert lb.feed("um\r\ndo") == ["um"]
    assert lb.feed("is\n\rtres\n") == ["dois", "tres"]
    lb.feed("prompt> ")
    assert lb.flush() == "prompt> "
    assert lb.flush() is None


def test_connection_roundtrip():
    async def scenario():
        received = []

        async def handle(reader, writer):
            writer.write(bytes([IAC, WILL, OPT_ECHO]) + "Bem-vindo à masmorra\r\nNome: ".encode("utf-8"))
            await writer.drain()
            got = await reader.readuntil(b"\r\n")
            received.append(got)
            writer.write(b"Ola " + got.strip() + b"\r\n")
            await writer.drain()
            writer.close()

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        lines, status = [], []
        conn = TelnetConnection(lines.append, status.append)
        await conn.connect("127.0.0.1", port)
        for _ in range(50):
            if "Nome: " in lines:
                break
            await asyncio.sleep(0.05)
        assert conn.server_echo
        conn.send("Fred")
        for _ in range(50):
            if status and status[-1] == "Desconectado.":
                break
            await asyncio.sleep(0.05)
        server.close()
        return lines, status, received

    lines, status, received = asyncio.run(scenario())
    assert lines[:3] == ["Bem-vindo à masmorra", "Nome: ", "Ola Fred"]
    # a resposta à negociação chega antes do comando
    assert received[0].endswith(b"Fred\r\n")
    assert status[-1] == "Desconectado."


def test_reconnect_keeps_new_connection():
    async def scenario():
        conns = []

        async def handle(reader, writer):
            conns.append(writer)
            writer.write(f"sessao {len(conns)}\r\n".encode())
            await writer.drain()
            try:
                await reader.read()
            except ConnectionError:
                pass

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        lines, status = [], []
        conn = TelnetConnection(lines.append, status.append)
        await conn.connect("127.0.0.1", port)
        await asyncio.sleep(0.2)
        await conn.disconnect()
        await conn.connect("127.0.0.1", port)
        await asyncio.sleep(0.3)
        alive = conn.connected
        await conn.disconnect()
        for w in conns:
            w.close()
        server.close()
        await server.wait_closed()
        await asyncio.sleep(0.05)
        return lines, status, alive

    lines, status, alive = asyncio.run(scenario())
    assert alive
    assert "sessao 1" in lines and "sessao 2" in lines
    assert status.count("Desconectado.") == 2


def test_eor_negotiated_and_marks_positions():
    from mud4all.telnet import EOR, OPT_EOR

    p = TelnetParser()
    _, rep = p.feed(bytes([IAC, WILL, OPT_EOR]))
    assert rep == bytes([IAC, DO, OPT_EOR])
    data, _ = p.feed(b"sala\r\n100pv >" + bytes([IAC, EOR]) + b"mais")
    assert data == b"sala\r\n100pv >mais" and p.mark_offsets == [13]


def test_prompt_with_eor_goes_to_on_prompt():
    from mud4all.telnet import EOR

    async def scenario():
        async def handle(reader, writer):
            writer.write(b"Uma sala escura.\r\n9999pv 9999pm 9999pe >" + bytes([IAC, EOR]) + b"Um orc chega.\r\n")
            await writer.drain()
            await asyncio.sleep(0.5)
            writer.close()

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        lines, prompts, status = [], [], []
        conn = TelnetConnection(lines.append, status.append, on_prompt=prompts.append)
        await conn.connect("127.0.0.1", port)
        for _ in range(40):
            if status and status[-1] == "Desconectado.":
                break
            await asyncio.sleep(0.05)
        server.close()
        await server.wait_closed()
        return lines, prompts

    lines, prompts = asyncio.run(scenario())
    assert prompts == ["9999pv 9999pm 9999pe >"]
    assert lines == ["Uma sala escura.", "Um orc chega."]


def test_connect_timeout_says_why(monkeypatch):
    async def times_out(host, port):
        raise asyncio.TimeoutError

    monkeypatch.setattr(asyncio, "open_connection", times_out)
    status = []
    conn = TelnetConnection(lambda line: None, status.append)
    asyncio.run(conn.connect("exemplo.invalid", 4000))
    assert status[-1] == "Falha ao conectar: o servidor não respondeu. Confira a sua internet ou tente mais tarde."


def test_refused_connection_is_explained_without_the_system_text():
    with socket.socket() as free:  # uma porta em que ninguém escuta
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    status = []
    conn = TelnetConnection(lambda line: None, status.append)
    assert asyncio.run(conn.connect("127.0.0.1", port)) is False
    assert status[-1] == ("Falha ao conectar: o servidor recusou a conexão. "
                          "O MUD pode estar desligado, ou a porta está errada.")


@pytest.mark.parametrize("error, expected", [
    # IPv4 e IPv6 falhando juntos, como o asyncio entrega para "localhost".
    (OSError(f"Multiple exceptions: [Errno {errno.ECONNREFUSED}] Connect call failed ('127.0.0.1', 4001), "
             f"[Errno {errno.ECONNREFUSED}] Connect call failed ('::1', 4001, 0, 0)"), "o servidor recusou"),
    (OSError("[WinError 1225] The remote computer refused the network connection"), "o servidor recusou"),
    (socket.gaierror(8, "nodename nor servname provided, or not known"), "o endereço não foi encontrado"),
    (OSError(errno.ENETUNREACH, "Network is unreachable"), "não há caminho"),
    (OSError(errno.ETIMEDOUT, "Operation timed out"), "o servidor não respondeu"),
    (OSError("outra coisa"), "outra coisa"),
])
def test_connect_problem(error, expected):
    assert connect_problem(error).startswith(expected)


def test_connecting_again_closes_the_old_connection():
    async def scenario():
        ended = []

        async def handle(reader, writer):
            writer.write(b"oi\r\n")
            await writer.drain()
            await reader.read()  # termina quando o cliente fecha
            ended.append(True)
            writer.close()

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        lost = []
        conn = TelnetConnection(lambda line: None, lambda message: None, on_lost=lambda: lost.append(True))
        await conn.connect("127.0.0.1", port)
        await asyncio.sleep(0.1)
        await conn.connect("127.0.0.1", port)  # sem desconectar antes
        await asyncio.sleep(0.2)
        alive = conn.connected
        await conn.disconnect()
        server.close()
        await server.wait_closed()
        await asyncio.sleep(0.05)
        return ended, lost, alive

    ended, lost, alive = asyncio.run(scenario())
    assert alive and len(ended) >= 1 and lost == []
