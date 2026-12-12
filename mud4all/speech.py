"""Saída de fala para leitores de tela, com tipos de voz independentes.

Usa os motores do accessible_output3: NVDA, JAWS, Dolphin, System Access ou
SAPI no Windows; VoiceOver ou a voz do sistema no macOS; speech-dispatcher
(Orca) no Linux. Se nada estiver disponível, o cliente segue só com texto.

Como no VipMud, cada tipo de texto tem a sua voz e as suas regras:

- incoming: texto que chega do MUD
- system:   avisos do cliente (conectado, voz salva...)
- output:   revisão do histórico na janela de saída
- entry:    eco do que é digitado na linha de comando

Vozes do sistema (macOS, SAPI, speech-dispatcher) ganham uma instância por
tipo, então podem falar ao mesmo tempo. Leitores de tela têm um canal só.
"""

from __future__ import annotations

import copy
import gc
import logging
import sys
import time

from .i18n import _
from .voices import SPEECHD_PREFIX, Voice, VoiceAdapter, adapter_for, pick_default

log = logging.getLogger(__name__)

VOICE_TYPES = ("incoming", "system", "output")
VOICE_TYPE_LABELS = {
    "incoming": "Texto do MUD",
    "system": "Avisos do programa",
    "output": "Revisão da saída",
}
MODES = ("queue", "interrupt", "over")
MODE_LABELS = {
    "queue": "Em fila (espera terminar a fala anterior)",
    "interrupt": "Interromper a fala anterior",
    "over": "Falar por cima, sem interromper",
}
# Motores especiais, além dos nomes reais do accessible_output3.
SAME = "same"  # usa o mesmo motor e voz do texto do MUD
NATIVE = "native"  # o programa não fala: o leitor de tela lê o controle sozinho

TYPE_DEFAULTS: dict[str, dict] = {
    "incoming": {"engine": "auto", "voice": None, "speed": 1.0, "mode": "queue",
                 "stop_on_typing": False},
    "system": {"engine": SAME, "voice": None, "speed": 1.0, "mode": "interrupt",
               "stop_on_typing": False},
    "output": {"engine": NATIVE, "voice": None, "speed": 1.0, "mode": "interrupt",
               "stop_on_typing": False},
}
# Depois do Enter, o leitor de tela fala a palavra digitada (eco de palavras, ligado por padrão no
# VoiceOver) e corta o que já estiver falando: a resposta do MUD, que chega antes, espera esse tanto.
ENTER_HOLD = 0.4
# O VoiceOver corta o que estiver falando quando recebe outro texto, e não diz quando terminou. Para
# ele, a fila espera o tempo que a fala anterior deve levar: tantos caracteres por segundo na
# velocidade 1x do menu Fala > Velocidade (que, com o VoiceOver, diz a que velocidade ele lê).
ESTIMATED_ENGINES = {"VoiceOver"}
CHARS_PER_SECOND = 15.0
LINE_PAUSE = 0.2  # segundos a mais por quebra de linha (o leitor faz uma pausa)


def speech_seconds(text: str, speed: float = 1.0) -> float:
    """Quanto tempo o leitor de tela deve levar para falar o texto."""
    try:
        speed = max(float(speed), 0.25)
    except (TypeError, ValueError):
        speed = 1.0
    return len(text.strip()) / (CHARS_PER_SECOND * speed) + LINE_PAUSE * text.strip().count("\n")


# Motores que podem ter várias instâncias falando juntas.
_MULTI_INSTANCE = {"MacSpeech", "sapi5", "Linux Speech Dispatcher"}


SPEECHD_NAME = "Linux Speech Dispatcher"


def _multi_instance(name: str) -> bool:
    return name in _MULTI_INSTANCE or name.startswith(SPEECHD_PREFIX)


def use_global_engines(settings: dict, general: dict) -> None:
    """Põe em `settings` os motores de fala da configuração geral.

    O motor (NVDA, JAWS, voz do sistema...) vale para o programa todo; um mundo
    guarda só voz, velocidade, modo e as outras opções.
    """
    if settings is general:
        return
    settings["engine"] = general.get("engine", "auto")
    types = settings.setdefault("types", {})
    for kind in VOICE_TYPES[1:]:
        saved = general.get("types", {}).get(kind, {})
        types.setdefault(kind, {})["engine"] = saved.get("engine", TYPE_DEFAULTS[kind]["engine"])


