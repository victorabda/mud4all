from mud4all.config import Config
from mud4all.speech import Speech, _Auto
from mud4all.voices import Voice, VoiceAdapter, pick_default
import mud4all.voices as voices


class FakeOut:
    def __init__(self, name="Fake", active=True):
        self.name = name
        self.active = active
        self.said = []
        self.silenced = 0

    def is_active(self):
        return self.active

    def speak(self, text, interrupt=False):
        self.said.append((text, interrupt))

    def silence(self):
        self.silenced += 1


def backend(*outs):
    b = _Auto([])
    b.outputs = list(outs)
    return b


def test_toggle_only_affects_incoming():
    o = FakeOut()
    s = Speech(backend=backend(o))
    s.speak_incoming("a")
    s.pump()
    s.toggle()
    s.speak_incoming("b")
    s.pump()
    s.speak("sistema")
    assert [t for t, _ in o.said] == ["a", "sistema"]


def test_blank_not_spoken_and_silence():
    o = FakeOut()
    s = Speech(backend=backend(o))
    s.speak("   ")
    s.silence()
    assert o.said == [] and o.silenced == 1


def test_auto_skips_broken_engines():
    class Broken:
        def __init__(self):
            raise ModuleNotFoundError("No module named 'AppKit'")

    class Works(FakeOut):
        def __init__(self):
            super().__init__("Works")

    a = _Auto([Broken, Works])
    assert len(a.outputs) == 1
    a.speak("oi")
    assert a.outputs[0].said == [("oi", False)]


def test_engine_choice():
    vo, sysv = FakeOut("VoiceOver"), FakeOut("MacSpeech")
    s = Speech(backend=backend(vo, sysv), settings={"engine": "MacSpeech", "voice": None, "speed": 1.0})
    s.speak("x")
    assert sysv.said and not vo.said
    assert s.engines() == ["VoiceOver", "MacSpeech"]


def test_pick_default_prefers_pt_br():
    vs = [Voice("a", "Alex", "en-US"), Voice("j", "Joana", "pt-PT"), Voice("l", "Luciana", "pt_BR")]
    assert pick_default(vs).id == "l"
    assert pick_default(vs[:2]).id == "j"
    assert pick_default(vs[:1]).id == "a"  # sem português, a primeira em inglês
    assert pick_default([Voice("x", "Sayo", "ja")]) is None


def test_apply_settings_uses_portuguese_and_rate(monkeypatch):
    applied = {}

    class FakeAdapter(VoiceAdapter):
        supports_voices = True

        def list(self):
            return [Voice("en", "Alex", "en-US"), Voice("pt", "Luciana", "pt-BR")]

        def set_voice(self, vid):
            applied["voice"] = vid

        def set_rate(self, pct):
            applied["speed"] = pct

    monkeypatch.setitem(voices._ADAPTERS, "MacSpeech", FakeAdapter)
    import mud4all.speech as sp
    monkeypatch.setattr(sp, "adapter_for", voices.adapter_for)
    Speech(backend=backend(FakeOut("MacSpeech")), settings={"engine": "auto", "voice": None, "speed": 1.5})
    assert applied == {"voice": "pt", "speed": 1.5}
    applied.clear()
    Speech(backend=backend(FakeOut("MacSpeech")), settings={"engine": "auto", "voice": "en", "speed": 1.0})
    assert applied["voice"] == "en"


def test_config_roundtrip(tmp_path):
    c = Config(tmp_path / "c.json")
    assert c.speech["engine"] == "auto"
    c.speech["voice"] = "pt"
    c.save()
    assert Config(tmp_path / "c.json").speech == {"engine": "auto", "voice": "pt", "read_prompt": False, "speed": 1.0}


def test_group_by_language_portuguese_first():
    from mud4all.voices import group_by_language

    vs = [Voice("a", "Alex", "en-US"), Voice("t", "Thomas", "fr-FR"), Voice("l", "Luciana", "pt-BR"),
          Voice("j", "Joana", "pt-PT"), Voice("x", "Xis", "")]
    g = group_by_language(vs)
    assert [label for label, _ in g] == ["Português", "Francês", "Inglês", "Outros"]
    assert [v.name for v in g[0][1]] == ["Joana", "Luciana"]


