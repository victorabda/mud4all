"""Separador de comandos, aliases, triggers e keys, sem interface.

Tudo fica em `scripts.json`:

    {"global": {"aliases": [], "triggers": [], "keys": []},
     "worlds": {"Nome do mundo": {"aliases": [], "triggers": [], "keys": []}}}

Cada item vale para todos os mundos ou só para um. Se os dois têm o mesmo nome,
vale o do mundo (mesmo desligado: é assim que se desliga um global num mundo só).
"""

from __future__ import annotations

import re
import time
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Deque, Dict, List, Optional, Sequence, Tuple

from .config import Broken, backup_broken, config_dir, read_json, write_json
from .patterns import compile_pattern

SEPARATORS = (";;", "|")  # ";" sozinho conflita com os MUDs; "&&" é código de cor
RAW_PREFIX = "\\"  # com o separador ligado, a linha começada por \ vai crua

CONTAINS = "contains"
WILDCARD = "wildcard"

MAX_DEPTH = 100  # alias que chama alias
MAX_COMMANDS = 200  # total gerado por uma linha digitada
LOOP_TIMES = 10  # um trigger que envia comandos pode disparar 10 vezes...
LOOP_SECONDS = 2.0  # ...a cada 2 segundos

_PLACEHOLDER = re.compile(r"%(\d{1,2})")
# Tirado do texto capturado: vem de outros jogadores e não pode virar um segundo comando.
UNSAFE = re.compile(r"[\x00-\x1f\x7f-\x9f;|]")


class ScriptLoop(Exception):
    """Um alias chamou a si mesmo sem parar."""


class ScriptLine(str):
    """Linha que começa com # numa janela de alias, trigger ou key: é um script do VipMud.

    Vai sem os valores trocados, junto com eles (`params`): quem executa troca os valores
    depois de ler o script, para o texto de outro jogador nunca virar comando.
    """

    params: List[str]
    from_trigger: bool

    def __new__(cls, text: str, params: Sequence[str] = (), from_trigger: bool = False) -> "ScriptLine":
        line = super().__new__(cls, text)
        line.params = list(params)
        line.from_trigger = from_trigger
        return line


def is_script(template: str) -> bool:
    """True se o comando de uma janela é script do VipMud (começa com `#`)."""
    return template.lstrip().startswith("#")


# ----- modelos -----
@dataclass
class Alias:
    """Um nome digitado que vira um ou mais comandos."""

    name: str
    commands: List[str] = field(default_factory=list)
    enabled: bool = True

    @property
    def key(self) -> str:
        """O que identifica o alias: o nome, sem diferenciar maiúsculas."""
        return self.name.lower()


@dataclass
class Trigger:
    """O que fazer quando o MUD manda uma linha que casa com o padrão."""

    name: str
    pattern: str
    mode: str = CONTAINS
    commands: List[str] = field(default_factory=list)
    sound: str = ""  # arquivo na pasta de sons
    volume: int = 100
    random_sound: bool = False  # sorteia entre os arquivos numerados
    speak: str = ""  # falado no lugar da linha
    gag: bool = False  # não falar a linha
    hide: bool = False  # não mostrar nem falar a linha
    enabled: bool = True
    loop: bool = False  # o som repete até ser parado
    music: bool = False  # o som é música de fundo (uma por aba, volume da música)
    stop_sounds: bool = False  # para os sons que estiverem tocando na aba

    @property
    def key(self) -> str:
        """O que identifica o trigger: o nome ou, sem ele, o padrão, sem diferenciar maiúsculas."""
        return (self.name or self.pattern).lower()


@dataclass
class Key:
    """Um atalho de teclado que envia comandos."""

    combo: str  # ex.: "Ctrl-Shift-F1"
    commands: List[str] = field(default_factory=list)
    enabled: bool = True

    @property
    def key(self) -> str:
        """O que identifica a key: a combinação de teclas, sem diferenciar maiúsculas."""
        return self.combo.lower()


KINDS = {"aliases": Alias, "triggers": Trigger, "keys": Key}


@dataclass
class Bucket:
    """Os aliases, triggers e keys de um lugar: os globais ou os de um mundo."""

    aliases: List[Alias] = field(default_factory=list)
    triggers: List[Trigger] = field(default_factory=list)
    keys: List[Key] = field(default_factory=list)

    def empty(self) -> bool:
        """True se não há nenhum item."""
        return not (self.aliases or self.triggers or self.keys)


