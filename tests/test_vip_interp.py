from pathlib import Path

import pytest
from vip_host import ORIGINALS, make

from mud4all.ansi import Style
from mud4all.vip.interpreter import Runtime, choose_numbered, parse_pick
from mud4all.vip.parser import read_file_text


def line(interp, text, styles=()):
    return interp.on_line(text, styles, now=0.0)


# ----- variáveis (manual, 2.4.4 a 2.4.7) -----
def test_var_default_reset_and_indirect():
    interp, host = make()
    interp.run("#var HP 50 100;#var name wart;#say {hello @{name}hog};#var Name1 Name2;#var @name1 hello")
    assert host.said[0][0] == "hello warthog"
    interp.run("#say @name1;#say @name2;#say %var(@name1);#reset;#say @hp")
    assert [s[0] for s in host.said[1:]] == ["Name2", "hello", "hello", "100"]


def test_arrays_with_loops():
    interp, _host = make()
    interp.run("#var row 0;#3 {#math row {@row + 1};#var column 0;"
               "#2 {#math column {@column + 1};#var n {Array@{row}x@column};#var @n 0}}")
    assert interp.get_var("Array3x2") == "0" and interp.get_var("Array1x1") == "0"


def test_local_beats_global_and_globals_are_shared():
    runtime = Runtime()
    a, host_a = make(runtime=runtime)
    b, host_b = make(world="Outro", runtime=runtime)
    a.run("#gvar X {global};#var X {local};#say @x")
    b.run("#say @x")
    assert host_a.said[0][0] == "local" and host_b.said[0][0] == "global"
    a.run("#unvar x;#say @x")
    assert host_a.said[1][0] == "global"


def test_assignment_uses_existing_global():
    interp, _host = make()
    interp.run("#gvar SlowWalkVal 0;@slowwalkVal = 1")
    assert interp.runtime.globals.get("slowwalkval") == "1" and "slowwalkval" not in interp.locals


def test_saved_values_win_over_the_file():
    interp, _host = make()
    interp.locals.set("autokill", "0")
    interp.load("#var autokill 1", "auto.set")
    assert interp.get_var("autokill") == "0" and interp.locals.default("autokill") == "1"
    interp.run("#var autokill 1")  # fora do carregamento, muda normalmente
    assert interp.get_var("autokill") == "1"


def test_additem_and_list_functions():
    interp, host = make()
    interp.run("#var lista {};#additem lista Ann;#additem lista Bob;#additem lista ann noduplicates;"
               "#forall @lista {#say {item %i}}")
    assert interp.get_var("lista") == "Ann|Bob"
    assert [s[0] for s in host.said] == ["item Ann", "item Bob"]


# ----- aliases, triggers e keys -----
def test_alias_parameters_and_nested_alias():
    interp, host = make("#alias pb {put %0 in bag}\n#alias loot {take %0 from corpse;pb %0}\n"
                        "#alias b {buy %1; put %1 in bag}")
    assert interp.call_alias("loot fiery red pendant")
    assert interp.call_alias("b bread")
    assert host.sent == ["take fiery red pendant from corpse", "put fiery red pendant in bag", "buy bread",
                         "put bread in bag"]
    assert not interp.call_alias("olhar")


def test_recursive_alias_stops():
    interp, host = make("#alias buy {buy %1; eat %1}")
    interp.call_alias("buy bread")
    assert any("níveis" in s for s in host.statuses)


def test_trigger_wildcards_capture_and_case():
    interp, host = make("#trigger {* gave you a *.} {tell %1 Thank you;put %2 in bag}\n"
                        "#trigger {You receive &points points.} {#say @points}\n"
                        "#trig {* shouts '*fred*'} {shout %1} {} AnyCase")
    line(interp, "Amy gave you a sword.")
    line(interp, "You receive 30 points.")
    line(interp, "you receive 31 points.")  # diferencia maiúsculas, como no VipMud
    line(interp, "Bob shouts 'hi FRED!'")
    assert host.sent == ["tell Amy Thank you", "put sword in bag", "shout Bob"]
    assert interp.get_var("points") == "30" and host.said[0][0] == "30"


