import os

from mud4all.worlds import AutoLogin, World
from mud4all.worlds import WorldStore as _WorldStore


def WorldStore(path):
    """Loja vazia (sem os mundos de exemplo da primeira execução)."""
    if not path.exists():
        path.write_text('{"worlds": []}', encoding="utf-8")
    return _WorldStore(path)


def test_store_roundtrip_with_password(tmp_path):
    st = WorldStore(tmp_path / "w.json")
    w = World("Valhalla", "valhalla.example", 4242, "Fred", ["look", "score"], "segredo", "Nome:", 7.0)
    st.put(w)
    st2 = WorldStore(tmp_path / "w.json")
    assert st2.worlds == [w] and st2.worlds[0].password == "segredo"
    if os.name != "nt":  # o Windows não tem essas permissões
        assert oct((tmp_path / "w.json").stat().st_mode & 0o777) == "0o600"


def test_server_sounds_are_on_by_default(tmp_path):
    path = tmp_path / "w.json"
    # arquivo de antes da mudança: o False gravado era o padrão antigo
    path.write_text('{"worlds": [{"name": "A", "host": "h", "server_sounds": false}, {"name": "B", "host": "h"}]}',
                    encoding="utf-8")
    st = WorldStore(path)
    assert [w.server_sounds for w in st.worlds] == [True, True]
    st.worlds[0].server_sounds = False  # agora é escolha do jogador, e fica
    st.save()
    assert [w.server_sounds for w in WorldStore(path).worlds] == [False, True]


def test_edit_rename_and_remove(tmp_path):
    st = WorldStore(tmp_path / "w.json")
    w = World("A", "h", 1, "Fred", password="pw")
    st.put(w)
    w2 = World("B", "h", 1, "Fred", password="pw")
    st.put(w2, replacing=w)
    assert [x.name for x in st.worlds] == ["B"]
    st.remove(w2)
    assert WorldStore(tmp_path / "w.json").worlds == []


class Clock:
    def __init__(self):
        self.t = 0.0
        self.jobs = []

    def schedule(self, delay, fn):
        self.jobs.append((self.t + delay, fn))

    def advance(self, dt):
        end = self.t + dt
        while True:
            due = [j for j in self.jobs if j[0] <= end]
            if not due:
                break
            job = min(due, key=lambda j: j[0])
            self.jobs.remove(job)
            self.t = job[0]
            job[1]()
        self.t = end


def make(world, password, clock):
    sent = []
    al = AutoLogin(world, password, lambda t, s: sent.append((t, s)), clock.schedule, now=lambda: clock.t)
    return al, sent


def test_name_waits_for_prompt_and_min_time():
    clock = Clock()
    al, sent = make(World("A", "h", 1, "Stoneheart", ["1"], login_delay=2.0), "pw", clock)
    al.on_line("Conectando ao mundo do TormentaMUD, aguarde..", False)
    clock.advance(0.5)
    al.on_line("  Criado por: Victor Almeida (Stoneheart), Eder Appel", False)
    clock.advance(0.5)
    assert sent == []
    al.on_line("Nome do personagem: ", False)  # chegou com 1s: espera até 2s
    clock.advance(0.9)
    assert sent == []
    clock.advance(0.2)
    assert sent == [("Stoneheart", False)]
    al.on_line("Senha: ", False)
    assert sent[-1] == ("pw", True)
    clock.advance(1.9)
    assert len(sent) == 2  # comandos só 2s depois do login
    clock.advance(0.2)
    assert sent[-1] == ("1", False)
    clock.advance(20)
    assert sent == [("Stoneheart", False), ("pw", True), ("1", False)]


def test_password_on_echo_off_and_fallbacks():
    clock = Clock()
    al, sent = make(World("A", "h", 1, "Fred", login_delay=2.0), "pw", clock)
    clock.advance(3)
    al.on_line("By what name do you wish to be known?", False)
    al.on_line("ignored", True)  # ainda não mandou o nome
    clock.advance(0.1)
    assert sent == [("Fred", False)]
    al.on_line("", True)  # servidor desligou o eco: pede senha
    assert sent[-1] == ("pw", True)

    clock2 = Clock()
    al2, sent2 = make(World("A", "h", 1, "Fred", login_delay=2.0), "pw", clock2)
    clock2.advance(10)  # nenhum pedido: manda o nome
    clock2.advance(6)  # nenhum pedido de senha: manda a senha
    assert sent2 == [("Fred", False), ("pw", True)]


def test_custom_name_prompt_and_default_delay():
    clock = Clock()
    w = World("T", "h", 1, "Stoneheart", name_prompt="nome do personagem")
    assert w.login_delay == 5.0
    al, sent = make(w, "", clock)
    al.on_line("Escolha:", False)  # termina em ':' mas não é o pedido configurado
    al.on_line("Nome do personagem: ", False)
    clock.advance(4.9)
    assert sent == []
    clock.advance(0.2)
    assert sent == [("Stoneheart", False)]


def test_commands_only():
    clock = Clock()
    al, sent = make(World("A", "h", 1, "", ["oi", " ", "tchau"]), "", clock)
    al.on_line("Menu>", False)
    clock.advance(10)
    assert sent == [("oi", False), ("tchau", False)]


def test_default_world(tmp_path):
    st = WorldStore(tmp_path / "w.json")
    a, b = World("A", "h", 1), World("B", "h", 2)
    st.put(a)
    st.put(b)
    st.set_default(b)
    assert WorldStore(tmp_path / "w.json").default.name == "B"
    b2 = World("B2", "h", 2)
    st.put(b2, replacing=b)  # renomear mantém o padrão
    assert st.default is b2
    st.remove(b2)
    assert st.default is None and WorldStore(tmp_path / "w.json").default is None


def test_first_run_has_tormenta_world(tmp_path):
    from mud4all.worlds import WorldStore

    store = WorldStore(tmp_path / "worlds.json")
    assert [(w.name, w.host, w.port, w.character) for w in store.worlds] == [
        ("TormentaMUD", "play.brmud.com.br", 4000, "")]
    assert store.default is None
    store.remove(store.worlds[0])
    assert WorldStore(tmp_path / "worlds.json").worlds == []  # apagado não volta


def test_world_speech_saved_and_kept_on_edit(tmp_path):
    st = WorldStore(tmp_path / "w.json")
    w = World("Inglês", "h", 1)
    st.put(w)
    st.find("Inglês").speech = {"voice": "en-voice", "speed": 1.5}
    st.save()
    st2 = WorldStore(tmp_path / "w.json")
    assert st2.find("Inglês").speech == {"voice": "en-voice", "speed": 1.5}
    edited = World("Inglês", "h2", 2)  # o diálogo de edição cria um World novo, sem fala
    st2.put(edited, replacing=st2.find("Inglês"))
    assert WorldStore(tmp_path / "w.json").find("Inglês").speech["voice"] == "en-voice"
