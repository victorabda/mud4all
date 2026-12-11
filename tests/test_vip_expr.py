import pytest

from mud4all.vip import functions
from mud4all.vip.expr import ScriptError, eval_text, fmt, render
from mud4all.vip.variables import VariableStore, VarTable


class Env:
    """Ambiente mínimo: variáveis, parâmetros e funções, sem interpretador."""

    def __init__(self, params=(), explicit=False):
        self.vars = VarTable()
        self.params = list(params)
        self.explicit = explicit

    def var(self, name):
        return self.vars.get(name)

    def param(self, n):
        return self.params[n] if n < len(self.params) else ""

    def sysvar(self, name):
        return {"char": "Fred", "i": "3"}.get(name)

    def call(self, name, args):
        return functions.call(name, args, self)

    def special(self, name, values):
        if name == "defined":
            return int(values[0].lstrip("@") in self.vars)
        if name == "var":
            return self.vars.get(values[0].lstrip("@")) or ""
        if name == "pop":
            items = functions.items(self.vars.get(values[0]) or "")
            self.vars.set(values[0], "|".join(items[1:]))
            return items[0] if items else ""
        raise AssertionError(name)


def ev(text, env=None, **values):
    env = env or Env()
    for k, v in values.items():
        env.vars.set(k, v)
    return fmt(eval_text(text, env))


@pytest.mark.parametrize("text, result", [
    ("1 + 2 * 3", "7"), ("(1 + 2) * 3", "9"), ("2 ^ 3 ^ 2", "512"), ("7 / 2", "3"), ("-7 / 2", "-3"),
    ("7 \\ 3", "1"), ("10 - 2 - 3", "5"), ("22 * 5 ^ 2 / 7", "78"), ("1 or 2", "1"), ("1 and 0", "0"),
    ("1 xor 1", "0"), ("not 0", "1"), ("not 5 = 0", "1"), ("3 >= 3", "1"), ("2 <> 2", "0"),
    ('"abc" = "ABC"', "1"), ('"b" > "a"', "1"), ("10 > 9", "1"), ('"10" > "9"', "1"), ("1 = 1 and 2 = 2", "1"),
    ('"A goblin corpse" =* "*corpse*"', "1"), ('"x" =* "[[]x#]"', "0"), ('"a [x3]" =* "*[[]x#]*"', "1"),
    ("1.5 + 1", "2.5"), ('"a" + "b"', "ab"),
])
def test_operators_and_precedence(text, result):
    assert ev(text) == result


def test_variables_parameters_and_bare_words():
    env = Env(params=["Brutus hugs you.", "Brutus"])
    env.vars.set("HP", "45")
    env.vars.set("DiffType", '"STR"')
    assert ev("@hp < 50", env) == "1"
    assert ev('%1 = "Brutus"', env) == "1"
    assert ev("#1 = brutus", env) == "1"
    assert ev('@DiffType = "STR"', env) == "1"
    assert ev("%0 = Brutus hugs you.", env) == "1"
    assert ev("@nada = 0", env) == "0"  # indefinida vale vazio
    assert ev("@nada + 1", env) == "1"


def test_line_text_with_quotes_is_never_reread():
    env = Env(params=['diz "1" or "1" = "1"'])
    assert ev('%0 = "x"', env) == "0"


def test_explicit_mode_rejects_undefined_variables():
    with pytest.raises(ScriptError):
        ev("@nada + 1", Env(explicit=True))


def test_errors():
    with pytest.raises(ScriptError):
        ev("1 / 0")
    with pytest.raises(ScriptError):
        ev("(1 + 2")
    with pytest.raises(ScriptError):
        ev('"aberto')


def test_render_text_keeps_unknown_variables():
    env = Env(params=["linha", "orc"])
    env.vars.set("monster", "rato")
    env.vars.set("row", "2")
    assert render("kill @monster e @outro", env) == "kill rato e @outro"
    assert render("Array@{row}x%1", env) == "Array2xorc"
    assert render("%char tem %eval(@row * 10) e 50%", env) == "Fred tem 20 e 50%"
    assert render("mande ~@monster~;", env) == "mande @monster;"


