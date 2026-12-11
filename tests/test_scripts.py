import json

import pytest

from mud4all.patterns import matches
from mud4all.scripts import (
    Alias, Key, LoopGuard, ScriptLoop, ScriptStore, Trigger, WILDCARD, combo_problem, expand_alias,
    make_combo, match_trigger, process_input, run_triggers, separator_of, split_combo,
)

ALIASES = [
    Alias("k", ["matar %1"]),
    Alias("dar2", ["dar %1 %2"]),
    Alias("gr", ["contar grupo %0"]),
    Alias("bb", ["levantar", "pegar espada bolsa", "empunhar espada"]),
]


@pytest.mark.parametrize("line", [
    "alias loot pegar tudo corpo;examinar corpo", "a;;b|c", "\\olhar", "  dois  espaços  ", "", "&&x",
])
def test_without_separator_the_line_goes_untouched(line):
    assert process_input(line, "", ALIASES) == [line]


@pytest.mark.parametrize("separator", [";;", "|"])
def test_separator_splits_only_on_the_chosen_one(separator):
    line = separator.join(["levantar", "pegar a;b", "olhar"])
    assert process_input(line, separator, []) == ["levantar", "pegar a;b", "olhar"]


def test_backslash_sends_raw_when_the_separator_is_on():
    assert process_input("\\k orc;;olhar", ";;", ALIASES) == ["k orc;;olhar"]


def test_separator_setting():
    assert separator_of({}) == ""
    assert separator_of({"separator_on": True, "separator": "|"}) == "|"
    assert separator_of({"separator_on": True, "separator": "&&"}) == ";;"
    assert separator_of({"separator_on": False, "separator": "|"}) == ""


@pytest.mark.parametrize("typed,sent", [
    ("k orc", ["matar orc"]),
    ("K orc", ["matar orc"]),
    ("dar2 pao Ana", ["dar pao Ana"]),
    ("gr vamos para o norte", ["contar grupo vamos para o norte"]),
    ("bb", ["levantar", "pegar espada bolsa", "empunhar espada"]),
    ("k", ["matar "]),
    ("dizer k orc", ["dizer k orc"]),
    ("kk orc", ["kk orc"]),
])
def test_aliases(typed, sent):
    assert expand_alias(typed, ALIASES) == sent


def test_alias_calls_alias_and_each_separated_part_expands():
    aliases = ALIASES + [Alias("luta", ["bb", "k %1"])]
    assert process_input("luta orc;;k rato", ";;", aliases) == [
        "levantar", "pegar espada bolsa", "empunhar espada", "matar orc", "matar rato"]


@pytest.mark.parametrize("commands", [["x"], ["x", "x"], ["y"]])
def test_alias_that_calls_itself_stops(commands):
    with pytest.raises(ScriptLoop):
        expand_alias("x", [Alias("x", commands), Alias("y", ["x"])])


def test_contains_and_wildcard_triggers():
    assert match_trigger(Trigger("", "com fome"), "Você está COM FOME.") is not None
    assert match_trigger(Trigger("", "com fome"), "Você está com sede.") is None
    arrive = Trigger("", "* chegou do norte.", WILDCARD)
    assert match_trigger(arrive, "Um orc chegou do norte.")[1:] == ["Um orc"]
    tell = Trigger("", "* diz para você: *", WILDCARD)
    assert match_trigger(tell, "Ana diz para você: oi: tudo bem?")[1:] == ["Ana", "oi: tudo bem?"]
    # as linhas silenciadas continuam iguais
    assert matches("* diz: *", "Ana diz: oi") and not matches("diz", "Ana diz: oi")


def test_trigger_actions_are_combined():
    triggers = [
        Trigger("a", "* chegou do norte.", WILDCARD, ["olhar %1"], sound="porta.wav"),
        Trigger("b", "orc", speak="orc!"),
        Trigger("c", "nada", hide=True),
    ]
    result = run_triggers("Um orc chegou do norte.", triggers, [], LoopGuard())
    assert result.commands == ["olhar Um orc"]
    assert [t.name for t in result.sounds] == ["a"]
    assert result.speak == ["orc!"] and result.gag and not result.hide


def test_other_players_cannot_inject_commands():
    trigger = Trigger("", "* diz: *", WILDCARD, ["dizer %2"])
    result = run_triggers("Mau diz: oi;;largar tudo|morrer\x1b", [trigger], ALIASES, LoopGuard())
    assert result.commands == ["dizer oilargar tudomorrer"]
    # um comando que é só o curinga não aciona alias escolhido por outro jogador
    trigger = Trigger("", "ordem: *", WILDCARD, ["%1"])
    assert run_triggers("ordem: bb", [trigger], ALIASES, LoopGuard()).commands == ["bb"]


def test_trigger_commands_can_call_aliases():
    result = run_triggers("um orc", [Trigger("", "orc", commands=["k orc"])], ALIASES, LoopGuard())
    assert result.commands == ["matar orc"]


