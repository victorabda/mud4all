"""A ajuda ensina o que o programa faz: os nomes dos campos e os exemplos são conferidos aqui."""

import pytest
from vip_host import make

from mud4all import i18n
from mud4all.help import LANGUAGES, search, topics
from mud4all.scripts import CONTAINS, WILDCARD, Alias, LoopGuard, ScriptLine, Trigger, process_input, run_triggers
from mud4all.vip.report import analyze

ALL = list(LANGUAGES)


def body(language, name):
    return next(t.body for t in topics(language, "linux") if t.name == name)


def commands(language, name):
    """As linhas de exemplo que são comandos de script."""
    return [line.strip() for line in body(language, name).splitlines() if line.startswith("    #")]


def test_same_topics_in_every_language():
    names = [[t.name for t in topics(language)] for language in ALL]
    assert names[0] == names[1] == names[2]
    assert len(set(names[0])) == len(names[0])
    # os que o programa abre direto
    assert {"start", "shortcuts", "alias_first", "trigger_first", "keys"} <= set(names[0])


@pytest.mark.parametrize("language", ALL)
@pytest.mark.parametrize("platform,mod", [("darwin", "Cmd"), ("win32", "Ctrl")])
def test_shortcut_keys_follow_the_system(language, platform, mod):
    result = topics(language, platform)
    assert all(t.title and t.body and "{mod}" not in t.body and "{alt}" not in t.body
               and "{word}" not in t.body for t in result)
    shortcuts = next(t for t in result if t.name == "shortcuts")
    assert f"{mod}+Shift+H" in shortcuts.body


@pytest.mark.parametrize("language", ALL)
@pytest.mark.parametrize("source,target", [
    ("start", "scripts"), ("scripts", "alias_first"), ("alias_first", "alias_params"),
    ("recipes", "adv_logic"), ("sounds", "trigger_sounds"), ("problems", "scripts_help"),
])
def test_references_to_other_topics_use_their_titles(language, source, target):
    title = next(t.title for t in topics(language) if t.name == target)
    assert f'"{title}"' in body(language, source)


LABELS = {
    "alias_first": ["Quando eu &digitar:", "&Enviar estes comandos (um por linha):", "&Vale para:"],
    "trigger_first": ["&Nome (opcional):", "&Quando aparecer:", "&Comparar:", "A linha contém o texto",
                      "&Enviar comandos (um por linha):"],
    "trigger_wildcards": ["A linha inteira, com curingas"],
    "trigger_speech": ["&Falar outro texto:", "Não falar a l&inha", "Escon&der a linha"],
    "trigger_sounds": ["Escol&her som...", "&Ouvir", "Sortear entre os arquivos n&umerados",
                       "Re&petir até eu parar", "Tocar como &música de fundo",
                       "Pa&rar os sons que estiverem tocando"],
    "keys": ["Aperte a &tecla:", "Ou escol&ha na lista:"],
    "adv_commands": ["Executar &comandos de script (#) digitados"],
}


@pytest.mark.parametrize("language", ALL)
def test_field_names_are_the_ones_in_the_windows(language):
    i18n.set_language(language)
    try:
        for name, labels in LABELS.items():
            for label in labels:
                shown = i18n._(label).replace("&", "").rstrip(":.")
                assert shown in body(language, name), (name, shown)
    finally:
        i18n.set_language("pt")


@pytest.mark.parametrize("language", ALL)
def test_every_script_example_loads_without_problems(language):
    found = 0
    for topic in topics(language):
        if topic.name == "recipes":
            continue  # vai no campo de comandos de uma janela: testado abaixo
        examples = commands(language, topic.name)
        if not examples:
            continue
        found += len(examples)
        source = "\n".join(examples)
        make(source)  # falha se o interpretador recusar alguma linha
        assert analyze("ajuda.set", source).items == [], (topic.name, source)
    assert found >= 15


