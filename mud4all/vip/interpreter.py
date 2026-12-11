"""Executa os scripts do VipMud numa aba.

O que é de todas as abas (variáveis e definições globais, classes globais, direções)
fica no `Runtime`. Cada aba tem um `Interpreter`, que fala com o programa por um
`Host`: enviar ao MUD, mostrar, falar, tocar som, agendar, perguntar ao jogador.

Os comandos são geradores: `#wait` e `#prompt` suspendem o script e devolvem o
controle ao programa, que continua depois. Nada trava a janela.

Segurança (o texto do MUD é escrito por outras pessoas):
- um bloco é lido do arquivo antes de os valores entrarem: o que vem de `%1` ou de
  uma variável nunca é lido de novo como script;
- o texto capturado pelos triggers perde controles, `;` e `|`;
- `#exec` com texto montado na hora, dentro de trigger, só se o jogador permitir;
- limites de passos, de profundidade e de alarmes.
"""

from __future__ import annotations

import inspect
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from .. import __version__
from ..ansi import COLOR_NAMES
from ..i18n import _
from ..patterns import to_regex
from ..scripts import LOOP_SECONDS, LOOP_TIMES, UNSAFE
from . import functions
from .commands import UnknownCommand, resolve
from .expr import ScriptError, Value, eval_text, fmt, number, render, truth
from .files import FileTable
from .keys import to_combo
from .parser import Arg, Assign, Command, Repeat, Send, Statement, parse_block, parse_script
from .text import escape_pattern, escape_script, matching_paren, unquote
from .variables import VarTable

MAX_STEPS = 50_000  # comandos por execução
MAX_DEPTH = 100  # alias dentro de alias, blocos dentro de blocos
MAX_REPEAT = 32_767
MAX_ALARMS = 200
MAX_WAITS = 10
MIN_ALARM = 0.1  # segundos
GAGON_REMINDER = 10.0

_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_VARIABLE = re.compile(r"@\{([A-Za-z][A-Za-z0-9_]*)\}|@([A-Za-z][A-Za-z0-9_]*)")


class AbortBlock(Exception):
    """#abort: termina o bloco atual."""


class AbortAll(Exception):
    """#abort 1: termina o script inteiro."""


@dataclass
class Wait:
    """Pedido de um script para parar e continuar depois (#wait)."""

    seconds: float
    kind: str = ""  # "", "text" ou "ok"


@dataclass
class Ask:
    """Uma pergunta de um script ao jogador (#prompt ou #pick)."""

    kind: str  # "prompt" ou "pick"
    title: str
    items: Tuple = ()
    selected: int = 0


# ----- o lado do programa -----
class Host:
    """O que o interpretador precisa do programa. Esta versão não faz nada (útil nos testes)."""

    world = ""  # nome do mundo da aba
    character = ""

    def send(self, command: str) -> None:
        """Envia um comando ao MUD."""
        ...
    def show(self, text: str, newline: bool = True) -> None:
        """Escreve um texto na saída, sem enviar nada."""
        ...
    def say(self, text: str, kind: str, display: bool, voice: bool, force: bool, newline: bool) -> None:
        """Mostra e fala um texto, conforme `display` e `voice`, com o tipo de voz `kind`."""
        ...
    def status(self, message: str) -> None:
        """Mostra um aviso do programa."""
        ...
    def schedule(self, seconds: float, fn: Callable[[], None]):
        """Chama `fn` daqui a `seconds` segundos. Devolve o que cancel() aceita."""
        return None
    def cancel(self, handle) -> None:
        """Cancela um agendamento de schedule()."""
        ...
    def connected(self, reference: Optional[str] = None) -> bool:
        """True se a aba (ou a indicada por `reference`) está conectada."""
        return False
    def recent_line(self, number: int) -> str:
        """Uma das últimas linhas recebidas; 1 é a mais recente."""
        return ""
    def find(self, text: str, flags: str) -> str:
        """Procura texto na saída da aba."""
        return ""
    def ask(self, request: Ask, answer: Callable[[Optional[str]], None]) -> None:
        """Faz a pergunta sem parar o programa e entrega a resposta a `answer` (None = cancelada)."""
        answer(None)
    def pick_now(self, title: str, items: Tuple, selected: int) -> Optional[str]:
        """Faz o jogador escolher um item e só volta com a resposta; None se não der."""
        return None
    def play(self, name: str, volume: int, loop: bool) -> int:
        """Toca um som e devolve o número dele, para controlar depois."""
        return 0
    def sound(self, handle: int, action: str, value: float = 0) -> Any:
        """Age sobre um som que está tocando (parar, volume etc.)."""
        return 0
    def bell(self) -> None:
        """Toca o aviso sonoro do sistema."""
        ...
    def set_speech(self, kind: str, mode: str) -> None:
        """Muda o modo de um tipo de voz."""
        ...
    def clipboard(self, text: Optional[str] = None) -> str:
        """Com texto, copia para a área de transferência; sem texto, devolve o que está nela."""
        return ""
    def gmcp(self, package: str) -> Any:
        """O último valor recebido de um pacote GMCP, ou None."""
        return None
    def execute_on(self, target: str, script: str) -> bool:
        """Roda um script em outra aba. False se ela não for encontrada."""
        return False
    def window_alias(self, line: str) -> bool:
        """Roda um alias criado nas janelas do MUD4all. False se não houver."""
        return False
    def load_file(self, name: str) -> bool:
        """Carrega um arquivo importado (#load). False se não existir."""
        return False
    def unload_file(self, name: str) -> bool:
        """Descarrega um arquivo importado (#unload). False se não existir."""
        return False
    def reload_files(self) -> None:
        """Carrega de novo todos os arquivos da aba."""
        ...
    def folders(self) -> Dict[str, str]:
        """As pastas do programa que os scripts podem consultar, por nome."""
        return {}
    def files_dir(self) -> Optional[Path]:
        """A pasta onde os scripts podem ler e escrever arquivos, ou None."""
        return None
    def tool(self, action: str, value: Any = None) -> None:
        """Ações de caminhos (speedwalk) e de palavras guardadas pedidas por um script."""
        ...  # caminhos e palavras guardadas


# ----- definições -----
@dataclass
class Definition:
    """Um alias, trigger ou key definido por um script."""

    kind: str  # "alias", "trigger" ou "key"
    key: str  # nome (minúsculas), nome ou padrão do trigger, ou a combinação da tecla
    body: str
    classes: Tuple[str, ...] = ()
    source: Optional[str] = None  # arquivo de onde veio; None = digitado ou criado na hora
    line: int = 0
    label: str = ""  # como o jogador escreveu
    pattern: str = ""
    regex: Any = None
    params: Tuple[int, ...] = ()  # grupos que viram %1, %2...
    captures: Tuple[Tuple[str, str], ...] = ()  # (grupo, variável) do &nome
    color: Optional[Tuple[bool, str, Optional[str]]] = None  # (brilhante, frente, fundo)
    substitutes: bool = False
    enabled: bool = True