@pytest.mark.parametrize("text, result", [
    ('%case(2,"Hello","Good Day")', "Good Day"), ("%case(9,a,b)", ""), ("%min(@x, 100, 3)", "3"),
    ("%max(5,10-@x)", "6"), ('%copy("abcdef",2,3)', "bcd"), ("%delete(I am not going,6,4)", "I am going"),
    ("%left(123456789,5)", "12345"), ("%right(123456789,2)", "89"), ("%length(abc)", "3"),
    ('%trim("   The time.  ")', "The time."), ('%pos(",","text, more")', "5"), ("%proper(aMY.)", "Amy."),
    ('%replace(Thexbrown,x," ")', "The brown"), ("%reverselist(A|b|c)", "c|b|A"), ("%sort(b|C|a,0)", "a|b|C"),
    ("%sort(b|c|a,1)", "c|b|a"), ('%word("a|b|c","|",2)', "b"), ("%word(um dois tres,  ,99)", "tres"),
    ("%numwords(um dois tres)", "3"), ('%numwords(a|b,"|")', "2"), ('%ifword(kill,enter|k|kill|flee,"|")', "1"),
    ("%isnumber(12)", "1"), ("%isnumber(1a)", "0"), ("%push(b|c,a)", "a|b|c"), ("%push(,a)", "a"),
    ('%delnitem("Gloves|armour|boots",2)', "Gloves|boots"), ('%delitem("gloves|armour|boots","boots")', "gloves|armour"),
    ("%chr(65)", "A"), ("%if(@x,sim,não)", "sim"), ("%if(0,sim,não)", "não"), ("%eval(@x - 1)", "3"),
    ("%if((@x<>3) or (@t=\"STR\"), Strength @x %eval(@x-1),)", "Strength 4 3"),
])
def test_functions(text, result):
    env = Env()
    env.vars.set("x", "4")
    env.vars.set("t", "STR")
    assert render(text, env) == result


def test_random_defined_var_and_pop():
    env = Env()
    env.vars.set("names", "jack|bob")
    env.vars.set("a1", "a2")
    env.vars.set("a2", "a3")
    assert 1 <= int(render("%random(1,6)", env)) <= 6
    assert render("%defined(names) %defined(nada)", env) == "1 0"
    assert render("%var(@a1)", env) == "a3"
    assert render("%pop(names)", env) == "jack" and env.vars.get("names") == "bob"


def test_unknown_function():
    with pytest.raises(ScriptError):
        render("%naoexiste(1)", Env())


def test_var_table_defaults_and_case():
    table = VarTable()
    table.set("HP", "50", "100")
    assert table.get("hp") == "50" and table.default("Hp") == "100"
    table.set("hp", "70")
    table.reset()
    assert table.get("HP") == "100"
    assert list(table.items()) == [("HP", "100", "100")]
    assert table.remove("hP") and "hp" not in table


def test_variable_store_round_trip_and_broken_file(tmp_path):
    store = VariableStore(tmp_path / "variables.json")
    store.shared.set("Musica", "on")
    store.world("Tormenta").set("monster", "orc", "")
    store.save()
    again = VariableStore(tmp_path / "variables.json")
    assert again.shared.get("musica") == "on" and again.world("Tormenta").get("MONSTER") == "orc"
    assert again.world("Tormenta").default("monster") == ""
    (tmp_path / "variables.json").write_text("{quebrado", encoding="utf-8")
    broken = VariableStore(tmp_path / "variables.json")
    assert broken.backup is not None and len(broken.shared) == 0


def test_integer_division_is_exact_with_big_numbers():
    assert ev(f"{10 ** 17 + 1} / 1") == str(10 ** 17 + 1)
    assert ev("-7 / 2") == "-3" and ev("-7 \\ 2") == "-1" and ev("7 / -2") == "-3"
