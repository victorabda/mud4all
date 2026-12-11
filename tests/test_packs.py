import json
import zipfile

import pytest

from mud4all.packs import SCRIPTS_FILE, PackError, describe, export_pack, install_pack, read_pack
from mud4all.scripts import Alias, Key, ScriptStore, Trigger
from test_sound import touch


def store_with_items(tmp_path, sounds):
    touch(sounds / "golpes" / "espada1.wav", b"um")
    touch(sounds / "golpes" / "espada2.wav", b"dois")
    store = ScriptStore(tmp_path / "scripts.json")
    store.put("aliases", Alias("bb", ["levantar", "olhar"]), None)
    store.put("triggers", Trigger("golpe", "* te acerta*", sound="golpes/espada1.wav", random_sound=True), "Mundo")
    store.put("triggers", Trigger("sumiu", "x", sound="nada.wav", commands=["olhar"]), "Mundo")
    store.put("keys", Key("F2", ["beber pocao"]), None)
    return store


def test_export_and_import_bring_items_and_sounds(tmp_path):
    mine, theirs = tmp_path / "meus-sons", tmp_path / "sons-dele"
    store = store_with_items(tmp_path, mine)
    items = {kind: [item for item, _scope in store.listing(kind, "Mundo")] for kind in ("aliases", "triggers", "keys")}
    target = tmp_path / "pacote.zip"
    assert export_pack(target, items, mine) == ["nada.wav"]

    pack = read_pack(target)
    assert sorted(pack.sounds) == ["golpes/espada1.wav", "golpes/espada2.wav"]
    lines = describe(pack)
    assert "Alias bb: envia levantar | olhar" in lines and "Key F2: envia beber pocao" in lines
    assert any("olhar" in line and "sumiu" in line for line in lines)

    other = ScriptStore(tmp_path / "outro.json")
    result = install_pack(pack, other, "Mundo dele", replace=False, root=theirs)
    assert (result.added, result.replaced, result.kept) == (4, 0, 0)
    golpe = other.find("triggers", "golpe", "Mundo dele")
    assert golpe.sound == "golpes/espada1.wav" and (theirs / "golpes" / "espada2.wav").read_bytes() == b"dois"
    assert other.find("triggers", "sumiu", "Mundo dele").sound == ""


def test_import_never_overwrites_sounds_and_respects_existing_items(tmp_path):
    mine, theirs = tmp_path / "meus", tmp_path / "dele"
    store = store_with_items(tmp_path, mine)
    target = tmp_path / "p.zip"
    export_pack(target, {"triggers": store.listing("triggers", "Mundo")[0:1] and
                         [store.find("triggers", "golpe", "Mundo")]}, mine)
    touch(theirs / "golpes" / "espada1.wav", b"outro som")
    other = ScriptStore(tmp_path / "outro.json")
    other.put("triggers", Trigger("golpe", "antigo"), None)
    kept = install_pack(read_pack(target), other, None, replace=False, root=theirs)
    assert (kept.added, kept.kept) == (0, 1) and other.find("triggers", "golpe", None).pattern == "antigo"
    replaced = install_pack(read_pack(target), other, None, replace=True, root=theirs)
    assert replaced.replaced == 1
    golpe = other.find("triggers", "golpe", None)
    assert golpe.sound == "golpes/2/espada1.wav"
    assert (theirs / "golpes" / "espada1.wav").read_bytes() == b"outro som"


def write_zip(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return path


def scripts_json(**items):
    return json.dumps({"version": 1, **items})


def test_paths_outside_the_folder_and_other_files_are_ignored(tmp_path):
    path = write_zip(tmp_path / "mal.zip", {
        SCRIPTS_FILE: scripts_json(triggers=[{"name": "t", "pattern": "x", "sound": "../../fora.wav"}]),
        "sons/../../fora.wav": b"x", "/etc/cron.wav": b"x", "sons/ok.wav": b"ok", "sons/virus.exe": b"x",
        "leia.txt": b"x",
    })
    pack = read_pack(path)
    assert list(pack.sounds) == ["ok.wav"]
    assert sorted(pack.ignored) == ["/etc/cron.wav", "leia.txt", "sons/../../fora.wav", "sons/virus.exe"]
    assert pack.items["triggers"][0].sound == ""
    install_pack(pack, ScriptStore(tmp_path / "s.json"), None, False, root=tmp_path / "sons")
    assert not (tmp_path / "fora.wav").exists()


def test_huge_file_is_refused_by_its_real_size(tmp_path, monkeypatch):
    import mud4all.packs as packs

    monkeypatch.setattr(packs, "MAX_SOUND_BYTES", 1000)
    path = write_zip(tmp_path / "bomba.zip", {SCRIPTS_FILE: scripts_json(), "sons/grande.wav": b"\0" * 50000})
    with pytest.raises(PackError, match="grande demais"):
        read_pack(path)


def test_total_size_is_limited(tmp_path, monkeypatch):
    import mud4all.packs as packs

    monkeypatch.setattr(packs, "MAX_TOTAL_BYTES", 1500)
    path = write_zip(tmp_path / "muitos.zip", {SCRIPTS_FILE: scripts_json(),
                                               **{f"sons/{i}.wav": b"\1" * 1000 for i in range(3)}})
    with pytest.raises(PackError):
        read_pack(path)


@pytest.mark.parametrize("content", [b"nao e zip", None, "{]", json.dumps({"triggers": "x"}),
                                     json.dumps({"triggers": [{"pattern": "sem nome"}]})])
def test_broken_packs_are_refused(tmp_path, content):
    path = tmp_path / "ruim.zip"
    if content is None:
        write_zip(path, {"sons/a.wav": b"a"})
    elif isinstance(content, bytes):
        path.write_bytes(content)
    else:
        write_zip(path, {SCRIPTS_FILE: content})
    with pytest.raises(PackError):
        read_pack(path)