class Definitions:
    """Os aliases, triggers e keys, cada um identificado pela sua chave."""

    def __init__(self) -> None:
        self.aliases: Dict[str, Definition] = {}
        self.triggers: Dict[str, Definition] = {}
        self.keys: Dict[str, Definition] = {}

    def table(self, kind: str) -> Dict[str, Definition]:
        """O dicionário de um tipo: "alias", "trigger" ou "key"."""
        return {"alias": self.aliases, "trigger": self.triggers, "key": self.keys}[kind]

    def add(self, d: Definition) -> None:
        """Acrescenta ou redefine; a redefinida vai para o fim da ordem."""
        table = self.table(d.kind)
        table.pop(d.key, None)  # redefinir põe no fim, como uma definição nova
        table[d.key] = d

    def remove_where(self, test: Callable[[Definition], bool]) -> int:
        """Apaga as definições para as quais `test` é verdadeiro. Devolve quantas."""
        count = 0
        for table in (self.aliases, self.triggers, self.keys):
            for key in [k for k, d in table.items() if test(d)]:
                del table[key]
                count += 1
        return count

    def clear(self) -> None:
        """Apaga tudo."""
        self.aliases.clear()
        self.triggers.clear()
        self.keys.clear()

    def all(self) -> List[Definition]:
        """Todas as definições: aliases, triggers e keys."""
        return list(self.aliases.values()) + list(self.triggers.values()) + list(self.keys.values())


class Runtime:
    """O que é compartilhado entre as abas."""

    def __init__(self, globals_table: Optional[VarTable] = None) -> None:
        self.globals = globals_table if globals_table is not None else VarTable()
        self.defs = Definitions()
        self.classes: Set[str] = set()
        self.directions: Dict[str, str] = {}
        self.explicit = False
        self.exec_allowed: Set[str] = set()  # arquivos em que #exec pode rodar texto vindo de trigger
        self.interpreters: List["Interpreter"] = []


# ----- execução -----
class Budget:
    """Quanto uma execução já gastou; é o que interrompe um script em laço sem fim."""

    def __init__(self) -> None:
        self.steps = 0
        self.sent = 0

    def step(self) -> None:
        """Conta um comando executado. ScriptError ao passar do limite."""
        self.steps += 1
        if self.steps > MAX_STEPS:
            raise ScriptError(_("O script passou de {count} comandos e foi interrompido.").format(count=MAX_STEPS))


@dataclass
class LineState:
    """A linha que um trigger está tratando e o que os comandos pediram para fazer com ela."""

    text: str
    gag_display: bool = False
    gag_voice: bool = False
    substitute: Optional[str] = None


@dataclass
class LineResult:
    """O destino de uma linha recebida depois de todos os triggers."""

    text: str  # o que mostrar (pode ter sido trocado por #sub)
    display: bool = True
    voice: bool = True
    voice_text: str = ""  # o que falar (sem os caracteres de #quiet)


class Context:
    """O ambiente de um script em execução: parâmetros, linha do trigger, arquivo de origem."""

    def __init__(self, interp: "Interpreter", params: Optional[List[str]] = None, source: Optional[str] = None,
                 from_trigger: bool = False, line: Optional[LineState] = None, loading: bool = False,
                 budget: Optional[Budget] = None, depth: int = 0, index: Optional[str] = None) -> None:
        self.interp = interp
        self.params = params or []
        self.source = source
        self.from_trigger = from_trigger
        self.line = line
        self.loading = loading
        self.budget = budget or Budget()
        self.depth = depth
        self.index = index  # %i e %repeatnum

    def child(self, params: Optional[List[str]] = None, index: Optional[str] = None, source: Optional[str] = None,
              same_depth: bool = False) -> "Context":
        """O ambiente de um script chamado por este. ScriptError se houver níveis demais."""
        depth = self.depth if same_depth else self.depth + 1
        if depth > MAX_DEPTH:
            raise ScriptError(_("Scripts dentro de scripts passaram de {count} níveis.").format(count=MAX_DEPTH))
        return Context(self.interp, self.params if params is None else params,
                       self.source if source is None else source, self.from_trigger, self.line, self.loading,
                       self.budget, depth, self.index if index is None else index)

    # Usado pelas expressões e pelo texto (ver expr.py e functions.py).
    @property
    def explicit(self) -> bool:
        """A opção Explicit do #configure."""
        return self.interp.runtime.explicit

    def var(self, name: str) -> Optional[str]:
        """O valor da variável, ou None."""
        return self.interp.get_var(name)

    def param(self, n: int) -> str:
        """O parâmetro `%n`, ou texto vazio."""
        return self.params[n] if n < len(self.params) else ""

    def sysvar(self, name: str) -> Optional[str]:
        """O valor de uma variável do sistema, ou None se não existir."""
        return self.interp.sysvar(name, self)

    def call(self, name: str, args) -> Value:
        """Executa uma função `%nome(...)`."""
        return functions.call(name, args, self)

    def special(self, name: str, values: List[Value]) -> Value:
        """Executa uma função que precisa do estado do interpretador."""
        return self.interp.special(name, [fmt(v) for v in values])


