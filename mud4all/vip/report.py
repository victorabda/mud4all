"""Relatório de um arquivo `.set`: o que funciona, o que é ignorado e por quê, linha a linha.

Feito sem executar nada: só olha os comandos, inclusive os de dentro dos blocos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..i18n import _
from ..scripts import combo_problem
from .commands import COMMANDS, IGNORED, UnknownCommand, resolve
from .expr import number
from .keys import to_combo
from .parser import Arg, Assign, Command, ParseError, Repeat, Send, Statement, parse_script

ERROR = "error"
IGNORED_ITEM = "ignored"
KEY = "key"
SECURITY = "security"
NOTE = "note"

KINDS = (ERROR, SECURITY, KEY, IGNORED_ITEM, NOTE)


@dataclass
class ReportItem:
    """Uma observação do relatório sobre uma linha do arquivo."""

    line: int
    kind: str
    text: str


@dataclass
class Report:
    """O resultado da análise de um arquivo `.set`."""

    name: str
    items: List[ReportItem] = field(default_factory=list)
    counts: Dict[str, int] = field(default_factory=lambda: {"aliases": 0, "triggers": 0, "keys": 0, "variables": 0})

    def add(self, line: int, kind: str, text: str) -> None:
        """Acrescenta uma observação."""
        self.items.append(ReportItem(line, kind, text))

    def of(self, kind: str) -> List[ReportItem]:
        """As observações de um tipo."""
        return [i for i in self.items if i.kind == kind]

    @property
    def errors(self) -> List[ReportItem]:
        """Só os erros."""
        return self.of(ERROR)

    def summary(self) -> str:
        """O resumo em uma frase, para mostrar e falar."""
        c = self.counts
        return _("{name}. Aliases: {aliases}, triggers: {triggers}, keys: {keys}, variáveis: {variables}. "
                 "Erros: {errors}, ignorados: {ignored}.").format(
            name=self.name, aliases=c["aliases"], triggers=c["triggers"], keys=c["keys"],
            variables=c["variables"], errors=len(self.errors),
            ignored=len(self.items) - len(self.errors) - len(self.of(NOTE)))

    def lines(self) -> List[str]:
        """Uma linha de texto por item, em ordem de gravidade e depois de linha."""
        labels = {ERROR: _("Erro"), SECURITY: _("Bloqueado"), KEY: _("Tecla"), IGNORED_ITEM: _("Ignorado"),
                  NOTE: _("Aviso")}
        ordered = sorted(self.items, key=lambda i: (KINDS.index(i.kind), i.line))
        return [_("{kind}, linha {line}: {text}").format(kind=labels[i.kind], line=i.line, text=i.text)
                for i in ordered]


def ignored_reason(command: str) -> str:
    """Explica ao jogador por que o MUD4all ignora um comando."""
    if command in ("syskey",):
        return _("#syskey usa funções de edição do VipMud; o MUD4all tem os próprios atalhos.")
    if command in ("automenu", "window", "edit"):
        return _("#{name} abre menus e janelas do VipMud; use os menus do MUD4all.").format(name=command)
    if command == "break":
        return _("#break: o MUD4all não tem depurador de scripts.")
    return _("#{name}: mundos, personagens e arquivos são cuidados pelo MUD4all.").format(name=command)


def block_positions(name: str, args) -> List[int]:
    """Quais argumentos do comando são blocos de script."""
    if name == "alarm":
        # #alarm [variável] segundos [comandos]: o bloco é o último, se não for o número de segundos.
        if len(args) >= 2 and number(args[-1].text) is None:
            return [len(args) - 1]
        return []
    return [i for i in COMMANDS[name][1] if i < len(args)]


def equivalent(combo: str) -> Optional[str]:
    """Onde fica, no MUD4all, o que uma tecla padrão do VipMud fazia."""
    if combo in tuple(f"Ctrl-{i}" for i in range(1, 10)):
        return _("Alt+1 a Alt+9")
    return {
        "Ctrl-F": _("Logs > Buscar na tela"), "F3": _("Logs > Buscar anterior"),
        "Shift-F3": _("Logs > Buscar seguinte"), "NumMultiply": _("Fala > Fala do MUD"),
        "Ctrl-Q": _("Conexão > Sair"),
    }.get(combo)


class Analyzer:
    """Percorre os comandos de um arquivo, sem executar, anotando no relatório."""

    def __init__(self, report: Report, numpad_speech_key: bool = True) -> None:
        self.report = report
        self.numpad_speech_key = numpad_speech_key

    def file(self, statements: List[Statement]) -> None:
        """Analisa os comandos do nível de fora do arquivo."""
        for st in statements:
            if isinstance(st, Send) and not st.raw:
                self.report.add(st.line, IGNORED_ITEM, _("Comando do MUD fora de alias, trigger ou key: não é "
                                                         "enviado ao carregar o arquivo: {text}").format(text=st.text))
            self.statement(st, in_trigger=False)

    def block(self, arg: Arg, line: int, in_trigger: bool) -> None:
        """Analisa o conteúdo de um bloco entre chaves."""
        statements, errors = parse_script(arg.text, False, line)
        for e in errors:
            self.report.add(e.line, ERROR, e.message)
        for st in statements:
            self.statement(st, in_trigger)

    def statement(self, st: Statement, in_trigger: bool) -> None:
        """Analisa um comando e os blocos dentro dele."""
        if isinstance(st, Repeat):
            if st.args:
                self.block(st.args[0], st.line, in_trigger)
            return
        if isinstance(st, Assign):
            self.report.counts["variables"] += 1
            return
        if not isinstance(st, Command):
            return
        try:
            name, _global = resolve(st.name)
        except UnknownCommand as e:
            text = _("#{name} pode ser mais de um comando.") if e.ambiguous else _("Comando desconhecido: #{name}")
            self.report.add(st.line, ERROR, text.format(name=e.name))
            return
        if COMMANDS[name][0] == IGNORED:
            self.report.add(st.line, IGNORED_ITEM, ignored_reason(name))
            return
        self._check(name, st)
        in_trigger = in_trigger or name == "trigger"
        if name == "execute" and in_trigger:
            self.report.add(st.line, SECURITY, _(
                "#exec dentro de um trigger executa o que outra pessoa escreveu no jogo. Fica bloqueado até "
                "você permitir para este arquivo em Scripts > Arquivos do VipMud."))
        for index in block_positions(name, st.args):
            self.block(st.args[index], st.line, in_trigger)

    def _check(self, name: str, st: Command) -> None:
        args = st.args
        counts = self.report.counts
        if name == "alias":
            counts["aliases"] += 1
            if args and args[0].text.strip().lower() == "login":
                self.report.add(st.line, NOTE, _("O alias login não é usado: o MUD4all entra no jogo com o "
                                                 "login automático do mundo."))
        elif name == "trigger":
            counts["triggers"] += 1
        elif name in ("variable", "math"):
            counts["variables"] += 1
        elif name == "key":
            counts["keys"] += 1
            self._key(st)
        elif name == "setspeech" and len(args) > 2:
            self.report.add(st.line, NOTE, _("#setspeech: a voz e a velocidade são escolhidas em Fala > "
                                             "Tipos de voz; os números do VipMud foram ignorados."))
        elif name == "configure" and args and args[0].text.strip().lower() not in ("explicit", "slowwalk"):
            self.report.add(st.line, IGNORED_ITEM, _("#config {option}: opção do VipMud sem efeito no MUD4all.").format(
                option=args[0].text.strip()))

    def _key(self, st: Command) -> None:
        if not st.args:
            return
        original = st.args[0].text.strip()
        combo = to_combo(original)
        if combo is None:
            self.report.add(st.line, KEY, _("A tecla {key} não existe no MUD4all; a key foi ignorada.").format(
                key=original))
            return
        problem = combo_problem(combo, self.numpad_speech_key)
        where = equivalent(combo)
        if problem == "reserved" or (problem is None and where):
            if where:
                text = _("A tecla {key} já é usada pelo MUD4all ({where}); a key do arquivo foi ignorada.")
            else:
                text = _("A tecla {key} já é usada pelo MUD4all; a key do arquivo foi ignorada.")
            self.report.add(st.line, KEY, text.format(key=original, where=where))
        elif problem == "typing":
            self.report.add(st.line, KEY, _("A tecla {key} serve para escrever ou ler o texto; a key foi ignorada.").format(
                key=original))


def analyze(name: str, source: str, numpad_speech_key: bool = True,
            statements: Optional[List[Statement]] = None, errors: Optional[List[ParseError]] = None) -> Report:
    """Gera o relatório de um arquivo; aceita os comandos já lidos para não ler duas vezes."""
    if statements is None or errors is None:
        statements, errors = parse_script(source, True)
    report = Report(name)
    for e in errors:
        report.add(e.line, ERROR, e.message)
    Analyzer(report, numpad_speech_key).file(statements)
    return report
