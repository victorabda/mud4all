"""Modo terminal: o MUD4all sem janela, para o console do Linux (e acesso por SSH).

Usa só a biblioteca padrão do Python, não precisa do wxPython. O texto do MUD
sai linha a linha, que é o que leitores de tela de terminal (Speakup, BRLTTY,
Orca) já leem. Por isso a fala própria vem desligada: ligue com --speech ou
com o comando /fala.

Linhas começadas por "/" são comandos do programa; o resto vai para o MUD.
"""

from __future__ import annotations

import asyncio
import copy
import re
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from typing import Callable, Optional, TextIO

from . import __version__
from .ansi import AnsiParser, strip_ansi
from .config import Config
from .i18n import AUTO, _, set_language, app_name
from .logs import SessionLog
from .reconnect import Reconnector
from .completion import WordStore
from .review import RecentLines
from .scripts import LoopGuard, ScriptStore, TriggerResult, separator_of
from .session import CommandRunner, process_line, rename_world_data, report_trigger_problems, script_tool
from .downloads import Downloader
from .server_sounds import ServerSounds, parse_msp
from .sound import EFFECT, MUSIC, SoundPlayer, world_sounds_dir
from .walk import PathStore, Walking
from .speech import Speech, use_global_engines, voiceover_refused_message
from .telnet import TelnetConnection
from .worlds import AutoLogin, World, WorldStore
from .vip.bridge import Bridge
from .vip.manager import ScriptManager

# Só as sequências de cor passam para o terminal; o resto que o MUD mandar é removido,
# para ele não conseguir limpar a tela, mudar o título ou mexer no teclado.
_COLOR = re.compile(r"(\x1b\[[0-9;]*m)")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")

HELP_TEXT = (
    "Comandos do MUD4all (o que não começa com / vai para o MUD):\n"
    "\n"
    "  /mundos                   lista os mundos salvos\n"
    "  /conectar NOME            conecta a um mundo salvo (nome ou número da lista)\n"
    "  /conectar ENDEREÇO PORTA\n"
    "  /novo                     cria um mundo\n"
    "  /editar NOME              edita um mundo\n"
    "  /excluir NOME             exclui um mundo\n"
    "  /padrao NOME              liga ou desliga a conexão ao abrir o programa\n"
    "  /reconectar               conecta de novo\n"
    "  /desconectar              fecha a conexão\n"
    "  /fala                     liga ou desliga a fala do MUD4all\n"
    "  /log                      liga ou desliga o log deste mundo\n"
    "  /scripts                  lista os arquivos do VipMud importados e os erros\n"
    "  /importar CAMINHO [MUNDO] importa um arquivo .set do VipMud\n"
    "  /variaveis                lista as variáveis dos scripts\n"
    "  /parar                    para alarmes, esperas e o envio dos scripts\n"
    "  /ajuda                    mostra esta ajuda\n"
    "  /sair                     fecha o programa (ou Ctrl+D)\n"
    "\n"
    "Para enviar ao MUD uma linha começada por /, digite // no lugar."
)

COMMANDS = {
    "help": ("ajuda", "help", "ayuda"),
    "quit": ("sair", "quit", "exit", "salir"),
    "worlds": ("mundos", "worlds"),
    "connect": ("conectar", "connect"),
    "reconnect": ("reconectar", "reconnect"),
    "disconnect": ("desconectar", "disconnect"),
    "speech": ("fala", "speech", "voz"),
    "log": ("log",),
    "new": ("novo", "new", "nuevo"),
    "edit": ("editar", "edit"),
    "delete": ("excluir", "delete", "eliminar"),
    "default": ("padrao", "padrão", "default", "predeterminado"),
    "scripts": ("scripts",),
    "import": ("importar", "import"),
    "variables": ("variaveis", "variáveis", "variables", "variables"),
    "stop": ("parar", "stop", "detener"),
}
CANCEL = ("/cancelar", "/cancel")
YES = ("s", "sim", "y", "yes", "si", "sí")


def clean_line(raw: str, colors: bool) -> str:
    """Texto do MUD seguro para imprimir, com ou sem as cores."""
    if not colors:
        return _CONTROL.sub("", strip_ansi(raw))
    parts = _COLOR.split(raw)
    # Posições ímpares são sequências de cor; as pares, texto a limpar.
    cleaned = "".join(p if i % 2 else _CONTROL.sub("", strip_ansi(p)) for i, p in enumerate(parts))
    return cleaned + ("\x1b[0m" if len(parts) > 1 else "")