def test_loop_stops_the_trigger_but_not_a_sound_only_one():
    clock = [0.0]
    guard = LoopGuard(now=lambda: clock[0])
    loop = Trigger("ciclo", "x", commands=["x"])
    noise = Trigger("som", "x", sound="a.wav")
    results = [run_triggers("x", [loop, noise], [], guard) for _ in range(30)]
    assert sum(len(r.commands) for r in results) == 10
    assert not loop.enabled and noise.enabled
    assert sum(len(r.sounds) for r in results) == 30


def test_spaced_out_firing_is_not_a_loop():
    clock = [0.0]
    guard = LoopGuard(now=lambda: clock[0])
    trigger = Trigger("", "x", commands=["y"])
    for _ in range(50):
        clock[0] += 0.5
        assert run_triggers("x", [trigger], [], guard).commands == ["y"]


def test_store_round_trip_and_world_overrides_global(tmp_path):
    store = ScriptStore(tmp_path / "s.json")
    store.put("aliases", Alias("k", ["matar %1"]), None)
    store.put("aliases", Alias("K", ["chutar %1"]), "Terra")
    store.put("triggers", Trigger("", "fome", commands=["comer pao"]), None)
    store.put("keys", Key("F2", ["beber pocao"]), "Terra")
    again = ScriptStore(tmp_path / "s.json")
    assert [a.commands for a in again.active("aliases", "Terra")] == [["chutar %1"]]
    assert [a.commands for a in again.active("aliases", "Outro")] == [["matar %1"]]
    assert [k.combo for k in again.active("keys", "Terra")] == ["F2"]
    assert again.active("keys", None) == []
    assert len(again.listing("aliases", "Terra")) == 2
    # desligar o do mundo desliga o apelido nele, sem voltar ao global
    again.find("aliases", "k", "Terra").enabled = False
    assert again.active("aliases", "Terra") == []


def test_edit_moves_between_world_and_global(tmp_path):
    store = ScriptStore(tmp_path / "s.json")
    old = Alias("a", ["um"])
    store.put("aliases", old, "Terra")
    store.put("aliases", Alias("a", ["dois"]), None, replacing=old, old_world="Terra")
    assert store.bucket("Terra").aliases == []
    assert store.shared.aliases[0].commands == ["dois"]


def test_scripts_follow_a_renamed_world(tmp_path):
    store = ScriptStore(tmp_path / "s.json")
    store.put("aliases", Alias("a", ["um"]), "Antigo")
    store.rename_world("Antigo", "Novo")
    again = ScriptStore(tmp_path / "s.json")
    assert [a.name for a in again.active("aliases", "Novo")] == ["a"]
    assert "Antigo" not in again.worlds


@pytest.mark.parametrize("content", ["{", "[]", '{"worlds": []}', '{"global": {"aliases": [{"commands": 1}]}}',
                                     '{"global": {"keys": ["x"]}}', '{"global": 3}'])
def test_broken_file_is_backed_up_and_does_not_crash(tmp_path, content):
    (tmp_path / "s.json").write_text(content, encoding="utf-8")
    store = ScriptStore(tmp_path / "s.json")
    assert store.backup is not None and store.backup.read_text(encoding="utf-8") == content


def test_missing_fields_get_defaults(tmp_path):
    data = {"global": {"triggers": [{"name": "", "pattern": "x"}]}}
    (tmp_path / "s.json").write_text(json.dumps(data), encoding="utf-8")
    trigger = ScriptStore(tmp_path / "s.json").shared.triggers[0]
    assert (trigger.mode, trigger.volume, trigger.enabled, trigger.commands) == ("contains", 100, True, [])


@pytest.mark.parametrize("combo,problem", [
    ("F2", None), ("Ctrl-E", None), ("Num8", None), ("Alt-K", None), ("Shift-F5", None),
    ("Ctrl-W", "reserved"), ("Ctrl-3", "reserved"), ("Ctrl-Shift-T", "reserved"), ("NumMultiply", "reserved"),
    ("A", "typing"), ("Shift-A", "typing"), ("Up", "typing"), ("5", "typing"),
    ("Tab", "unknown"), ("Enter", "unknown"), ("Escape", "unknown"),
])
def test_which_keys_can_be_used(combo, problem):
    assert combo_problem(combo) == problem


def test_numpad_star_is_free_when_it_does_not_toggle_speech():
    assert combo_problem("NumMultiply", numpad_speech_key=False) is None


def test_combo_text():
    assert make_combo("F1", ctrl=True, shift=True) == "Ctrl-Shift-F1"
    assert split_combo("Ctrl-Shift-F1") == ("F1", True, False, True)


def test_trigger_sound_options_are_saved_and_stop_is_reported(tmp_path):
    store = ScriptStore(tmp_path / "scripts.json")
    store.put("triggers", Trigger("luta", "Você venceu", sound="vitoria.mp3", loop=True, music=True), None)
    store.put("triggers", Trigger("fim", "A luta acabou", stop_sounds=True), None)
    loaded = ScriptStore(tmp_path / "scripts.json").active("triggers", None)
    found = {t.name: t for t in loaded}
    assert found["luta"].loop and found["luta"].music and not found["luta"].stop_sounds
    result = run_triggers("A luta acabou.", loaded, [], LoopGuard())
    assert result.stop_sounds and result.sounds == []
