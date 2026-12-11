from mud4all.review import MAX_LINES, RecentLines
from mud4all.scripts import combo_problem


def test_conta_de_tras_para_frente():
    recent = RecentLines()
    for line in ("primeira", "segunda", "terceira"):
        recent.add(line)
    assert recent.get(1) == "terceira"
    assert recent.get(3) == "primeira"
    assert recent.get(4) is None
    assert recent.get(0) is None


def test_ignora_linhas_vazias_e_tira_espacos():
    recent = RecentLines()
    recent.add("  Um orc chegou.  ")
    recent.add("")
    recent.add("   ")
    assert recent.get(1) == "Um orc chegou."
    assert recent.get(2) is None


def test_guarda_so_as_ultimas():
    recent = RecentLines()
    for i in range(1, MAX_LINES + 4):
        recent.add(f"linha {i}")
    assert recent.get(1) == f"linha {MAX_LINES + 3}"
    assert recent.get(MAX_LINES) == "linha 4"
    assert recent.get(MAX_LINES + 1) is None


def test_alt_numero_e_atalho_do_programa():
    for i in range(1, MAX_LINES + 1):
        assert combo_problem(f"Alt-{i}") == "reserved"
    assert combo_problem("Alt-0") is None
