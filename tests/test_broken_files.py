import os

import pytest

from mud4all.config import Config
from mud4all.worlds import WorldStore


@pytest.mark.parametrize("content", ['{"worlds": [', "[]", '{"worlds": 1}', '{"worlds": [{"name": "sem host"}]}',
                                     '{"worlds": ["texto"]}'])
def test_broken_worlds_file_is_backed_up_before_overwrite(tmp_path, content):
    path = tmp_path / "worlds.json"
    path.write_text(content, encoding="utf-8")
    store = WorldStore(path)
    assert store.backup == tmp_path / "worlds.json.corrompido"
    store.save()
    assert store.backup.read_text(encoding="utf-8") == content
    if os.name != "nt":  # o Windows não tem essas permissões
        assert store.backup.stat().st_mode & 0o077 == 0  # senhas: só o dono lê


@pytest.mark.parametrize("content", ['{"ui": ', "[]", '{"ui": 3}', '{"gags": {}}'])
def test_broken_config_file_is_backed_up_and_defaults_used(tmp_path, content):
    path = tmp_path / "config.json"
    path.write_text(content, encoding="utf-8")
    config = Config(path)
    assert config.ui["theme"] == "dark" and config.data["gags"] == []
    config.save()
    assert config.backup.read_text(encoding="utf-8") == content


def test_backups_are_reused_or_numbered_never_overwritten(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("um", encoding="utf-8")
    first = Config(path).backup
    assert Config(path).backup == first  # mesmo defeito: não acumula cópias
    path.write_text("dois", encoding="utf-8")
    second = Config(path).backup
    assert second != first
    assert (first.read_text(), second.read_text()) == ("um", "dois")


def test_good_or_missing_files_make_no_backup(tmp_path):
    assert Config(tmp_path / "config.json").backup is None
    store = WorldStore(tmp_path / "worlds.json")
    assert store.backup is None
    store.save()
    assert WorldStore(tmp_path / "worlds.json").backup is None
    assert not list(tmp_path.glob("*.corrompido*"))
