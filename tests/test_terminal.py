import asyncio
import io

import pytest

from mud4all import logs
from mud4all.__main__ import has_display, main
from mud4all.config import Config
from mud4all.i18n import TERMINAL_HELP
from mud4all.scripts import WILDCARD, Alias, ScriptStore, Trigger
from mud4all.speech import Speech, _Auto
from mud4all.telnet import IAC, WILL, WONT, OPT_ECHO
from mud4all.terminal import HELP_TEXT, TerminalClient, clean_line
from mud4all.worlds import World, WorldStore


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(logs, "config_dir", lambda: tmp_path)
    (tmp_path / "worlds.json").write_text('{"worlds": []}', encoding="utf-8")
    return Config(tmp_path / "config.json"), WorldStore(tmp_path / "worlds.json"), tmp_path


async def until(condition, seconds=3.0):
    for _ in range(int(seconds / 0.02)):
        if condition():
            return
        await asyncio.sleep(0.02)
    raise AssertionError("tempo esgotado")


def logged(tmp_path):
    return "".join(p.read_text(encoding="utf-8") for p in sorted((tmp_path / "logs").rglob("*.txt")))


def test_play_session_with_password_gags_and_log(env):
    config, worlds, tmp_path = env
    config.data["gags"] = [{"pattern": "*barulho*", "hide": True}]
    worlds.put(World("Teste", "127.0.0.1", 1))
    received = []

    async def scenario():
        async def handle(reader, writer):
            writer.write("Bem-vindo à masmorra\r\num barulho chato\r\n".encode())
            writer.write(bytes([IAC, WILL, OPT_ECHO]) + b"Senha:\r\n")
            received.append(await reader.readline())
            writer.write(bytes([IAC, WONT, OPT_ECHO]) + b"\x1b[31mUm orc chega.\x1b[0m\r\n")
            received.append(await reader.readline())
            received.append(await reader.readline())
            writer.close()

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        worlds.find("Teste").port = server.sockets[0].getsockname()[1]
        out = io.StringIO()
        client = TerminalClient(config, worlds, out=out)
        lines = asyncio.Queue()
        task = asyncio.ensure_future(client.run(lines, world_name="teste"))
        await until(lambda: "Senha:" in out.getvalue() and client.conn.server_echo)
        lines.put_nowait("s3gredo")
        await until(lambda: "Um orc chega." in out.getvalue())
        lines.put_nowait("olhar")
        lines.put_nowait("//emote ri")
        await until(lambda: len(received) == 3)
        lines.put_nowait("/sair")
        await asyncio.wait_for(task, 3)
        server.close()
        return out.getvalue()

    output = asyncio.run(scenario())
    # A primeira linha vem junto com as respostas da negociação telnet.
    assert received[0].endswith(b"s3gredo\r\n")
    assert received[1].endswith(b"olhar\r\n") and received[2] == b"/emote ri\r\n"
    assert "Bem-vindo à masmorra" in output and "barulho" not in output
    assert "\x1b" not in output
    log = logged(tmp_path)
    assert "Um orc chega." in log and "olhar" in log
    assert "s3gredo" not in log


def test_commands(env):
    config, worlds, tmp_path = env
    worlds.put(World("Alfa", "a.example", 1))
    worlds.put(World("Beta", "b.example", 2))

    async def scenario():
        out = io.StringIO()
        client = TerminalClient(config, worlds, out=out)
        assert client.find_world("2").name == "Beta" and client.find_world("ALFA").name == "Alfa"
        assert client.find_world("3") is None
        for line in ("/mundos", "/ajuda", "/xyz", "olhar", "/conectar nada"):
            assert await client.handle_input(line)
        assert not await client.handle_input("/quit")
        return out.getvalue()

    output = asyncio.run(scenario())
    assert "1. Alfa (a.example 1)" in output and "2. Beta (b.example 2)" in output
    assert "/reconectar" in output
    assert "Comando desconhecido." in output
    assert "Não conectado." in output
    assert "Mundo não encontrado: nada" in output


def test_speech_only_when_asked(env):
    config, worlds, _ = env

    class Out:
        name = "Fake"
        said = []

        def is_active(self):
            return True

        def speak(self, text, interrupt=False):
            self.said.append(text)

        def silence(self):
            pass

    backend = _Auto([])
    backend.outputs = [Out()]
    client = TerminalClient(config, worlds, out=io.StringIO(),
                            make_speech=lambda settings: Speech(backend=backend, settings=settings))
    client.on_line("calado")
    client.toggle_speech()
    client.on_line("falado")
    client.speech.pump()
    said = " ".join(Out.said)
    assert "falado" in said and "calado" not in said
    assert "types" not in config.speech  # o modo terminal não altera os ajustes salvos


def test_the_mud_cannot_control_the_terminal():
    hostile = "oi\x1b[2J\x1b]0;título\x07\x1b[31mvermelho\x9b\r"
    assert "\x1b" not in clean_line(hostile, False) and "\x07" not in clean_line(hostile, False)
    colored = clean_line(hostile, True)
    assert "\x1b[31m" in colored and "\x1b[2J" not in colored and "\x1b]" not in colored
    assert colored.endswith("\x1b[0m")


def test_help_text_is_translated():
    assert HELP_TEXT == TERMINAL_HELP


def test_linux_without_display_uses_the_terminal(monkeypatch):
    import mud4all.__main__ as entry
    import mud4all.terminal as terminal

    monkeypatch.setattr(entry.sys, "platform", "linux")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert not has_display()
    calls = []
    monkeypatch.setattr(terminal, "run", lambda *args: calls.append(args))
    main(["mud.example", "23"])
    assert calls == [("mud.example", 23, None, None, False)]
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    assert has_display()