def test_incoming_waits_while_mac_voice_busy():
    class Synth:
        busy = True

        def isSpeaking(self):
            return self.busy

    o = FakeOut("MacSpeech")
    o.synth = Synth()
    s = Speech(backend=backend(o))
    s.speak_incoming("Você entra na taverna.")
    s.speak_incoming("Um anão está aqui.")
    s.pump()
    assert o.said == []
    s.speak_incoming("9999pv 9999pm 9999pe >")
    o.synth.busy = False
    s.pump()
    assert o.said == [("Você entra na taverna.\nUm anão está aqui.\n9999pv 9999pm 9999pe >", False)]


def test_silence_clears_queue():
    o = FakeOut()
    s = Speech(backend=backend(o))
    s.speak_incoming("a")
    s.silence()
    s.pump()
    assert o.said == []


def test_group_only_menu_languages():
    from mud4all.voices import MENU_LANGUAGES, group_by_language

    vs = [Voice("a", "Alex", "en-US"), Voice("t", "Thomas", "fr-FR"), Voice("l", "Luciana", "pt-BR"),
          Voice("m", "Mónica", "es-ES")]
    g = group_by_language(vs, only=MENU_LANGUAGES)
    assert [label for label, _ in g] == ["Português", "Inglês", "Espanhol"]


def test_speed_labels_and_steps():
    from mud4all.voices import speed_label, step_speed

    assert speed_label(1.0) == "1x" and speed_label(1.25) == "1,25x" and speed_label(0.5) == "0,5x"
    assert step_speed(1.0, 1) == 1.25 and step_speed(1.0, -1) == 0.75
    assert step_speed(3.0, 1) == 3.0 and step_speed(0.5, -1) == 0.5
    assert step_speed(1.1, 0) == 1.0


def test_voice_types_modes_and_typing():
    o = FakeOut()
    s = Speech(backend=backend(o))
    # Texto do MUD em fila; aviso do sistema interrompe e limpa a fila do sistema.
    s.speak_incoming("linha 1")
    s.speak_incoming("linha 2")
    s.pump()
    assert o.said[-1] == ("linha 1\nlinha 2", False)
    s.speak("aviso", interrupt=True)
    assert o.said[-1] == ("aviso", True)
    # Tipo "same" usa o mesmo motor do texto do MUD; "native" não fala por nós.
    assert s.type_settings("system")["engine"] == "same"
    assert s.native("output")
    s.speak_as("output", "revisão")
    assert o.said[-1] == ("aviso", True)
    # Por padrão, digitar não cala nada.
    s.speak_incoming("continua")
    s.on_typing()
    s.pump()
    assert o.silenced == 0 and o.said[-1] == ("continua", False)
    s.speak("aviso", interrupt=True)
    # Com a opção marcada, digitar cala o texto do MUD e descarta a fila.
    s.type_settings("incoming")["stop_on_typing"] = True
    s.speak_incoming("pendente")
    s.on_typing()
    s.pump()
    assert o.silenced >= 1 and o.said[-1] == ("aviso", True)


def test_voice_type_over_mode_does_not_interrupt():
    o = FakeOut()
    s = Speech(backend=backend(o))
    s.type_settings("incoming")["mode"] = "over"
    s.speak_incoming("a")
    assert o.said == [("a", False)]
    s.type_settings("incoming")["mode"] = "interrupt"
    s.speak_incoming("b")
    assert o.said[-1] == ("b", True)


def test_gags_default_in_config(tmp_path):
    c = Config(tmp_path / "config.json")
    assert c.data["gags"] == []


def test_use_switches_settings_per_world():
    o = FakeOut()
    default = {}
    s = Speech(backend=backend(o), settings=default)
    world = {"speed": 2.0}
    s.use(world)
    assert s.settings is world and world["types"]["system"]["engine"] == "same"
    s.settings["read_prompt"] = True
    assert not default.get("read_prompt")  # a fala padrão não muda
    s.speak_incoming("x")
    s.use(default)
    s.pump()
    assert o.said == []  # fila do mundo anterior descartada


