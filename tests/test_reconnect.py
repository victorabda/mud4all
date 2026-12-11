import asyncio

from mud4all import reconnect
from mud4all.reconnect import DELAYS, Reconnector
from mud4all.telnet import TelnetConnection


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_delays_grow_and_then_give_up():
    r = Reconnector(Clock())
    r.connected()
    got = [r.lost()] + [r.failed() for _ in DELAYS[1:]]
    assert got == list(DELAYS)
    assert r.retrying
    assert r.failed() is None and not r.retrying


def test_quit_command_does_not_reconnect():
    clock = Clock()
    r = Reconnector(clock)
    for command in ("quit", " Sair ", "0"):
        r.connected()
        r.sent(command)
        clock.t += 2
        assert r.lost() is None and not r.retrying


def test_old_quit_or_later_command_still_reconnects():
    clock = Clock()
    r = Reconnector(clock)
    r.connected()
    r.sent("quit")
    clock.t += reconnect.QUIT_WINDOW + 1
    assert r.lost() == DELAYS[0]
    r.connected()
    r.sent("quit")
    r.sent("olhar")
    assert r.lost() is not None


def test_connection_that_keeps_dropping_stops_and_stable_one_starts_over():
    clock = Clock()
    r = Reconnector(clock)
    for expected in DELAYS:
        r.connected()
        clock.t += 1
        assert r.lost() == expected
    r.connected()
    assert r.lost() is None
    r.connected()
    clock.t += reconnect.STABLE_AFTER
    assert r.lost() == DELAYS[0]


def test_on_lost_only_when_the_server_drops():
    async def scenario():
        writers = []

        async def handle(reader, writer):
            writers.append(writer)
            try:
                await reader.read()
            except ConnectionError:
                pass

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        lost = []
        conn = TelnetConnection(lambda line: None, lambda msg: None, on_lost=lambda: lost.append(1))

        assert await conn.connect("127.0.0.1", port)
        await asyncio.sleep(0.1)
        await conn.disconnect()
        by_user = len(lost)

        assert await conn.connect("127.0.0.1", port)
        await asyncio.sleep(0.1)
        writers[-1].close()
        await asyncio.sleep(0.2)
        for w in writers:
            w.close()
        server.close()
        await server.wait_closed()
        await asyncio.sleep(0.05)
        return by_user, len(lost)

    assert asyncio.run(scenario()) == (0, 1)


def test_disconnect_cancels_a_connection_in_progress(monkeypatch):
    class Writer:
        closed = False

        def close(self):
            self.closed = True

        def is_closing(self):
            return self.closed

    writer = Writer()

    async def slow_open(host, port):
        await asyncio.sleep(0.1)
        return None, writer

    monkeypatch.setattr(asyncio, "open_connection", slow_open)

    async def scenario():
        conn = TelnetConnection(lambda line: None, lambda msg: None)
        pending = asyncio.ensure_future(conn.connect("exemplo", 1))
        await asyncio.sleep(0.02)
        await conn.disconnect()
        return await pending, conn.connected

    assert asyncio.run(scenario()) == (False, False)
    assert writer.closed
