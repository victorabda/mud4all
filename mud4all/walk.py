"""Speedwalk: gravar caminhos, andar por eles (`.nome`), voltar (`..nome`) e a escrita curta
(`.3n2e`). Sem wx: cada aba passa como enviar, avisar e agendar.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional

from .config import Broken, backup_broken, config_dir, read_json, write_json
from .i18n import _

STEP_SECONDS = 0.1  # intervalo entre os passos, para o MUD não descartar comandos
MAX_STEPS = 500  # por caminho

_PAIRS = (("n", "s"), ("e", "w"), ("u", "d"), ("ne", "sw"), ("nw", "se"),
          ("north", "south"), ("east", "west"), ("up", "down"),
          ("northeast", "southwest"), ("northwest", "southeast"))
OPPOSITES: Dict[str, str] = {}
for _a, _b in _PAIRS:
    OPPOSITES[_a], OPPOSITES[_b] = _b, _a

_MOVE = r"(\d{0,3})(ne|nw|se|sw|n|s|e|w|u|d)"
_SHORT = re.compile(rf"(?:{_MOVE}\s*)+", re.IGNORECASE)
_MOVES = re.compile(_MOVE, re.IGNORECASE)


class TooLong(Exception):
    """O caminho passou de MAX_STEPS passos."""


def parse_short(text: str) -> Optional[List[str]]:
    """"3n2e" -> ["n", "n", "n", "e", "e"]. None se não for a escrita curta.

    Precisa ter ao menos um número: assim uma linha como ".new" continua indo ao MUD.
    """
    text = text.strip()
    if not any(c.isdigit() for c in text) or not _SHORT.fullmatch(text):
        return None
    steps: List[str] = []
    for count, direction in _MOVES.findall(text):
        times = int(count) if count else 1
        if len(steps) + times > MAX_STEPS:
            raise TooLong()
        steps.extend([direction.lower()] * times)
    return steps


def opposite(step: str, extra: Optional[Mapping[str, str]] = None) -> Optional[str]:
    """A direção contrária, ou None se o passo não é uma direção. `extra` são as do #direction."""
    key = step.strip().lower()
    if extra and key in extra:
        return extra[key]
    return OPPOSITES.get(key)


def reverse_path(steps: List[str], extra: Optional[Mapping[str, str]] = None):
    """(volta, None), ou (None, passo) quando um passo não tem contrário."""
    back: List[str] = []
    for step in reversed(steps):
        other = opposite(step, extra)
        if other is None:
            return None, step
        back.append(other)
    return back, None


def compress(steps: List[str], extra: Optional[Mapping[str, str]] = None) -> List[str]:
    """Tira as idas e voltas: n n e w s n -> n n."""
    result: List[str] = []
    for step in steps:
        other = opposite(step, extra)
        if other is not None and result and result[-1].strip().lower() == other.lower():
            result.pop()
        else:
            result.append(step)
    return result


def only_directions(steps: List[str], extra: Optional[Mapping[str, str]] = None) -> List[str]:
    """Só os passos que são direções."""
    return [s for s in steps if opposite(s, extra) is not None]


def valid_name(name: str) -> bool:
    """Uma palavra só, que não comece com ponto (o ponto é de quem chama o caminho)."""
    return bool(name) and len(name.split()) == 1 and name == name.strip() and not name.startswith(".")


