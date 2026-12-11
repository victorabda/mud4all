import ast
import pathlib
import re

import pytest

from mud4all import i18n
from mud4all.i18n import _, set_language
from mud4all.speech import MODE_LABELS, VOICE_TYPE_LABELS
from mud4all.voices import ENGINE_LABELS, speed_label

ROOT = pathlib.Path(__file__).resolve().parent.parent / "mud4all"


def ui_strings():
    keys = set()
    for path in ROOT.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                keys.add(node.args[0].value)
    keys |= set(VOICE_TYPE_LABELS.values()) | set(MODE_LABELS.values())
    keys |= {v for v in ENGINE_LABELS.values() if v.startswith("Voz do sistema")}
    keys |= {"Português", "Espanhol", "Inglês", "Não falar", "Não falar nem mostrar"}
    return keys


@pytest.fixture(autouse=True)
def back_to_portuguese():
    yield
    set_language("pt")


@pytest.mark.parametrize("lang", ["es", "en"])
def test_every_ui_string_is_translated(lang):
    table = i18n.TRANSLATIONS[lang]
    missing = sorted(k for k in ui_strings() if k not in table)
    assert missing == []


@pytest.mark.parametrize("lang", ["es", "en"])
def test_translations_keep_placeholders_and_shortcuts(lang):
    for src, dst in i18n.TRANSLATIONS[lang].items():
        assert set(re.findall(r"{\w+}", src)) == set(re.findall(r"{\w+}", dst)), src
        assert src.partition("\t")[2] == dst.partition("\t")[2], src


def test_switch_language():
    assert _("&Fala") == "&Fala"
    set_language("en")
    assert _("&Fala") == "&Speech" and speed_label(1.25) == "1.25x"
    set_language("es")
    assert _("Desconectado.") == "Desconectado." and speed_label(1.25) == "1,25x"
    assert set_language("xx") == "pt"


def test_system_language():
    assert i18n.system_language("pt_BR.UTF-8") == "pt"
    assert i18n.system_language("es-AR") == "es"
    assert i18n.system_language("en_US") == "en"
    assert i18n.system_language("fr_FR") == "en"
    assert i18n.system_language("C.UTF-8") == "pt"


def test_about_text_registered():
    from mud4all.i18n import EN, ES

    assert any("{author}" in v and "MUD4all" in v for v in EN.values())
    assert any("{author}" in v and "MUD4all" in v for v in ES.values())


@pytest.mark.parametrize("lang,name", [("pt", "MUD para todos"), ("es", "MUD para todos"), ("en", "MUD4all")])
def test_program_name_follows_the_language(lang, name):
    set_language(lang)
    assert i18n.app_name() == name
    for key in ("Ajuda do MUD4all", "O arquivo não é um pacote do MUD4all: {error}"):
        assert name in _(key)


@pytest.mark.parametrize("lang", ["pt", "es"])
def test_help_and_about_use_the_local_name(lang):
    from mud4all.help import topics

    set_language(lang)
    text = _(i18n.ABOUT_TEXT) + "".join(t.title + t.body for t in topics(lang, "linux"))
    assert "MUD para todos" in text
    # Só sobra o nome original onde é o sistema que o usa: o menu do app no macOS.
    left = text.replace("menu MUD4all", "").replace("menú MUD4all", "")
    assert "MUD4all" not in left


@pytest.mark.parametrize("lang,python", [("pt", "MUD4all (ou o Python)"), ("es", "MUD4all (o Python)")])
def test_system_permission_list_keeps_the_real_name(lang, python):
    from mud4all.speech import voiceover_refused_message

    set_language(lang)
    message = voiceover_refused_message()
    assert python in message and "MUD para todos" in message