def save_global_engines(settings: dict, general: dict) -> None:
    """Grava na configuração geral os motores escolhidos em `settings`."""
    if settings is general:
        return
    general["engine"] = settings.get("engine", "auto")
    types = general.setdefault("types", {})
    for kind in VOICE_TYPES[1:]:
        chosen = settings.get("types", {}).get(kind, {})
        types.setdefault(kind, {})["engine"] = chosen.get("engine", TYPE_DEFAULTS[kind]["engine"])


class Channel:
    """Um tipo de voz: motor, voz, velocidade, fila e regras de interrupção."""

    def __init__(self, kind: str, speech: "Speech") -> None:
        self.kind = kind
        self.speech = speech
        self._queue: list[str] = []
        self._out = None
        self._out_key = None
        self._configured = None  # saída que já recebeu a voz e a velocidade deste canal

    @property
    def settings(self) -> dict:
        """As preferências deste tipo de voz."""
        return self.speech.type_settings(self.kind)

    @property
    def native(self) -> bool:
        """True se o programa não fala este tipo: o leitor de tela lê o controle."""
        return self.settings.get("engine") == NATIVE

    def _resolve(self):
        """Instância de motor deste canal (criada uma vez por motor escolhido)."""
        engine = self.settings.get("engine", "auto")
        if engine == NATIVE:
            return None
        if engine == SAME and self.kind != "incoming":
            return self.speech.channel("incoming").output()
        shared = self.speech.shared_output(engine)
        if shared is None:
            return None
        name = getattr(shared, "name", "")
        if self.kind == "incoming" or not _multi_instance(name):
            return shared
        if self._out_key != name:
            try:
                self._out = type(shared)()
                self._out_key = name
            except Exception as e:
                log.info("Sem instância própria para %s: %s", self.kind, e)
                return shared
        return self._out

    def output(self):
        """O motor que este tipo usa agora, ou None."""
        return self._resolve()

    def _ready_output(self):
        """Saída para falar agora. Se ela mudou (o leitor de tela foi fechado ou
        aberto), aplica a voz e a velocidade antes."""
        out = self._resolve()
        if out is not None and out is not self._configured:
            self.apply()
            self._configured = out
        return out

    def apply(self) -> None:
        """Põe a voz e a velocidade escolhidas no motor deste tipo."""
        settings = self.settings
        if settings.get("engine") in (NATIVE, SAME) and self.kind != "incoming":
            return
        out = self._resolve()
        if out is None:
            return
        self._configured = out
        ad = adapter_for(out)
        if not ad.supports_voices:
            return
        try:
            voices = ad.list()
            voice_id = settings.get("voice")
            if not voice_id or voice_id not in {v.id for v in voices}:
                default = pick_default(voices)
                voice_id = default.id if default else None
            if voice_id:
                ad.set_voice(voice_id)
            ad.set_rate(float(settings.get("speed", 1.0)))
        except Exception as e:
            log.warning("Não foi possível ajustar a voz de %s: %s", self.kind, e)

    def speak(self, text: str, interrupt: bool | None = None) -> None:
        """Fala o texto no modo deste tipo, ou o põe na fila.

        `interrupt=True` corta a fala anterior; `False` garante que não corta; None segue a preferência.
        """
        if not text.strip():
            return
        mode = self.settings.get("mode", "queue")
        if interrupt is True:
            mode = "interrupt"
        elif interrupt is False and mode == "interrupt":
            mode = "over"
        if mode == "queue":
            self._queue.append(text)
            return
        out = self._ready_output()
        if out is None:
            return
        if mode == "interrupt":
            self._queue.clear()
        self._say(out, text, mode == "interrupt")

    def pump(self) -> None:
        """Fala de uma vez o que está na fila, se o motor já terminou a fala anterior."""
        if not self._queue or self.speech.holding(self.kind):
            return
        out = self._ready_output()
        if out is None:
            self._queue.clear()
            return
        if (_is_busy(out) and not self.speech.stuck(out)) or self.speech.still_speaking(out):
            return
        text = "\n".join(self._queue)
        self._queue.clear()
        self._say(out, text, False)

    def _say(self, out, text: str, interrupt: bool) -> None:
        """Fala no motor. Se a ligação com ele caiu (o speech-dispatcher foi reiniciado, como o Pied faz
        ao trocar de voz), refaz a ligação, põe a voz de novo e tenta mais uma vez."""
        try:
            out.speak(text, interrupt=interrupt)
        except Exception as first:
            reconnect = getattr(out, "reconnect", None)
            if reconnect is None:
                self.speech.failed(self.kind, first)
                return
            try:
                reconnect()
                self.speech.apply_settings()
                out.speak(text, interrupt=interrupt)
            except Exception as e:
                self.speech.failed(self.kind, e)
                return
        self.speech.spoke(out, text)

    def silence(self) -> None:
        """Esvazia a fila e cala o motor."""
        self._queue.clear()
        out = self._resolve()
        if out is None:
            return
        self.speech.spoke(out, "")
        try:
            if hasattr(out, "silence"):
                out.silence()
            else:
                out.speak("", interrupt=True)
        except VoiceOverRefused as e:
            self.speech.failed(self.kind, e)  # a mesma recusa da fala: avisada uma vez só
        except Exception as e:
            log.warning("Erro ao silenciar (%s): %s", self.kind, e)