class Interpreter:
    """Executa os scripts de uma aba, com as variáveis, definições, alarmes e arquivos dela."""

    def __init__(self, runtime: Runtime, host: Host, locals_table: Optional[VarTable] = None) -> None:
        self.runtime = runtime
        self.host = host
        self.locals = locals_table if locals_table is not None else VarTable()
        self.defs = Definitions()
        self.classes: Set[str] = set()
        self.current_class: Optional[str] = None
        self.ignore = {"trigger": False, "alias": False, "key": False}
        self.alarms: Dict[int, dict] = {}
        self._next_alarm = 1
        self.waits: List[dict] = []
        self.pending_gag: List[Any] = [0, False, False]  # linhas que faltam, tela, voz
        self.gagon: Optional[Tuple[bool, bool]] = None  # (tela, voz) até #ungagon
        self._gagon_timer = None
        self.quiet: Set[str] = set()
        self.passthru: Set[str] = set()
        self.found_line = ""
        self.play_handle = 0
        self.mp3_loop = 0
        self.volume = 100
        self.files = FileTable(host.files_dir)
        self._fires: Dict[int, List[float]] = {}
        self._clock = 0.0
        self.typed_notice = False
        self._sink: Optional[List[str]] = None  # ao carregar um arquivo, os erros vão para o relatório
        runtime.interpreters.append(self)

    def close(self) -> None:
        """Para tudo o que está pendente e sai do Runtime. Chamado ao fechar a aba."""
        self.stop_all(quiet=True)
        self.files.close_all()
        if self in self.runtime.interpreters:
            self.runtime.interpreters.remove(self)

    # ----- variáveis -----
    def get_var(self, name: str) -> Optional[str]:
        """O valor da variável: a da aba esconde a global de mesmo nome."""
        value = self.locals.get(name)
        return value if value is not None else self.runtime.globals.get(name)

    def _var_name(self, raw: str, ctx: Context) -> str:
        name = render(raw, ctx).strip().lstrip("@")
        if name.startswith("{") and name.endswith("}"):
            name = name[1:-1]
        if not _NAME.match(name):
            raise ScriptError(_("Nome de variável inválido: {name}").format(name=name or raw))
        return name

    def assign(self, name: str, value: str, ctx: Context, scope: str = "set", default: Optional[str] = None) -> None:
        """`scope`: "local" (#var), "global" (#gvar) ou "set" (a que existir; senão local)."""
        if scope == "global":
            table = self.runtime.globals
        elif scope == "local":
            table = self.locals
        else:
            table = self.locals if name in self.locals or name not in self.runtime.globals else self.runtime.globals
        if ctx.loading and name in table:
            # Ao carregar um arquivo, o valor guardado da sessão anterior vale mais que o do arquivo.
            table.set(name, table.get(name) or "", default if default is not None else value)
            return
        table.set(name, value, default)

    def sysvar(self, name: str, ctx: Context) -> Optional[str]:
        """O valor de uma variável do sistema (`%time`, `%world` etc.), ou None."""
        def folder(which: str) -> Callable[[], str]:
            return lambda: self.host.folders().get(which, "")

        values = {
            "foundline": lambda: self.found_line,
            "repeatnum": lambda: ctx.index or "0", "i": lambda: ctx.index or "0",
            "crlf": lambda: "\r\n", "cr": lambda: "\r", "lf": lambda: "\n", "socket": lambda: "0",
            "char": lambda: self.host.character, "reference": lambda: self.host.world,
            "hosttitle": lambda: self.host.world, "playhandle": lambda: str(self.play_handle),
            "mp3loop": lambda: str(self.mp3_loop), "password": lambda: "",
            "connected": lambda: "1" if self.host.connected() else "0",
            "version": lambda: version_number(), "clipboard": lambda: self.host.clipboard(),
            "volume": lambda: str(self.volume), "lastline": lambda: self.host.recent_line(1),
            "homefolder": folder("home"), "mudfolder": folder("mud"), "soundsfolder": folder("sounds"),
            "logsfolder": folder("logs"),
            "installfolder": lambda: "",
        }
        getter = values.get(name)
        return getter() if getter else None

    def special(self, name: str, values: List[str]) -> Value:
        """As funções que consultam o estado do interpretador, como %defined e %var."""
        first = values[0] if values else ""
        if name == "defined":
            key = first.lstrip("@")
            return int(key in self.locals or key in self.runtime.globals)
        if name == "var":
            return self.get_var(first.lstrip("@")) or ""
        if name == "pop":
            key = first.lstrip("@")
            items = functions.items(self.get_var(key) or "")
            if not items:
                return ""
            table = self.locals if key in self.locals else self.runtime.globals
            table.set(key, functions.LIST.join(items[1:]))
            return items[0]
        if name == "lastline":
            n = number(first)
            return self.host.recent_line(int(n) if n else 1)
        if name == "connected":
            return int(self.host.connected(first or None))
        if name == "charinfo":
            what = first.lower()
            return {"name": self.host.character, "mudname": self.host.world, "reference": self.host.world,
                    "connected": "1" if self.host.connected() else "0"}.get(what, "")
        if name == "endoffile":
            n = number(first)
            return int(self.files.end_of_file(int(n) if n else 0))
        if name == "switchdirection":
            return self.runtime.directions.get(first.lower(), first)
        if name == "pick":
            title, entries, selected = parse_pick(first)
            if not entries:
                return ""
            return self.host.pick_now(title, tuple(entries), selected) or ""
        if name == "gmcp":
            return gmcp_value(self.host.gmcp(first), values[1] if len(values) > 1 else "")
        raise ScriptError(name)

    # ----- classes -----
    def enabled_classes(self) -> Set[str]:
        """As classes ligadas, incluindo os nomes do mundo e do personagem."""
        own = {self.host.world.lower(), self.host.character.lower()} - {""}
        return self.classes | self.runtime.classes | own

    def active(self, d: Definition) -> bool:
        """True se a definição está ligada e todas as classes dela também."""
        if not d.enabled:
            return False
        if not d.classes:
            return True
        enabled = self.enabled_classes()
        return all(c in enabled for c in d.classes)

    def _classes(self, arg: Optional[Arg], ctx: Context) -> Tuple[str, ...]:
        if arg is None:
            return (self.current_class,) if self.current_class else ()
        text = render(arg.text, ctx).strip()
        if not text:
            return ()  # {} no lugar da classe: sem classe
        return tuple(c.strip().lower() for c in text.split("|") if c.strip() and c.strip() != "0")

    def lookup(self, kind: str, key: str) -> Optional[Definition]:
        """A definição ativa: a da aba vale mais que a global de mesmo nome."""
        for defs in (self.defs, self.runtime.defs):
            d = defs.table(kind).get(key)
            if d is not None and self.active(d):
                return d
        return None

    def triggers(self) -> List[Definition]:
        """Os triggers ativos, os da aba escondendo os globais; os que têm #sub vêm primeiro."""
        own = self.defs.triggers
        found = list(own.values()) + [d for k, d in self.runtime.defs.triggers.items() if k not in own]
        found = [d for d in found if self.active(d)]
        return [d for d in found if d.substitutes] + [d for d in found if not d.substitutes]

    # ----- execução -----
    def run(self, source: str, ctx: Optional[Context] = None) -> None:
        """Executa um bloco de script (texto)."""
        ctx = ctx or Context(self)
        self._drive(self._block(source, ctx))

    def _drive(self, gen, value: Any = None) -> None:
        while True:
            try:
                request = gen.send(value)
            except StopIteration:
                return
            except (AbortAll, AbortBlock):
                return
            except ScriptError as e:
                if self._sink is not None:
                    self._sink.append(str(e))
                else:
                    self.host.status(_("Erro no script: {error}").format(error=e))
                return
            value = None
            if isinstance(request, Wait):
                if self._suspend(gen, request):
                    return
            elif isinstance(request, Ask):
                state = {"sync": True, "answered": False, "value": None}

                def answer(result, state=state, gen=gen):
                    if state["sync"]:
                        state["answered"], state["value"] = True, result
                    else:
                        self._drive(gen, result)

                self.host.ask(request, answer)
                state["sync"] = False
                if not state["answered"]:
                    return
                value = state["value"]

    def _suspend(self, gen, request: Wait) -> bool:
        if len(self.waits) >= MAX_WAITS:
            return False
        entry: Dict[str, Any] = {"gen": gen, "kind": request.kind, "handle": None}

        def resume() -> None:
            if entry not in self.waits:
                return
            self.waits.remove(entry)
            self.host.cancel(entry["handle"])
            self._drive(gen)

        entry["resume"] = resume
        self.waits.append(entry)
        entry["handle"] = self.host.schedule(max(request.seconds, 0.0), resume)
        return True

    def _wake(self, kind: str) -> None:
        for entry in [w for w in self.waits if w["kind"] == kind]:
            entry["resume"]()

    def _block(self, source: str, ctx: Context):
        try:
            yield from self._statements(parse_block(source), ctx)
        except AbortBlock:
            return

    def _statements(self, statements, ctx: Context, top: bool = False):
        for st in statements:
            if top and ctx.loading and isinstance(st, Send):
                continue  # comando do MUD solto no arquivo: não é enviado ao carregar
            yield from self._statement(st, ctx)

    def _statement(self, st: Statement, ctx: Context):
        ctx.budget.step()
        if isinstance(st, Send):
            yield from self._send_statement(st, ctx)
        elif isinstance(st, Assign):
            name = self._var_name(st.target, ctx)
            self.assign(name, unquote(render(st.value, ctx).strip()), ctx)
        elif isinstance(st, Repeat):
            count = min(st.count, MAX_REPEAT)
            body = st.args[0].text
            for i in range(1, count + 1):
                yield from self._block(body, ctx.child(index=str(i), same_depth=True))
        elif isinstance(st, Command):
            try:
                name, is_global = resolve(st.name)
            except UnknownCommand as e:
                raise ScriptError(_("Comando desconhecido: #{name}").format(name=e.name)) from e
            handler = getattr(self, "_c_" + name, None)
            if handler is None:
                return  # comando do VipMud sem efeito no MUD4all
            result = handler(st.args, ctx, is_global)
            if inspect.isgenerator(result):
                yield from result

    def _send_statement(self, st: Send, ctx: Context):
        if st.raw:
            self.send(st.text, ctx)
            return
        text = render(st.text, ctx).strip()
        if not text:
            return
        # Comando que começa com um parâmetro não chama alias: quem escolheria seria outro jogador.
        starts_with_value = bool(re.match(r"^[%#]\d", st.text.lstrip()))
        if not starts_with_value and not self.ignore["alias"]:
            d = self.lookup("alias", text.split()[0].lower())
            if d is not None:
                yield from self._call_alias(d, text, ctx)
                return
            if self.host.window_alias(text):
                ctx.budget.sent += 1
                return
        self.send(text, ctx)

    def _call_alias(self, d: Definition, text: str, ctx: Context):
        words = text.split()
        rest = text.split(None, 1)[1] if len(words) > 1 else ""
        child = ctx.child(params=[rest] + words[1:], source=d.source)
        yield from self._block(d.body, child)

    def send(self, text: str, ctx: Context) -> None:
        """Envia ao MUD, tirando quebras de linha e caracteres de controle."""
        text = _CONTROL.sub("", text.replace("\r\n", " ").replace("\n", " ").replace("\r", " "))
        ctx.budget.sent += 1
        self.host.send(text)

    # ----- entradas vindas do programa -----
    def load(self, source_text: str, source: str) -> List[Tuple[int, str]]:
        """Carrega um arquivo: registra aliases, triggers e keys e roda o resto.

        Devolve os erros (linha, mensagem). Um erro num comando não impede os seguintes.
        """
        statements, errors = parse_script(source_text, True)
        found = [(e.line, e.message) for e in errors]
        self.unload(source)
        saved_class = self.current_class
        self.current_class = None
        ctx = Context(self, source=source, loading=True)
        for st in statements:
            self._sink = []
            self._drive(self._statements([st], ctx, top=True))
            found += [(st.line, message) for message in self._sink]
        self._sink = None
        self.current_class = saved_class
        return found

    def unload(self, source: str) -> None:
        """Apaga tudo o que um arquivo definiu."""
        self.defs.remove_where(lambda d: d.source == source)
        self.runtime.defs.remove_where(lambda d: d.source == source)

    def run_typed(self, line: str) -> None:
        """Uma linha digitada que começa com #. As definições feitas assim valem até fechar o programa."""
        before = len(self.defs.all()) + len(self.runtime.defs.all())
        self.run(line, Context(self))
        if not self.typed_notice and len(self.defs.all()) + len(self.runtime.defs.all()) > before:
            self.typed_notice = True
            self.host.status(_("O que é criado na linha de comando vale até fechar o programa. Para guardar, "
                               "use as janelas do menu Scripts ou um arquivo .set."))

    def run_script(self, text: str, params: List[str], from_trigger: bool = False) -> None:
        """Uma linha de script vinda das janelas de alias, trigger ou key."""
        self.run(text, Context(self, params=list(params), from_trigger=from_trigger))

    def expand_variables(self, text: str) -> str:
        """`@nome` e `@{nome}` das variáveis que existem; o resto fica como está (e-mails, por exemplo)."""
        if "@" not in text:
            return text

        def value(found) -> str:
            found_value = self.get_var(found.group(1) or found.group(2))
            return found.group(0) if found_value is None else found_value

        return _VARIABLE.sub(value, text)

    def call_alias(self, line: str) -> bool:
        """Executa o alias do arquivo, se a primeira palavra for um. Devolve se havia."""
        words = line.split()
        if not words or self.ignore["alias"]:
            return False
        d = self.lookup("alias", words[0].lower())
        if d is None:
            return False
        self._drive(self._call_alias(d, line, Context(self, source=d.source)))
        return True

    def hook(self, name: str) -> None:
        """Aliases especiais: OnConnect, OnDisconnect, SessionOn e SessionOff."""
        d = self.lookup("alias", name.lower())
        if d is not None:
            self._drive(self._block(d.body, Context(self, params=[""], source=d.source)))

    def key(self, combo: str) -> bool:
        """Roda a key da combinação de teclas. False se não houver ou se as keys estiverem desligadas."""
        if self.ignore["key"]:
            return False
        d = self.lookup("key", combo)
        if d is None:
            return False
        self.run(d.body, Context(self, source=d.source))
        return True

    def on_line(self, text: str, styles=(), now: float = 0.0) -> LineResult:
        """Uma linha recebida: roda os triggers e diz se ela aparece e é falada."""
        self._clock = now
        self._wake("text")
        line = LineState(text)
        remaining, display, voice = self.pending_gag
        if remaining > 0:
            line.gag_display, line.gag_voice = display, voice
            self.pending_gag[0] = remaining - 1
        if not self.ignore["trigger"] and text.strip():
            for d in self.triggers():
                if line.substitute is not None:
                    break  # a linha trocada por #sub não dispara mais nada
                found = self._match(d, text, styles)
                if found is not None:
                    self._fire(d, found, line)
        result = LineResult(line.substitute if line.substitute is not None else text)
        result.display = not line.gag_display
        result.voice = not line.gag_voice
        if self.gagon is not None:
            result.display = result.display and not self.gagon[0]
            result.voice = result.voice and not self.gagon[1]
        result.voice_text = "".join(c for c in result.text if c not in self.quiet) if self.quiet else result.text
        return result

    def _match(self, d: Definition, text: str, styles) -> Optional[Tuple[List[str], List[Tuple[str, str]]]]:
        line = text.strip()
        if d.color is not None:
            return ([line], []) if _color_matches(d.color, styles) else None
        found = d.regex.fullmatch(line) if d.regex is not None else None
        if found is None:
            return None
        params = [line] + [found.group(i) or "" for i in d.params]
        captures = [(var, found.group(group) or "") for group, var in d.captures]
        return params, captures

    def _fire(self, d: Definition, found, line: LineState) -> None:
        params, captures = found
        ctx = Context(self, params=[UNSAFE.sub("", p) for p in params], source=d.source, from_trigger=True,
                      line=line)
        try:
            for var, value in captures:
                self.assign(var, UNSAFE.sub("", value), ctx)
        except ScriptError as e:
            self.host.status(_("Erro no script: {error}").format(error=e))
            return
        self._drive(self._block(d.body, ctx))
        if ctx.budget.sent:
            times = self._fires.setdefault(id(d), [])
            times.append(self._clock)
            times[:] = [t for t in times if self._clock - t <= LOOP_SECONDS]
            if len(times) > LOOP_TIMES:
                d.enabled = False
                times.clear()
                self.host.status(_("Trigger {name} desligado: estava disparando sem parar.").format(
                    name=d.label or d.pattern))

    def stop_all(self, quiet: bool = False) -> None:
        """Para alarmes, esperas e o #gagon."""
        for alarm in list(self.alarms.values()):
            self.host.cancel(alarm["handle"])
        self.alarms.clear()
        for entry in list(self.waits):
            self.host.cancel(entry["handle"])
            entry["gen"].close()
        self.waits.clear()
        self.gagon = None
        self.host.cancel(self._gagon_timer)
        self._gagon_timer = None
        self.pending_gag = [0, False, False]
        if not quiet:
            self.host.status(_("Scripts parados."))

    # ----- definições -----
    def _definitions(self, is_global: bool) -> Definitions:
        return self.runtime.defs if is_global else self.defs

    def _expand_definition(self, text: str, ctx: Context, pattern: bool = False) -> str:
        """%expand(...) troca os valores na hora de definir; o resto fica para a hora de usar.

        Só o %expand de fora das chaves: o de uma definição dentro de outra (um #trigger dentro
        de um alias) espera a sua vez, quando aquele comando rodar.
        """
        if "%expand(" not in text.lower():
            return text
        out: List[str] = []
        depth = 0
        i = 0
        low = text.lower()
        while i < len(text):
            c = text[i]
            if c == "~" and i + 1 < len(text):
                out.append(text[i:i + 2])
                i += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif depth == 0 and low.startswith("%expand(", i):
                close = matching_paren(text, i + 7)
                if close != -1:
                    out.append(render(text[i + 8:close], _ExpandOnly(ctx, pattern)))
                    i = close + 1
                    continue
            out.append(c)
            i += 1
        return "".join(out)

    def _c_alias(self, args, ctx, is_global):
        if not args:
            return
        name = render(args[0].text, ctx).strip()
        if not name or len(args) < 2:
            return
        body = self._expand_definition(args[1].text, ctx)
        d = Definition("alias", name.lower(), body, self._classes(args[2] if len(args) > 2 else None, ctx),
                       ctx.source, 0, name)
        self._definitions(is_global).add(d)

    def _c_key(self, args, ctx, is_global):
        if len(args) < 2:
            return
        written = render(args[0].text, ctx).strip()
        combo = to_combo(written)
        if combo is None:
            return  # o relatório já avisou
        body = self._expand_definition(args[1].text, ctx)
        d = Definition("key", combo, body, self._classes(args[2] if len(args) > 2 else None, ctx), ctx.source, 0,
                       written)
        self._definitions(is_global).add(d)

    def _c_trigger(self, args, ctx, is_global):
        if len(args) < 2:
            return
        pattern = self._expand_definition(args[0].text, ctx, pattern=True)
        flags = {render(a.text, ctx).strip().lower() for a in args[3:]}
        body = self._expand_definition(args[1].text, ctx)
        classes = self._classes(args[2] if len(args) > 2 else None, ctx)
        name = ""
        if pattern.startswith("<") and ">" in pattern:
            name, pattern = pattern[1:pattern.index(">")], pattern[pattern.index(">") + 1:]
        d = Definition("trigger", (name or pattern), body, classes, ctx.source, 0, name or pattern, pattern)
        d.substitutes = bool(re.search(r"#sub", body, re.IGNORECASE))
        if "color" in flags:
            d.color = parse_color(pattern)
            if d.color is None:
                raise ScriptError(_("Cor desconhecida no trigger: {pattern}").format(pattern=pattern))
        else:
            d.regex, d.params, d.captures = compile_trigger(pattern, "anycase" in flags)
        self._definitions(is_global).add(d)

    def _remove(self, kind: str, args, ctx, is_global) -> None:
        if not args:
            return
        key = render(args[0].text, ctx).strip()
        if kind == "alias":
            key = key.lower()
        elif kind == "key":
            key = to_combo(key) or key
        classes = self._classes(args[1], ctx) if len(args) > 1 else None
        table = self._definitions(is_global).table(kind)
        d = table.get(key)
        if kind == "trigger" and d is None:
            d = next((t for t in table.values() if t.label.lower() == key.lower()), None)
            key = d.key if d is not None else key
        if d is not None and (classes is None or set(classes) <= set(d.classes)):
            del table[key]

    def _c_unalias(self, args, ctx, is_global):
        self._remove("alias", args, ctx, is_global)

    def _c_untrigger(self, args, ctx, is_global):
        self._remove("trigger", args, ctx, is_global)

    def _c_unkey(self, args, ctx, is_global):
        self._remove("key", args, ctx, is_global)

    def _c_class(self, args, ctx, is_global):
        if not args:
            enabled = sorted(self.enabled_classes())
            self.host.show(_("Classes ligadas: {classes}").format(classes=", ".join(enabled) or _("nenhuma")))
            return
        name = render(args[0].text, ctx).strip().lower()
        action = render(args[1].text, ctx).strip().lower() if len(args) > 1 else ""
        classes = self.runtime.classes if is_global else self.classes
        if action in ("enable", "on"):
            classes.add(name)
        elif action in ("disable", "off"):
            classes.discard(name)
        else:
            self.current_class = None if name in ("0", "") else name

    def _c_unclass(self, args, ctx, is_global):
        if not args:
            return
        name = render(args[0].text, ctx).strip().lower()
        for defs in (self.defs, self.runtime.defs):
            for d in defs.all():
                if name in d.classes:
                    d.classes = tuple(c for c in d.classes if c != name)

    def _c_delclass(self, args, ctx, is_global):
        if args:
            name = render(args[0].text, ctx).strip().lower()
            for defs in (self.defs, self.runtime.defs):
                defs.remove_where(lambda d: name in d.classes)

    def _c_killall(self, args, ctx, is_global):
        self.defs.clear()
        self.locals.clear()
        self.classes.clear()
        self.stop_all(quiet=True)

    def _c_ignore(self, args, ctx, is_global):
        if not args:
            return
        what = render(args[0].text, ctx).strip().lower().rstrip("s")
        on = render(args[1].text, ctx).strip().lower() if len(args) > 1 else "on"
        if what in self.ignore:
            self.ignore[what] = on in ("on", "true", "yes", "1")

    # ----- variáveis -----
    def _c_variable(self, args, ctx, is_global):
        if not args:
            return
        name = self._var_name(args[0].text, ctx)
        value = unquote(render(args[1].text, ctx).strip()) if len(args) > 1 else ""
        default = unquote(render(args[2].text, ctx).strip()) if len(args) > 2 else None
        self.assign(name, value, ctx, "global" if is_global else "local", default)

    def _c_unvariable(self, args, ctx, is_global):
        if args:
            name = self._var_name(args[0].text, ctx)
            (self.runtime.globals if is_global else self.locals).remove(name)

    def _c_math(self, args, ctx, is_global):
        if len(args) < 2:
            return
        name = self._var_name(args[0].text, ctx)
        self.assign(name, fmt(eval_text(args[1].text, ctx)), ctx, "global" if is_global else "set")

    def _c_additem(self, args, ctx, is_global):
        if len(args) < 2:
            return
        name = self._var_name(args[0].text, ctx)
        item = unquote(render(args[1].text, ctx).strip())
        flags = render(args[2].text, ctx).strip().lower() if len(args) > 2 else ""
        current = functions.items(self.get_var(name) or "")
        if "noduplicates" in flags and item.casefold() in (i.casefold() for i in current):
            return
        self.assign(name, functions.LIST.join(current + [item]), ctx, "global" if is_global else "set")

    def _c_reset(self, args, ctx, is_global):
        self.locals.reset()

    def _c_configure(self, args, ctx, is_global):
        if not args:
            return
        option = render(args[0].text, ctx).strip().lower()
        value = render(args[1].text, ctx).strip().lower() if len(args) > 1 else "on"
        if option == "explicit":
            self.runtime.explicit = value in ("on", "true", "yes", "1")
        elif option == "slowwalk":
            self.host.tool("slowwalk", value in ("on", "true", "yes", "1"))

    def _c_direction(self, args, ctx, is_global):
        if len(args) >= 2:
            a, b = render(args[0].text, ctx).strip(), render(args[1].text, ctx).strip()
            self.runtime.directions[a.lower()] = b
            self.runtime.directions.setdefault(b.lower(), a)

    # ----- controle -----
    def _c_if(self, args, ctx, is_global):
        if len(args) < 2:
            return
        if truth(eval_text(args[0].text, ctx)):
            yield from self._block(args[1].text, ctx.child(same_depth=True))
        elif len(args) > 2:
            yield from self._block(args[2].text, ctx.child(same_depth=True))

    def _c_abort(self, args, ctx, is_global):
        if args and render(args[0].text, ctx).strip():
            raise AbortAll()
        raise AbortBlock()

    def _c_while(self, args, ctx, is_global):
        if len(args) < 2:
            return
        while truth(eval_text(args[0].text, ctx)):
            ctx.budget.step()
            yield from self._block(args[1].text, ctx.child(same_depth=True))

    def _c_until(self, args, ctx, is_global):
        if len(args) < 2:
            return
        while True:
            ctx.budget.step()
            yield from self._block(args[1].text, ctx.child(same_depth=True))
            if truth(eval_text(args[0].text, ctx)):
                return

    def _c_forall(self, args, ctx, is_global):
        if len(args) < 2:
            return
        for item in functions.items(unquote(render(args[0].text, ctx).strip())):
            yield from self._block(args[1].text, ctx.child(index=item, same_depth=True))

    def _c_wait(self, args, ctx, is_global):
        seconds = _seconds(render(args[0].text, ctx)) if args else 0.0
        kind = render(args[1].text, ctx).strip().lower() if len(args) > 1 else ""
        yield Wait(seconds, kind if kind in ("text", "ok") else "")

    def _c_ok(self, args, ctx, is_global):
        self._wake("ok")
        self.host.tool("ok")

    # ----- caminhos e palavras guardadas -----
    def _c_record(self, args, ctx, is_global):
        self.host.tool("record")

    def _c_endrecord(self, args, ctx, is_global):
        values = [render(a.text, ctx).strip() for a in args]
        flags = {f.strip().lower() for v in values[1:] for f in v.split("|")}
        self.host.tool("endrecord", (values[0] if values else "", flags))

    def _c_erase(self, args, ctx, is_global):
        self.host.tool("erase")

    def _c_stop(self, args, ctx, is_global):
        self.host.tool("stop")

    def _c_pause(self, args, ctx, is_global):
        self.host.tool("pause")

    def _c_unpause(self, args, ctx, is_global):
        self.host.tool("unpause")

    def _word_list(self, args, ctx) -> List[str]:
        words = " ".join(render(a.text, ctx) for a in args)
        return [w.strip() for w in words.split("|") if w.strip()]

    def _c_tab(self, args, ctx, is_global):
        self.host.tool("tab", self._word_list(args, ctx))

    def _c_untab(self, args, ctx, is_global):
        self.host.tool("untab", self._word_list(args, ctx))

    def _c_alarm(self, args, ctx, is_global):
        values = [render(a.text, ctx).strip() for a in args]
        var = None
        if values and _number(values[0]) is None:
            var = self._var_name(args[0].text, ctx)
            args, values = args[1:], values[1:]
        if not values or _number(values[0]) is None:
            raise ScriptError(_("#alarm precisa do número de segundos."))
        seconds = _number(values[0])
        body = args[1].text if len(args) > 1 else None
        if body is None:
            # Só a variável e o tempo: muda o tempo de um alarme que já existe.
            alarm = self.alarms.get(int(number(self.get_var(var) or "0") or 0)) if var else None
            if alarm is not None:
                alarm["interval"], alarm["repeat"] = max(abs(seconds), MIN_ALARM), seconds < 0
            return
        if len(self.alarms) >= MAX_ALARMS:
            raise ScriptError(_("Alarmes demais ao mesmo tempo (máximo {count}).").format(count=MAX_ALARMS))
        number_id = self._next_alarm
        self._next_alarm += 1
        alarm = {"interval": max(abs(seconds), MIN_ALARM), "repeat": seconds < 0, "body": body, "handle": None,
                 "ctx": Context(self, params=list(ctx.params), source=ctx.source, from_trigger=ctx.from_trigger)}
        self.alarms[number_id] = alarm
        self._schedule_alarm(number_id)
        if var:
            self.assign(var, str(number_id), ctx)

    def _schedule_alarm(self, number_id: int) -> None:
        alarm = self.alarms[number_id]

        def fire() -> None:
            current = self.alarms.get(number_id)
            if current is not alarm:
                return
            if alarm["repeat"]:
                self._schedule_alarm(number_id)
            else:
                del self.alarms[number_id]
            base = alarm["ctx"]
            self.run(alarm["body"], Context(self, params=base.params, source=base.source,
                                            from_trigger=base.from_trigger))

        alarm["handle"] = self.host.schedule(alarm["interval"], fire)

    def _c_unalarm(self, args, ctx, is_global):
        if not args:
            return
        value = _number(render(args[0].text, ctx).strip())
        if value is None:
            # O nome da variável sem o @, como em "#unalarm check": o número do alarme está nela.
            value = _number(str(self.get_var(self._var_name(args[0].text, ctx)) or "").strip())
        if value is None:
            return
        if value < 0:
            ids = list(self.alarms)
        else:
            ids = [int(value)]
        for number_id in ids:
            alarm = self.alarms.pop(number_id, None)
            if alarm is not None:
                self.host.cancel(alarm["handle"])

    def _c_execute(self, args, ctx, is_global):
        if not args:
            return
        arg = args[0]
        if arg.braced:
            script, built = arg.text, False  # bloco escrito no arquivo: lido como qualquer outro
        else:
            script = render(arg.text, ctx)
            built = script != arg.text  # montado na hora com valores (#exec %2)
        if built and ctx.from_trigger and (ctx.source is None or ctx.source not in self.runtime.exec_allowed):
            self.host.status(_("#exec bloqueado: o texto veio do jogo. Permita em Scripts > Arquivos do VipMud."))
            return
        target = render(args[1].text, ctx).strip() if len(args) > 1 else ""
        if target:
            if not self.host.execute_on(target, script):
                self.host.status(_("Não há aba aberta para {name}.").format(name=target))
            return
        if built:
            yield from self._statements(parse_block(script), ctx.child())
        else:
            yield from self._block(script, ctx.child())

    # ----- fala e tela -----
    def _c_say(self, args, ctx, is_global):
        if not args:
            return
        text = render(args[0].text, ctx)
        options = {o.strip() for o in render(args[1].text, ctx).lower().split("|")} if len(args) > 1 else set()
        kind, display = "incoming", True
        if "voiceonly" in options:
            kind, display = "system", False
        for name, mapped in (("entry", "entry"), ("edit", "entry"), ("output", "output"), ("system", "system"),
                             ("incoming", "incoming")):
            if name in options:
                kind = mapped
        if "nodisplay" in options:
            display = False
        self.host.say(text, kind, display, "novoice" not in options, "current" in options,
                      "noreturn" not in options)

    def _gag_mode(self, args, ctx, start: int) -> Tuple[bool, bool]:
        mode = render(args[start].text, ctx).strip().lower() if len(args) > start else "all"
        if mode == "display":
            return True, False
        if mode == "voice":
            return False, True
        return True, True

    def _c_gagline(self, args, ctx, is_global):
        count, start = 1, 0
        first = _number(render(args[0].text, ctx)) if args else None
        if first is not None:
            count, start = max(int(first), 0), 1
        display, voice = self._gag_mode(args, ctx, start)
        if ctx.line is not None:
            ctx.line.gag_display = ctx.line.gag_display or display
            ctx.line.gag_voice = ctx.line.gag_voice or voice
            count -= 1
        if count > 0:
            self.pending_gag = [count, display, voice]

    def _c_ungagline(self, args, ctx, is_global):
        self.pending_gag = [0, False, False]

    def _c_gagon(self, args, ctx, is_global):
        self.gagon = self._gag_mode(args, ctx, 0)
        if self._gagon_timer is None:
            self._remind_gagon()

    def _remind_gagon(self) -> None:
        def remind() -> None:
            self._gagon_timer = None
            if self.gagon is not None:
                self.host.status(_("A saída continua calada por um script. Scripts > Parar scripts devolve."))
                self._remind_gagon()

        self._gagon_timer = self.host.schedule(GAGON_REMINDER, remind)

    def _c_ungagon(self, args, ctx, is_global):
        self.gagon = None
        self.host.cancel(self._gagon_timer)
        self._gagon_timer = None

    def _c_substitute(self, args, ctx, is_global):
        if args and ctx.line is not None:
            ctx.line.substitute = render(args[0].text, ctx)

    def _c_quiet(self, args, ctx, is_global):
        self.quiet = set(args[0].text) if args else set()

    def _c_passthru(self, args, ctx, is_global):
        self.passthru = set(args[0].text) if args else set()

    def _c_setspeech(self, args, ctx, is_global):
        if len(args) >= 2:
            self.host.set_speech(render(args[0].text, ctx).strip().lower(), render(args[1].text, ctx).strip().lower())

    def _c_bell(self, args, ctx, is_global):
        self.host.bell()

    def _c_clipboard(self, args, ctx, is_global):
        if args:
            self.host.clipboard(render(args[0].text, ctx))

    def _c_find(self, args, ctx, is_global):
        if args:
            flags = render(args[1].text, ctx).lower() if len(args) > 1 else ""
            self.found_line = self.host.find(render(args[0].text, ctx), flags)

    def _c_prompt(self, args, ctx, is_global):
        if not args:
            return
        name = self._var_name(args[0].text, ctx)
        title = render(args[1].text, ctx) if len(args) > 1 else name
        answer = yield Ask("prompt", title)
        if answer is None:
            raise AbortAll()  # o jogador cancelou
        self.assign(name, answer, ctx)

    def _c_pick(self, args, ctx, is_global):
        if not args:
            return
        title, entries, selected = parse_pick(render(args[0].text, ctx))
        if not entries:
            return
        answer = yield Ask("pick", title, tuple(entries), selected)
        if answer:
            self.send(answer, ctx)

    # ----- som -----
    def _play(self, args, ctx, loop: bool) -> None:
        if not args:
            return
        name = choose_numbered(render(args[0].text, ctx).strip())
        volume = 100
        if len(args) > 1:
            value = _number(render(args[1].text, ctx))
            volume = int(value) if value is not None else 100
        volume = max(0, min(volume, 100)) * self.volume // 100
        handle = self.host.play(name, volume, loop)
        if handle:
            self.play_handle = handle
            if loop:
                self.mp3_loop = handle

    def _c_play(self, args, ctx, is_global):
        self._play(args, ctx, False)

    def _c_playloop(self, args, ctx, is_global):
        self._play(args, ctx, True)

    def _c_pc(self, args, ctx, is_global):
        if len(args) < 2:
            return
        handle_value = _number(render(args[0].text, ctx))
        handle = int(handle_value) if handle_value is not None else 0
        action = render(args[1].text, ctx).strip().lower()
        raw_value = render(args[2].text, ctx).strip() if len(args) > 2 else ""
        if action == "stop":
            self.host.sound(handle if handle > 0 else 0, "stop")
            if handle <= 0 or handle == self.mp3_loop:
                self.mp3_loop = 0
        elif action == "volume":
            value = _number(fmt(eval_text(raw_value, ctx))) if raw_value else None
            if value is None:
                return
            value = max(0, min(int(value), 100))
            if handle <= 0:
                self.volume = value
            else:
                self.host.sound(handle, "volume", value)
        elif action == "pan":
            value = _number(raw_value)
            if value is not None:
                self.host.sound(handle, "pan", max(-1.0, min(value / 5000, 1.0)))
        elif action == "isplaying" and raw_value:
            name = self._var_name(raw_value, ctx)
            self.assign(name, "1" if self.host.sound(handle, "playing") else "0", ctx)

    # ----- arquivos -----
    def _c_file(self, args, ctx, is_global):
        if len(args) >= 2:
            length = _number(render(args[2].text, ctx)) if len(args) > 2 else None
            self.files.open(_int_arg(args[0], ctx), render(args[1].text, ctx).strip(), int(length or 0))

    def _c_close(self, args, ctx, is_global):
        if args:
            self.files.close(_int_arg(args[0], ctx))

    def _c_read(self, args, ctx, is_global):
        if len(args) >= 2:
            record = _number(render(args[2].text, ctx)) if len(args) > 2 else None
            value = self.files.read(_int_arg(args[0], ctx), int(record) if record else None)
            self.assign(self._var_name(args[1].text, ctx), value, ctx)

    def _c_write(self, args, ctx, is_global):
        if len(args) >= 2:
            extra = render(args[2].text, ctx).strip() if len(args) > 2 else ""
            record = _number(extra)
            self.files.write(_int_arg(args[0], ctx), render(args[1].text, ctx), int(record) if record else None,
                             newline=extra.lower() != "noreturn")

    def _c_delfile(self, args, ctx, is_global):
        if args:
            self.files.delete(render(args[0].text, ctx).strip())

    def _c_send(self, args, ctx, is_global):
        if not args:
            return
        prefix = render(args[1].text, ctx) if len(args) > 1 else ""
        suffix = render(args[2].text, ctx) if len(args) > 2 else ""
        for line in self.files.lines(render(args[0].text, ctx).strip()):
            self.send(prefix + line + suffix.replace("\r", "").replace("\n", ""), ctx)

    def _c_load(self, args, ctx, is_global):
        if args and not self.host.load_file(render(args[0].text, ctx).strip()):
            self.host.status(_("Arquivo não encontrado entre os importados: {name}").format(
                name=render(args[0].text, ctx).strip()))

    def _c_unload(self, args, ctx, is_global):
        if args:
            self.host.unload_file(render(args[0].text, ctx).strip())

    def _c_reload(self, args, ctx, is_global):
        self.host.reload_files()


