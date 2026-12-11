from pathlib import Path

import pytest
from vip_host import ORIGINALS

from mud4all.patterns import compile_pattern
from mud4all.vip.commands import UnknownCommand, resolve
from mud4all.vip.keys import to_combo
from mud4all.vip.parser import Arg, Assign, Command, Repeat, Send, parse_block, parse_script, read_file_text, split_args
from mud4all.vip.report import ERROR, IGNORED_ITEM, KEY, NOTE, SECURITY, analyze
from mud4all.vip.text import Func, Literal, Param, SysVar, VarRef, compile_text, split_func_args

FIXTURE = Path(__file__).parent / "fixtures" / "vipmud" / "exemplo.set"


def statements():
    found, errors = parse_script(read_file_text(FIXTURE.read_bytes()), True)
    assert errors == []
    return found


def test_file_statements_and_lines():
    found = statements()
    names = [(type(s).__name__, getattr(s, "name", ""), s.line) for s in found]
    assert names == [
        ("Command", "gvar", 2), ("Command", "dir", 3), ("Command", "var", 4), ("Command", "galias", 6),
        ("Command", "ke", 9), ("Command", "trig", 10), ("Command", "trigger", 11), ("Repeat", "", 12),
        ("Assign", "", 13), ("Send", "", 14), ("Command", "alias", 15),
    ]


def test_comments_are_removed():
    found = statements()
    assert found[0].args == (Arg("contador", False), Arg("0", False))
    assert found[1].args == (Arg("n", False), Arg("s", False))


def test_newline_inside_braces_keeps_else_branch():
    alias = statements()[3]
    assert [a.text.strip()[:3] for a in alias.args] == ["lig", "#if", ""]
    (if_command,) = parse_block(alias.args[1].text)
    assert if_command.name == "if" and len(if_command.args) == 3


def test_trigger_with_name_class_and_flag():
    trig = statements()[5]
    assert [a.text for a in trig.args] == [
        "<ganho>Você ganhou &{xp} pontos.", "#math contador {@contador + 1}", "xp|grupo", "AnyCase"]


def test_repeat_assign_and_passthru():
    found = statements()
    assert isinstance(found[7], Repeat) and found[7].count == 5
    assert found[8] == Assign("contador", "3", 13)
    assert found[9] == Send("diga cru; sem separar @nada", 14, raw=True)


def test_block_semicolons_escapes_and_double_separator():
    block = parse_block("olhar;; ~;pegar; #say {a;b}")
    assert block == (Send("olhar", 1), Send("~;pegar", 1), Command("say", (Arg("a;b", True),), 1))


def test_unbalanced_braces_are_reported_with_line():
    _found, errors = parse_script("#say oi\n#alias x {olhar\n", True)
    assert [(e.line, e.message) for e in errors] == [(2, "Chave aberta e não fechada.")]
    _found, errors = parse_script("olhar }\n", True)
    assert errors[0].line == 1


def test_split_args_words_and_functions():
    assert split_args(" %eval(@a - @b) NoDisplay") == (Arg("%eval(@a - @b)", False), Arg("NoDisplay", False))
    assert split_args("{a b} c") == (Arg("a b", True), Arg("c", False))


def test_number_after_hash_alone_is_a_parameter():
    assert parse_block("#1") == (Send("#1", 1),)


def test_crlf_and_cp1252():
    data = "#say {ação}\r\n#say ok".encode("cp1252")
    found, errors = parse_script(read_file_text(data), True)
    assert errors == [] and found[0].args[0].text == "ação" and found[1].line == 2
    assert read_file_text("ação".encode("utf-8")) == "ação"
    assert read_file_text(b"\xef\xbb\xbfoi") == "oi"


def test_url_is_not_a_comment():
    (say,) = parse_block("#say {veja http://exemplo.com}")
    assert say.args[0].text == "veja http://exemplo.com"


def test_compile_text_parts():
    assert compile_text("kill @monster now") == (Literal("kill "), VarRef("monster", "@monster"), Literal(" now"))
    assert compile_text("Array@{row}x@col") == (
        Literal("Array"), VarRef("row", "@{row}"), Literal("x"), VarRef("col", "@col"))
    assert compile_text("hug #1 %2") == (Literal("hug "), Param(1), Literal(" "), Param(2))
    assert compile_text("a ~@b ~;") == (Literal("a @b ;"),)
    assert compile_text("%char e %eval(1+2)") == (
        SysVar("char", "%char"), Literal(" e "), Func("eval", ("1+2",), "%eval(1+2)"))
    assert compile_text("x@ y 50%") == (Literal("x@ y 50%"),)