def _is_active(out) -> bool:
    try:
        return bool(out.is_active())
    except Exception:
        return False


def _is_busy(out) -> bool:
    try:
        synth = getattr(out, "synth", None)  # NSSpeechSynthesizer (macOS)
        if synth is not None:
            return bool(synth.isSpeaking())
        if hasattr(out, "is_speaking"):  # speech-dispatcher
            return bool(out.is_speaking())
    except Exception:
        pass
    return False  # leitores de tela: mandamos o lote assim que chega


class Speech:
    """A fala do programa: um canal para cada tipo de voz, sobre os motores disponíveis."""

    def __init__(self, backend=None, settings: dict | None = None, now=time.monotonic) -> None:
        self.enabled = True  # Numpad * liga/desliga a fala do texto recebido
        self.now = now
        self._hold_until = 0.0
        self._speaking_until: dict = {}  # id(motor) -> quando a última fala deve terminar
        self._last_spoken: dict = {}  # id(motor) -> (quando, texto) da última fala
        self.on_refused = None  # chamado, uma vez só, quando o VoiceOver recusa a fala
        self._refused_told = False
        self._refused_logged = False
        # `settings` guarda o tipo "incoming" no topo (formato antigo) e os outros em "types".
        self.settings = self._with_defaults(settings if settings is not None else {})
        self._backend = backend if backend is not None else self._load_backend()
        self._channels = {kind: Channel(kind, self) for kind in VOICE_TYPES}
        self.apply_settings()

    @staticmethod
    def _with_defaults(settings: dict) -> dict:
        for key, value in TYPE_DEFAULTS["incoming"].items():
            settings.setdefault(key, value)
        types = settings.setdefault("types", {})
        for kind in VOICE_TYPES[1:]:
            current = types.setdefault(kind, {})
            for key, value in TYPE_DEFAULTS[kind].items():
                current.setdefault(key, value)
        return settings

    def use(self, settings: dict) -> None:
        """Passa a usar outro conjunto de ajustes (ex.: a fala própria de um mundo)."""
        for ch in self._channels.values():
            ch._queue.clear()
        self.settings = self._with_defaults(settings)
        self.apply_settings()

    @staticmethod
    def _load_backend():
        try:
            import accessible_output3
        except Exception as e:  # biblioteca ausente
            log.warning("Fala indisponível: %s", e)
            return None
        backend = _Auto(accessible_output3.get_output_classes())
        if not backend.outputs:
            log.warning("Fala indisponível: nenhum motor de fala carregou")
            return None
        return backend

    @property
    def available(self) -> bool:
        """True se há como falar neste computador."""
        return self._backend is not None

    # ----- tipos de voz -----
    def type_settings(self, kind: str) -> dict:
        """O dicionário de um tipo de voz. O `incoming` fica no topo; os outros, em `types`."""
        return self.settings if kind == "incoming" else self.settings["types"][kind]

    def snapshot(self) -> dict:
        """Cópia independente das preferências atuais."""
        return copy.deepcopy(self.settings)

    def restore(self, saved: dict) -> None:
        """Volta a uma cópia de snapshot(), sem trocar o objeto `settings`, e aplica."""
        self.settings.clear()
        self.settings.update(copy.deepcopy(saved))
        self.apply_settings()

    def channel(self, kind: str) -> Channel:
        """O canal de um tipo de voz."""
        return self._channels[kind]

    def shared_output(self, engine: str):
        """O motor escolhido; se ele não estiver aberto agora, o automático."""
        if not self._backend:
            return None
        if engine not in ("auto", SAME, NATIVE):
            chosen = self._backend.active_output(engine)
            if chosen is not None:
                return chosen
        return self._backend.get_first_available_output()

    # ----- motores e vozes (do texto do MUD, usados pelo menu Fala) -----
    def engines(self) -> list[str]:
        """Nomes dos motores que o jogador pode escolher, entre os ativos agora.

        O speech-dispatcher "puro" fica de fora: no Linux é o que o Automático já usa (o sintetizador
        padrão do sistema), e os outros sintetizadores aparecem cada um com o seu nome.
        """
        if not self._backend:
            return []
        return [name for name in self._backend.active_names() if name != SPEECHD_NAME]

    def outputs(self) -> list:
        """Os motores que estão falando cada tipo de voz agora, sem repetir."""
        found: dict = {}
        for ch in self._channels.values():
            out = ch.output()
            if out is not None:
                found[id(out)] = out
        return list(found.values())

    def stop_outputs(self, outs: list) -> None:
        """Cala esses motores, sem esvaziar as filas: o que ainda não foi enviado sai pelo motor novo.

        Serve quando o motor muda: o que o motor antigo já recebeu não pode continuar falando.
        """
        for out in outs:
            self.spoke(out, "")
            try:
                if hasattr(out, "silence"):
                    out.silence()
                else:
                    out.speak("", interrupt=True)
            except Exception as e:
                log.info("Erro ao calar o motor antigo: %s", e)

    def current_output(self):
        """O motor que fala o texto do MUD."""
        return self._channels["incoming"].output()

    def adapter(self, engine: str | None = None) -> VoiceAdapter:
        """O adaptador de vozes e velocidade do motor pedido; None é o do texto do MUD."""
        if engine in (None, "auto", SAME):
            return adapter_for(self.current_output() if engine != "auto" else self.shared_output("auto"))
        if engine == NATIVE:
            return VoiceAdapter(None)
        return adapter_for(self.shared_output(engine))

    def voices(self, engine: str | None = None) -> list[Voice]:
        """As vozes do motor; lista vazia se ele não permitir ou falhar."""
        try:
            return self.adapter(engine).list()
        except Exception as e:
            log.warning("Não foi possível listar vozes: %s", e)
            return []

    def apply_settings(self) -> None:
        """Aplica a voz e a velocidade de todos os tipos."""
        for ch in self._channels.values():
            ch.apply()

    # ----- fala -----
    def speak(self, text: str, interrupt: bool = False) -> None:
        """Avisos do programa (tipo "system")."""
        if self.available:
            self._channels["system"].speak(text, interrupt=interrupt or None)

    def speak_as(self, kind: str, text: str, interrupt: bool | None = None) -> None:
        """Fala com a voz de um tipo (incoming, system ou output). Não faz nada sem motor."""
        if self.available:
            self._channels[kind].speak(text, interrupt)

    def speak_incoming(self, text: str) -> None:
        """Texto do MUD, respeitando o liga/desliga (Numpad *)."""
        if self.enabled and self.available:
            self._channels["incoming"].speak(text)

    def native(self, kind: str) -> bool:
        """True se esse tipo é lido pelo próprio leitor de tela."""
        return self._channels[kind].native

    def pump(self) -> None:
        """Anda as filas de fala. A interface chama a cada fração de segundo."""
        for ch in self._channels.values():
            ch.pump()

    def silence(self) -> None:
        """Cala todos os tipos, uma vez por motor."""
        silenced = set()
        for ch in self._channels.values():
            out = ch.output()
            if id(out) in silenced:
                ch._queue.clear()
                continue
            silenced.add(id(out))
            ch.silence()

    def close(self) -> None:
        """O programa vai fechar: cala o que estiver falando e fecha as ligações com o speech-dispatcher.

        Sem isto, o speech-dispatcher termina de falar o que já recebeu depois de o programa sair.
        """
        for ch in self._channels.values():
            ch._queue.clear()
        try:
            self.silence()
        except Exception as e:
            log.info("Erro ao calar ao fechar: %s", e)
        outs = list(self._backend.outputs) if self._backend else []
        outs += [ch._out for ch in self._channels.values() if ch._out is not None]
        for out in outs:
            if getattr(out, "name", "").startswith(SPEECHD_PREFIX) or getattr(out, "name", "") == "Linux Speech Dispatcher":
                try:
                    out._client.cancel()
                except Exception as e:
                    log.info("Erro ao calar o speech-dispatcher: %s", e)
        _close_speechd_clients()

    def entered(self) -> None:
        """A linha de comando foi enviada (Enter): a fala do MUD espera o eco do leitor de tela."""
        out = self._channels["incoming"].output()
        if out is not None and not _multi_instance(getattr(out, "name", "")):
            self._hold_until = self.now() + ENTER_HOLD

    def holding(self, kind: str) -> bool:
        """True enquanto a fala do MUD espera, logo depois do Enter."""
        return kind == "incoming" and self.now() < self._hold_until

    def spoke(self, out, text: str) -> None:
        """O motor começou a falar `text` (vazio: foi calado). Só conta nos que não dizem quando terminam."""
        self._last_spoken[id(out)] = (self.now(), text)
        if getattr(out, "name", "") in ESTIMATED_ENGINES:
            self._speaking_until[id(out)] = self.now() + speech_seconds(text, self.settings.get("speed", 1.0))

    def failed(self, kind: str, error: Exception) -> None:
        """Um motor não conseguiu falar: vai para o log; a recusa do VoiceOver também avisa o jogador."""
        if not isinstance(error, VoiceOverRefused):
            log.warning("Erro ao falar (%s): %s", kind, error)
            return
        # Enquanto o jogador não liberar, toda tentativa falha: uma linha no terminal basta.
        if not self._refused_logged:
            self._refused_logged = True
            number = getattr(error.__cause__, "errornumber", None)
            log.warning("O VoiceOver não aceitou a fala (erro %s). Marque \"Permitir que o VoiceOver seja "
                        "controlado com AppleScript\" no Utilitário VoiceOver, em Geral.", number)
        if not self._refused_told and self.on_refused is not None:
            self._refused_told = True  # antes de avisar: o próprio aviso também não vai ser falado
            self.on_refused()

    def stuck(self, out) -> bool:
        """True se o motor diz que ainda fala, mas já passou muito mais que o tempo esperado.

        Acontece quando a ligação cai no meio da fala e o aviso de fim nunca chega: sem isto a fila esperaria para sempre.
        """
        when, text = self._last_spoken.get(id(out), (self.now(), ""))
        if self.now() - when <= speech_seconds(text) * 2 + 10:
            return False
        if hasattr(out, "_is_speaking"):
            out._is_speaking = False
        return True

    def still_speaking(self, out) -> bool:
        """True se, pela estimativa, o motor ainda não terminou a última fala."""
        return self.now() < self._speaking_until.get(id(out), 0.0)

    def on_typing(self) -> None:
        """Usuário digitou: cala os tipos de voz marcados para isso."""
        for ch in self._channels.values():
            if ch.settings.get("stop_on_typing") and not ch.native:
                ch.silence()

    def toggle(self) -> bool:
        """Liga ou desliga a fala do MUD. Desligar cala na hora, inclusive o que o leitor de tela já recebeu."""
        self.enabled = not self.enabled
        if not self.enabled:
            self._channels["incoming"].silence()
        return self.enabled