def test_named_trigger_capture_in_braces_and_untrigger():
    interp, host = make("#trigger {<prompt>&{mana}m/&{endurance}e/&{hp}h} {#gagline all}\n"
                        "#untrigger prompt")
    assert not interp.defs.triggers
    interp.load("#trigger {<prompt>&{mana}m/&{endurance}e/&{hp}h} {#gagline all}", "x.set")
    result = line(interp, "100m/90e/80h")
    assert (interp.get_var("mana"), interp.get_var("endurance"), interp.get_var("hp")) == ("100", "90", "80")
    assert not result.display and not result.voice


def test_captured_text_cannot_inject_commands():
    interp, host = make("#trigger {* tells you '*'} {%2;#say %2;#var ultimo %2}")
    line(interp, "Mau tells you 'quit;#exec {quit} } {#say x}|bye'")
    assert host.sent == ["quit#exec {quit} } {#say x}bye"]
    assert interp.get_var("ultimo") == "quit#exec {quit} } {#say x}bye"
    assert host.said[0][0] == "quit#exec {quit} } {#say x}bye"


def test_command_starting_with_parameter_does_not_call_alias():
    interp, host = make("#alias quit {#say nunca}\n#trigger {Fred tells you '*'} {%1}")
    line(interp, "Fred tells you 'quit'")
    assert host.sent == ["quit"] and host.said == []


def test_exec_from_trigger_is_blocked_until_allowed():
    source = "#trigger {* tells the group '*'} {#exec %2}"
    interp, host = make(source)
    line(interp, "Amy tells the group 'kill rat'")
    assert host.sent == [] and "bloqueado" in host.statuses[0]
    interp.runtime.exec_allowed.add("teste.set")
    line(interp, "Amy tells the group 'kill rat'")
    assert host.sent == ["kill rat"]


def test_exec_braced_block_and_other_session():
    interp, host = make()
    interp.run("#exec {olhar;#say feito}")
    interp.run("#exec {quaff potion} Amy")
    assert host.sent == ["olhar"] and host.said[0][0] == "feito"
    assert host.executed == [("Amy", "quaff potion")]


def test_keys_and_classes():
    interp, host = make("#class battle\n#key F7 {kick monster}\n#class 0\n#key F10 {#class battle enable}\n"
                        "#key shift-F10 {#class battle disable}\n#key numpad8 {n}")
    assert not interp.key("F7")
    assert interp.key("F10") and interp.key("F7")
    assert interp.key("Shift-F10") and not interp.key("F7")
    assert interp.key("Num8")
    assert host.sent == ["kick monster", "n"]


def test_several_classes_and_world_class():
    interp, host = make("#trigger {* is stunned.} {kill %1} {Valhalla|AutoKill}")
    line(interp, "Rat is stunned.")
    interp.run("#class autokill enable")
    line(interp, "Rat is stunned.")
    assert host.sent == ["kill Rat"]


def test_global_definitions_are_shared():
    runtime = Runtime()
    a, _host_a = make("#galias k {kill %1}", runtime=runtime)
    b, host_b = make(world="Outro", runtime=runtime)
    assert b.call_alias("k rat") and host_b.sent == ["kill rat"]


def test_window_alias_is_called_from_scripts():
    interp, host = make("#alias atk {bb}")
    host.window_aliases["bb"] = ["levantar", "empunhar espada"]
    interp.call_alias("atk")
    assert host.sent == ["levantar", "empunhar espada"]


def test_trigger_loop_is_stopped():
    interp, host = make("#trigger {*rat*} {kill rat}")
    for _i in range(12):
        line(interp, "a rat")
    assert len(host.sent) == 11 and any("disparando sem parar" in s for s in host.statuses)