def talk(client, *lines):
    async def scenario():
        for line in lines:
            assert await client.handle_input(line)

    asyncio.run(scenario())


def client_for(env):
    config, worlds, _ = env
    out = io.StringIO()
    return TerminalClient(config, worlds, out=out), worlds, out


def test_create_world(env):
    client, worlds, out = client_for(env)
    talk(client, "/novo", "Meu MUD", "mud.example", "", "Fred")
    assert client.hide_input  # a próxima pergunta é a senha
    talk(client, "s3gredo")
    assert not client.hide_input
    talk(client, "Nome:", "7", "talvez", "s", "x", "s", "olhar; pontos ;")
    w = WorldStore(worlds.path).find("Meu MUD")
    assert (w.host, w.port, w.character, w.password, w.name_prompt, w.login_delay, w.commands) == (
        "mud.example", 4000, "Fred", "s3gredo", "Nome:", 7.0, ["olhar", "pontos"])
    assert w.server_sounds and w.download_sounds == "yes" and "Responda s ou n." in out.getvalue()
    assert "Responda s, n ou p." in out.getvalue()
    assert "s3gredo" not in out.getvalue() and "Mundo Meu MUD salvo." in out.getvalue()


def test_invalid_answers_are_asked_again(env):
    client, worlds, out = client_for(env)
    worlds.put(World("Ocupado", "h", 1))
    talk(client, "/novo", "", "123", "ocupado", "Novo", "", "h", "abc", "70000", "23", "", "", "", "99", "", "", "", "")
    text = out.getvalue()
    for message in ("Digite um nome.", "só números", "Já existe um mundo", "Informe o endereço",
                    "de 1 a 65535", "de 0 a 60"):
        assert message in text
    assert worlds.find("Novo").port == 23


def test_edit_keeps_and_clears_values_and_hides_password(env):
    client, worlds, out = client_for(env)
    worlds.put(World("A", "h", 23, "Fred", ["say a;b"], "s3gredo", "Nome:", 7.0))
    worlds.find("A").speech = {"speed": 2.0}
    worlds.find("A").log = False
    worlds.set_default(worlds.find("A"))
    talk(client, "/editar a", "B", "", "", "-", "", "", "", "", "", "")
    w = WorldStore(worlds.path).find("B")
    assert (w.host, w.port, w.character, w.password, w.commands) == ("h", 23, "", "s3gredo", ["say a;b"])
    assert w.speech == {"speed": 2.0} and w.log is False
    assert worlds.default.name == "B" and worlds.find("A") is None
    assert "s3gredo" not in out.getvalue()


def test_cancel_changes_nothing(env):
    client, worlds, out = client_for(env)
    talk(client, "/novo", "Quase", "/cancelar")
    assert worlds.worlds == [] and "Cancelado." in out.getvalue()
    talk(client, "/mundos")  # voltou a aceitar comandos


def test_delete_needs_confirmation_and_default_toggles(env):
    client, worlds, _ = client_for(env)
    worlds.put(World("A", "h", 1))
    talk(client, "/excluir A", "")
    assert worlds.find("A") is not None
    talk(client, "/padrao 1")
    assert worlds.default.name == "A"
    talk(client, "/padrao 1")
    assert worlds.default is None
    talk(client, "/excluir A", "s")
    assert WorldStore(worlds.path).worlds == []


def test_aliases_separator_and_triggers_in_the_terminal(env):
    config, worlds, tmp_path = env
    config.ui.update(separator_on=True, separator=";;")
    worlds.put(World("Teste", "127.0.0.1", 1))
    scripts = ScriptStore(tmp_path / "scripts.json")
    scripts.put("aliases", Alias("k", ["matar %1"]), None)
    scripts.put("triggers", Trigger("", "* chegou.", WILDCARD, ["olhar %1"], sound="porta.wav"), "Teste")
    scripts.put("triggers", Trigger("", "segredo", hide=True), None)
    received, played = [], []

    class FakePlayer:
        def play(self, *args, **options):
            played.append(args)

        def stop(self, **filters):
            pass

        def pump(self):
            pass

        def close(self):
            pass

    async def scenario():
        async def handle(reader, writer):
            writer.write("Um orc chegou.\r\num segredo\r\n".encode())
            for _ in range(4):
                received.append((await reader.readline()).decode().strip())
            writer.close()

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        worlds.find("Teste").port = server.sockets[0].getsockname()[1]
        out = io.StringIO()
        client = TerminalClient(config, worlds, out=out, scripts=scripts, player=FakePlayer())
        lines = asyncio.Queue()
        task = asyncio.ensure_future(client.run(lines, world_name="teste"))
        await until(lambda: len(received) == 1)
        lines.put_nowait("k rato;;alias x a;b")
        lines.put_nowait("\\k cru")
        await until(lambda: len(received) == 4)
        lines.put_nowait(None)
        await task
        server.close()
        return out.getvalue()

    output = asyncio.run(scenario())
    assert received == ["olhar Um orc", "matar rato", "alias x a;b", "k cru"]
    assert played == [("porta.wav", 100, False)]
    assert "segredo" not in output
    assert "k rato;;alias x a;b" in logged(tmp_path)


def test_msp_lines_never_show_in_the_terminal(env):
    client, worlds, out = client_for(env)
    client.on_line("!!SOUND(trovao V=50)")
    client.on_line("Fulano diz: !!SOUND(trovao)")
    text = out.getvalue()
    assert "!!SOUND(trovao V=50)" not in text and "Fulano diz: !!SOUND(trovao)" in text
