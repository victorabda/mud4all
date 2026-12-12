from mud4all.config import Config
from mud4all.fonts import chosen_face, default_face, usable_faces


def test_list_is_sorted_without_hidden_fonts_or_repeats():
    names = ["Monaco", ".SF NS Mono", "@MS Gothic", "andale mono", "Menlo", "Monaco", ""]
    assert usable_faces(names) == ["andale mono", "Menlo", "Monaco"]


def test_emoji_and_signwriting_fonts_are_not_offered():
    names = ["Noto Color Emoji", "Noto Sans SignWriting", "Noto Sans Mono", "DejaVu Sans Mono"]
    assert usable_faces(names) == ["DejaVu Sans Mono", "Noto Sans Mono"]


def test_missing_or_invalid_font_falls_back_to_the_default():
    assert chosen_face("Menlo", ["Menlo", "Monaco"]) == "Menlo"
    assert chosen_face("Consolas", ["Menlo"]) == ""
    assert chosen_face(None, ["Menlo"]) == ""
    assert chosen_face(["Menlo"], ["Menlo"]) == ""


def test_default_font_of_each_system_when_installed():
    assert default_face(["Consolas", "Courier New"], "win32") == "Consolas"
    assert default_face(["Courier New"], "win32") == ""
    assert default_face(["Andale Mono", "Menlo"], "darwin") == "Andale Mono"
    assert default_face(["Consolas", "Menlo"], "darwin") == ""
    assert default_face(["Consolas"], "linux") == "Monospace"
    assert default_face([], "linux") == "Monospace"


def test_old_config_uses_the_default_font(tmp_path):
    (tmp_path / "c.json").write_text('{"ui": {}}', encoding="utf-8")
    assert Config(tmp_path / "c.json").ui["font_face"] == ""
