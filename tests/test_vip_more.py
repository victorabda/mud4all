
import pytest
from vip_host import ORIGINALS, FakeHost, make

from mud4all.vip.commands import COMMANDS, IGNORED
from mud4all.vip.interpreter import gmcp_value, version_number
from mud4all.vip.parser import read_file_text


class Clipboard(FakeHost):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.clip = ""
        self.gmcp_data = {"Char.Vitals": {"hp": 80, "maxhp": 100, "pos": ["de pé"]}}
        self.bells = 0

    def clipboard(self, text=None):
        if text is not None:
            self.clip = text
        return self.clip

    def gmcp(self, package):
        return self.gmcp_data.get(package)

    def bell(self):
        self.bells += 1

    def find(self, text, flags):
        return "Um orc chega." if "orc" in text else ""


def test_text_and_list_functions_from_the_manual():
    interp, host = make()
    interp.run("#var oldString {This is the text we want, this is the text we do not want};"
               "#say {%copy(@oldstring,1,%pos(\",\",@oldstring)-1)};"
               "#var trip {s|E|E|N};#dir N S;#dir E W;"
               "#while {%length(@trip)>0} {%SwitchDirection(%pop(trip))}")
    assert host.said[0][0] == "This is the text we want"
    assert host.sent == ["N", "W", "W", "S"]


def test_lastline_find_clipboard_gmcp_and_bell():
    host = Clipboard()
    from mud4all.vip.interpreter import Interpreter, Runtime

    interp = Interpreter(Runtime(), host)
    host.recent = ["primeira", "segunda", "terceira"]
    interp.run("#5 {#say {%lastline(6-%repeatnum)} NoDisplay}")
    assert [s[0] for s in host.said] == ["", "", "primeira", "segunda", "terceira"]
    interp.run("#find orc reverse;#say %foundline;#clip {copiado};#say %clipboard;#bell")
    interp.run("#say {%gmcp(Char.Vitals,hp)/%gmcp(Char.Vitals,maxhp) %gmcp(Char.Vitals,pos.0)}")
    assert [s[0] for s in host.said[5:]] == ["Um orc chega.", "copiado", "80/100 de pé"]
    assert host.bells == 1


def test_gmcp_value_paths():
    data = {"Vitals": {"hp": 5, "ok": True}, "lista": [1, 2]}
    assert gmcp_value(data, "vitals.HP") == "5" and gmcp_value(data, "vitals.ok") == "1"
    assert gmcp_value(data, "lista") == "[1, 2]" and gmcp_value(data, "nada") == "" and gmcp_value(None, "x") == ""


def test_version_and_system_values():
    interp, host = make()
    interp.run("#say {%version %char %hosttitle %password.}")
    assert host.said[0][0] == f"{version_number()} Fred Valhalla ."


def test_case_if_and_defined_examples():
    interp, host = make()
    interp.run('#var abc;#say {%case(%defined(abc)+1,"Not defined","defined")};'
               '#say {%case(%defined(xyz)+1,"Not defined","defined")};'
               '#var answer 0;#say {%if(@answer,"Yes","Too bad")}')
    assert [s[0] for s in host.said] == ["defined", "Not defined", "Too bad"]


def test_ignored_commands_do_nothing():
    interp, host = make()
    interp.run("#automenu main;#syskey clear_line;#window entry;olhar")
    assert host.sent == ["olhar"] and host.statuses == []
    assert {name for name, (status, _b) in COMMANDS.items() if status == IGNORED} >= {"syskey", "automenu", "window"}


def test_follow_like_file_writes_a_speedwalk(tmp_path):
    source = (
        "#alias Fp {\n    #prompt person {Person's name};\n    follow @person;\n"
        "    #file 1 {follow-@person.set};\n    #write 1 {#alias Follow-@person ~{} noReturn;\n"
        "    #trigger {<Follow>%expand(@person leaves *).} {\n        #write 1 {%1 ~; } noReturn}}\n\n"
        "#alias fpStop {\n    #write 1 {~}};\n    #close 1;\n    #untrigger Follow}\n")
    interp, host = make(source, files=tmp_path)
    host.answers = ["Amy"]
    interp.call_alias("Fp")
    interp.on_line("Amy leaves north.", (), 0.0)
    interp.on_line("Bob leaves south.", (), 0.0)
    interp.on_line("Amy leaves east.", (), 0.0)
    interp.call_alias("fpStop")
    interp.on_line("Amy leaves west.", (), 0.0)
    assert host.sent == ["follow Amy"]
    assert (tmp_path / "follow-Amy.set").read_text(encoding="utf-8") == "#alias Follow-Amy {north ; east ; }\n"


SAMPLES = ORIGINALS / "SampleScripts"


@pytest.mark.skipif(not SAMPLES.is_dir(), reason="exemplos do VipMud não estão neste computador")
def test_vipmud_follow_sample(tmp_path):
    interp, host = make(read_file_text((SAMPLES / "follow.set").read_bytes()), files=tmp_path)
    host.answers = ["Amy"]
    interp.call_alias("fp")
    interp.on_line("Amy leaves north.", (), 0.0)
    interp.call_alias("fpstop")
    assert (tmp_path / "follow-Amy.set").read_text(encoding="utf-8") == "#alias Follow-Amy {north ; }\n"
    assert host.statuses == []


def test_record_files_cannot_grow_without_limit(tmp_path):
    interp, host = make(files=tmp_path)
    interp.run("#file 6 {fichas.dat} 10;#write 6 {x} 1000000000")
    assert host.statuses and "grande demais" in host.statuses[-1]
    interp.run("#write 6 {Rato} 3;#read 6 @linha 3")
    assert interp.get_var("linha") == "Rato"