def test_sapi_voices_in_english_and_spanish_appear_in_the_menu():
    from mud4all.voices import MENU_LANGUAGES, SapiAdapter, group_by_language

    class Token:
        def __init__(self, lcid):
            self.lcid = lcid

        def GetAttribute(self, name):
            if self.lcid is None:
                raise OSError("sem atributo")
            return self.lcid

    class Sapi:
        _voices = {"Maria": Token("416"), "Zira": Token("409;9"), "Hazel": Token("809"),
                   "Helena": Token("c0a"), "Paulina": Token("80A"), "Peruana": Token("280a"),
                   "Voice English": Token(None), "Hortense": Token("40c")}

    voices = SapiAdapter(Sapi()).list()
    assert {v.name: v.lang for v in voices} == {
        "Maria": "pt-BR", "Zira": "en-US", "Hazel": "en-GB", "Helena": "es-ES", "Paulina": "es-MX",
        "Peruana": "es", "Voice English": "en", "Hortense": ""}
    groups = group_by_language(voices, only=MENU_LANGUAGES)
    assert [(label, len(g)) for label, g in groups] == [("Português", 1), ("Inglês", 3), ("Espanhol", 3)]


def test_system_access_library_bug_is_worked_around():
    class SystemAccess:  # como no accessible_output3: carrega em `lib`, mas consulta `dll`
        name = "System Access"

        def __init__(self):
            self.lib = type("Dll", (), {"SA_IsRunning": staticmethod(lambda: True)})()

        def is_active(self):
            try:
                return self.dll.SA_IsRunning()
            except Exception:
                return False

    assert _Auto([SystemAccess]).get_first_available_output() is not None


def test_jaws_has_a_readable_name():
    from mud4all.voices import engine_label

    assert engine_label("jaws") == "JAWS"


def test_closed_screen_reader_falls_back_to_automatic_and_comes_back():
    nvda, sapi = FakeOut("NVDA"), FakeOut("sapi5")
    s = Speech(backend=backend(nvda, sapi), settings={"engine": "NVDA"})
    s.speak("um")
    nvda.active = False  # o usuário fechou o NVDA
    s.speak("dois")
    nvda.active = True
    s.speak("três")
    assert [t for t, _ in nvda.said] == ["um", "três"]
    assert [t for t, _ in sapi.said] == ["dois"]


def test_fallback_voice_gets_the_portuguese_voice_and_speed(monkeypatch):
    applied = []

    class FakeAdapter(VoiceAdapter):
        supports_voices = True

        def list(self):
            return [Voice("en", "Alex", "en-US"), Voice("pt", "Maria", "pt-BR")]

        def set_voice(self, vid):
            applied.append(vid)

        def set_rate(self, speed):
            applied.append(speed)

    monkeypatch.setitem(voices._ADAPTERS, "sapi5", FakeAdapter)
    nvda, sapi = FakeOut("NVDA"), FakeOut("sapi5")
    s = Speech(backend=backend(nvda, sapi), settings={"engine": "NVDA", "speed": 2.0})
    assert applied == []
    nvda.active = False
    s.speak_incoming("oi")
    s.pump()
    assert applied[:2] == ["pt", 2.0]
    assert sapi.said


def test_engine_is_global_but_voice_stays_per_world():
    from mud4all.speech import save_global_engines, use_global_engines

    general = {"engine": "NVDA", "voice": "padrão", "speed": 1.0, "types": {"system": {"engine": "sapi5"}}}
    world = {"engine": "jaws", "voice": "do mundo", "speed": 2.0, "types": {"system": {"engine": "same", "speed": 3.0}}}
    use_global_engines(world, general)
    assert (world["engine"], world["voice"], world["speed"]) == ("NVDA", "do mundo", 2.0)
    assert world["types"]["system"] == {"engine": "sapi5", "speed": 3.0}
    world["engine"] = "auto"
    save_global_engines(world, general)
    assert general["engine"] == "auto" and general["voice"] == "padrão"