class TerminalClient:
    """Uma conexão no terminal. Tudo roda no mesmo loop asyncio."""

    def __init__(
        self,
        config: Config,
        worlds: WorldStore,
        out: Optional[TextIO] = None,
        encoding: Optional[str] = None,
        speak: bool = False,
        colors: bool = False,
        make_speech: Optional[Callable[[dict], Speech]] = None,
        scripts: Optional[ScriptStore] = None,
        player: Optional[SoundPlayer] = None,
        vip: Optional[ScriptManager] = None,
    ) -> None:
        self.config = config
        self.worlds = worlds
        # Aliases e triggers são criados pela janela; aqui eles só são usados.
        self.scripts = scripts or ScriptStore(config.path.with_name("scripts.json"))
        self.player = player or SoundPlayer(config.data["sound"], on_error=self._sound_error)
        self._loop: Optional[asyncio.AbstractEventLoop] = None  # para avisos vindos da thread de sons
        self.loop_guard = LoopGuard()
        self.recent = RecentLines()
        self.gmcp: dict = {}  # último valor de cada pacote GMCP
        self.out = out or sys.stdout
        self.colors = colors
        self.speaking = speak
        self.speech: Optional[Speech] = None
        self._make_speech = make_speech or (lambda settings: Speech(settings=settings))
        self.world: Optional[World] = None
        self.host, self.port = "", 4000
        self.ansi = AnsiParser()
        self.log: Optional[SessionLog] = None
        self.log_enabled = True
        self.autologin: Optional[AutoLogin] = None
        self._generation = 0  # invalida temporizadores de login de conexões anteriores
        self._form = None  # perguntas em andamento (criar, editar ou excluir mundo)
        self._asking_secret = False
        self.conn = TelnetConnection(
            on_line=self.on_line,
            on_status=self.on_status,
            encoding=encoding or config.ui.get("encoding", "auto"),
            on_prompt=lambda line: self.on_line(line, True),
            on_lost=self._on_lost,
            on_gmcp=self._on_gmcp,
        )
        self.runner = CommandRunner(vip=lambda: self.vip, aliases=lambda: self._active("aliases"),
                                    send=self._send_typed, send_shown=self._script_send,
                                    secret=lambda: self.conn.server_echo, status=self.on_status)
        # Caminhos são usados e gravados aqui também; completar palavras é só da janela.
        self.paths = PathStore(config.path.with_name("paths.json"))
        self.words = WordStore(config.path.with_name("words.json"))
        self.walking = Walking(
            store=self.paths, world=lambda: self._scripts_world, vip=lambda: self.vip, send=self.runner.run,
            connected=lambda: self.conn.connected, secret=lambda: self.conn.server_echo,
            safe=lambda: bool(config.data["walk"].get("safe", False)), status=self.on_status,
            schedule=lambda seconds, fn: asyncio.get_event_loop().call_later(seconds, fn),
            cancel=lambda handle: handle.cancel())
        self.runner.walk = self.walking
        self.vip_manager = vip or ScriptManager(config.path.with_name("vipmud"),
                                                config.path.with_name("variables.json"))
        self.vip = None
        self.vip_bridge: Optional[Bridge] = None
        self._scripts_world: Optional[str] = None
        self.load_scripts()
        self.server_sounds: Optional[ServerSounds] = None  # sons pedidos pelo MUD, se o mundo permitir
        self._downloader: Optional[Downloader] = None
        self._download_warned = False
        self.reconnector = Reconnector()
        self._retry_task: Optional[asyncio.Task] = None

    # ----- saída -----
    def show(self, text: str, logged: Optional[str] = None) -> None:
        """Imprime uma linha e grava no log (sem as cores)."""
        self.out.write(text + "\n")
        self.out.flush()
        self.record(text if logged is None else logged)

    def record(self, text: str) -> None:
        """Escreve uma linha no log, se houver; se falhar, avisa uma vez e segue sem log."""
        if self.log is not None and not self.log.write(text + "\n"):
            error = self.log.error
            self.log = None
            self.on_status(_("Não foi possível gravar o log: {error}").format(error=error))

    def say(self, text: str) -> None:
        """Texto do programa que não vai para o log (perguntas sobre os mundos)."""
        self.out.write(text + "\n")
        self.out.flush()
        if self.speaking and self.speech is not None:
            self.speech.speak(text)

    def on_status(self, msg: str) -> None:
        """Mostra um aviso do programa entre colchetes e o fala."""
        self.show(f"[{msg}]")
        if self.speaking and self.speech is not None:
            self.speech.speak(msg)

    def on_line(self, raw: str, is_prompt: bool = False) -> None:
        """Trata uma linha recebida: sons, login automático, triggers, saída e fala."""
        segments = self.ansi.parse(raw)
        text = _CONTROL.sub("", "".join(seg.text for seg in segments))
        msp = parse_msp(text)
        if msp is not None:
            # Pedido de som do MUD: nunca aparece, mesmo com os sons desligados.
            if self.server_sounds is not None:
                self.server_sounds.msp(msp)
            return
        if self.autologin is not None:
            self.autologin.on_line(text, self.conn.server_echo)
            if self.autologin.state == "done":
                self.autologin = None
        line = process_line(text, [seg.style for seg in segments], scripts=self._active, guard=self.loop_guard,
                            gags=self.config.data.get("gags", []), vip=self.vip,
                            triggers_on=self.config.data["scripts"].get("triggers_on", True),
                            now=time.monotonic(), skip_blank=self.config.ui.get("skip_blank", True))
        if not line.hide:
            if not is_prompt:
                self.recent.add(line.text)
            self.show(line.text if line.replaced else clean_line(raw, self.colors), logged=line.text)
            if not line.silent and self.speaking and self.speech is not None:
                if not is_prompt or self.speech.settings.get("read_prompt", False):
                    self.speech.speak_incoming(line.spoken)
        self._apply_triggers(line.triggers)
        self.vip_manager.save_variables()

    # ----- scripts -----
    def _active(self, kind: str) -> list:
        saved = self.worlds.find(self.world.name) if self.world and self.world.name else None
        return self.scripts.active(kind, saved.name if saved else None)

    def _apply_triggers(self, result: TriggerResult) -> None:
        report_trigger_problems(result, self.on_status, self.scripts.save, self.runner)
        if result.stop_sounds:
            self.player.stop(owner=self)
        for t in result.sounds:
            error = self.player.play(t.sound, t.volume, t.random_sound, owner=self,
                                     loops=-1 if t.loop else 1, kind=MUSIC if t.music else EFFECT)
            if error:
                self.on_status(_("Não foi possível tocar o som: {error}").format(error=error))
        if self.speaking and self.speech is not None:
            for message in result.speak:
                self.speech.speak_incoming(message)
        self.runner.run_all(result.commands)

    # ----- scripts do VipMud -----
    def load_scripts(self) -> None:
        """(Re)carrega os arquivos do VipMud que valem para o mundo atual."""
        keep = None
        if self.vip is not None:
            self.vip_bridge.stop()
            self.vip.close()
            if not self._scripts_world:
                keep = self.vip.locals
        saved = self.worlds.find(self.world.name) if self.world and self.world.name else None
        self._scripts_world = saved.name if saved else None

        def schedule(seconds, fn):
            return asyncio.get_event_loop().call_later(seconds, fn)

        def speak(text, kind, force):
            if not self.speaking or self.speech is None:
                return
            if kind == "incoming":
                self.speech.speak_incoming(text)
            else:
                self.speech.speak(text)

        self.vip_bridge = Bridge(
            self.vip_manager, self.player, self, send=self._script_send,
            show=lambda text: self.show(text.rstrip("\n")), speak=speak, status=self.on_status,
            active=lambda: True, schedule=schedule, cancel=lambda handle: handle.cancel(),
            world=lambda: self._scripts_world, character=lambda: self.world.character if self.world else "",
            is_connected=lambda: self.conn.connected, recent=self.recent.get, gmcp=lambda: self.gmcp,
            window_alias=self.runner.window_alias, ask=self._script_question, bell=lambda: self.out.write("\a"),
            reload=self.load_scripts, tool=self._script_tool)
        self.vip = self.vip_manager.interpreter(self.vip_bridge, self._scripts_world, keep)
        self.vip_bridge.interp = self.vip
        broken = self.vip_manager.load_for(self.vip, self._scripts_world)
        if broken:
            self.on_status(_("Há erros nos scripts {files}: veja /scripts.").format(
                files=", ".join(f.name for f in broken)))

    def _script_tool(self, action: str, value) -> None:
        def set_safe(on: bool) -> None:
            self.config.data["walk"]["safe"] = on
            self.config.save()

        script_tool(action, value, walking=self.walking, words=self.words, world=self._scripts_world,
                    set_safe=set_safe, show=self.on_status)

    def _send_typed(self, command: str) -> None:
        self.reconnector.sent(command)
        self.conn.send(command)

    def _script_send(self, command: str) -> None:
        if self.conn.server_echo:
            return
        self.show(command)
        self._send_typed(command)

    def _script_question(self, request, answer) -> None:
        """#prompt e #pick: a pergunta vira uma pergunta do terminal."""
        def form():
            if request.kind == "pick":
                for number, (caption, _value) in enumerate(request.items, 1):
                    self.say(f"{number}. {caption}")
                reply = yield self.say((request.title or _("Escolha um item:")) + " " + _("(número)"))
                reply = reply.strip()
                if reply.isdigit() and 1 <= int(reply) <= len(request.items):
                    answer(request.items[int(reply) - 1][1])
                else:
                    answer(None)
                return
            reply = yield self.say(request.title + ":")
            answer(reply)
        self._start_form(form())

    def list_script_files(self) -> None:
        """Mostra os arquivos do VipMud importados."""
        files = self.vip_manager.library.files
        if not files:
            self.on_status(_("Nenhum arquivo do VipMud importado. Use /importar CAMINHO [MUNDO]."))
            return
        for f in files:
            state = _("ligado") if f.enabled else _("desligado")
            scope = f.world or _("todos os mundos")
            self.show(f"{f.name}: {scope}, {state}")
            for line, message in self.vip_manager.errors.get(f.source, []):
                self.show("  " + _("Erro, linha {line}: {text}").format(line=line, text=message))

    def import_script_file(self, args: list) -> None:
        """O comando /importar: copia um arquivo .set, para um mundo ou para todos."""
        if not args:
            self.on_status(_("Use /importar CAMINHO [MUNDO]."))
            return
        path = Path(args[0]).expanduser()
        world = self.find_world(" ".join(args[1:])) if len(args) > 1 else None
        if len(args) > 1 and world is None:
            self.on_status(_("Mundo não encontrado: {name}").format(name=" ".join(args[1:])))
            return
        try:
            report = self.vip_manager.library.import_file(path, world.name if world else None)[1]
        except OSError as e:
            self.on_status(_("Não foi possível importar {name}: {error}").format(name=path.name, error=e))
            return
        self.show(report.summary())
        for line in report.lines():
            self.show("  " + line)
        self.load_scripts()

    def list_variables(self) -> None:
        """Mostra as variáveis dos scripts."""
        tables = [(_("todos os mundos"), self.vip_manager.runtime.globals), (_("este mundo"), self.vip.locals)]
        empty = True
        for scope, table in tables:
            for name, value, _default in table.items():
                empty = False
                self.show(f"@{name} = {value} ({scope})")
        if empty:
            self.on_status(_("Nenhuma variável."))

    # ----- fala -----
    def load_speech(self) -> None:
        """Prepara a fala com os ajustes do mundo (ou os padrões), sem alterar os arquivos."""
        if not self.speaking:
            return
        saved = self.world.speech if self.world and self.world.speech else self.config.speech
        settings = copy.deepcopy(saved)
        use_global_engines(settings, self.config.speech)
        if self.speech is None:
            self.speech = self._make_speech(settings)
            self.speech.on_refused = lambda: self.on_status(voiceover_refused_message())
        else:
            self.speech.use(settings)

    def toggle_speech(self) -> None:
        """Liga ou desliga a fala do texto do MUD."""
        self.speaking = not self.speaking
        if self.speaking:
            self.load_speech()
            if self.speech is None or not self.speech.available:
                self.speaking = False
                self.on_status(_("Fala indisponível neste computador."))
                return
            self.on_status(_("Fala do MUD ligada"))
        else:
            if self.speech is not None:
                self.speech.silence()
            self.on_status(_("Fala do MUD desligada"))

    # ----- conexão -----
    async def connect(self, host: str, port: int, world: Optional[World] = None) -> None:
        """Conecta a um endereço, encerrando a conexão anterior."""
        await self.disconnect()
        self.host, self.port, self.world = host, port, world
        self.ansi.reset()
        self.load_speech()
        self.start_log()
        self._start_autologin()
        self._start_server_sounds()
        saved = self.worlds.find(world.name) if world and world.name else None
        if (saved.name if saved else None) != self._scripts_world:
            self.walking.cancel_record()  # o caminho começado era do outro mundo
            self.load_scripts()
        if await self.conn.connect(host, port):
            self.reconnector.connected()
            self.vip.hook("OnConnect")

    async def disconnect(self) -> None:
        """Desconecta a pedido do jogador e cancela as tentativas de reconexão."""
        self._generation += 1
        self.autologin = None
        self.reconnector.reset()
        self.walking.stop_walk(quiet=True)
        task, self._retry_task = self._retry_task, None
        if task is not None:
            task.cancel()
        self.player.stop(owner=self)
        if self.conn.connected:
            self.vip.hook("OnDisconnect")
        await self.conn.disconnect()

    def _sound_error(self, error: str) -> None:
        """Problema descoberto na thread de sons: avisa na thread do programa."""
        if self._loop is not None:
            self._loop.call_soon_threadsafe(
                self.on_status, _("Não foi possível tocar o som: {error}").format(error=error))

    # ----- reconexão automática -----
    def _on_lost(self) -> None:
        self._generation += 1  # os temporizadores de login da conexão que caiu não valem mais
        self.autologin = None
        self.player.stop(owner=self)
        self.walking.stop_walk()
        self.vip.hook("OnDisconnect")
        if not self.config.ui.get("auto_reconnect", True):
            return
        delay = self.reconnector.lost()
        if delay is not None:
            self._retry_task = asyncio.get_event_loop().create_task(self._retry(delay))
        elif self.reconnector.attempts:
            self.on_status(_("Não foi possível reconectar. Use Reconectar para tentar de novo."))

    async def _retry(self, delay: Optional[int]) -> None:
        while delay is not None:
            self.on_status(_("Reconectando em {seconds} segundos.").format(seconds=delay))
            await asyncio.sleep(delay)
            if await self.conn.connect(self.host, self.port):
                self.reconnector.connected()
                self.vip.hook("OnConnect")
                self.ansi.reset()
                self.start_log()
                self._start_autologin()
                return
            delay = self.reconnector.failed()
        self.on_status(_("Não foi possível reconectar. Use Reconectar para tentar de novo."))

    def _start_server_sounds(self) -> None:
        saved = self.worlds.find(self.world.name) if self.world and self.world.name else None
        on = bool(saved is not None and saved.server_sounds)
        self.conn.set_server_sounds(on)
        self.server_sounds = None
        if on:
            self.server_sounds = ServerSounds(
                self.player, self, world_sounds_dir(saved.name),
                on_missing=lambda: self.on_status(_("Este mundo pediu sons que não estão na pasta: {folder}").format(
                    folder=world_sounds_dir(saved.name))),
                downloader=self._download,
            )

    def _download(self, name: str, base: str, extension: str, done, failed=lambda: None) -> bool:
        saved = self.worlds.find(self.world.name) if self.world and self.world.name else None
        if saved is None or saved.download_sounds == "no":
            return False
        if saved.download_sounds != "yes":
            if not self._download_warned:
                self._download_warned = True
                self.on_status(_("Este mundo quer baixar sons de {host}. Para permitir, use /editar e responda s "
                                 "em Baixar os sons que faltam.").format(host=urlsplit(base).netloc or base))
            return False
        if self._downloader is None or self._downloader.folder != world_sounds_dir(saved.name):
            loop = self._loop
            self._downloader = Downloader(world_sounds_dir(saved.name), self.player.check,
                                          deliver=(lambda fn: loop.call_soon_threadsafe(fn)) if loop else (lambda fn: fn()))
        return self._downloader(name, base, extension, done, failed)

    def _on_gmcp(self, package: str, data) -> None:
        self.gmcp[package] = data  # para os scripts (%gmcp)
        if self.server_sounds is not None:
            self.server_sounds.gmcp(package, data)

    def _start_autologin(self) -> None:
        w = self.world
        if not w or not (w.character or w.password or w.commands):
            return
        generation = self._generation
        loop = asyncio.get_event_loop()

        def schedule(delay, fn):
            loop.call_later(delay, lambda: generation == self._generation and fn())

        self.autologin = AutoLogin(w, w.password, self._send_auto, schedule)

    def _send_auto(self, text: str, secret: bool) -> None:
        if not secret:
            self.show(text)
        self.conn.send(text)

    # ----- log -----
    @property
    def logging_on(self) -> bool:
        """True se o log desta conexão está ligado."""
        saved = self.worlds.find(self.world.name) if self.world and self.world.name else None
        return saved.log if saved is not None else self.log_enabled

    def start_log(self) -> None:
        """Começa um log novo, se estiver ligado."""
        self.stop_log()
        if not self.host or not self.logging_on:
            return
        w = self.world
        self.log = SessionLog((w.name if w else "") or self.host, w.character if w else "",
                              self.config.data["logs"], secret=w.password if w else "")

    def stop_log(self) -> None:
        """Fecha o log atual, se houver."""
        if self.log is not None:
            self.log.close()
            self.log = None

    def toggle_log(self) -> None:
        """Liga ou desliga o log, guardando a escolha no mundo salvo."""
        if not self.host:
            self.on_status(_("Não conectado."))
            return
        on = not self.logging_on
        saved = self.worlds.find(self.world.name) if self.world and self.world.name else None
        if saved is not None:
            saved.log = on
            self.worlds.save()
        self.log_enabled = on
        name = (self.world.name if self.world else "") or self.host
        if on:
            self.start_log()
            self.on_status(_("Log ligado em {name}.").format(name=name))
        else:
            self.on_status(_("Log desligado em {name}.").format(name=name))
            self.stop_log()

    # ----- entrada -----
    async def handle_input(self, line: str) -> bool:
        """Trata uma linha digitada. Devolve False quando é para sair."""
        if self._form is not None:
            return self._answer(line)
        if line.startswith("//"):
            line = line[1:]
        elif line.startswith("/"):
            return await self._command(line[1:].split())
        typed = bool(self.config.data["scripts"].get("typed", False))
        if self.conn.server_echo:  # senha: vai como foi digitada e não vai para o log
            self.conn.send(line)
            return True
        if not self.conn.connected and not self.runner.wants_script(line, typed):
            self.on_status(_("Não conectado.") + " " + _("Digite /ajuda para ver os comandos."))
            return True
        self.record(line)
        self.runner.typed(line, separator_of(self.config.ui), typed)
        self.vip_manager.save_variables()
        return True

    async def _command(self, words: list) -> bool:
        name = words[0].lower() if words else ""
        action = next((key for key, names in COMMANDS.items() if name in names), None)
        args = words[1:]
        if action == "quit":
            return False
        if action == "help":
            self.show(_(HELP_TEXT))
        elif action == "worlds":
            self.list_worlds()
        elif action == "connect":
            await self._connect_command(args)
        elif action == "reconnect":
            if self.host:
                await self.connect(self.host, self.port, self.world)
            else:
                self.on_status(_("Não conectado."))
        elif action == "disconnect":
            await self.disconnect()
        elif action == "speech":
            self.toggle_speech()
        elif action == "log":
            self.toggle_log()
        elif action == "new":
            self._start_form(self._world_form(None))
        elif action in ("edit", "delete", "default"):
            self._world_command(action, " ".join(args))
        elif action == "scripts":
            self.list_script_files()
        elif action == "import":
            self.import_script_file(args)
        elif action == "variables":
            self.list_variables()
        elif action == "stop":
            self.walking.stop_walk(quiet=True)
            self.vip.stop_all()
            self.vip_bridge.stop()
        else:
            self.on_status(_("Comando desconhecido.") + " " + _("Digite /ajuda para ver os comandos."))
        return True

    def list_worlds(self) -> None:
        """Mostra os mundos salvos, numerados."""
        if not self.worlds.worlds:
            self.on_status(_("Nenhum mundo salvo."))
            return
        for number, w in enumerate(self.worlds.worlds, 1):
            default = _(" (padrão)") if w is self.worlds.default else ""
            self.show(f"{number}. {w.label}{default}")

    def find_world(self, text: str) -> Optional[World]:
        """Mundo salvo pelo número da lista ou pelo nome (sem diferenciar maiúsculas)."""
        if text.isdigit() and 1 <= int(text) <= len(self.worlds.worlds):
            return self.worlds.worlds[int(text) - 1]
        return next((w for w in self.worlds.worlds if w.name.lower() == text.lower()), None)

    async def _connect_command(self, args: list) -> None:
        if not args:
            self.list_worlds()
            self.on_status(_("Use /conectar com o nome ou o número do mundo."))
            return
        world = self.find_world(" ".join(args))
        if world is not None:
            await self.connect(world.host, world.port, world)
        elif len(args) == 2 and args[1].isdigit() and 0 < int(args[1]) < 65536:
            await self.connect(args[0], int(args[1]))
        else:
            self.on_status(_("Mundo não encontrado: {name}").format(name=" ".join(args)))

    # ----- criar, editar e excluir mundos -----
    @property
    def hide_input(self) -> bool:
        """O que está sendo digitado é uma senha."""
        return self._asking_secret or self.conn.server_echo

    def _world_command(self, action: str, name: str) -> None:
        world = self.find_world(name) if name else None
        if world is None:
            self.list_worlds()
            if name:
                self.on_status(_("Mundo não encontrado: {name}").format(name=name))
            else:
                self.on_status(_("Diga o nome ou o número do mundo depois do comando."))
        elif action == "edit":
            self._start_form(self._world_form(world))
        elif action == "delete":
            self._start_form(self._delete_form(world))
        elif world is self.worlds.default:
            self.worlds.set_default(None)
            self.on_status(_("{name} não conecta mais ao abrir o programa.").format(name=world.name))
        else:
            self.worlds.set_default(world)
            self.on_status(_("{name} vai conectar ao abrir o programa.").format(name=world.name))

    def _start_form(self, form) -> None:
        self._form = form
        self._advance(None)

    def _advance(self, answer: Optional[str]) -> None:
        try:
            self._form.send(answer)
        except StopIteration:
            self._form = None

    def _answer(self, line: str) -> bool:
        command = line.strip().lower()
        if command in CANCEL or command[1:] in COMMANDS["quit"] and command.startswith("/"):
            self._form.close()
            self._form = None
            self._asking_secret = False
            self.say(_("Cancelado."))
            return command in CANCEL
        if self._asking_secret:
            self.out.write("\n")  # o Enter da senha não aparece
        self._advance(line)
        return True

    def _ask(self, label: str, current: str, check=None, optional: bool = False, secret: bool = False):
        """Uma pergunta. Enter mantém o valor atual; "-" apaga um campo opcional."""
        while True:
            shown = _("já definida") if secret and current else current
            self._asking_secret = secret
            answer = yield self.say(f"{label} [{shown}]:" if shown else f"{label}:")
            self._asking_secret = False
            if not secret:
                answer = answer.strip()
            if answer == "-" and optional:
                value = ""
            else:
                value = answer or current
            error = check(value) if check else None
            if not error:
                return value
            self.say(error)

    def _world_form(self, old: Optional[World]):
        base = old or World("", "", 4000)
        self.say(_("Responda e aperte Enter. Enter sem nada mantém o valor entre colchetes, "
                   "- apaga um campo opcional e /cancelar desiste."))

        def check_name(value):
            if not value:
                return _("Digite um nome.")
            other = self.find_world(value) if not value.isdigit() else None
            if value.isdigit():
                return _("O nome não pode ser só números.")
            if other is not None and other is not old:
                return _("Já existe um mundo com esse nome.")

        def check_port(value):
            if not (value.isdigit() and 0 < int(value) < 65536):
                return _("A porta é um número de 1 a 65535.")

        def check_delay(value):
            if not (value.isdigit() and int(value) <= 60):
                return _("Digite um número de 0 a 60.")

        name = yield from self._ask(_("Nome do mundo"), base.name, check_name)
        host = yield from self._ask(_("Endereço"), base.host,
                                    lambda v: None if v else _("Informe o endereço do MUD."))
        port = yield from self._ask(_("Porta"), str(base.port), check_port)
        character = yield from self._ask(_("Nome do personagem"), base.character, optional=True)
        password = yield from self._ask(_("Senha"), base.password, optional=True, secret=True)
        name_prompt = yield from self._ask(_("Texto que pede o nome"), base.name_prompt, optional=True)
        delay = yield from self._ask(_("Espera antes do login em segundos"), str(int(base.login_delay)), check_delay)
        yes, no = _("s"), _("n")
        sounds = yield from self._ask(_("Tocar os sons enviados pelo MUD (s/n)"), yes if base.server_sounds else no,
                                      lambda v: None if v.lower() in YES + ("n", "nao", "não", "no") else
                                      _("Responda s ou n."))
        ask = _("p")
        current = {"yes": yes, "no": no}.get(base.download_sounds, ask)
        download = yield from self._ask(_("Baixar os sons que faltam (s/n, ou p para perguntar)"), current,
                                        lambda v: None if v.lower() in YES + ("n", "nao", "não", "no", ask) else
                                        _("Responda s, n ou p."))
        joined = "; ".join(base.commands)
        typed = yield from self._ask(_("Comandos ao conectar, separados por ponto e vírgula"), joined, optional=True)
        commands = base.commands if typed == joined else [c.strip() for c in typed.split(";") if c.strip()]

        world = World(name, host, int(port), character, list(commands), password, name_prompt, float(delay),
                      server_sounds=sounds.lower() in YES,
                      download_sounds="yes" if download.lower() in YES else "ask" if download.lower() == ask else "no")
        self.worlds.put(world, replacing=old)
        if old is not None and old.name != world.name:
            error = rename_world_data(old.name, world.name, self.worlds, self.scripts, self.vip_manager,
                                      self.paths, self.words)
            if error is not None:
                self.say(_("Não foi possível mover os logs: {error}").format(error=error))
        if old is not None and self.world is old:
            self.world = world
            if old.name != world.name:
                self.load_scripts()  # os arquivos do VipMud acompanham o nome novo
        self.say(_("Mundo {name} salvo.").format(name=name))

    def _delete_form(self, world: World):
        answer = yield self.say(_("Excluir o mundo {name}?").format(name=world.name) + " " + _("(s/N)"))
        if answer.strip().lower() in YES:
            self.worlds.remove(world)
            self.say(_("Mundo {name} excluído.").format(name=world.name))
        else:
            self.say(_("Cancelado."))

    def show_help(self) -> None:
        """Mostra a lista de comandos, separada do que veio antes por uma linha em branco."""
        self.show("")
        self.show(_(HELP_TEXT))

    # ----- ciclo principal -----
    async def run(
        self,
        lines: "asyncio.Queue",
        host: Optional[str] = None,
        port: int = 4000,
        world_name: Optional[str] = None,
        tick: Callable[[], None] = lambda: None,
    ) -> None:
        """Consome as linhas digitadas até /sair ou até a entrada acabar (None)."""
        self.show(f"{app_name()} {__version__}. " + _("Digite /ajuda para ver os comandos."))
        self._loop = asyncio.get_event_loop()

        async def keep_going():
            while True:
                tick()
                if self.speech is not None:
                    self.speech.pump()
                self.player.pump()
                await asyncio.sleep(0.08)

        background = asyncio.ensure_future(keep_going())
        try:
            if host or world_name or self.worlds.default is not None:
                self.show_help()
            if host:
                await self.connect(host, port)
            elif world_name:
                await self._connect_command(world_name.split())
            elif self.worlds.default is not None:
                w = self.worlds.default
                await self.connect(w.host, w.port, w)
            else:
                self.list_worlds()
                self.show_help()
            while True:
                line = await lines.get()
                if line is None or not await self.handle_input(line):
                    break
                tick()  # esconde a digitação já, se a próxima pergunta é a senha
        finally:
            background.cancel()
            await self.disconnect()
            self.vip_manager.save_variables(force=True)
            self.stop_log()
            if self.speech is not None:
                self.speech.close()
            self.player.close()


