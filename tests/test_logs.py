import os
from datetime import datetime

import pytest

from mud4all import logs
from mud4all.config import Config
from mud4all.i18n import set_language
from mud4all.logs import MB, SessionLog, cleanup, safe_name, timestamp
from mud4all.worlds import World, WorldStore

WHEN = datetime(2026, 12, 9, 15, 30, 5)


def make(tmp_path, world="TormentaMUD", character="Fred", secret="", **settings):
    base = {"max_file_mb": 0, "max_total_mb": 0, "keep_days": 0, "timestamps": False}
    base.update(settings)
    return SessionLog(world, character, base, secret=secret, root=tmp_path, now=lambda: WHEN)


def test_file_name_folder_and_content(tmp_path):
    log = make(tmp_path)
    assert not list(tmp_path.iterdir())  # sem texto, sem arquivo
    assert log.write("Você entra na ") and log.write("taverna.\n")
    log.close()
    assert log.path == tmp_path / "TormentaMUD" / "2026-12-09-153005-Fred.txt"
    assert log.path.read_text(encoding="utf-8") == "Você entra na taverna.\n"
    if os.name != "nt":  # o Windows não tem essas permissões
        assert log.path.stat().st_mode & 0o077 == 0


def test_same_second_never_overwrites(tmp_path):
    a, b = make(tmp_path, character=""), make(tmp_path, character="")
    a.write("a\n")
    b.write("b\n")
    a.close()
    b.close()
    assert [a.path.name, b.path.name] == ["2026-12-09-153005.txt", "2026-12-09-153005-2.txt"]
    assert a.path.read_text() == "a\n"


@pytest.mark.parametrize("name", ["../../etc", "a/b\\c", "..", "  ", "CON", 'x:*?"<>|'])
def test_world_name_cannot_escape_the_logs_folder(tmp_path, name):
    log = make(tmp_path, world=name, character=name)
    log.write("x\n")
    log.close()
    assert log.path.parent.parent == tmp_path
    assert safe_name(name) not in ("", ".", "..", "CON")


def test_timestamps_only_at_line_start(tmp_path):
    log = make(tmp_path, timestamps=True)
    log.write("um ")
    log.write("dois\ntrês\n")
    log.close()
    assert log.path.read_text(encoding="utf-8") == "[09/12/2026 15:30:05] um dois\n[09/12/2026 15:30:05] três\n"


def test_timestamp_date_order_follows_the_language():
    try:
        set_language("en")
        assert timestamp(WHEN) == "2026-12-09 15:30:05"
        set_language("es")
        assert timestamp(WHEN) == "09/12/2026 15:30:05"
    finally:
        set_language("pt")


def test_password_is_masked(tmp_path):
    log = make(tmp_path, secret="s3nha")
    log.write("Senha:\ns3nha\n")
    log.close()
    assert "s3nha" not in log.path.read_text()