# ----- controle -----
def test_if_else_on_next_line_and_abort():
    interp, host = make("#GAlias autokill {\n   #if {@autokill=1} {#var autokill 0;#say {autokil off}}\n"
                        "       {#var autokill 1;#say {autokill on}}} {}\n#var autokill 1")
    interp.call_alias("autokill")
    interp.call_alias("autokill")
    assert [s[0] for s in host.said] == ["autokil off", "autokill on"]


def test_abort_levels():
    interp, host = make()
    interp.run("#3 {#say {try %i};#if {%i = 2} {#abort};#say {ok %i}};#say fim")
    assert [s[0] for s in host.said] == ["try 1", "ok 1", "try 2", "ok 2", "try 3", "ok 3", "fim"]
    host.said.clear()
    interp.run("#3 {#say {try %i};#if {%i = 2} {#abort 1}};#say fim")
    assert [s[0] for s in host.said] == ["try 1", "try 2"]


def test_while_until_and_step_limit():
    interp, host = make()
    interp.run("#var c 3;#while {@c > 0} {#say @c;#math c {@c - 1}};#say blastoff")
    interp.run("#var c 2;#until {@c < 1} {#say @c;#math c {@c-1}}")
    assert [s[0] for s in host.said] == ["3", "2", "1", "blastoff", "2", "1"]
    interp.run("#while {1} {olhar}")
    assert any("interrompido" in s for s in host.statuses)


def test_alarms_repeat_adjust_and_cancel():
    interp, host = make()
    interp.run("#alarm 3.5 {shout oi}")
    interp.run("#alarm check -2 {save}")
    host.advance(4)
    assert host.sent == ["save", "shout oi", "save"]
    interp.run("#alarm check -5")
    host.advance(6)
    assert host.sent.count("save") == 3
    interp.run("#unalarm @check")
    host.advance(20)
    assert host.sent.count("save") == 3


def test_alarm_keeps_trigger_parameters():
    interp, host = make("#trigger {&{charname} shouts 'Fred'} {#alarm 1 {shout @charname %1}}")
    line(interp, "Amy shouts 'Fred'")
    host.advance(1)
    assert host.sent == ["shout Amy"]


def test_wait_seconds_text_and_ok():
    interp, host = make()
    interp.run("um;#wait 1;dois")
    assert host.sent == ["um"]
    host.advance(1)
    interp.run("tres;#wait 4 text;quatro")
    line(interp, "chegou algo")
    interp.run("cinco;#wait 3 ok;seis")
    interp.run("#ok")
    assert host.sent == ["um", "dois", "tres", "quatro", "cinco", "seis"]


def test_prompt_and_pick():
    interp, host = make("#alias pm {#prompt monster {Monster name?};kill @monster}")
    host.answers = ["orc"]
    interp.call_alias("pm")
    host.answers = ["kill fox"]
    interp.run("#pick {p:select monster|rabbit:kill rabbit|*fox:kill fox}")
    interp.run("kill %pick(p:monstro|rat|*witch:Broomhilda)")
    assert host.sent == ["kill orc", "kill fox", "kill Broomhilda"]
    assert parse_pick("p:T|a:1|*b") == ("T", [("a", "1"), ("b", "b")], 1)


def test_say_options():
    interp, host = make()
    interp.run("#say {hi there};#say {low} VoiceOnly;#say x NoDisplay|current;#say y NoVoice")
    assert host.said == [("hi there", "incoming", True, True, False), ("low", "system", False, True, False),
                         ("x", "incoming", False, True, True), ("y", "incoming", True, False, False)]