def test_linux_voice_variants_are_left_out_of_the_list():
    from mud4all.voices import SpeechdAdapter

    class Client:
        def list_synthesis_voices(self):
            return [("Portuguese (Brazil)", "pt-BR", "none"), ("Portuguese (Brazil)+Adam", "pt-BR", "Adam"),
                    ("English (America)", "en-US", "none"), ("English (America)+Alex", "en-US", "Alex")]

    output = type("Out", (), {"_client": Client()})()
    # "Adam" não está entre os timbres escolhidos; "Alex" está.
    assert [v.name for v in SpeechdAdapter(output).list()] == [
        "Portuguese (Brazil)", "English (America)", "English (America)+Alex"]


def test_linux_offers_at_most_twenty_voices_per_language():
    from mud4all.voices import MENU_LANGUAGES, SpeechdAdapter, group_by_language

    bases = [("Portuguese (Portugal)", "pt"), ("Portuguese (Brazil)", "pt-BR"), ("Spanish (Spain)", "es"),
             ("Spanish (Latin America)", "es-419"), ("English (Great Britain)", "en-GB"),
             ("English (America)", "en-US")]
    variants = [f"male{i}" for i in range(1, 9)] + [f"female{i}" for i in range(1, 6)] + [
        "Max", "Annie", "klatt", "klatt2", "klatt3", "klatt4", "Alex", "linda", "Demonic", "croak", "whisper"]

    class Client:
        def list_synthesis_voices(self):
            return [(n, lang, "none") for n, lang in bases] + [
                (f"{n}+{v}", lang, v) for n, lang in bases for v in variants]

    voices = SpeechdAdapter(type("Out", (), {"_client": Client()})()).list()
    groups = group_by_language(voices, only=MENU_LANGUAGES)
    assert [(label, len(g)) for label, g in groups] == [("Português", 20), ("Inglês", 20), ("Espanhol", 20)]
    assert pick_default(voices).name == "Portuguese (Brazil)"
    assert not any("Demonic" in v.name or "croak" in v.name for v in voices)


def test_long_voice_lists_keep_the_best_and_the_chosen_one():
    from mud4all.voices import MENU_LANGUAGES, group_by_language

    novelty = [Voice(n, n, "en-US") for n in ("Bells", "Boing", "Zarvox", "Bubbles")]
    others = [Voice(f"x{i}", f"Voz {i:02}", "en-ZA") for i in range(25)]
    good = [Voice("s", "Samantha", "en-US"), Voice("d", "Daniel", "en-GB")]
    (_, shown), = group_by_language(novelty + others + good, only=MENU_LANGUAGES)
    names = [v.name for v in shown]
    assert len(names) == 20 and "Samantha" in names and "Daniel" in names
    assert not set(names) & {"Bells", "Boing", "Zarvox", "Bubbles"}
    (_, shown), = group_by_language(novelty + others + good, only=MENU_LANGUAGES, keep="Zarvox")
    assert "Zarvox" in [v.name for v in shown] and len(shown) == 20



def test_voiceover_is_reached_again_after_restarting(monkeypatch):
    """Desligado e ligado de novo (Cmd+F5), o VoiceOver continua recebendo a fala do programa."""
    import sys
    import types

    import mud4all.speech as speech

    processes = []

    class Process:
        def __init__(self, pid):
            self.pid, self.alive, self.said = pid, True, []
            processes.append(self)

        def output(self, text, timeout=None):
            if not self.alive:
                raise RuntimeError("Application isn't running.")
            self.said.append(text)

    monkeypatch.setitem(sys.modules, "appscript", types.SimpleNamespace(app=lambda pid: Process(pid)))
    process = {"pid": None}
    monkeypatch.setattr(speech, "_voiceover_pid", lambda: process["pid"])

    class VoiceOver(FakeOut):
        def __init__(self):
            super().__init__("VoiceOver", active=False)  # o is_active antigo, que ficava preso

    class MacSpeech(FakeOut):
        def __init__(self):
            super().__init__("MacSpeech")

    auto = _Auto([VoiceOver, MacSpeech])
    assert auto.get_first_available_output().name == "MacSpeech"
    process["pid"] = 100
    assert auto.get_first_available_output().name == "VoiceOver"
    assert auto.active_output("VoiceOver") is auto.outputs[0]
    assert auto.active_names() == ["VoiceOver", "MacSpeech"]
    auto.speak("antes")
    auto.speak("ainda")
    processes[0].alive = False  # Cmd+F5 duas vezes: outro processo
    process["pid"] = 200
    auto.speak("depois")
    assert [(p.pid, p.said) for p in processes] == [(100, ["antes", "ainda"]), (200, ["depois"])]