class EchoControl:
    """Esconde o que é digitado quando o MUD pede senha. Só em terminais Unix."""

    def __init__(self, stream: TextIO) -> None:
        self.hidden = False
        self._saved = None
        try:
            import termios

            if stream.isatty():
                self._termios = termios
                self._fd = stream.fileno()
                self._saved = termios.tcgetattr(self._fd)
        except (ImportError, OSError, ValueError):
            pass

    def set_hidden(self, hidden: bool) -> None:
        """Esconde ou volta a mostrar o que se digita no terminal (para senhas)."""
        if self._saved is None or hidden == self.hidden:
            return
        attributes = list(self._saved)
        if hidden:
            attributes[3] &= ~self._termios.ECHO
        self._termios.tcsetattr(self._fd, self._termios.TCSANOW, attributes)
        self.hidden = hidden

    def restore(self) -> None:
        """Deixa o terminal mostrando a digitação de novo."""
        self.set_hidden(False)


def run(
    host: Optional[str] = None,
    port: int = 4000,
    encoding: Optional[str] = None,
    world: Optional[str] = None,
    speak: bool = False,
) -> None:
    """Roda o modo terminal até o jogador sair."""
    config = Config()
    set_language(config.ui.get("language", AUTO))
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    echo = EchoControl(sys.stdin)

    async def main() -> None:
        client = TerminalClient(config, WorldStore(), encoding=encoding, speak=speak,
                                colors=bool(config.ui.get("colors", False)) and sys.stdout.isatty())
        stores = (config, client.worlds, client.scripts, client.paths, client.words, client.vip_manager.library,
                  client.vip_manager.variables)
        for store in stores:
            if store.backup is not None:
                client.on_status(_("O arquivo {file} está com defeito e não foi carregado por completo. "
                                   "Uma cópia foi guardada em:\n{backup}").format(file=store.path.name,
                                                                                 backup=store.backup))
        loop = asyncio.get_event_loop()
        lines: asyncio.Queue = asyncio.Queue()

        def read_keyboard() -> None:
            try:
                for line in iter(sys.stdin.readline, ""):
                    loop.call_soon_threadsafe(lines.put_nowait, line.rstrip("\r\n"))
                loop.call_soon_threadsafe(lines.put_nowait, None)
            except (OSError, RuntimeError):
                pass  # o programa está fechando

        threading.Thread(target=read_keyboard, name="mud4all-keyboard", daemon=True).start()
        await client.run(lines, host, port, world, tick=lambda: echo.set_hidden(client.hide_input))

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    finally:
        echo.restore()
