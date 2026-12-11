"""Completar palavras e as palavras guardadas (completion.py)."""

from mud4all.completion import Completer, WordStore, candidates, word_at

LINES = ["Um Garmok pasta aqui.", "Você vê uma poção e um gato.", "O Garmok olha para o garoto."]


def test_saved_words_come_first_then_the_most_recent():
    assert candidates("ga", [], LINES) == ["garoto", "Garmok", "gato"]
    assert candidates("ga", ["Gandalf", "goblin city square"], LINES) == ["Gandalf", "garoto", "Garmok", "gato"]


def test_ignores_accents_and_short_words():
    assert candidates("pocao", [], LINES) == ["poção"]
    assert candidates("u", [], LINES) == ["uma"]  # "Um" e "um" são curtas demais


def test_repeating_goes_through_the_choices_and_back_to_what_was_typed():
    completer = Completer()
    text = "matar ga"
    seen = []
    for _i in range(5):
        found = completer.complete(text, [], LINES)
        text = text[:len(text) - found.remove] + found.insert
        seen.append((text, found.original))
    assert seen == [("matar garoto", False), ("matar Garmok", False), ("matar gato", False), ("matar ga", True),
                    ("matar garoto", False)]


def test_editing_starts_a_new_search():
    completer = Completer()
    assert completer.complete("matar ga", [], LINES).insert == "garoto"
    assert completer.complete("olhar po", [], LINES).insert == "poção"


def test_saved_phrase():
    found = Completer().complete("ir gob", ["goblin city square"], [])
    assert found.insert == "goblin city square" and found.remove == 3


def test_nothing_to_complete():
    completer = Completer()
    assert completer.complete("", [], LINES) is None
    assert completer.complete("matar ", [], LINES) is None
    assert completer.complete("matar xyz", [], LINES) is None


def test_word_at_cursor():
    line = "Um Garmok pasta."
    assert word_at(line, 3) == word_at(line, 6) == word_at(line, 9) == "Garmok"
    assert word_at("   ", 1) == ""


def test_store_keeps_words_by_world(tmp_path):
    store = WordStore(tmp_path / "words.json")
    assert store.add("Valhalla", "Garmok") and store.add("Valhalla", "  goblin   city ")
    assert not store.add("Valhalla", "   ")
    assert WordStore(store.path).words("Valhalla") == ["goblin city", "Garmok"]
    assert store.words(None) == []
    assert store.remove("Valhalla", "garmok") and not store.remove("Valhalla", "nada")
    store.rename_world("Valhalla", "Asgard")
    assert WordStore(store.path).words("Asgard") == ["goblin city"]


def test_broken_store_is_backed_up(tmp_path):
    path = tmp_path / "words.json"
    path.write_text("{quebrado", encoding="utf-8")
    store = WordStore(path)
    assert store.backup is not None and store.words("x") == []