def test_mud_speech_waits_for_the_screen_reader_echo_after_enter():
    clock = [0.0]
    reader, system = FakeOut("VoiceOver"), FakeOut("MacSpeech")
    s = Speech(backend=backend(reader), settings={}, now=lambda: clock[0])
    s.entered()
    s.speak_incoming("Entrada para o Mundo")
    s.pump()
    assert reader.said == []  # o leitor de tela ainda está falando a palavra digitada
    clock[0] = 0.5
    s.pump()
    assert reader.said == [("Entrada para o Mundo", False)]

    own_voice = Speech(backend=backend(system), settings={}, now=lambda: clock[0])
    own_voice.entered()
    own_voice.speak_incoming("sem espera")
    own_voice.pump()
    assert system.said == [("sem espera", False)]  # voz do sistema: não briga com o eco



def test_voiceover_queue_waits_the_estimated_time_of_each_speech():
    """O VoiceOver corta a fala anterior: a fila espera o tempo que ela deve levar, e junta o que chegou."""
    from mud4all.speech import speech_seconds

    clock = [0.0]
    reader = FakeOut("VoiceOver")
    s = Speech(backend=backend(reader), settings={}, now=lambda: clock[0])
    room = "Oficina dos Objetos\nBaús, suportes, tochas e utensílios comuns foram dispostos como em uma aula."
    s.speak_incoming(room)
    s.pump()
    s.speak_incoming("o mestre da oficina diz, bem-vindo.")
    s.speak_incoming("o mestre da oficina diz, examine os objetos.")
    clock[0] = 1.0
    s.pump()
    assert reader.said == [(room, False)]  # a descrição ainda está sendo lida
    clock[0] = speech_seconds(room) + 0.01
    s.pump()
    assert reader.said[1] == ("o mestre da oficina diz, bem-vindo.\no mestre da oficina diz, examine os objetos.", False)

    s.speak_incoming("mais uma linha")
    s.silence()  # Ctrl cala: a espera acaba junto
    s.speak_incoming("depois de calar")
    s.pump()
    assert reader.said[-1] == ("depois de calar", False)


def test_estimate_follows_the_speed_menu_and_other_engines_do_not_wait():
    from mud4all.speech import speech_seconds

    assert speech_seconds("a" * 30, 2.0) == speech_seconds("a" * 15, 1.0)
    clock = [0.0]
    system = FakeOut("MacSpeech")
    s = Speech(backend=backend(system), settings={}, now=lambda: clock[0])
    s.speak_incoming("um")
    s.pump()
    s.speak_incoming("dois")
    s.pump()
    assert [text for text, _i in system.said] == ["um", "dois"]  # a voz do sistema diz quando está ocupada


def test_turning_mud_speech_off_silences_what_was_already_sent():
    reader = FakeOut("VoiceOver")
    s = Speech(backend=backend(reader), settings={})
    s.speak_incoming("uma descrição longa que o leitor de tela ainda está lendo")
    s.pump()
    s.speak_incoming("linha na fila")
    s.toggle()
    s.pump()
    assert reader.silenced == 1 and [t for t, _i in reader.said] == [
        "uma descrição longa que o leitor de tela ainda está lendo"]


