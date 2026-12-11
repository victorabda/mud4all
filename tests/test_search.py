from mud4all.scripts import combo_problem
from mud4all.search import find_line, utf16_length

TEXT = "Um orc chegou.\nVocê está com fome.\nO ORC saiu.\nNada aqui.\n"


def test_comeca_pela_ocorrencia_mais_recente():
    found = find_line(TEXT, "orc")
    assert found.line == "O ORC saiu."
    assert TEXT[found.start:].startswith("O ORC")


def test_continua_para_cima_e_para_baixo():
    newest = find_line(TEXT, "orc")
    older = find_line(TEXT, "orc", cursor=newest.start)
    assert older.line == "Um orc chegou."
    assert find_line(TEXT, "orc", cursor=older.start) is None
    assert find_line(TEXT, "orc", cursor=older.start, older=False) == newest
    assert find_line(TEXT, "orc", cursor=newest.start, older=False) is None


def test_cursor_no_meio_da_linha_nao_repete_a_linha():
    newest = find_line(TEXT, "orc")
    assert find_line(TEXT, "orc", cursor=newest.start + 5).line == "Um orc chegou."


def test_ignora_acentos_e_maiusculas():
    assert find_line(TEXT, "VOCE ESTA").line == "Você está com fome."


def test_nada_para_buscar_ou_nao_achado():
    assert find_line(TEXT, "   ") is None
    assert find_line(TEXT, "dragão") is None
    assert find_line("", "orc") is None


def test_posicao_conta_emoji_como_o_sistema():
    text = "🐉 dragão\norc\n"
    assert find_line(text, "orc", length=utf16_length).start == 10
    assert find_line(text, "orc").start == 9


def test_atalhos_da_busca_sao_do_programa():
    for combo in ("Ctrl-F", "F3", "Shift-F3", "Ctrl-G", "Ctrl-Shift-G"):
        assert combo_problem(combo) == "reserved"