class PathStore:
    """Os caminhos gravados, por mundo ("" = abas sem mundo salvo)."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or (config_dir() / "paths.json")
        self.worlds: Dict[str, Dict[str, List[str]]] = {}
        self.backup: Optional[Path] = None
        self.load()

    def load(self) -> None:
        """Lê o paths.json. Se estiver com defeito, guarda uma cópia em `backup`."""
        self.worlds = {}
        try:
            raw = read_json(self.path)
        except Broken:
            self.backup = backup_broken(self.path)
            return
        if raw is None:
            return
        worlds = raw.get("worlds") if isinstance(raw, dict) else None
        if not isinstance(worlds, dict):
            self.backup = backup_broken(self.path)
            return
        for world, paths in worlds.items():
            if isinstance(paths, dict):
                self.worlds[world] = {
                    name: [s for s in steps if isinstance(s, str) and s.strip()][:MAX_STEPS]
                    for name, steps in paths.items() if isinstance(steps, list)
                }

    def save(self) -> None:
        """Grava o paths.json, sem os mundos que ficaram sem caminhos."""
        write_json(self.path, {"worlds": {w: p for w, p in self.worlds.items() if p}}, private=True)

    def paths(self, world: Optional[str]) -> Dict[str, List[str]]:
        """Cópia dos caminhos do mundo (nome: passos); None é a aba sem mundo salvo."""
        return dict(self.worlds.get(world or "", {}))

    def find(self, world: Optional[str], name: str) -> Optional[str]:
        """O nome como foi gravado, sem diferenciar maiúsculas."""
        wanted = name.casefold()
        return next((n for n in self.worlds.get(world or "", {}) if n.casefold() == wanted), None)

    def put(self, world: Optional[str], name: str, steps: List[str], replacing: Optional[str] = None) -> None:
        """Grava um caminho, no lugar do de mesmo nome e do `replacing` (ao renomear)."""
        paths = self.worlds.setdefault(world or "", {})
        for old in (replacing, self.find(world, name)):
            if old is not None:
                paths.pop(old, None)
        paths[name] = list(steps)[:MAX_STEPS]
        self.save()

    def remove(self, world: Optional[str], name: str) -> None:
        """Apaga o caminho, se existir."""
        if self.worlds.get(world or "", {}).pop(name, None) is not None:
            self.save()

    def rename_world(self, old: str, new: str) -> None:
        """Passa os caminhos para o novo nome do mundo; os que já houver lá têm preferência."""
        if old == new or old not in self.worlds:
            return
        moved = self.worlds.pop(old)
        target = self.worlds.setdefault(new, {})
        for name, steps in moved.items():
            target.setdefault(name, steps)
        self.save()


class Walking:
    """A gravação e a caminhada de uma aba.

    - `world()`: o mundo da aba; `vip()`: o interpretador dela;
    - `send(step)`: envia um passo, como um comando de script;
    - `connected()` e `secret()`: sem conexão, ou num pedido de senha, nada é enviado;
    - `safe()`: modo seguro, em que o próximo passo espera o #ok;
    - `schedule(segundos, fn)` devolve algo que `cancel` aceita.
    """

    def __init__(self, *, store: PathStore, world: Callable[[], Optional[str]], vip: Callable[[], Any],
                 send: Callable[[str], None], connected: Callable[[], bool], secret: Callable[[], bool],
                 safe: Callable[[], bool], status: Callable[[str], None],
                 schedule: Callable[[float, Callable[[], None]], Any], cancel: Callable[[Any], None]) -> None:
        self.store, self.world, self.vip = store, world, vip
        self.send, self.connected, self.secret, self.safe = send, connected, secret, safe
        self.status, self.schedule, self.cancel = status, schedule, cancel
        self.recording = False
        self.record_paused = False
        self.recorded: List[str] = []
        self.pending: List[str] = []  # passos que faltam
        self.walking = False
        self.walk_paused = False
        self._timer: Any = None

    def _directions(self) -> Mapping[str, str]:
        return self.vip().runtime.directions

    def _class(self, name: str, on: bool) -> None:
        """Como no VipMud: as classes "recording" e "playback" ficam ligadas enquanto isso acontece."""
        classes = self.vip().classes
        if on:
            classes.add(name)
        else:
            classes.discard(name)

    # ----- gravar -----
    def record(self) -> None:
        """Começa a gravar um caminho."""
        if self.recording:
            self.status(_("Já está gravando."))
            return
        self.recording, self.record_paused, self.recorded = True, False, []
        self._class("recording", True)
        self.status(_("Gravação começada."))

    def add(self, command: str) -> None:
        """Um comando do jogador: entra no caminho se estiver gravando."""
        command = command.strip()
        if not self.recording or self.record_paused or self.secret() or not command or command.startswith("#"):
            return
        if len(self.recorded) >= MAX_STEPS:
            self.record_paused = True
            self.status(_("Caminho longo demais (máximo {count} passos). A gravação foi pausada.").format(
                count=MAX_STEPS))
            return
        self.recorded.append(command)

    def erase(self) -> None:
        """Apaga o último passo gravado."""
        if not self.recording:
            return  # um trigger com #erase não deve incomodar fora da gravação
        if not self.recorded:
            self.status(_("Nada para apagar."))
            return
        self.status(_("Apagado: {step}").format(step=self.recorded.pop()))

    def end_record(self, name: str, shorten: bool = False, directions_only: bool = False) -> bool:
        """Guarda o caminho. Com nome inválido ou sem passos, a gravação continua."""
        if not self.recording:
            self.status(_("Não está gravando."))
            return False
        name = name.strip().lstrip(".")
        if not valid_name(name):
            self.status(_("Dê um nome de uma palavra só ao caminho."))
            return False
        steps = list(self.recorded)
        if directions_only:
            steps = only_directions(steps, self._directions())
        if shorten:
            steps = compress(steps, self._directions())
        if not steps:
            self.status(_("Nenhum passo para gravar."))
            return False
        self.store.put(self.world(), name, steps)
        self._end_recording()
        self.status(_("Caminho {name} gravado com {count} passos.").format(name=name, count=len(steps)))
        return True

    def cancel_record(self) -> None:
        """Abandona a gravação sem salvar."""
        if self.recording:
            self._end_recording()
            self.status(_("Gravação cancelada."))

    def _end_recording(self) -> None:
        self.recording, self.record_paused, self.recorded = False, False, []
        self._class("recording", False)

    # ----- andar -----
    def handle(self, line: str) -> bool:
        """`.nome`, `..nome`, `.3n2e` e `..3n2e`. Devolve False se a linha deve seguir para o MUD."""
        text = line.strip()
        if not text.startswith("."):
            return False
        back = text.startswith("..")
        name = text[2:] if back else text[1:]
        if not name or name.startswith("."):
            return False
        found = self.store.find(self.world(), name)
        if found is not None:
            steps = self.store.paths(self.world())[found]
        else:
            alias = self.vip().lookup("alias", "." + name.lower()) if len(name.split()) == 1 else None
            if alias is not None:
                if not back:
                    return False  # um alias .nome de um arquivo do VipMud roda como qualquer outro
                steps = [s.strip() for s in re.split(r"[;\n]", alias.body) if s.strip()]
                script = next((s for s in steps if s.startswith("#")), None)
                if script is not None:
                    self.status(_("Não dá para fazer a volta: {step} não tem direção contrária.").format(step=script))
                    return True
            else:
                try:
                    steps = parse_short(name)
                except TooLong:
                    self.status(_("Caminho longo demais (máximo {count} passos).").format(count=MAX_STEPS))
                    return True
                if steps is None:
                    return False
        if back:
            steps, problem = reverse_path(steps, self._directions())
            if steps is None:
                self.status(_("Não dá para fazer a volta: {step} não tem direção contrária.").format(step=problem))
                return True
        self.start(steps)
        return True

    def start(self, steps: List[str]) -> None:
        """Começa a andar pelos passos, parando uma caminhada anterior. Não anda durante pedido de senha."""
        if not self.connected():
            self.status(_("Não conectado."))
            return
        if self.secret() or not steps:
            return
        self._reset_walk()
        self.pending, self.walking = list(steps), True
        self._class("playback", True)
        self._next()

    def _next(self) -> None:
        self._timer = None
        if not self.walking or self.walk_paused:
            return
        if self.secret() or not self.connected():
            self._reset_walk()
            return
        step = self.pending.pop(0)
        self.add(step)  # andar por um caminho durante a gravação grava os passos dele
        self.send(step)
        if not self.walking:
            return  # o próprio passo parou a caminhada
        if not self.pending:
            self._reset_walk()
            self.status(_("Fim do caminho."))
        elif not self.safe():
            self._timer = self.schedule(STEP_SECONDS, self._next)

    def ok(self) -> None:
        """#ok: no modo seguro, manda o próximo passo."""
        if self.walking and self.safe() and self._timer is None:
            self._next()

    def _reset_walk(self) -> None:
        if self._timer is not None:
            self.cancel(self._timer)
            self._timer = None
        if self.walking:
            self._class("playback", False)
        self.pending, self.walking, self.walk_paused = [], False, False

    def stop_walk(self, quiet: bool = False) -> bool:
        """Para a caminhada, avisando se `quiet` for False. False se não havia caminhada."""
        if not self.walking:
            return False
        self._reset_walk()
        if not quiet:
            self.status(_("Caminhada parada."))
        return True

    # ----- parar, pausar e continuar -----
    def stop(self) -> None:
        """#stop: para a caminhada; se não houver, desiste da gravação."""
        if not self.stop_walk():
            self.cancel_record()

    def pause(self) -> None:
        """Pausa a caminhada ou, se não houver, a gravação."""
        if self.walking and not self.walk_paused:
            self.walk_paused = True
            if self._timer is not None:
                self.cancel(self._timer)
                self._timer = None
            self.status(_("Caminhada pausada."))
        elif self.recording and not self.record_paused:
            self.record_paused = True
            self.status(_("Gravação pausada."))

    def unpause(self) -> None:
        """Continua a caminhada ou a gravação pausada."""
        if self.walking and self.walk_paused:
            self.walk_paused = False
            self.status(_("Caminhada continuada."))
            self._next()
        elif self.recording and self.record_paused:
            self.record_paused = False
            self.status(_("Gravação continuada."))