class _ExpandOnly:
    """Ambiente do %expand: troca as variáveis agora e protege o valor; o resto fica para depois."""

    def __init__(self, ctx: Context, pattern: bool) -> None:
        self.ctx = ctx
        self.pattern = pattern
        self.explicit = False

    def var(self, name: str) -> Optional[str]:
        value = self.ctx.var(name)
        if value is None:
            return None
        return escape_pattern(value) if self.pattern else escape_script(value)

    def param(self, n: int) -> str:
        return "%" + str(n)

    def sysvar(self, name: str) -> Optional[str]:
        return None

    def call(self, name, args):
        return "%" + name + "(" + ",".join(args) + ")"


def compile_trigger(pattern: str, anycase: bool):
    """Padrão do VipMud → (regex, grupos dos %N, grupos dos &variável)."""
    parts: List[str] = []
    captures: List[Tuple[str, str]] = []
    i = 0
    literal_start = 0
    while i < len(pattern):
        if pattern[i] == "&" and not (i > 0 and pattern[i - 1] == "[" and pattern[i + 1:i + 2] == "]"):
            name_end = None
            if pattern[i + 1:i + 2] == "{":
                close = pattern.find("}", i + 2)
                if close != -1:
                    name, name_end = pattern[i + 2:close], close + 1
            else:
                j = i + 1
                while j < len(pattern) and pattern[j].isascii() and (pattern[j].isalnum() or pattern[j] == "_"):
                    j += 1
                if j > i + 1:
                    name, name_end = pattern[i + 1:j], j
            if name_end is not None and _NAME.match(name):
                parts.append(to_regex(pattern[literal_start:i], capture=True))
                group = f"v{len(captures)}"
                parts.append(f"(?P<{group}>.*?)")
                captures.append((group, name))
                i = literal_start = name_end
                continue
        i += 1
    parts.append(to_regex(pattern[literal_start:], capture=True))
    regex = re.compile("".join(parts), re.IGNORECASE if anycase else 0)
    named = set(regex.groupindex.values())
    params = tuple(i for i in range(1, regex.groups + 1) if i not in named)
    return regex, params, tuple(captures)


