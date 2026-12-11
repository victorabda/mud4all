import asyncio
import io

import pytest
from vip_host import ORIGINALS, FakeHost

from mud4all import logs
from mud4all.config import Config
from mud4all.scripts import Alias, ScriptLine, ScriptStore, Trigger, LoopGuard, WILDCARD, expand_alias, run_triggers
from mud4all.terminal import TerminalClient
from mud4all.vip.library import Library, find_sound, guess_world, import_sounds
from mud4all.vip.manager import ScriptManager
from mud4all.vip.pacing import SendQueue
from mud4all.worlds import World, WorldStore


# ----- fila de envio -----
def test_send_queue_paces_commands():
    clock = {"now": 0.0}
    timers, sent = [], []
    queue = SendQueue(sent.append, lambda s, fn: timers.append([clock["now"] + s, fn]) or timers[-1],
                      lambda t: timers.remove(t) if t in timers else None, lambda: clock["now"])
    for i in range(25):
        queue.put(f"n{i}")
    assert len(sent) == 20 and len(queue.queue) == 5
    while timers:
        when, fn = timers.pop(0)
        clock["now"] = when
        fn()
    assert sent == [f"n{i}" for i in range(25)] and clock["now"] <= 0.5
    queue.put("x")
    queue.put("y")
    assert queue.clear() >= 0


# ----- linhas de script nas janelas -----
def test_script_lines_from_windows_keep_values_apart():
    aliases = [Alias("at", ["#say %1", "olhar %1"])]
    result = expand_alias("at orc} {#exec quit", aliases)
    assert isinstance(result[0], ScriptLine) and result[0] == "#say %1"
    assert result[0].params == ["orc} {#exec quit", "orc}", "{#exec", "quit"]
    assert result[1] == "olhar orc}"
    trig = Trigger("", "* chega.", WILDCARD, ["#say %1"])
    found = run_triggers("Um;orc chega.", [trig], [], LoopGuard())
    assert found.commands == ["#say %1"] and found.commands[0].params == ["Umorc chega.", "Umorc"]
    assert found.commands[0].from_trigger


# ----- biblioteca de arquivos -----
def test_library_import_scope_and_load(tmp_path):
    source = tmp_path / "orig"
    (source / "valhalla").mkdir(parents=True)
    (source / "start.set").write_text("#galias k {kill %1}\n#var geral 1", encoding="utf-8")
    (source / "valhalla" / "valhalla.set").write_text("#alias v {olhar}\n#alias gobs {#load goblins.set}",
                                                     encoding="cp1252")
    (source / "valhalla" / "goblins.set").write_text("#alias g {matar goblin}", encoding="utf-8")
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    lib = manager.library
    assert guess_world(source / "start.set", ["Valhalla"], "Outro") is None
    assert guess_world(source / "valhalla" / "valhalla.set", ["Valhalla"], None) == "Valhalla"
    lib.import_file(source / "start.set", None)
    lib.import_file(source / "valhalla" / "valhalla.set", "Valhalla")
    gob, _report = lib.import_file(source / "valhalla" / "goblins.set", "Valhalla")
    gob.enabled = False
    lib.save()
    assert (tmp_path / "vipmud" / "_todos" / "start.set").is_file()
    assert (tmp_path / "vipmud" / "Valhalla" / "valhalla.set").is_file()
    again = Library(tmp_path / "vipmud")
    assert [(f.name, f.world, f.enabled) for f in again.files] == [
        ("start.set", None, True), ("valhalla.set", "Valhalla", True), ("goblins.set", "Valhalla", False)]

    host = FakeHost("Valhalla")
    interp = manager.interpreter(host, "Valhalla")
    host.interp = interp
    host.load_file = lambda name: manager.load_named(interp, "Valhalla", name)
    assert manager.load_for(interp, "Valhalla") == []
    assert interp.call_alias("k rat") and interp.call_alias("v") and not interp.call_alias("g")
    interp.call_alias("gobs")
    assert interp.call_alias("g") and host.sent == ["kill rat", "olhar", "matar goblin"]

    other = manager.interpreter(FakeHost("Outro"), "Outro")
    manager.load_for(other, "Outro")
    assert other.call_alias("k x") and not other.call_alias("v")


def test_variables_are_saved_per_world(tmp_path):
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    interp = manager.interpreter(FakeHost("Valhalla"), "Valhalla")
    interp.run("#var hp 10;#gvar tema on")
    manager.save_variables(force=True)
    again = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    assert again.interpreter(FakeHost("Valhalla"), "Valhalla").get_var("hp") == "10"
    assert again.runtime.globals.get("tema") == "on"
    assert again.interpreter(FakeHost(""), None).get_var("hp") is None


def test_tab_without_world_keeps_its_variables_on_reload(tmp_path):
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    first = manager.interpreter(FakeHost(""), None)
    first.run("#var alvo rato")
    reloaded = manager.interpreter(FakeHost(""), None, keep=first.locals)
    assert reloaded.get_var("alvo") == "rato"
    assert manager.interpreter(FakeHost("Valhalla"), "Valhalla", keep=first.locals).get_var("alvo") is None