def test_gagline_gagon_substitute_and_quiet():
    interp, host = make("#trigger {Spam*} {#gagline 2 voice}\n"
                        "#trigger {* tells you '*'} {#sub {%1: %2}}\n"
                        "#trigger {*: hi} {#say nunca}\n"
                        "#alias xp {#gagon voice;score;#class xp enable}\n"
                        "#trigger {You are a citizen.} {#ungagon;#gagline voice;#class xp disable} {xp}")
    first, second, third = line(interp, "Spam 1"), line(interp, "depois"), line(interp, "livre")
    assert (first.display, first.voice, second.voice, third.voice) == (True, False, False, True)
    sub = line(interp, "james tells you 'hi'")
    assert sub.text == "james: hi" and host.said == []
    interp.call_alias("xp")
    assert not line(interp, "Score: 10").voice
    end = line(interp, "You are a citizen.")
    assert not end.voice and line(interp, "seguinte").voice
    interp.run("#quiet {*!}")
    assert line(interp, "a*b!").voice_text == "ab"


def test_gagon_reminds_and_stop_all():
    interp, host = make()
    interp.run("#gagon;#alarm -1 {olhar};#wait 50;depois")
    host.advance(10)
    assert any("calada" in s for s in host.statuses)
    interp.stop_all()
    host.advance(30)
    assert "depois" not in host.sent and line(interp, "x").display
    assert host.sent.count("olhar") == 10


def test_color_trigger():
    interp, host = make("#GTrigger {cyan on green} {#var OKFlag 1} {} color")
    line(interp, "Sala", [Style("white")])
    assert interp.get_var("okflag") is None
    line(interp, "Sala", [Style("cyan", "green")])
    assert interp.get_var("okflag") == "1"


def test_expand_fixes_value_at_definition_and_protects_it():
    interp, host = make()
    interp.run("#var testVar 100;#alias testAlias {%expand(#say {the value is @testvar})};#var testVar 120")
    interp.call_alias("testAlias")
    interp.run("#var person {Amy;quit};#trigger {<Follow>%expand(@person leaves *).} {#say %1}")
    line(interp, "Amy;quit leaves north.")
    assert [s[0] for s in host.said] == ["the value is 100", "north"]


def test_sounds_and_volume():
    interp, host = make()
    interp.run("#play warning.wav 50;#var h %playhandle;#playloop theme.mp3 80;#pc 0 volume 50;#play x.wav")
    interp.run("#pc %mp3loop volume 30;#pc @h stop;#pc %mp3loop isplaying tocando;#pc 0 stop")
    assert host.played == [("warning.wav", 50, False, 1), ("theme.mp3", 80, True, 2), ("x.wav", 50, False, 3)]
    assert host.sounds == [(2, "volume", 30), (1, "stop", 0), (2, "playing", 0), (0, "stop", 0)]
    assert interp.get_var("tocando") == "1" and interp.mp3_loop == 0


def test_random_numbered_sound():
    assert choose_numbered("Hit*4.wav", lambda a, b: b) == "Hit4.wav"
    assert choose_numbered("Valhalla\\welcom.wav") == "Valhalla\\welcom.wav"


def test_setspeech_and_system_values():
    interp, host = make()
    interp.run("#setspeech incoming off;#say {%char em %reference, %eval(%connected + 1)}")
    assert host.speech == [("incoming", "off")] and host.said[0][0] == "Fred em Valhalla, 2"


def test_hooks_typed_lines_and_unknown_command():
    interp, host = make("#alias OnConnect {#say conectou}")
    interp.hook("OnConnect")
    interp.run_typed("#alias oi {olá}")
    interp.run_typed("#naoexiste")
    assert host.said[0][0] == "conectou" and interp.call_alias("oi") and host.sent == ["olá"]
    assert any("até fechar o programa" in s for s in host.statuses)
    assert any("Comando desconhecido" in s for s in host.statuses)


def test_load_reports_errors_per_line_and_unload():
    interp, host = make()
    errors = interp.load("#alias a {x}\n#var 9x 1\n#alias b {y}\nolhar", "f.set")
    assert [line for line, _m in errors] == [2]
    assert interp.call_alias("b z") and host.sent == ["y"]  # o erro da linha 2 não parou o resto
    interp.unload("f.set")
    assert not interp.call_alias("a")