def parse_color(spec: str) -> Optional[Tuple[bool, str, Optional[str]]]:
    """"bright red on blue" -> (brilhante, frente, fundo). None se não for uma cor."""
    words = spec.lower().split()
    bright = bool(words) and words[0] == "bright"
    if bright:
        words = words[1:]
    if not words or words[0] not in COLOR_NAMES:
        return None
    fg, bg = words[0], None
    if len(words) >= 3 and words[1] == "on" and words[2] in COLOR_NAMES:
        bg = words[2]
    elif len(words) > 1:
        return None
    return bright, fg, bg


def _color_matches(color, styles) -> bool:
    bright, fg, bg = color
    for style in styles:
        if getattr(style, "fg", None) == fg and (not bright or getattr(style, "bright", False)) and (
                bg is None or getattr(style, "bg", None) == bg):
            return True
    return False


def parse_pick(text: str) -> Tuple[str, List[Tuple[str, str]], int]:
    """`p:Título|rato:kill rat|*raposa:kill fox|texugo` → (título, [(legenda, valor)], escolhido)."""
    title, entries, selected = "", [], 0
    for item in functions.items(text):
        caption, sep, value = item.partition(":")
        if not sep:
            value = caption
        if caption.lower() == "p" and sep:
            title = value
            continue
        if caption.startswith("*"):
            caption = caption[1:]
            if not sep:
                value = caption
            selected = len(entries)
        entries.append((caption, value))
    return title, entries, selected