def test_split_function_arguments():
    assert split_func_args('%0,  ,99') == ("%0", "  ", "99")
    assert split_func_args('",",@s') == ('","', "@s")
    assert split_func_args("%if((a), b c %eval(1,2),)") == ("%if((a), b c %eval(1,2),)",)


@pytest.mark.parametrize("written, full, is_global", [
    ("trig", "trigger", False), ("tr", "trigger", False), ("ke", "key", False), ("gkey", "key", True),
    ("GTrigger".lower(), "trigger", True), ("gvar", "variable", True), ("gagline", "gagline", False),
    ("gagon", "gagon", False), ("var", "variable", False), ("unvar", "unvariable", False),
    ("for", "forall", False), ("exec", "execute", False), ("sub", "substitute", False),
    ("conf", "configure", False), ("lo", "load", False), ("wind", "window", False), ("char", "character", False),
    ("gmath", "math", True), ("dir", "direction", False), ("untrig", "untrigger", False),
])
def test_command_names_and_abbreviations(written, full, is_global):
    assert resolve(written) == (full, is_global)


def test_unknown_and_ambiguous_commands():
    with pytest.raises(UnknownCommand) as e:
        resolve("un")
    assert e.value.ambiguous
    with pytest.raises(UnknownCommand):
        resolve("xyz")
    with pytest.raises(UnknownCommand):
        resolve("kill")  # #KillAll não pode ser abreviado


@pytest.mark.parametrize("name, combo", [
    ("F2", "F2"), ("shift-f7", "Shift-F7"), ("Shift-Control-5", "Ctrl-Shift-5"), ("numpad8", "Num8"),
    ("NumPad*", "NumMultiply"), ("Numpad/", "NumDivide"), ("numpad+", "NumPlus"), ("NumpadDash", "NumMinus"),
    ("numpad.", "NumDecimal"), ("control-alt-l", "Ctrl-Alt-L"), ("Alt-Shift-Numpad7", "Alt-Shift-Num7"),
    ("Escape", None), ("control-]", None), ("shift-enter", None), ("super-F1", None),
])
def test_key_names(name, combo):
    assert to_combo(name) == combo


def test_literal_bracket_pattern_has_no_nested_set_warning():
    # "[[]" é o colchete literal do VipMud (gobs.set); com -W error um aviso quebraria os testes.
    assert compile_pattern("*[[]x#]*").fullmatch("A rat [x3] is here")


def test_report_of_fixture():
    report = analyze("exemplo.set", FIXTURE.read_text(encoding="utf-8"))
    assert report.errors == []
    assert report.counts == {"aliases": 2, "triggers": 2, "keys": 1, "variables": 6}


def test_report_kinds():
    source = (
        "#gkey control-1 {#say %lastline(1)}\n"
        "#key Escape {#syskey clear_line}\n"
        "#trigger {* tells the group '*'} {#exec %2}\n"
        "#galias login {#wait 2}\n"
        "#automenu main\n"
        "#setspeech VoiceOnly sapi 2 100 55\n"
        "olhar\n"
        "#foo\n"
        "#key shift-pagedown {x}\n"
    )
    report = analyze("x.set", source)
    kinds = {(i.line, i.kind) for i in report.items}
    assert kinds == {
        (1, KEY), (2, KEY), (2, IGNORED_ITEM), (3, SECURITY), (4, NOTE), (5, IGNORED_ITEM), (6, NOTE),
        (7, IGNORED_ITEM), (8, ERROR), (9, KEY),
    }
    assert "Alt+1 a Alt+9" in report.lines()[3] or any("Alt+1 a Alt+9" in line for line in report.lines())
    assert report.lines()[0].startswith("Erro, linha 8")


SAMPLES = ORIGINALS


@pytest.mark.skipif(not SAMPLES.is_dir(), reason="exemplos do VipMud não estão neste computador")
def test_vipmud_samples_have_no_syntax_errors():
    files = sorted(SAMPLES.glob("*.set")) + sorted(SAMPLES.glob("*/*.set"))
    assert len(files) == 10
    for path in files:
        report = analyze(path.name, read_file_text(path.read_bytes()))
        assert report.errors == [], (path, report.lines())


def test_big_blocks_are_read_quickly():
    import time

    body = "#alias grande {" + ";".join(f"#if (@x > {i}) {{say {i}}}" for i in range(3000)) + "}\n"
    start = time.perf_counter()
    statements, errors = parse_script(body, True)
    assert len(statements) == 1 and errors == []
    assert time.perf_counter() - start < 2.0