def _fix_system_access(out) -> None:
    """O accessible_output3 0.1.2 carrega a DLL do System Access em `lib`, mas usa `dll`.

    Sem isto, o System Access nunca é reconhecido. A DLL é só de 32 bits.
    """
    if getattr(out, "name", "") == "System Access" and not hasattr(out, "dll"):
        lib = getattr(out, "lib", None)
        if lib is not None:
            out.dll = lib


VOICEOVER_ID = "com.apple.VoiceOver"
VOICEOVER_COMMANDS = "/System/Library/CoreServices/VoiceOver.app/Contents/Resources/VoiceOver.sdef"


_VOICEOVER_PID: dict = {"pid": None}


def _find_process(name: str):
    """O número do primeiro processo com esse nome (macOS, pela libproc), ou None."""
    import ctypes

    libproc = ctypes.CDLL("/usr/lib/libproc.dylib")
    count = libproc.proc_listallpids(None, 0)
    pids = (ctypes.c_int * (count + 64))()
    count = libproc.proc_listallpids(pids, ctypes.sizeof(pids))
    buffer = ctypes.create_string_buffer(64)
    for pid in pids[:max(count, 0)]:
        if pid > 0 and libproc.proc_name(pid, buffer, ctypes.sizeof(buffer)) > 0 and buffer.value == name.encode():
            return pid
    return None


