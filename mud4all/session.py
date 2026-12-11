"""O que uma aba faz com as linhas recebidas e com os comandos, igual na janela (session_ui.py) e no
modo terminal (terminal.py). Sem wx: cada interface diz como mostrar, falar e enviar.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

from .i18n import _
from .logs import rename_world_logs
from .patterns import matches
from .scripts import LoopGuard, ScriptLine, ScriptLoop, TriggerResult, expand_alias, process_input, run_triggers
from .sound import rename_world_sounds

MAX_WINDOW_DEPTH = 20  # alias das janelas chamando alias dos arquivos do VipMud, e vice-versa


def find_gag(gags: Sequence[dict], text: str) -> Optional[dict]:
    """A primeira linha silenciada (Fala > Linhas silenciadas) que casa com o texto."""
    for gag in gags:
        try:
            if matches(gag["pattern"], text):
                return gag
        except Exception:  # padrão estragado no config.json: é ignorado
            continue
    return None


@dataclass
class LineOutcome:
    """O que fazer com uma linha recebida, depois dos triggers e das linhas silenciadas."""

    text: str  # o que mostrar (um #sub pode ter trocado)
    spoken: str  # o que falar (sem os caracteres do #quiet)
    hide: bool = False  # nem mostrar nem falar
    silent: bool = False  # mostrar sem falar
    replaced: bool = False  # trocada por #sub
    triggers: TriggerResult = field(default_factory=TriggerResult)  # o que os triggers das janelas pedem


def process_line(text: str, styles: list, *, scripts: Callable[[str], list], guard: LoopGuard,
                 gags: Sequence[dict], vip, triggers_on: bool, now: float,
                 skip_blank: bool = False) -> LineOutcome:
    """Roda os triggers das janelas e os dos arquivos do VipMud e as linhas silenciadas.

    `scripts(kind)` dá os aliases ou triggers que valem na aba; `vip` é o interpretador dela.
    Com `skip_blank`, linha em branco (ou que um #sub deixou em branco) é escondida.
    """
    outcome = LineOutcome(text, text)
    if not text.strip():
        outcome.hide = skip_blank
        return outcome
    if triggers_on:
        outcome.triggers = run_triggers(text, scripts("triggers"), scripts("aliases"), guard)
    gag = find_gag(gags, text)
    outcome.hide = outcome.triggers.hide or bool(gag is not None and gag.get("hide"))
    outcome.silent = outcome.triggers.gag or gag is not None
    if triggers_on:
        found = vip.on_line(text, styles, now)
        outcome.hide = outcome.hide or not found.display
        outcome.silent = outcome.silent or not found.voice
        outcome.text, outcome.spoken = found.text, found.voice_text
        outcome.replaced = found.text != text
    if skip_blank and not outcome.text.strip():
        outcome.hide = True
    return outcome


class CommandRunner:
    """Leva ao MUD os comandos da linha digitada, das janelas de scripts e dos arquivos do VipMud.

    - `vip()`: o interpretador da aba (muda quando os scripts são recarregados);
    - `aliases()`: os aliases das janelas que valem na aba;
    - `send(command)`: envia um comando digitado (a linha já foi mostrada);
    - `send_shown(command)`: envia um comando feito por script, mostrando-o;
    - `secret()`: o MUD está pedindo senha (nada sai sozinho);
    - `status(message)`: avisa o jogador.

    `walk` (walk.Walking) é a gravação e a caminhada da aba. Só o que o jogador digita, aperta numa key
    ou escreve num script chama um caminho: o que vem direto de um trigger não, porque o texto de um
    trigger pode ter sido escrito por outro jogador.
    """

    def __init__(self, *, vip: Callable[[], object], aliases: Callable[[], list], send: Callable[[str], None],
                 send_shown: Callable[[str], None], secret: Callable[[], bool],
                 status: Callable[[str], None]) -> None:
        self.vip, self.aliases = vip, aliases
        self.send, self.send_shown, self.secret, self.status = send, send_shown, secret, status
        self.walk = None
        self._depth = 0

    def _walk(self, command: str) -> bool:
        """`.nome` ou `.3n2e`: começa a andar. Devolve se era um caminho."""
        return self.walk is not None and self.walk.handle(command)

    def _record(self, command: str) -> None:
        if self.walk is not None:
            self.walk.add(command)

    def report_loop(self, name: str) -> None:
        """Avisa que um alias foi interrompido por chamar a si mesmo."""
        self.status(_("O alias {name} chama a si mesmo sem parar.").format(name=name))

    # ----- linha digitada -----
    def wants_script(self, line: str, typed_on: bool) -> bool:
        """Linha digitada que é comando de script (só com a opção ligada nas Preferências)."""
        return typed_on and line.lstrip().startswith("#") and "#" not in self.vip().passthru

    def typed(self, line: str, separator: str, typed_on: bool) -> None:
        """Uma linha digitada (não a senha): script, passagem direta com >, aliases ou o próprio texto."""
        vip = self.vip()
        if self.wants_script(line, typed_on):
            vip.run_typed(line)
            return
        if typed_on and line.startswith(">"):
            self._record(line[1:])
            self.send(line[1:])  # passa direto, sem alias nem variáveis
            return
        try:
            commands = process_input(line, separator, self.aliases())
        except ScriptLoop as e:
            self.report_loop(str(e))
            return
        for command in commands:
            if isinstance(command, ScriptLine):
                vip.run_script(command, command.params)
                continue
            if self._walk(command):
                continue
            if typed_on:
                command = vip.expand_variables(command)  # quem digitou é o jogador: o alias já recebe os valores
            self._record(command)
            if not vip.call_alias(command):
                self.send(command)

    # ----- comandos das janelas e dos scripts -----
    def run(self, command: str) -> None:
        """Um comando vindo das janelas de alias, trigger ou key."""
        if self._depth > MAX_WINDOW_DEPTH:
            self.status(_("Aliases chamando uns aos outros sem parar."))
            return
        self._depth += 1
        try:
            vip = self.vip()
            if isinstance(command, ScriptLine):
                vip.run_script(command, command.params, command.from_trigger)
            elif not vip.call_alias(command) and not self.secret():
                self.send_shown(vip.expand_variables(command))
        finally:
            self._depth -= 1

    def run_all(self, commands: List[str]) -> None:
        """Roda os comandos de um trigger. Não envia nada durante um pedido de senha."""
        if not self.secret():  # nunca responder sozinho a um pedido de senha
            for command in commands:
                self.run(command)

    def window_alias(self, line: str) -> bool:
        """Executa um alias das janelas (ou um caminho) pedido por um script. Devolve se havia."""
        if self._walk(line):
            return True
        try:
            expanded = expand_alias(line, self.aliases())
        except ScriptLoop as e:
            self.report_loop(str(e))
            return True
        if len(expanded) == 1 and expanded[0] == line and not isinstance(expanded[0], ScriptLine):
            return False
        for command in expanded:
            self.run(command)
        return True

    def key(self, commands: List[str]) -> None:
        """Os comandos de uma key das janelas (podem usar aliases)."""
        for command in commands:
            try:
                expanded = expand_alias(command, self.aliases())
            except ScriptLoop as e:
                self.report_loop(str(e))
                continue
            for line in expanded:
                if not isinstance(line, ScriptLine):
                    if self._walk(line):
                        continue
                    if not self.secret():
                        self._record(line)
                self.run(line)


def report_trigger_problems(result: TriggerResult, status: Callable[[str], None], save: Callable[[], None],
                            runner: CommandRunner) -> None:
    """Avisa dos triggers desligados por ciclo e dos aliases em ciclo."""
    if result.stopped:
        save()
    for trigger in result.stopped:
        status(_("Trigger {name} desligado: estava disparando sem parar.").format(
            name=trigger.name or trigger.pattern))
    for name in result.loops:
        runner.report_loop(name)


def script_tool(action: str, value, *, walking, words, world: Optional[str],
                set_safe: Callable[[bool], None], show: Callable[[str], None]) -> None:
    """O que os comandos de caminhos e de palavras guardadas dos scripts pedem à aba."""
    if action == "record":
        walking.record()
    elif action == "endrecord":
        name, flags = value
        walking.end_record(name, "compress" in flags, "directions" in flags)
    elif action == "erase":
        walking.erase()
    elif action == "stop":
        walking.stop()
    elif action == "pause":
        walking.pause()
    elif action == "unpause":
        walking.unpause()
    elif action == "ok":
        walking.ok()
    elif action == "slowwalk":
        set_safe(value)
    elif action == "tab":
        if not value:
            show(_("Palavras guardadas: {words}").format(
                words=", ".join(words.words(world)) or _("nenhuma")))
        for word in reversed(value):  # a primeira da lista é oferecida primeiro
            words.add(world, word)
    elif action == "untab":
        for word in value:
            words.remove(world, word)


def rename_world_data(old: str, new: str, worlds, scripts, vip, *stores) -> Optional[OSError]:
    """Leva para o nome novo de um mundo os logs, os sons, os scripts, os arquivos do VipMud e o que
    houver em `stores` (caminhos e palavras guardadas).

    Chame depois de `WorldStore.put`. Devolve o erro ao mover os logs ou os sons, se houver.
    """
    others = [w.name for w in worlds.worlds if w.name != new]
    error = rename_world_logs(old, new, others)
    error = rename_world_sounds(old, new) or error
    scripts.rename_world(old, new)
    vip.rename_world(old, new)
    for store in stores:
        store.rename_world(old, new)
    return error
