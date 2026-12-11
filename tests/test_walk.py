"""Speedwalk: gravar, andar, voltar e a escrita curta (walk.py), e a ligação com a linha digitada
e com os scripts do VipMud.
"""

import pytest
from vip_host import make

from mud4all.completion import WordStore
from mud4all.session import CommandRunner, script_tool
from mud4all.walk import PathStore, TooLong, Walking, compress, parse_short, reverse_path


class Tab:
    """Uma aba de mentira: o interpretador, o envio e o relógio."""

    def __init__(self, tmp_path, source=""):
        self.interp, self.host = make(source)
        self.sent, self.messages, self.shown = [], [], []
        self.connected, self.secret, self.safe = True, False, False
        self.runner = CommandRunner(vip=lambda: self.interp, aliases=lambda: [], send=self.sent.append,
                                    send_shown=self.sent.append, secret=lambda: self.secret,
                                    status=self.messages.append)
        self.words = WordStore(tmp_path / "words.json")
        self.walk = Walking(
            store=PathStore(tmp_path / "paths.json"), world=lambda: "Valhalla", vip=lambda: self.interp,
            send=self.runner.run, connected=lambda: self.connected, secret=lambda: self.secret,
            safe=lambda: self.safe, status=self.messages.append, schedule=self.host.schedule, cancel=self.host.cancel)
        self.runner.walk = self.walk
        self.interp.host.window_alias = self.runner.window_alias
        self.interp.host.tool = lambda action, value=None: script_tool(
            action, value, walking=self.walk, words=self.words, world="Valhalla",
            set_safe=lambda on: setattr(self, "safe", on), show=self.shown.append)

    def type(self, *lines):
        for line in lines:
            self.runner.typed(line, "", True)

    def record(self, name, *moves):
        self.walk.record()
        self.type(*moves)
        self.walk.end_record(name)
        self.sent.clear()

    def finish(self):
        self.host.advance(60)


@pytest.fixture
def tab(tmp_path):
    return Tab(tmp_path)


def test_short_notation():
    assert parse_short("3n2e") == ["n", "n", "n", "e", "e"]
    assert parse_short("2ne u 1SW") == ["ne", "ne", "u", "sw"]
    assert parse_short("new") is None  # sem número, vai para o MUD
    assert parse_short("3x") is None and parse_short("3") is None
    with pytest.raises(TooLong):
        parse_short("999n")


def test_reverse_and_compress_with_english_directions():
    assert reverse_path(["n", "e", "u", "ne"]) == (["sw", "d", "w", "s"], None)
    assert reverse_path(["n", "open door"]) == (None, "open door")
    assert compress("n n e w s n".split()) == ["n", "n"]
    assert compress(["n", "open door", "s"]) == ["n", "open door", "s"]
    assert reverse_path(["fora"], {"fora": "dentro"}) == (["dentro"], None)


def test_walks_one_step_at_a_time(tab):
    tab.type(".3n2e")
    assert tab.sent == ["n"]
    tab.finish()
    assert tab.sent == ["n", "n", "n", "e", "e"]
    assert tab.messages == ["Fim do caminho."]


def test_short_notation_backwards(tab):
    tab.type("..2n1e")
    tab.finish()
    assert tab.sent == ["w", "s", "s"]


def test_other_lines_with_a_dot_go_to_the_mud(tab):
    tab.type(".new", "...", ".", "..nada")
    assert tab.sent == [".new", "...", ".", "..nada"]


def test_record_walk_and_return(tab):
    tab.record("Temple", "n", "n", "e")
    tab.type(".temple")
    tab.finish()
    assert tab.sent == ["n", "n", "e"]
    tab.sent.clear()
    tab.type("..TEMPLE")
    tab.finish()
    assert tab.sent == ["w", "s", "s"]


def test_saved_paths_survive_and_follow_the_world(tab):
    tab.record("temple", "n", "e")
    store = PathStore(tab.walk.store.path)
    assert store.paths("Valhalla") == {"temple": ["n", "e"]}
    store.rename_world("Valhalla", "Asgard")
    assert PathStore(store.path).paths("Asgard") == {"temple": ["n", "e"]}