# O que cada lição promete, por idioma.
VARIABLES = {
    "pt": ("alvo lobo", "m", "matar lobo", "O orc está morto!", "Mortes: 1"),
    "es": ("objetivo lobo", "m", "matar lobo", "El orco está muerto!", "Muertes: 1"),
    "en": ("target wolf", "m", "kill wolf", "The orc is dead!", "Deaths: 1"),
}


@pytest.mark.parametrize("language", ALL)
def test_variables_lesson(language):
    choose, attack, sent, death, said = VARIABLES[language]
    interp, host = make("\n".join(commands(language, "adv_variables")))
    assert interp.call_alias(choose) and interp.call_alias(attack)
    assert host.sent == [sent]
    interp.on_line(death, (), now=0.0)
    assert [s[0] for s in host.said] == [said]


LOGIC = {
    "pt": ("Vida", "beber poção", "descansar", ["sentar", "levantar"], "salvando", "parasalvar", "salvar"),
    "es": ("Vida", "beber poción", "descansar", ["sentarse", "levantarse"], "guardando", "parar", "guardar"),
    "en": ("Health", "drink potion", "rest", ["sit", "stand"], "saving", "nosaving", "save"),
}


@pytest.mark.parametrize("language", ALL)
def test_conditions_and_time_lesson(language):
    stat, potion, rest, both, start, stop, save = LOGIC[language]
    interp, host = make("\n".join(commands(language, "adv_logic")))
    interp.on_line(f"{stat}: 80", (), now=0.0)
    assert host.sent == []
    interp.on_line(f"{stat}: 12", (), now=10.0)
    assert host.sent == [potion]
    host.sent.clear()
    interp.call_alias(rest)
    host.advance(11)
    assert host.sent == both
    host.sent.clear()
    interp.call_alias(start)
    host.advance(601)
    assert host.sent == [save, save]
    interp.call_alias(stop)
    host.advance(900)
    assert host.sent == [save, save]  # o alarme parou mesmo


@pytest.mark.parametrize("language", ALL)
def test_recipe_with_a_condition_works_in_a_trigger_window(language):
    stat, potion = LOGIC[language][:2]
    [command] = commands(language, "recipes")
    trigger = Trigger("", f"{stat}: *", WILDCARD, [command])
    interp, host = make()
    for line in (f"{stat}: 80", f"{stat}: 12"):
        for line_command in run_triggers(line, [trigger], [], LoopGuard()).commands:
            assert isinstance(line_command, ScriptLine)
            interp.run_script(line_command, line_command.params)
    assert host.sent == [potion]


def test_window_lessons():
    """Os exemplos das janelas de alias e trigger, como a ajuda em português descreve."""
    aliases = [Alias("bb", ["beber água do cantil"]), Alias("k", ["matar %1"]), Alias("dp", ["dar %1 para %2"]),
               Alias("gr", ["contar grupo %0"])]
    typed = {"bb": "beber água do cantil", "k orc": "matar orc", "dp pão joão": "dar pão para joão",
             "gr vamos para o norte": "contar grupo vamos para o norte"}
    for line, expected in typed.items():
        assert process_input(line, "", aliases) == [expected]

    def run(line, trigger):
        return run_triggers(line, [trigger], [], LoopGuard())

    assert run("Você está com fome.", Trigger("fome", "Você está com fome", CONTAINS, ["comer pão"])).commands == [
        "comer pão"]
    arrived = Trigger("", "* chegou do norte.", WILDCARD, ["olhar %1"])
    assert run("Um orc chegou do norte.", arrived).commands == ["olhar Um orc"]
    told = Trigger("", "* te diz '*'", WILDCARD, speak="%1: %2")
    assert run("Ana te diz 'oi'", told).speak == ["Ana: oi"]


def test_search_ignores_accents_and_puts_titles_first():
    items = topics("pt")
    assert search(items, "") == items
    found = [t.name for t in search(items, "variaveis")]
    assert found[0] == "adv_variables"
    assert [t.name for t in search(items, "TRIGGER som")][0] == "trigger_sounds"
    assert search(items, "xyzzy") == []