def _voiceover_pid():
    """O número do processo do VoiceOver aberto agora, ou None se ele está desligado."""
    import os

    pid = _VOICEOVER_PID["pid"]
    if pid is not None:
        try:
            os.kill(pid, 0)  # só confere se o processo ainda existe
            return pid
        except ProcessLookupError:
            pass
        except PermissionError:
            return pid
    _VOICEOVER_PID["pid"] = _find_process("VoiceOver")
    return _VOICEOVER_PID["pid"]


class VoiceOverRefused(Exception):
    """O VoiceOver está aberto, mas não aceitou o texto (em geral, o controle por AppleScript está desligado)."""


# Erros do AppleScript de quando o VoiceOver está abrindo ou fechando: não são recusa.
_VOICEOVER_PASSING = (-600, -609)
# Segundos esperando a resposta do VoiceOver (o appscript espera 60, com o programa parado) e,
# depois de uma recusa, sem chamar de novo, para cada linha do MUD não esperar outra vez.
VOICEOVER_TIMEOUT = 3
VOICEOVER_RETRY = 10.0


def voiceover_refused_message() -> str:
    """O aviso de como permitir que o VoiceOver seja controlado pelo programa."""
    return _("O VoiceOver não aceitou a fala do MUD4all. Abra o Utilitário VoiceOver, em Geral, e marque "
             "\"Permitir que o VoiceOver seja controlado com AppleScript\". Se já estiver marcado, permita o "
             "MUD4all (ou o Python) em Ajustes do Sistema, Privacidade e Segurança, Automação.")