def test_voiceover_refusal_is_reported_once_and_restarting_is_not_a_refusal(monkeypatch):
    """Com o controle por AppleScript desligado, o jogador não ouve nada: o programa avisa."""
    import sys
    import types

    import mud4all.speech as speech

    class Gone(Exception):
        errornumber = -600  # o VoiceOver fechando

    class Disabled(Exception):
        errornumber = -1708

    errors = [Gone(), Disabled(), Disabled()]
    waits = []

    def output(text, timeout=None):
        waits.append(timeout)
        raise errors.pop(0)

    clock = [1000.0]
    monkeypatch.setattr(speech.time, "monotonic", lambda: clock[0])

    monkeypatch.setitem(sys.modules, "appscript", types.SimpleNamespace(
        app=lambda pid: types.SimpleNamespace(output=output)))
    monkeypatch.setattr(speech, "_voiceover_pid", lambda: 100)

    class VoiceOver(FakeOut):
        def __init__(self):
            super().__init__("VoiceOver")

    s = Speech(backend=_Auto([VoiceOver]), settings={})
    told = []
    s.on_refused = lambda: told.append(True)
    s.speak("um")
    assert told == []
    s.speak("dois")
    s.speak("três")  # logo depois da recusa, nem chama: cada chamada pode deixar o programa esperando
    assert told == [True] and len(errors) == 1
    clock[0] += speech.VOICEOVER_RETRY
    s.speak("quatro")  # mais tarde tenta de novo, sem repetir o aviso
    assert told == [True] and not errors
    assert waits == [speech.VOICEOVER_TIMEOUT] * 3


def test_voiceover_refusal_is_logged_once_even_when_silencing(monkeypatch, caplog):
    import sys
    import types

    import mud4all.speech as speech

    class Disabled(Exception):
        errornumber = -1708

    def output(text, timeout=None):
        raise Disabled()

    clock = [1000.0]
    monkeypatch.setattr(speech.time, "monotonic", lambda: clock[0])
    monkeypatch.setitem(sys.modules, "appscript", types.SimpleNamespace(
        app=lambda pid: types.SimpleNamespace(output=output)))
    monkeypatch.setattr(speech, "_voiceover_pid", lambda: 100)

    class VoiceOver(FakeOut):
        def __init__(self):
            super().__init__("VoiceOver")

    s = Speech(backend=_Auto([VoiceOver]), settings={})
    told = []
    s.on_refused = lambda: told.append(True)
    for _round in range(3):
        s.silence()
        clock[0] += speech.VOICEOVER_RETRY
        s.speak("oi")
        clock[0] += speech.VOICEOVER_RETRY
    messages = [r.getMessage() for r in caplog.records if r.name == "mud4all.speech" and r.levelname == "WARNING"]
    assert len(messages) == 1 and "AppleScript" in messages[0] and "-1708" in messages[0]
    assert told == [True]


def test_voiceover_commands_do_not_depend_on_voiceover_being_ready(monkeypatch):
    """Os comandos vêm do arquivo: um VoiceOver ainda abrindo não deixa o programa mudo."""
    import sys
    import types

    from mud4all import speech

    linked, said = [], []

    def app(pid, terms=None):
        linked.append((pid, terms))
        return types.SimpleNamespace(output=lambda text, timeout=None: said.append(text))

    terminology = types.SimpleNamespace(tablesforsdef=lambda data: ("tabelas", data))
    monkeypatch.setitem(sys.modules, "appscript", types.SimpleNamespace(app=app, terminology=terminology))
    monkeypatch.setattr(speech, "_voiceover_pid", lambda: 100)
    monkeypatch.setattr(speech, "VOICEOVER_COMMANDS", __file__)  # um arquivo que existe em qualquer sistema

    out = types.SimpleNamespace(name="VoiceOver")
    speech._fix_voiceover(out)
    out.speak("olá")
    assert said == ["olá"]
    assert linked[0][0] == 100 and linked[0][1][0] == "tabelas"


class FakeSpeechdClient:
    def __init__(self):
        self.module = "espeak-ng"

    def list_output_modules(self):
        return ("rhvoice", "espeak-ng", "dummy")

    def set_output_module(self, module):
        self.module = module

    def list_synthesis_voices(self):
        if self.module == "rhvoice":
            return (("Letícia-F123", "pt", "none"),)
        return (("Portuguese (Brazil)", "pt-BR", "none"),)

    def set_synthesis_voice(self, name):
        self.voice = name

    def set_rate(self, rate):
        self.rate = rate