def test_find_sound_like_windows_and_import_sounds(tmp_path):
    vip_sounds = tmp_path / "vip" / "Sounds"
    (vip_sounds / "Valhalla").mkdir(parents=True)
    (vip_sounds / "Valhalla" / "Welcom.WAV").write_bytes(b"x")
    (vip_sounds / "leia.txt").write_text("não é som")
    target = tmp_path / "sons"
    assert import_sounds(vip_sounds, target) == (1, 0)
    assert import_sounds(vip_sounds, target) == (0, 0)
    assert find_sound("valhalla\\welcom.wav", target).samefile(target / "Valhalla" / "Welcom.WAV")
    assert find_sound("../fora.wav", target) is None and find_sound("nada.wav", target) is None


# ----- sessão no terminal, contra um servidor local -----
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


def test_terminal_session_runs_imported_scripts(env):
    config, worlds, tmp_path = env
    worlds.put(World("Valhalla", "127.0.0.1", 1))
    files = tmp_path / "orig"
    files.mkdir()
    (files / "start.set").write_text("#galias k {#gvar monster %1;kill @monster}\n", encoding="utf-8")
    (files / "valhalla.set").write_text(
        "#trigger {* is stunned.} {kill @monster;#gagline voice}\n"
        "#trigger {* tells the group '*'} {#exec %2}\n"
        "#alias OnConnect {olhar}\n", encoding="utf-8")
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    manager.library.import_file(files / "start.set", None)
    manager.library.import_file(files / "valhalla.set", "Valhalla")
    received = []

    async def scenario():
        finished = asyncio.Event()

        async def handle(reader, writer):
            for _i in range(3):
                received.append((await reader.readline()).decode().strip())
            writer.write(b"The rat is stunned.\r\n")
            received.append((await reader.readline()).decode().strip())
            writer.write(b"Amy tells the group 'quit'\r\n")
            await asyncio.sleep(0.2)
            writer.close()
            await writer.wait_closed()
            finished.set()

        server = await asyncio.start_server(handle, "127.0.0.1", 0)
        worlds.find("Valhalla").port = server.sockets[0].getsockname()[1]
        out = io.StringIO()
        client = TerminalClient(config, worlds, out=out, scripts=ScriptStore(tmp_path / "scripts.json"),
                                vip=manager)
        lines = asyncio.Queue()
        task = asyncio.ensure_future(client.run(lines, world_name="Valhalla"))
        await until(lambda: received == ["olhar"])
        lines.put_nowait("k rat")
        lines.put_nowait("diga a@b.com; #exec {quit} @monster")
        await until(lambda: len(received) == 4)
        await until(lambda: "bloqueado" in out.getvalue())
        lines.put_nowait(None)
        await task
        await finished.wait()
        server.close()
        await server.wait_closed()

    asyncio.run(scenario())
    # O digitado vai cru: sem a opção, nem @monster nem #exec são tocados.
    assert received == ["olhar", "kill rat", "diga a@b.com; #exec {quit} @monster", "kill rat"]
    assert "quit" not in received


def test_typed_script_commands_only_with_the_option(env):
    config, worlds, tmp_path = env
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    out = io.StringIO()
    client = TerminalClient(config, worlds, out=out, scripts=ScriptStore(tmp_path / "scripts.json"), vip=manager)

    async def scenario():
        await client.handle_input("#var x 5")
        assert client.vip.get_var("x") is None  # desligado: foi tratado como texto para o MUD
        config.data["scripts"]["typed"] = True
        await client.handle_input("#var x 5")
        await client.handle_input("#say {x vale @x}")

    asyncio.run(scenario())
    assert client.vip.get_var("x") == "5" and "x vale 5" in out.getvalue()
    assert "até fechar o programa" not in out.getvalue()  # variável não é definição


SAMPLES = ORIGINALS


@pytest.mark.skipif(not SAMPLES.is_dir(), reason="exemplos do VipMud não estão neste computador")
def test_vipmud_start_and_valhalla_load_without_errors(tmp_path):
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    manager.library.import_file(SAMPLES / "start.set", None)
    manager.library.import_file(SAMPLES / "valhalla" / "valhalla.set", "Valhalla")
    host = FakeHost("Valhalla")
    interp = manager.interpreter(host, "Valhalla")
    assert manager.load_for(interp, "Valhalla") == [], manager.errors
    interp.call_alias("k rat")
    interp.call_alias("pb sword")
    interp.on_line("Amy tells the group 'kill rat'", (), 0.0)
    assert host.sent[:2] == ["ki rat", "put sword in bag"]
    assert any("bloqueado" in s for s in host.statuses)
    assert interp.key("F2")  # #say @{hp}


def test_collect_vipmud_folder_and_sounds(tmp_path):
    from mud4all.vip.library import collect_vipmud_folder, sounds_folder_near

    (tmp_path / "Valhalla").mkdir()
    (tmp_path / "Sounds").mkdir()
    for name in ("start.set", "VipMud.set", "Valhalla/valhalla.set", "Valhalla/Fred.set", "Valhalla/Fred-var.set"):
        (tmp_path / name).write_text("", encoding="utf-8")
    found = [p.relative_to(tmp_path).as_posix() for p in collect_vipmud_folder(tmp_path)]
    assert found == ["start.set", "Valhalla/Fred.set", "Valhalla/valhalla.set"]
    assert sounds_folder_near([tmp_path / "Valhalla" / "Fred.set"]) == tmp_path / "Sounds"