def _voiceover_terms() -> dict:
    """Os comandos do VoiceOver, lidos do arquivo dele, para passar ao appscript.

    Sem isto o appscript pergunta ao próprio VoiceOver. Se ele ainda está abrindo, responde sem
    comando nenhum, o appscript guarda essa resposta e nada mais é falado até o programa fechar
    ("Unknown property, element or command: 'output'").
    """
    try:
        from appscript import terminology

        with open(VOICEOVER_COMMANDS, "rb") as f:
            return {"terms": terminology.tablesforsdef(f.read())}
    except Exception as e:
        log.info("Comandos do VoiceOver não lidos do arquivo: %s", e)
        return {}  # o appscript pergunta ao VoiceOver


def _fix_voiceover(out) -> None:
    """O accessible_output3 0.1.2 fala pelo VoiceOver com o `output` do AppleScript, ligado uma vez só.

    Quando o VoiceOver é desligado e ligado de novo (Cmd+F5), ou só é ligado depois de o programa abrir,
    essa ligação fica presa ao processo antigo e o que é enviado se perde (às vezes sem erro): o
    programa passava a falar com a voz do sistema, por cima do leitor de tela. A pergunta "está
    ligado?" vai ao macOS, e a ligação é refeita pelo número do processo quando ele muda (pelo caminho
    do app, o appscript guarda o processo antigo em cache).

    O `output` corta o que o VoiceOver estiver falando. Anúncios de acessibilidade com prioridade
    foram testados com o VoiceOver e também cortaram no jogo (e chegavam a sumir), por isso não são usados.
    """
    if getattr(out, "name", "") != "VoiceOver":
        return
    import appscript

    linked = {"pid": None, "retry_at": 0.0}

    def output(text: str) -> None:
        pid = _voiceover_pid()
        if pid is None:
            return
        if pid != linked["pid"]:
            out.app = appscript.app(pid=pid, **_voiceover_terms())
            linked.update(pid=pid, retry_at=0.0)
        if time.monotonic() < linked["retry_at"]:
            return
        try:
            out.app.output(text, timeout=VOICEOVER_TIMEOUT)
        except Exception as e:
            if getattr(e, "errornumber", None) in _VOICEOVER_PASSING:
                raise
            linked["retry_at"] = time.monotonic() + VOICEOVER_RETRY
            raise VoiceOverRefused(str(e)) from e

    out.speak = lambda text, interrupt=False: output(text)
    out.silence = lambda: output("")
    out.is_active = lambda: _voiceover_pid() is not None