class FakeSpeechd:
    name = "Linux Speech Dispatcher"

    def __init__(self):
        self._client = FakeSpeechdClient()

    def is_active(self):
        return True


def test_speechd_synthesizers_become_engines():
    s = Speech(backend=_Auto([FakeSpeechd]))
    assert s.engines() == ["speechd:rhvoice", "speechd:espeak-ng"]  # o puro é o Automático
    assert s.shared_output("auto").name == "Linux Speech Dispatcher"
    assert s.shared_output("Linux Speech Dispatcher").name == "Linux Speech Dispatcher"  # config antiga segue valendo
    assert [v.name for v in s.voices("speechd:rhvoice")] == ["Letícia-F123"]
    assert [v.name for v in s.voices("auto")] == ["Portuguese (Brazil)"]


def test_speechd_with_one_synthesizer_adds_nothing():
    class One(FakeSpeechd):
        def __init__(self):
            super().__init__()
            self._client.list_output_modules = lambda: ("espeak-ng", "dummy")

    assert Speech(backend=_Auto([One])).engines() == []


def test_speechd_engine_labels():
    from mud4all.voices import engine_label

    assert engine_label("speechd:rhvoice") == "RHVoice"
    assert engine_label("speechd:piper-generic") == "piper-generic"


class DroppingOut(FakeOut):
    """Um motor cuja ligação caiu: a primeira fala falha até chamar reconnect()."""

    def __init__(self):
        super().__init__("Drop")
        self.alive = False
        self.reconnected = 0

    def speak(self, text, interrupt=False):
        if not self.alive:
            raise BrokenPipeError("speech-dispatcher reiniciou")
        super().speak(text, interrupt)

    def reconnect(self):
        self.reconnected += 1
        self.alive = True


def test_speech_reconnects_and_repeats_when_the_connection_drops():
    o = DroppingOut()
    s = Speech(backend=backend(o))
    s.speak("aviso", interrupt=True)
    assert o.reconnected == 1 and [t for t, _ in o.said] == ["aviso"]
    s.speak_incoming("texto")
    s.pump()
    assert [t for t, _ in o.said] == ["aviso", "texto"] and o.reconnected == 1


def test_queue_does_not_wait_forever_for_a_speech_that_never_ends():
    clock = [0.0]

    class Stuck(FakeOut):
        def is_speaking(self):
            return bool(self.said)  # depois da primeira fala, o aviso de fim nunca chega

    o = Stuck()
    s = Speech(backend=backend(o), now=lambda: clock[0])
    s.speak_incoming("primeira")
    s.pump()
    s.speak_incoming("segunda")
    s.pump()
    assert [t for t, _ in o.said] == ["primeira"]
    clock[0] = 100.0
    s.pump()
    assert [t for t, _ in o.said] == ["primeira", "segunda"]


def test_close_silences_and_closes_speech_dispatcher_connections(monkeypatch):
    import sys
    import types

    class Client:
        def __init__(self):
            self.calls = []

        def cancel(self):
            self.calls.append("cancel")

        def close(self):
            self.calls.append("close")

    class Spd(FakeOut):
        def __init__(self):
            super().__init__("Linux Speech Dispatcher")
            self._client = Client()

    monkeypatch.setitem(sys.modules, "speechd", types.SimpleNamespace(SSIPClient=Client))
    o = Spd()
    forgotten = Client()  # uma ligação que nenhum motor guarda
    s = Speech(backend=backend(o))
    s.speak_incoming("texto na fila")
    s.close()
    assert o.silenced >= 1 and o._client.calls[-2:] == ["cancel", "close"]
    assert forgotten.calls == ["close"]
    s.pump()
    assert o.said == []


def test_changing_engine_silences_the_old_one_but_keeps_the_queue():
    old, new = FakeOut("Old"), FakeOut("New")
    s = Speech(backend=backend(old, new))
    s.speak_incoming("na fila")
    before = s.outputs()
    assert before == [old]
    s.settings["engine"] = "New"
    s.stop_outputs(before)
    assert old.silenced == 1 and new.silenced == 0
    s.pump()
    assert new.said == [("na fila", False)] and old.said == []