def test_erase_compress_and_directions_only(tab):
    tab.walk.record()
    tab.type("n", "e", "w", "look", "e", "u")
    tab.walk.erase()
    assert tab.messages[-1] == "Apagado: u"
    tab.walk.end_record("a", shorten=True, directions_only=True)
    assert tab.walk.store.paths("Valhalla")["a"] == ["n", "e"]


def test_bad_name_or_empty_recording_keeps_recording(tab):
    tab.walk.record()
    assert not tab.walk.end_record("a")
    tab.type("n")
    assert not tab.walk.end_record("duas palavras")
    assert tab.walk.recording and tab.walk.recorded == ["n"]


def test_passwords_are_never_recorded_or_walked(tab):
    tab.walk.record()
    tab.secret = True
    tab.walk.add("segredo")
    tab.type(".3n")
    assert tab.walk.recorded == [] and tab.sent == []


def test_keys_are_recorded_and_can_walk(tab):
    tab.walk.record()
    tab.runner.key(["n"])
    tab.runner.key([".2e"])
    tab.finish()
    assert tab.walk.recorded == ["n", "e", "e"] and tab.sent == ["n", "e", "e"]


def test_triggers_cannot_start_a_walk(tab):
    """O texto de um trigger pode ter sido escrito por outro jogador."""
    tab.runner.run_all([".3n"])
    assert tab.sent == [".3n"] and not tab.walk.walking


def test_stop_pause_and_lost_connection(tab):
    tab.type(".5n")
    tab.walk.pause()
    tab.finish()
    assert tab.sent == ["n"]
    tab.walk.unpause()
    assert tab.sent == ["n", "n"]
    assert tab.walk.stop_walk()
    tab.finish()
    assert tab.sent == ["n", "n"] and not tab.walk.stop_walk()
    tab.type(".5n")
    tab.connected = False
    tab.finish()
    assert len(tab.sent) == 3 and not tab.walk.walking


def test_not_connected(tab):
    tab.connected = False
    tab.type(".3n")
    assert tab.sent == [] and tab.messages == ["Não conectado."]


def test_safe_walk_waits_for_ok(tab):
    tab.safe = True
    tab.type(".3n")
    tab.finish()
    assert tab.sent == ["n"]
    tab.interp.run("#ok")
    tab.interp.run("#ok")
    assert tab.sent == ["n", "n", "n"] and not tab.walk.walking


def test_vipmud_commands(tab):
    tab.interp.run("#record")
    tab.type("n", "s", "e")
    tab.interp.run("#endrecord x compress")
    assert tab.walk.store.paths("Valhalla") == {"x": ["e"]}
    tab.interp.run("#config SlowWalk True")
    assert tab.safe
    tab.interp.run("#erase")  # fora da gravação não faz nem diz nada
    assert tab.messages[-1].startswith("Caminho x gravado")


def test_recording_and_playback_classes(tmp_path):
    tab = Tab(tmp_path, "#trigger {Alas, you cannot go that way.} {#stop} playback")
    tab.safe = True
    tab.type(".3n")
    tab.interp.on_line("Alas, you cannot go that way.", (), now=0.0)
    assert not tab.walk.walking
    tab.interp.on_line("Alas, you cannot go that way.", (), now=1.0)


def test_script_can_call_a_saved_path(tmp_path):
    tab = Tab(tmp_path, "#alias casa {.temple}")
    tab.record("temple", "n", "e")
    tab.type("casa")
    tab.finish()
    assert tab.sent == ["n", "e"]


def test_alias_with_a_dot_from_a_file_can_be_walked_back(tmp_path):
    tab = Tab(tmp_path, "#alias .mid {n; e; e}")
    tab.type("..mid")
    tab.finish()
    assert tab.sent == ["w", "w", "s"]


def test_tab_and_untab(tab):
    tab.interp.run("#tab Xanotaneous|goblin city")
    assert tab.words.words("Valhalla") == ["Xanotaneous", "goblin city"]
    tab.interp.run("#untab Xanotaneous")
    tab.interp.run("#tab")
    assert tab.shown == ["Palavras guardadas: goblin city"]