_NUMBERED = re.compile(r"^(.*)\*(\d+)(\.[^.\\/]*)?$")


def choose_numbered(name: str, choose: Callable[[int, int], int] = random.randint) -> str:
    """`grito*10.wav` → `grito1.wav` a `grito10.wav`, sorteado."""
    found = _NUMBERED.match(name)
    if not found:
        return name
    top = max(int(found.group(2)), 1)
    return f"{found.group(1)}{choose(1, top)}{found.group(3) or ''}"


def gmcp_value(data: Any, path: str) -> str:
    """Segue um caminho como "stats.hp" dentro de um dado GMCP; texto vazio se não existir."""
    for part in [p for p in path.split(".") if p]:
        if isinstance(data, dict):
            data = next((v for k, v in data.items() if k.lower() == part.lower()), None)
        elif isinstance(data, list) and part.isdigit() and int(part) < len(data):
            data = data[int(part)]
        else:
            data = None
        if data is None:
            return ""
    if data is None:
        return ""
    if isinstance(data, (dict, list)):
        return json.dumps(data, ensure_ascii=False)
    if isinstance(data, bool):
        return "1" if data else "0"
    return str(data)


def version_number() -> str:
    """0.1.0 → 001000 (formato do %version do VipMud: x yy zzz)."""
    parts = [int(p) if p.isdigit() else 0 for p in __version__.split(".")[:3]] + [0, 0, 0]
    return f"{parts[0]}{parts[1]:02d}{parts[2]:03d}"


def _number(text: str) -> Optional[float]:
    n = number(text)
    return None if n is None else float(n)


def _seconds(text: str) -> float:
    n = _number(text.strip())
    return max(n, 0.0) if n is not None else 0.0


def _int_arg(arg: Arg, ctx: Context) -> int:
    n = number(render(arg.text, ctx).strip())
    if n is None:
        raise ScriptError(_("Número de arquivo inválido: {value}").format(value=arg.text))
    return int(n)