def test_big_log_continues_in_another_file_without_cutting_lines(tmp_path):
    log = make(tmp_path, max_file_mb=1)
    line = "x" * (MB // 2) + "\n"
    for _ in range(5):
        log.write(line)
    log.close()
    files = sorted((tmp_path / "TormentaMUD").iterdir())
    assert len(files) == 3
    assert all(f.read_text().endswith("\n") for f in files)
    # Conta o texto, não os bytes: no Windows o fim de linha ocupa dois.
    assert sum(len(f.read_text()) for f in files) == 5 * len(line)


def old_file(folder, name, size, age_days, now):
    path = folder / name
    path.write_bytes(b"x" * size)
    os.utime(path, (now - age_days * 86400,) * 2)
    return path


def test_total_limit_removes_oldest_first(tmp_path):
    now = 1_000_000_000
    a = old_file(tmp_path, "2026-01-01-000000.txt", 40, 30, now)
    b = old_file(tmp_path, "2026-02-01-000000-Fred.txt", 40, 20, now)
    c = old_file(tmp_path, "2026-03-01-000000.txt", 40, 10, now)
    assert cleanup(tmp_path, max_total_bytes=90, now=now) == [a]
    assert b.exists() and c.exists()


def test_age_limit_spares_user_files_and_open_logs(tmp_path):
    now = 1_000_000_000
    old = old_file(tmp_path, "2026-01-01-000000.txt", 1, 100, now)
    mine = old_file(tmp_path, "minhas anotações.txt", 1, 100, now)
    open_one = old_file(tmp_path, "2026-01-02-000000.txt", 1, 100, now)
    logs._ACTIVE.add(open_one)
    try:
        assert cleanup(tmp_path, keep_days=30, now=now) == [old]
    finally:
        logs._ACTIVE.discard(open_one)
    assert mine.exists() and open_one.exists()


def test_no_limits_removes_nothing(tmp_path):
    old_file(tmp_path, "2000-01-01-000000.txt", 10, 9000, 1_000_000_000)
    assert cleanup(tmp_path) == []


def test_disk_error_is_reported_not_raised(tmp_path):
    blocker = tmp_path / "arquivo"
    blocker.write_text("não sou uma pasta")
    log = make(blocker)
    assert log.write("x\n") is False
    assert isinstance(log.error, OSError)


def test_logging_is_on_by_default_and_survives_editing_the_world(tmp_path):
    store = WorldStore(tmp_path / "w.json")
    world = World("A", "h", 1)
    assert world.log is True
    store.put(world)
    store.find("A").log = False
    store.save()
    store = WorldStore(tmp_path / "w.json")
    assert store.find("A").log is False
    store.put(World("A2", "h", 1), replacing=store.find("A"))  # o diálogo cria um World novo
    assert WorldStore(tmp_path / "w.json").find("A2").log is False


def test_old_files_get_the_defaults(tmp_path):
    (tmp_path / "w.json").write_text('{"worlds": [{"name": "A", "host": "h"}]}', encoding="utf-8")
    assert WorldStore(tmp_path / "w.json").find("A").log is True
    (tmp_path / "c.json").write_text('{"ui": {}}', encoding="utf-8")
    assert Config(tmp_path / "c.json").data["logs"]["max_total_mb"] == 200


@pytest.mark.parametrize("system,command", [("darwin", "open"), ("linux", "xdg-open")])
def test_open_folder_uses_the_system_program(monkeypatch, tmp_path, system, command):
    calls = []
    monkeypatch.setattr(logs.sys, "platform", system)
    monkeypatch.setattr(logs.subprocess, "Popen", calls.append)
    logs.open_path(tmp_path)
    assert calls == [[command, str(tmp_path)]]


def test_renaming_a_world_moves_its_logs_and_keeps_writing_to_the_same_file(tmp_path):
    log = make(tmp_path, world="Antigo")
    log.write("antes\n")
    assert logs.rename_world_logs("Antigo", "Novo", root=tmp_path) is None
    log.write("depois\n")
    log.close()
    assert not (tmp_path / "Antigo").exists()
    assert log.path.parent == tmp_path / "Novo"
    assert log.path.read_text() == "antes\ndepois\n"


def test_log_not_started_yet_goes_to_the_new_folder(tmp_path):
    log = make(tmp_path, world="Antigo")
    logs.rename_world_logs("Antigo", "Novo", root=tmp_path)
    log.write("x\n")
    log.close()
    assert log.path.parent == tmp_path / "Novo"


def test_renaming_into_an_existing_folder_never_overwrites(tmp_path):
    for world, text in (("Antigo", "um\n"), ("Novo", "dois\n")):
        log = make(tmp_path, world=world)
        log.write(text)
        log.close()
    assert logs.rename_world_logs("Antigo", "Novo", root=tmp_path) is None
    files = sorted((tmp_path / "Novo").iterdir())
    assert sorted(f.read_text() for f in files) == ["dois\n", "um\n"]
    assert all(logs._OUR_FILE.fullmatch(f.name) for f in files)
    assert not (tmp_path / "Antigo").exists()


def test_changing_only_the_case_of_the_name(tmp_path):
    log = make(tmp_path, world="mud")
    log.write("x\n")
    log.close()
    assert logs.rename_world_logs("mud", "MUD", root=tmp_path) is None
    assert [p.name for p in tmp_path.iterdir()] == ["MUD"]
    assert len(list((tmp_path / "MUD").iterdir())) == 1


def test_folder_shared_with_another_world_stays(tmp_path):
    log = make(tmp_path, world="a_b")
    log.write("x\n")
    log.close()
    logs.rename_world_logs("a/b", "c", other_worlds=["a_b"], root=tmp_path)
    assert log.path.exists() and not (tmp_path / "c").exists()


def test_failure_to_move_is_reported_and_the_log_goes_on(tmp_path):
    log = make(tmp_path, world="Antigo")
    log.write("antes\n")
    (tmp_path / "Novo").write_text("um arquivo no lugar da pasta")
    assert isinstance(logs.rename_world_logs("Antigo", "Novo", root=tmp_path), OSError)
    assert log.write("depois\n")
    log.close()
    assert log.path.read_text() == "antes\ndepois\n"
