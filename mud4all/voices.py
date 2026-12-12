"""Escolha de voz e velocidade para os motores de voz do sistema.

Leitores de tela (VoiceOver, NVDA, JAWS...) usam a voz configurada neles;
aqui só controlamos as vozes de sistema: NSSpeechSynthesizer (macOS),
SAPI 5 (Windows) e speech-dispatcher (Linux).
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass

from .i18n import get_language

log = logging.getLogger(__name__)

# Velocidades oferecidas, como múltiplo da velocidade normal da voz.
SPEEDS = (0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)


def speed_label(x: float) -> str:
    """1.0 -> '1x', 1.25 -> '1,25x'."""
    text = f"{x:.2f}".rstrip("0").rstrip(".")
    return (text if get_language() == "en" else text.replace(".", ",")) + "x"


def step_speed(current: float, step: int) -> float:
    """Próxima velocidade da lista (step +1 mais rápida, -1 mais lenta)."""
    idx = min(range(len(SPEEDS)), key=lambda i: abs(SPEEDS[i] - current))
    return SPEEDS[max(0, min(len(SPEEDS) - 1, idx + step))]


def _log3(x: float) -> float:
    return math.log(max(x, 0.1)) / math.log(3)


# Rótulos em português para os motores do accessible_output3.
ENGINE_LABELS = {
    "MacSpeech": "Voz do sistema (macOS)",
    "VoiceOver": "VoiceOver",
    "sapi5": "Voz do sistema (SAPI 5)",
    "Linux Speech Dispatcher": "Voz do sistema (speech-dispatcher)",
    "NVDA": "NVDA",
    "jaws": "JAWS",  # é assim, em minúsculas, que o accessible_output3 chama o JAWS
    "Dolphin": "Dolphin",
    "System Access": "System Access",
}

# O SAPI informa o idioma da voz por um código do Windows (LCID) em hexadecimal.
_SAPI_REGIONS = {
    0x416: "pt-BR", 0x816: "pt-PT",
    0x409: "en-US", 0x809: "en-GB", 0xC09: "en-AU", 0x1009: "en-CA", 0x4009: "en-IN",
    0x40A: "es-ES", 0xC0A: "es-ES", 0x80A: "es-MX", 0x540A: "es-US",
}
# Outras regiões: os 10 bits de baixo do código dizem o idioma.
_SAPI_LANGUAGES = {0x16: "pt", 0x09: "en", 0x0A: "es"}
# Último recurso: o nome da voz.
_SAPI_NAME_HINTS = {
    "pt": ("portug", "brazil", "brasil"),
    "en": ("english", "inglês"),
    "es": ("spanish", "español", "espanhol"),
}


def sapi_language(lcids: str, name: str = "") -> str:
    """Idioma de uma voz SAPI, a partir do atributo Language (ex.: "409;9") ou do nome."""
    try:
        code = int(lcids.split(";")[0].strip(), 16)
    except ValueError:
        code = 0
    lang = _SAPI_REGIONS.get(code) or _SAPI_LANGUAGES.get(code & 0x3FF)
    if lang:
        return lang
    lower = name.lower()
    return next((lang for lang, hints in _SAPI_NAME_HINTS.items() if any(h in lower for h in hints)), "")


@dataclass(frozen=True)
class Voice:
    """Uma voz instalada no sistema."""

    id: str
    name: str
    lang: str  # ex.: "pt-BR", "en-US"; "" se desconhecido

    @property
    def label(self) -> str:
        """O texto da voz no menu: nome e idioma."""
        return f"{self.name} ({self.lang})" if self.lang else self.name


# No Linux, cada sintetizador do speech-dispatcher vira um motor: "speechd:rhvoice".
SPEECHD_PREFIX = "speechd:"
_SPEECHD_MODULES = {"espeak-ng": "eSpeak NG", "espeak": "eSpeak", "rhvoice": "RHVoice", "piper": "Piper",
                    "festival": "Festival", "flite": "Flite", "openjtalk": "Open JTalk",
                    "espeak-ng-mbrola": "MBROLA"}


def engine_label(name: str) -> str:
    """O nome do motor para mostrar ao jogador."""
    if name.startswith(SPEECHD_PREFIX):
        module = name[len(SPEECHD_PREFIX):]
        return _SPEECHD_MODULES.get(module, module)
    return ENGINE_LABELS.get(name, name)


LANGUAGE_NAMES = {
    "pt": "Português", "en": "Inglês", "es": "Espanhol", "fr": "Francês", "de": "Alemão",
    "it": "Italiano", "nl": "Holandês", "ru": "Russo", "ja": "Japonês", "zh": "Chinês",
    "ko": "Coreano", "ar": "Árabe", "pl": "Polonês", "sv": "Sueco", "tr": "Turco",
}


# Idiomas oferecidos no menu Voz, nesta ordem.
MENU_LANGUAGES = ("pt", "en", "es")


def lang_code(v: Voice) -> str:
    """Só o idioma da voz, sem a região: "pt", "en"."""
    return v.lang.replace("_", "-").split("-")[0].lower()


# No máximo tantas vozes por idioma no menu.
MENU_LIMIT = 20
# Critérios para escolher quando há mais. Não existe estatística de uso por voz: valem as
# regiões com mais falantes e as vozes de leitura mais conhecidas do macOS e do Windows.
_REGIONS = {
    "pt": ("pt-br", "pt-pt"),
    "es": ("es-mx", "es-419", "es-us", "es-es"),
    "en": ("en-us", "en-gb", "en-in", "en-au", "en-ca"),
}
_KNOWN_VOICES = ("luciana", "joana", "samantha", "daniel", "karen", "moira", "rishi", "tessa",
                 "mónica", "paulina", "eddy", "reed", "maria", "david", "zira", "mark", "hazel",
                 "helena", "sabina")
# Vozes de brincadeira do macOS (sinos, robôs, sussurros): não servem para ler um MUD.
_NOVELTY_VOICES = ("albert", "bad news", "bahh", "bells", "boing", "bubbles", "cellos", "good news",
                   "jester", "organ", "superstar", "trinoids", "whisper", "wobble", "zarvox")


def most_used(voices: list[Voice], keep: str | None = None) -> list[Voice]:
    """Até MENU_LIMIT vozes de um idioma, as mais usadas. `keep` (a voz escolhida) nunca sai."""
    if len(voices) <= MENU_LIMIT:
        return list(voices)

    def rank(v: Voice):
        name = v.name.split(" (")[0].lower()
        regions = _REGIONS.get(lang_code(v), ())
        region = v.lang.replace("_", "-").lower()
        return (v.id != keep, name in _NOVELTY_VOICES, name not in _KNOWN_VOICES,
                regions.index(region) if region in regions else len(regions), v.name)

    return sorted(voices, key=rank)[:MENU_LIMIT]


def group_by_language(
    voices: list[Voice], only: tuple[str, ...] | None = None, keep: str | None = None
) -> list[tuple[str, list[Voice]]]:
    """Agrupa vozes por idioma. Com `only` (o menu), mantém só esses idiomas, na ordem
    dada, com as vozes mais usadas de cada um; sem `only`, português primeiro e o
    resto em ordem alfabética."""
    groups: dict[str, list[Voice]] = {}
    for v in voices:
        code = lang_code(v) or "?"
        if only is None or code in only:
            groups.setdefault(code, []).append(v)
    if only is not None:
        return [(LANGUAGE_NAMES[c], sorted(most_used(groups[c], keep), key=lambda v: v.name))
                for c in only if c in groups]

    def label(code: str) -> str:
        return LANGUAGE_NAMES.get(code, "Outros" if code == "?" else code)

    ordered = sorted(groups, key=lambda c: (c != "pt", label(c)))
    return [(label(c), sorted(groups[c], key=lambda v: v.name)) for c in ordered]


def pick_default(voices: list[Voice], lang: str = "pt") -> Voice | None:
    """Primeira voz do idioma pedido, preferindo pt-BR.

    Sem nenhuma, a primeira de outro idioma do menu (inglês, depois espanhol), para o motor não ficar
    com uma voz que o menu não mostra como escolhida. None se não houver voz em nenhum deles.
    """
    def norm(v: Voice) -> str:
        return v.lang.replace("_", "-").lower()

    for v in voices:
        if norm(v) == "pt-br":
            return v
    for code in (lang,) + tuple(c for c in MENU_LANGUAGES if c != lang):
        for v in voices:
            if norm(v).startswith(code):
                return v
    return None


class VoiceAdapter:
    """Interface comum. Motores sem controle de voz usam esta base."""

    supports_voices = False

    def __init__(self, output) -> None:
        self.output = output

    def list(self) -> list[Voice]:
        """As vozes do motor. Este adaptador básico, para leitores de tela, não tem nenhuma."""
        return []

    def set_voice(self, voice_id: str) -> None:
        """Troca a voz; ignorado nos motores que não permitem."""
        pass

    def set_rate(self, speed: float) -> None:
        """Muda a velocidade (1.0 = normal); ignorado nos motores que não permitem."""
        pass


class MacAdapter(VoiceAdapter):
    """A voz do sistema do macOS."""

    supports_voices = True

    def list(self) -> list[Voice]:
        """As vozes instaladas, ordenadas por idioma e nome."""
        from AppKit import NSSpeechSynthesizer

        voices = []
        for vid in NSSpeechSynthesizer.availableVoices():
            attrs = NSSpeechSynthesizer.attributesForVoice_(vid) or {}
            name = str(attrs.get("VoiceName", vid))
            lang = str(attrs.get("VoiceLocaleIdentifier", "")).replace("_", "-")
            voices.append(Voice(str(vid), name, lang))
        return sorted(voices, key=lambda v: (v.lang, v.name))

    def set_voice(self, voice_id: str) -> None:
        """Troca a voz."""
        self.output.synth.setVoice_(voice_id)

    NORMAL_WPM = 180

    def set_rate(self, speed: float) -> None:
        """Muda a velocidade, convertida em palavras por minuto."""
        self.output.synth.setRate_(self.NORMAL_WPM * speed)  # palavras por minuto


class SapiAdapter(VoiceAdapter):
    """O SAPI 5, a voz do sistema no Windows."""

    supports_voices = True

    def list(self) -> list[Voice]:
        """As vozes instaladas, com o idioma deduzido dos atributos e do nome."""
        voices = []
        for name, token in self.output._voices.items():
            try:
                lcids = str(token.GetAttribute("Language"))
            except Exception:
                lcids = ""
            voices.append(Voice(name, name, sapi_language(lcids, name)))
        return voices

    def set_voice(self, voice_id: str) -> None:
        """Troca a voz."""
        self.output.set_voice(voice_id)

    def set_rate(self, speed: float) -> None:
        """Muda a velocidade, convertida para a escala de -10 a 10 do SAPI."""
        # SAPI: -10..10, onde +10 é cerca de 3x e -10 cerca de 1/3
        self.output.set_rate(max(-10, min(10, round(10 * _log3(speed)))))


# Timbres do eSpeak NG oferecidos além das vozes de base: femininos, masculinos e os
# de som mais claro. Os outros (robôs, sussurro, caricaturas) ficam de fora.
# (Os nomes são os do speech-dispatcher: "female1", e não "f1" como no eSpeak.)
_ESPEAK_VARIANTS = ("max", "annie", "female1", "female2", "female3", "female4", "female5",
                    "male1", "male2", "male3", "male4", "male5", "male6", "male7",
                    "klatt", "klatt2", "klatt3", "klatt4", "alex", "linda")
# Em qual voz de base de cada idioma os timbres são oferecidos.
_ESPEAK_MAIN = {"pt": "pt-br", "es": "es-419", "en": "en-us"}


class SpeechdAdapter(VoiceAdapter):
    """O speech-dispatcher, no Linux."""

    supports_voices = True

    def list(self) -> list[Voice]:
        """As vozes disponíveis, sem as centenas de variações de timbre do eSpeak NG."""
        client = self.output._client
        voices = [Voice(name, name, lang) for name, lang, *_ in client.list_synthesis_voices()]
        # O eSpeak NG repete cada voz com mais de cem timbres ("Portuguese (Brazil)+Adam").
        # Ficam as vozes de base e, até completar MENU_LIMIT por idioma, os timbres
        # mais úteis da voz principal.
        base = [v for v in voices if "+" not in v.name]
        if not base:
            return voices
        result = list(base)
        for language, region in _ESPEAK_MAIN.items():
            main = next((v for v in base if v.lang.lower() == region), None)
            if main is None:
                continue
            variants = {v.name.split("+", 1)[1].lower(): v for v in voices
                        if v.name.startswith(main.name + "+")}
            room = MENU_LIMIT - sum(lang_code(v) == language for v in base)
            result += [variants[n] for n in _ESPEAK_VARIANTS if n in variants][:max(0, room)]
        return result

    def set_voice(self, voice_id: str) -> None:
        """Troca a voz."""
        self.output._client.set_synthesis_voice(voice_id)

    def set_rate(self, speed: float) -> None:
        """Muda a velocidade, convertida para a escala de -100 a 100."""
        # speech-dispatcher: -100..100, onde +100 é cerca de 3x
        self.output._client.set_rate(max(-100, min(100, round(100 * _log3(speed)))))


_ADAPTERS = {"MacSpeech": MacAdapter, "sapi5": SapiAdapter, "Linux Speech Dispatcher": SpeechdAdapter}


def adapter_for(output) -> VoiceAdapter:
    """O adaptador próprio do motor, ou o básico (sem vozes) se não houver."""
    name = getattr(output, "name", "")
    cls = SpeechdAdapter if name.startswith(SPEECHD_PREFIX) else _ADAPTERS.get(name, VoiceAdapter)
    return cls(output)