def test_file_commands_stay_in_their_folder(tmp_path):
    interp, host = make(files=tmp_path / "arquivos")
    interp.run("#file 1 lista.txt;#write 1 {um};#write 1 {dois};#close 1;#file 2 lista.txt;"
               "#while {%endoffile(2) = 0} {#read 2 linha;#say @linha}")
    assert [s[0] for s in host.said] == ["um", "dois"]
    interp.run("#file 6 reg.db 5;#write 6 {abc} 3;#read 6 r 3;#say @r")
    assert host.said[-1][0] == "abc"
    interp.run("#file 1 ../fora.txt")
    interp.run("#delfile /etc/passwd")
    assert sum("própria pasta" in s for s in host.statuses) == 2
    interp.run("#send lista.txt {say } {}")
    assert host.sent == ["say um", "say dois"]


# ----- arquivos de exemplo -----
FIXTURES = Path(__file__).parent / "fixtures" / "vipmud"


def test_toggle_like_file():
    interp, host = make("#GVar SlowWalkVal 0\n#config slowwalk off\n#GKey f9 { \n"
                        "    #if {@slowwalkVal = 0} \n        {@slowwalkVal = 1 ;#say {on}}\n"
                        "        {@slowwalkVal = 0 ;#say {off}}}")
    interp.key("F9")
    interp.key("F9")
    assert [s[0] for s in host.said] == ["on", "off"]


def test_keypad_like_file_redefines_keys():
    interp, host = make("#alias keypad {#if {%1 = \"1\"} {\n#key numpad1 1;\n#key numpad2 2\n} {\n"
                        "#key numpad1 %reference ;\n#key numpad2 south}}")
    interp.call_alias("keypad 1")
    interp.key("Num1")
    interp.call_alias("keypad")
    interp.key("Num1")
    interp.key("Num2")
    assert host.sent == ["1", "Valhalla", "south"]


SAMPLES = ORIGINALS / "SampleScripts"


@pytest.mark.skipif(not SAMPLES.is_dir(), reason="exemplos do VipMud não estão neste computador")
def test_vipmud_samples_toggle_autokill_keypad():
    def load(name):
        return read_file_text((SAMPLES / name).read_bytes())

    interp, host = make(load("Toggle.set"))
    interp.key("F9")
    interp.key("F9")
    assert [s[0] for s in host.said] == ["slowwalk is now on", "slowwalk is now off"]

    interp, host = make(load("autokill.set"))
    interp.run("#gvar monster rat")
    interp.call_alias("k rat")  # o exemplo esqueceu o # do GVar: o VipMud também mandaria a linha ao MUD
    result = line(interp, "The rat is stunned, but will probably regain consciousness again.")
    assert host.sent == ["GVar monster rat", "kill rat", "kill rat"] and not result.voice
    interp.call_alias("autokill")
    line(interp, "The rat is incapacitated!")
    assert host.said[0][0] == "autokil off" and len(host.sent) == 3

    interp, host = make(load("keypad.set"))
    interp.call_alias("keypad 1")
    interp.key("Num5")
    interp.call_alias("keypad 0")
    interp.key("Num3")
    interp.key("Num7")
    assert host.sent == ["5", "flee"] and host.said[0][0] == "not-defined"


@pytest.mark.parametrize("stop", ["#unalarm check", "#unalarm @check", "#UnAlarm Check", "#unalarm {check}"])
def test_unalarm_accepts_the_variable_with_or_without_at(stop):
    interp, host = make()
    interp.run("#alarm check -2 {save};#alarm outro -2 {look}")
    interp.run(stop)
    host.advance(5)
    assert host.sent == ["look", "look"]  # só o alarme pedido parou


def test_unalarm_with_an_unknown_name_stops_nothing():
    interp, host = make()
    interp.run("#alarm check -2 {save};#unalarm naoexiste")
    host.advance(3)
    assert host.sent == ["save"]