def _read_item(cls, raw: dict):
    """Um item do arquivo, com os tipos conferidos. Campos que faltam ficam no padrão."""
    values = {}
    for name, spec in cls.__dataclass_fields__.items():
        if name not in raw:
            continue
        value = raw[name]
        if name == "commands":
            if not isinstance(value, list):
                raise TypeError(name)
            value = [str(c) for c in value]
        elif spec.type == "bool":
            value = bool(value)
        elif spec.type == "int":
            value = int(value)
        else:
            value = str(value)
        values[name] = value
    return cls(**values)


class ScriptStore:
    """Aliases, triggers e keys salvos."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or (config_dir() / "scripts.json")
        self.shared = Bucket()
        self.worlds: Dict[str, Bucket] = {}
        self.backup: Optional[Path] = None  # cópia feita porque o arquivo estava com defeito
        self.load()

    def load(self) -> None:
        """Lê o scripts.json. Se estiver com defeito, guarda uma cópia em `backup`."""
        self.shared, self.worlds = Bucket(), {}
        try:
            raw = read_json(self.path)
        except Broken:
            self.backup = backup_broken(self.path)
            return
        if raw is None:
            return
        if not isinstance(raw, dict) or not isinstance(raw.get("worlds", {}), dict):
            self.backup = backup_broken(self.path)
            return
        self.shared = self._read_bucket(raw.get("global", {}))
        for name, data in raw.get("worlds", {}).items():
            self.worlds[name] = self._read_bucket(data)

    def _read_bucket(self, data) -> Bucket:
        bucket = Bucket()
        if not isinstance(data, dict):
            self.backup = backup_broken(self.path)
            return bucket
        for kind, cls in KINDS.items():
            items = data.get(kind, [])
            if not isinstance(items, list):
                self.backup = backup_broken(self.path)
                continue
            for item in items:
                try:
                    getattr(bucket, kind).append(_read_item(cls, item))
                except (TypeError, ValueError, AttributeError):
                    self.backup = backup_broken(self.path)  # este item sumiria no próximo salvamento
        return bucket

    def save(self) -> None:
        """Grava o scripts.json, sem os mundos que ficaram vazios."""
        data = {
            "global": asdict(self.shared),
            "worlds": {name: asdict(b) for name, b in self.worlds.items() if not b.empty()},
        }
        write_json(self.path, data, private=True)  # os comandos podem ter coisas particulares

    def bucket(self, world: Optional[str]) -> Bucket:
        """Itens de um mundo, ou os globais quando `world` é vazio."""
        if not world:
            return self.shared
        return self.worlds.setdefault(world, Bucket())

    def listing(self, kind: str, world: Optional[str]) -> List[Tuple[object, Optional[str]]]:
        """(item, mundo) de tudo o que se aplica ao mundo, ligado ou não; o mundo é None nos globais."""
        own = list(getattr(self.worlds[world], kind)) if world and world in self.worlds else []
        result = [(item, world) for item in own]
        result += [(item, None) for item in getattr(self.shared, kind)]
        return sorted(result, key=lambda pair: (pair[0].key, pair[1] is None))

    def active(self, kind: str, world: Optional[str]) -> list:
        """O que vale agora: o do mundo esconde o global de mesmo nome; desligados ficam de fora."""
        own = list(getattr(self.worlds[world], kind)) if world and world in self.worlds else []
        names = {item.key for item in own}
        items = own + [item for item in getattr(self.shared, kind) if item.key not in names]
        return [item for item in items if item.enabled]

    def find(self, kind: str, key: str, world: Optional[str]):
        """Item com esse nome exatamente nesse lugar (mundo ou global)."""
        if world and world not in self.worlds:
            return None
        return next((i for i in getattr(self.bucket(world), kind) if i.key == key.lower()), None)

    def put(self, kind: str, item, world: Optional[str], replacing=None, old_world: Optional[str] = None) -> None:
        """Adiciona um item, ou troca `replacing` (que estava em `old_world`) por ele."""
        if replacing is not None:
            self.remove(kind, replacing, old_world, save=False)
        getattr(self.bucket(world), kind).append(item)
        self.save()

    def remove(self, kind: str, item, world: Optional[str], save: bool = True) -> None:
        """Tira exatamente este item (não outro igual) dos globais (world=None) ou do mundo."""
        items = getattr(self.bucket(world), kind)
        items[:] = [i for i in items if i is not item]
        if save:
            self.save()

    def rename_world(self, old: str, new: str) -> None:
        """Os scripts acompanham o mundo renomeado, sem apagar os que o nome novo já tenha."""
        if old == new or old not in self.worlds:
            return
        moved = self.worlds.pop(old)
        target = self.bucket(new)
        for kind in KINDS:
            have = {i.key for i in getattr(target, kind)}
            getattr(target, kind).extend(i for i in getattr(moved, kind) if i.key not in have)
        self.save()


# ----- comandos digitados -----
def _fill(template: str, values: Sequence[str]) -> str:
    """Troca %0, %1... pelos valores, numa passada só; o que não existe fica vazio."""

    def value(match):
        i = int(match.group(1))
        return values[i] if i < len(values) else ""

    return _PLACEHOLDER.sub(value, template)


def expand_alias(line: str, aliases: Sequence[Alias]) -> List[str]:
    """Comandos que a linha gera. Sem alias na primeira palavra, a própria linha, sem mudança."""
    table = {a.key: a for a in aliases}
    result: List[str] = []
    steps = 0

    def expand(command: str, depth: int) -> None:
        nonlocal steps
        words = command.split()
        alias = table.get(words[0].lower()) if words else None
        if alias is None:
            result.append(command)
        else:
            if depth >= MAX_DEPTH:
                raise ScriptLoop(alias.name)
            rest = command.split(None, 1)[1] if len(words) > 1 else ""
            for template in alias.commands:
                steps += 1
                if steps > MAX_COMMANDS:
                    raise ScriptLoop(alias.name)
                if is_script(template):
                    result.append(ScriptLine(template.strip(), [rest] + words[1:]))
                elif template.strip():
                    expand(_fill(template, [rest] + words[1:]), depth + 1)

    expand(line, 0)
    return result


def process_input(line: str, separator: str, aliases: Sequence[Alias]) -> List[str]:
    """O que enviar ao MUD para uma linha digitada. `separator` vazio = desligado."""
    if separator:
        if line.startswith(RAW_PREFIX):
            return [line[len(RAW_PREFIX):]]
        parts = line.split(separator)
    else:
        parts = [line]
    result: List[str] = []
    for part in parts:
        result += expand_alias(part, aliases)
    return result


def separator_of(ui: dict) -> str:
    """Separador em uso segundo a configuração; "" se estiver desligado."""
    if not ui.get("separator_on"):
        return ""
    chosen = ui.get("separator")
    return chosen if chosen in SEPARATORS else SEPARATORS[0]


# ----- triggers -----
def match_trigger(trigger: Trigger, text: str) -> Optional[List[str]]:
    """[linha, 1º curinga, 2º...] se o trigger casa com a linha; senão None."""
    line = text.strip()
    if not trigger.pattern or not line:
        return None
    if trigger.mode == WILDCARD:
        found = compile_pattern(trigger.pattern, True, True).fullmatch(line)
        return [line, *found.groups()] if found else None
    return [line] if trigger.pattern.lower() in line.lower() else None


class LoopGuard:
    """Segura triggers que disparam sem parar (a resposta do comando dispara o mesmo trigger)."""

    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        self.now = now
        self._times: Dict[int, Deque[float]] = {}

    def allow(self, trigger: Trigger) -> bool:
        """Registra um disparo. False quando o trigger disparou vezes demais em pouco tempo (laço)."""
        now = self.now()
        times = self._times.setdefault(id(trigger), deque())
        while times and now - times[0] > LOOP_SECONDS:
            times.popleft()
        times.append(now)
        if len(times) <= LOOP_TIMES:
            return True
        times.clear()
        return False


@dataclass
class TriggerResult:
    """A soma do que os triggers que casaram com uma linha pedem."""

    commands: List[str] = field(default_factory=list)
    sounds: List[Trigger] = field(default_factory=list)
    speak: List[str] = field(default_factory=list)
    gag: bool = False
    hide: bool = False
    stop_sounds: bool = False  # parar os sons da aba antes de tocar os novos
    stopped: List[Trigger] = field(default_factory=list)  # desligados agora por estarem em ciclo
    loops: List[str] = field(default_factory=list)  # aliases em ciclo


def run_triggers(
    text: str, triggers: Sequence[Trigger], aliases: Sequence[Alias], guard: LoopGuard
) -> TriggerResult:
    """O que fazer com uma linha recebida. Todos os triggers que casam são executados.

    Só os que enviam comandos são vigiados contra ciclo: um som pode tocar muitas
    vezes seguidas numa luta.
    """
    result = TriggerResult()
    for trigger in triggers:
        if not trigger.enabled:
            continue
        try:
            found = match_trigger(trigger, text)
        except re.error:
            continue
        if found is None:
            continue
        commands = [c for c in trigger.commands if c.strip()]
        if commands and not guard.allow(trigger):
            trigger.enabled = False
            result.stopped.append(trigger)
            continue
        safe = [UNSAFE.sub("", value) for value in found]
        for template in commands:
            if is_script(template):
                result.commands.append(ScriptLine(template.strip(), safe, from_trigger=True))
                continue
            command = _fill(template, safe)
            try:
                # Comando que começa com um curinga não chama alias: quem escolheria seria outro jogador.
                if template.lstrip().startswith("%"):
                    result.commands.append(command)
                else:
                    result.commands += expand_alias(command, aliases)
            except ScriptLoop as e:
                result.loops.append(str(e))
        if trigger.stop_sounds:
            result.stop_sounds = True
        if trigger.sound:
            result.sounds.append(trigger)
        if trigger.speak:
            result.speak.append(_fill(trigger.speak, found))
        result.gag = result.gag or trigger.gag or bool(trigger.speak)
        result.hide = result.hide or trigger.hide
    return result


# ----- keys -----
MODIFIERS = ("Ctrl", "Alt", "Shift")
FUNCTION_KEYS = tuple(f"F{i}" for i in range(1, 13))
NUMPAD_KEYS = tuple(f"Num{i}" for i in range(10)) + ("NumPlus", "NumMinus", "NumMultiply", "NumDivide", "NumDecimal")
LETTERS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
DIGITS = tuple("0123456789")
EDIT_KEYS = ("Up", "Down", "Left", "Right", "Home", "End", "PageUp", "PageDown", "Insert", "Delete")
KEY_NAMES = FUNCTION_KEYS + NUMPAD_KEYS + LETTERS + DIGITS + EDIT_KEYS

# Atalhos do programa e de edição de texto, que uma key não pode tomar.
RESERVED = {
    "Ctrl-Shift-C", "Ctrl-Shift-R", "Ctrl-R", "Ctrl-Q", "Ctrl-Shift-F", "Ctrl-Shift-Up", "Ctrl-Shift-Down",
    "Ctrl-Shift-V", "Ctrl-Shift-P", "Ctrl-Shift-T", "Ctrl-Shift-X", "Ctrl-Shift-H", "Ctrl-L", "Ctrl-W", "Ctrl-NumPlus", "Ctrl-NumMinus",
    "Ctrl-C", "Ctrl-V", "Ctrl-X", "Ctrl-A", "Ctrl-Z", "Ctrl-H", "Ctrl-M", "Alt-F4",
    *(f"Ctrl-{i}" for i in range(1, 10)),
    *(f"Alt-{i}" for i in range(1, 10)),  # reler as últimas linhas
    "Ctrl-F", "F3", "Shift-F3", "Ctrl-G", "Ctrl-Shift-G",  # buscar no texto
    "Ctrl-Shift-M", "Ctrl-Shift-S", "Alt-PageUp", "Alt-PageDown",  # menu Sons
    "Ctrl-T",  # novo trigger com a última linha
}


def make_combo(key: str, ctrl: bool = False, alt: bool = False, shift: bool = False) -> str:
    """Monta o texto de uma combinação de teclas, como "Ctrl-Shift-F1"."""
    used = [name for name, on in zip(MODIFIERS, (ctrl, alt, shift)) if on]
    return "-".join(used + [key])


def split_combo(combo: str) -> Tuple[str, bool, bool, bool]:
    """(tecla, ctrl, alt, shift)."""
    parts = combo.split("-")
    return parts[-1], "Ctrl" in parts[:-1], "Alt" in parts[:-1], "Shift" in parts[:-1]


def combo_problem(combo: str, numpad_speech_key: bool = True) -> Optional[str]:
    """None se a combinação pode ser usada; "unknown", "reserved" ou "typing" se não."""
    key, ctrl, alt, _shift = split_combo(combo)
    if key not in KEY_NAMES:
        return "unknown"
    if combo in RESERVED or (combo == "NumMultiply" and numpad_speech_key):
        return "reserved"
    if not (ctrl or alt) and key in LETTERS + DIGITS + EDIT_KEYS:
        return "typing"  # é usada para escrever ou andar pelo texto
    return None