def _close_speechd_clients() -> None:
    """Fecha toda ligação aberta com o speech-dispatcher, esteja onde estiver.

    Uma ligação esquecida é fechada pelo Python só quando ele já está terminando, e aí a biblioteca
    do speechd não consegue parar a thread dela e escreve "PythonFinalizationError" no terminal.
    Fechar uma ligação já fechada não faz nada.
    """
    speechd = sys.modules.get("speechd")
    client_class = getattr(speechd, "SSIPClient", None)
    if client_class is None:
        return
    for obj in gc.get_objects():
        try:
            if isinstance(obj, client_class):
                obj.close()
        except Exception as e:
            log.info("Erro ao fechar o speech-dispatcher: %s", e)


def _make_reconnectable(out) -> None:
    """Dá ao speech-dispatcher um `reconnect()`, para voltar a falar depois de ele ser reiniciado."""
    if getattr(out, "name", "") != "Linux Speech Dispatcher" and not getattr(out, "name", "").startswith(SPEECHD_PREFIX):
        return

    def reconnect() -> None:
        import speechd

        try:
            out._client.close()
        except Exception:
            pass
        client = speechd.SSIPClient("")
        module = getattr(out, "_module", None)
        if module:
            client.set_output_module(module)
        out._client = client
        out._is_speaking = False

    out.reconnect = reconnect


def _speechd_modules(out) -> list:
    """Uma saída para cada sintetizador do speech-dispatcher (eSpeak NG, RHVoice, Piper...).

    O accessible_output3 só usa o sintetizador padrão do sistema, e as vozes dos outros não
    apareciam. Devolve lista vazia se `out` não for o speech-dispatcher ou se só houver um.
    """
    if getattr(out, "name", "") != "Linux Speech Dispatcher" or not _is_active(out):
        return []
    try:
        modules = [m for m in out._client.list_output_modules() if m != "dummy"]
    except Exception as e:
        log.info("Sintetizadores do speech-dispatcher não listados: %s", e)
        return []
    if len(modules) < 2:
        return []
    result = []
    for module in modules:
        try:
            module_out = _speechd_class(type(out), module)()
            _make_reconnectable(module_out)
            result.append(module_out)
        except Exception as e:
            log.info("Sintetizador %s indisponível: %s", module, e)
    return result


def _speechd_class(base, module: str):
    """A saída do speech-dispatcher presa a um sintetizador. Cada instância tem a sua ligação."""

    def __init__(self):
        base.__init__(self)
        if self._client is not None:
            self._client.set_output_module(module)

    return type("SpeechdModule", (base,), {"name": SPEECHD_PREFIX + module, "_module": module, "__init__": __init__})


class _Auto:
    """Como o Auto do accessible_output3, mas um motor que falha ao carregar
    (ex.: falta o pyobjc no macOS) não derruba os outros."""

    def __init__(self, output_classes) -> None:
        self.outputs = []
        for cls in output_classes:
            try:
                out = cls()
                _fix_system_access(out)
                _fix_voiceover(out)
                _make_reconnectable(out)
                self.outputs.append(out)
            except Exception as e:
                log.info("Motor %s indisponível: %s", getattr(cls, "name", cls), e)
        # Depois de todos: o automático continua sendo a voz padrão do sistema.
        for out in list(self.outputs):
            self.outputs.extend(_speechd_modules(out))

    def get_first_available_output(self):
        """O primeiro motor da lista que está ativo agora, ou None."""
        return next((out for out in self.outputs if _is_active(out)), None)

    def active_output(self, name: str):
        """O motor com esse nome, se estiver ativo."""
        return next((out for out in self.outputs if getattr(out, "name", None) == name and _is_active(out)), None)

    def active_names(self) -> list[str]:
        """Os nomes dos motores ativos agora."""
        return [out.name for out in self.outputs if _is_active(out)]

    def speak(self, text: str, interrupt: bool = False) -> None:
        """Fala no primeiro motor ativo."""
        out = self.get_first_available_output()
        if out is not None:
            out.speak(text, interrupt=interrupt)
