"""O que a janela e o modo terminal fazem igual com as linhas e os comandos (session.py)."""

from vip_host import FakeHost, make

from mud4all.logs import logs_dir
from mud4all.scripts import Alias, LoopGuard, ScriptStore, Trigger
from mud4all.session import CommandRunner, find_gag, process_line, rename_world_data
from mud4all.vip.manager import ScriptManager
from mud4all.worlds import World, WorldStore


def runner_for(interp, aliases=(), secret=False):
    sent, shown, status = [], [], []
    runner = CommandRunner(vip=lambda: interp, aliases=lambda: list(aliases), send=sent.append,
                           send_shown=shown.append, secret=lambda: secret, status=status.append)
    return runner, sent, shown, status


def test_find_gag_skips_broken_patterns():
    gags = [{"pattern": None}, {"pattern": "* diz: *", "hide": True}]
    assert find_gag(gags, "Ana diz: oi") is gags[1]
    assert find_gag(gags, "nada") is None


def test_process_line_joins_window_triggers_gags_and_vip_scripts():
    interp, _host = make("#trigger {* chega.} {#sub {chegou %1}}")
    triggers = [Trigger("", "lobo", commands=["fugir"])]
    scripts = {"triggers": triggers, "aliases": []}.get
    line = process_line("Um lobo chega.", [], scripts=scripts, guard=LoopGuard(), gags=[], vip=interp,
                        triggers_on=True, now=0.0)
    assert line.replaced and line.text == "chegou Um lobo"
    assert line.triggers.commands == ["fugir"] and not line.hide and not line.silent

    gagged = process_line("Ana diz: oi", [], scripts=scripts, guard=LoopGuard(), gags=[{"pattern": "* diz: *"}],
                          vip=interp, triggers_on=False, now=0.0)
    assert gagged.silent and not gagged.hide and not gagged.replaced and not gagged.triggers.commands


def test_blank_lines_are_hidden_only_when_asked():
    interp, _host = make("#trigger {lixo} {#sub { }}")

    def run(text, **options):
        return process_line(text, [], scripts=lambda kind: [], guard=LoopGuard(), gags=[], vip=interp,
                            triggers_on=True, now=0.0, **options)

    for blank in ("", "   ", "\t"):
        assert run(blank, skip_blank=True).hide
        assert not run(blank).hide
    assert run("lixo", skip_blank=True).hide  # um #sub deixou a linha em branco
    assert not run("Um lobo chega.", skip_blank=True).hide


def test_typed_line_scripts_passthru_aliases_and_variables():
    interp, host = make("#alias k {kill %1}")
    interp.run("#var alvo rato")
    runner, sent, _shown, _status = runner_for(interp, [Alias("oi", ["say oi"])])
    runner.typed(">@alvo k", ";;", True)
    runner.typed("k @alvo", "", True)
    runner.typed("oi", "", True)
    runner.typed("olhar @alvo", "", True)
    runner.typed("olhar @alvo", "", False)
    runner.typed("#var hp 5", "", True)
    assert sent == ["@alvo k", "say oi", "olhar rato", "olhar @alvo"]
    assert host.sent == ["kill rato"] and interp.get_var("hp") == "5"
    assert runner.wants_script("#say x", True) and not runner.wants_script("#say x", False)


def test_window_and_file_aliases_calling_each_other_stop():
    interp, _host = make("#alias b {a}")
    runner, sent, shown, status = runner_for(interp, [Alias("a", ["b"])])
    interp.host.window_alias = runner.window_alias
    assert runner.window_alias("a")
    assert status == ["Aliases chamando uns aos outros sem parar."]
    assert not sent and not shown


def test_trigger_commands_wait_while_the_mud_asks_for_a_password():
    interp, _host = make()
    runner, _sent, shown, _status = runner_for(interp, secret=True)
    runner.run_all(["norte"])
    assert shown == []


def test_rename_world_moves_vipmud_files_and_variables(tmp_path, monkeypatch):
    monkeypatch.setattr("mud4all.config.config_dir", lambda: tmp_path)
    monkeypatch.setattr("mud4all.logs.config_dir", lambda: tmp_path)
    monkeypatch.setattr("mud4all.sound.config_dir", lambda: tmp_path)
    source = tmp_path / "v.set"
    source.write_text("#alias k {kill %1}", encoding="utf-8")
    worlds = WorldStore(tmp_path / "worlds.json")
    worlds.put(World("Velho", "h", 1))
    scripts = ScriptStore(tmp_path / "scripts.json")
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    manager.library.import_file(source, "Velho")
    manager.interpreter(FakeHost("Velho"), "Velho").run("#var hp 10")
    (logs_dir() / "Velho").mkdir(parents=True)
    worlds.put(World("Novo", "h", 1), replacing=worlds.find("Velho"))
    assert rename_world_data("Velho", "Novo", worlds, scripts, manager) is None
    assert [f.world for f in manager.library.files] == ["Novo"]
    assert manager.library.file_path(manager.library.files[0]).exists()
    assert manager.variables.world("Novo").get("hp") == "10"
    assert (logs_dir() / "Novo").is_dir()

