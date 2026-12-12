"""Uma aba da janela principal: a conexão com um mundo, a saída e a linha de comando."""

from __future__ import annotations

import sys
import time
from collections import deque
from typing import TYPE_CHECKING

import wx

from .ansi import AnsiParser, Segment
from .completion import Completer, word_at
from .i18n import _
from .colors import FOCUS_COLORS, foreground
from .fonts import default_face
from .logs import SessionLog
from .reconnect import Reconnector
from .review import RecentLines
from .scripts import LoopGuard, TriggerResult, is_script, separator_of
from .session import CommandRunner, process_line, report_trigger_problems, script_tool
from .vip_ui import make_bridge
from .server_sounds import ServerSounds, parse_msp
from .sound import world_sounds_dir
from .telnet import TelnetConnection
from .walk import Walking
from .worlds import AutoLogin, World
from .wxutil import set_accessible_names

if TYPE_CHECKING:
    from .app import MainFrame


MAX_OUTPUT_CHARS = 500_000
FOCUS_BORDER = 3  # espessura da borda que mostra o campo com o foco
TRIM_TO_CHARS = 400_000
HISTORY_SIZE = 500
SEEN_LINES = 500  # linhas recebidas em que Ctrl+Espaço procura palavras
ENTRY_LINES = 3  # altura da linha de comando, em linhas de texto


def show_scrollbar(ctrl: wx.TextCtrl, dark: bool) -> None:
    """No macOS, deixa a barra de rolagem visível enquanto houver o que rolar.

    O padrão do sistema é a barra "sobreposta", que só aparece durante a rolagem.
    A barra acompanha o tema, e a horizontal só aparece com linha mais larga que a janela.
    """
    if sys.platform != "darwin":
        return
    try:
        import objc
        from AppKit import NSAppearance

        scroll_view = objc.objc_object(c_void_p=ctrl.GetHandle())
        scroll_view.setScrollerStyle_(0)  # NSScrollerStyleLegacy: fixa, não sobreposta
        scroll_view.setAutohidesScrollers_(True)  # some só quando não há o que rolar
        look = NSAppearance.appearanceNamed_("NSAppearanceNameDarkAqua" if dark else "NSAppearanceNameAqua")
        scroll_view.setAppearance_(look)
    except Exception:
        pass  # sem a barra fixa, a rolagem continua funcionando


class Session(wx.Panel):
    """Uma aba: um mundo, com sua conexão, saída, linha de comando e histórico."""

    def __init__(self, frame: "MainFrame", notebook: wx.Notebook, encoding: str) -> None:
        super().__init__(notebook)
        self.frame = frame
        self.speech = frame.speech
        self.config = frame.config
        # Estado fora do objeto wx: as respostas da rede podem chegar depois de a aba fechar.
        self._alive = {"alive": True}
        self.conn = TelnetConnection(
            on_line=self._later(self._on_line),
            on_status=self._later(self._on_status),
            encoding=encoding,
            on_gmcp=self._later(self._on_gmcp),
            on_prompt=self._later(lambda line: self._on_line(line, True)),
            on_lost=self._later(self._on_lost),
        )
        self.reconnector = Reconnector()
        self._retry_timer: wx.CallLater | None = None
        self._login_generation = 0  # invalida temporizadores de login de conexões anteriores
        self.gmcp: dict = {}  # último valor de cada pacote GMCP (para scripts na fase 2)
        self.server_sounds: ServerSounds | None = None  # sons pedidos pelo MUD, se o mundo permitir
        self.autologin: AutoLogin | None = None
        self.world: World | None = None
        self._color_runs: list = []  # (início, fim, cor) do texto colorido da saída, para refazer as cores
        self._mono = None  # a fonte em uso, para os estilos não a perderem
        self.host, self.port = "", 4000
        self.ansi = AnsiParser()
        self.history: list[str] = []
        self.history_pos = 0
        self.unread = False  # chegou texto enquanto a aba estava em segundo plano
        self.log: SessionLog | None = None
        self.log_enabled = True  # só para conexões sem mundo salvo; os salvos guardam em World.log
        self.loop_guard = LoopGuard()  # segura triggers em ciclo
        self.recent = RecentLines()  # para reler com Alt+1 a Alt+9
        self.seen: deque = deque(maxlen=SEEN_LINES)  # para completar palavras
        self.completer = Completer()
        self.vip = None  # interpretador dos scripts do VipMud desta aba
        self.vip_bridge = None
        self._scripts_world: str | None = None
        self.runner = CommandRunner(vip=lambda: self.vip, aliases=lambda: self.scripts("aliases"),
                                    send=self._send_typed, send_shown=self._send_shown,
                                    secret=lambda: self.conn.server_echo, status=self._on_status)
        self.walking = Walking(
            store=frame.paths, world=lambda: self.script_world, vip=lambda: self.vip, send=self.runner.run,
            connected=lambda: self.conn.connected, secret=lambda: self.conn.server_echo,
            safe=lambda: bool(self.config.data["walk"].get("safe", False)), status=self._on_status,
            schedule=lambda seconds, fn: wx.CallLater(max(int(seconds * 1000), 1), self._later(fn)),
            cancel=lambda timer: timer.Stop())
        self.runner.walk = self.walking

        self.output = self._make_output()
        # Linha de comando com algumas linhas de altura: Enter envia, Shift+Enter quebra a linha.
        # Sem TE_RICH2: no Windows, o campo rico guarda a cor em cada caractere, e depois de trocar de
        # tema o texto digitado continuava na cor antiga, igual à do fundo novo.
        self.entry = wx.TextCtrl(self, style=wx.TE_MULTILINE, name=_("Comando"))
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.output, 1, wx.EXPAND | wx.ALL, FOCUS_BORDER)
        sizer.Add(self.entry, 0, wx.EXPAND | wx.ALL, FOCUS_BORDER)
        self.SetSizer(sizer)
        self._watch_focus(self.entry)
        self.Bind(wx.EVT_PAINT, self._paint_focus)
        self.set_font_size(frame.font_size())

        self.entry.Bind(wx.EVT_KEY_DOWN, self._on_entry_key)
        self.apply_theme()
        self.load_scripts()

    def _make_output(self) -> wx.TextCtrl:
        style = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2
        if not self.config.ui.get("wrap", True):
            style |= wx.TE_DONTWRAP
        output = wx.TextCtrl(self, style=style, name=_("Saída do MUD"))
        output.Bind(wx.EVT_KEY_UP, self._on_output_key_up)
        self._watch_focus(output)
        return output

    # ----- indicador de foco -----
    def _watch_focus(self, ctrl: wx.TextCtrl) -> None:
        def changed(event):
            event.Skip()
            if self:  # a aba pode estar sendo fechada
                self.Refresh()

        ctrl.Bind(wx.EVT_SET_FOCUS, changed)
        ctrl.Bind(wx.EVT_KILL_FOCUS, changed)

    def _paint_focus(self, event) -> None:
        """Borda colorida em volta da saída ou da linha de comando, a que tiver o foco.

        A saída é somente leitura e não mostra cursor: sem a borda, não dá para ver
        que o foco está nela.
        """
        dc = wx.PaintDC(self)
        focused = wx.Window.FindFocus()
        for ctrl in (self.output, self.entry):
            if focused == ctrl:
                theme = self.config.ui.get("theme", "dark")
                dc.SetPen(wx.TRANSPARENT_PEN)
                dc.SetBrush(wx.Brush(wx.Colour(*FOCUS_COLORS.get(theme, FOCUS_COLORS["dark"]))))
                dc.DrawRectangle(ctrl.GetRect().Inflate(FOCUS_BORDER, FOCUS_BORDER))

    def rebuild_output(self) -> None:
        """Recria a saída com ou sem quebra de linha (o wx só define isso na criação).

        O texto é mantido; as cores do que já estava na janela voltam às do tema.
        """
        old = self.output
        had_focus = old.HasFocus()
        position = old.GetInsertionPoint()
        new = self._make_output()
        new.ChangeValue(old.GetValue())
        self.GetSizer().Replace(old, new)
        old.Destroy()
        self.output = new
        new.MoveBeforeInTabOrder(self.entry)
        self.set_font_size(self.frame.font_size())
        self.apply_theme()
        set_accessible_names(self)
        if had_focus:
            new.SetFocus()
            new.SetInsertionPoint(position)
        else:
            new.SetInsertionPointEnd()
            new.ShowPosition(new.GetLastPosition())

    def _later(self, fn):
        alive = self._alive

        def call(*args):
            wx.CallAfter(lambda: alive["alive"] and fn(*args))
        return call

    # ----- estado -----
    @property
    def active(self) -> bool:
        """True se esta é a aba escolhida."""
        return self.frame.session is self

    @property
    def title(self) -> str:
        """O nome da aba: o do mundo, o endereço ou "Sem conexão"."""
        if self.world and self.world.name:
            return self.world.name
        if self.host:
            return self.host
        return _("Sem conexão")

    @property
    def idle(self) -> bool:
        """Aba vazia, que pode ser usada pela próxima conexão."""
        return not self.host and not self.conn.connected

    @property
    def retrying(self) -> bool:
        """A conexão caiu e o programa vai tentar de novo."""
        return self.reconnector.retrying

    @property
    def script_world(self) -> str | None:
        """Mundo dono dos scripts desta aba; None = só os que valem para todos."""
        w = self.saved_world
        return w.name if w is not None else None

    def scripts(self, kind: str) -> list:
        """Os aliases, triggers ou keys (`kind`) que valem nesta aba."""
        return self.frame.scripts.active(kind, self.script_world)

    # ----- log -----
    @property
    def saved_world(self) -> World | None:
        """O mundo desta aba como está salvo agora, ou None se não for salvo."""
        return self.frame.worlds.find(self.world.name) if self.world and self.world.name else None

    @property
    def log_world(self) -> str:
        """Nome usado na pasta de logs: o do mundo ou, sem ele, o endereço."""
        return (self.world.name if self.world else "") or self.host

    @property
    def logging_on(self) -> bool:
        """True se o log desta aba está ligado."""
        w = self.saved_world
        return w.log if w is not None else self.log_enabled

    def start_log(self) -> None:
        """Começa um arquivo de log novo, se o mundo desta aba grava log."""
        self.stop_log()
        if not self.host or not self.logging_on:
            return
        w = self.world
        self.log = SessionLog(self.log_world, w.character if w else "", self.config.data["logs"],
                              secret=w.password if w else "")

    def stop_log(self) -> None:
        """Fecha o log atual, se houver."""
        if self.log is not None:
            self.log.close()
            self.log = None

    def close(self) -> None:
        """Desliga tudo o que é da aba (conexão, sons, scripts, log) antes de ela ser removida."""
        self._alive["alive"] = False
        self.walking.stop_walk(quiet=True)
        self._stop_retry()
        self._drop_autologin()
        self.stop_log()
        self.frame.sound.stop(owner=self)
        if self.vip is not None:
            self.vip_bridge.stop()
            self.vip.close()
        self.frame.net.submit(self.conn.disconnect())

    # ----- scripts do VipMud -----
    def load_scripts(self) -> None:
        """(Re)carrega os arquivos do VipMud que valem para o mundo desta aba."""
        keep = None
        if self.vip is not None:
            self.vip_bridge.stop()
            self.vip.close()
            if not self._scripts_world:
                keep = self.vip.locals
        self._scripts_world = self.script_world
        self.vip_bridge = make_bridge(self)
        self.vip = self.frame.vip.interpreter(self.vip_bridge, self._scripts_world, keep)
        self.vip_bridge.interp = self.vip
        broken = self.frame.vip.load_for(self.vip, self._scripts_world)
        if broken:
            self._on_status(_("Há erros nos scripts {files}: veja Scripts > Arquivos do VipMud.").format(
                files=", ".join(f.name for f in broken)))

    def _connected(self) -> None:
        self.reconnector.connected()
        self.vip.hook("OnConnect")


    def script_tool(self, action: str, value) -> None:
        """#record, #ok, #tab e os outros comandos de caminhos e palavras."""
        script_tool(action, value, walking=self.walking, words=self.frame.words, world=self.script_world,
                    set_safe=self.frame.set_safe_walk, show=self._on_status)

    # ----- palavras -----
    def complete_word(self) -> None:
        """Ctrl+Espaço: completa a palavra antes do cursor; de novo, passa à próxima."""
        if self.conn.server_echo:
            return
        position = self.entry.GetInsertionPoint()
        found = self.completer.complete(self.entry.GetRange(0, position),
                                        self.frame.words.words(self.script_world), self.seen)
        if found is None:
            self.speech.speak(_("Nenhuma palavra encontrada."), interrupt=True)
            return
        start = position - found.remove
        self.entry.Replace(start, position, found.insert)
        self.entry.SetInsertionPoint(start + len(found.insert))
        self.speech.speak(found.insert, interrupt=True)

    def save_word(self, ctrl: wx.TextCtrl) -> None:
        """Ctrl+Shift+Espaço: guarda a seleção ou a palavra no cursor."""
        if self.conn.server_echo:
            return
        word = ctrl.GetStringSelection().strip()
        if not word:
            ok, column, line = ctrl.PositionToXY(ctrl.GetInsertionPoint())
            word = word_at(ctrl.GetLineText(line), column) if ok else ""
        if word and self.frame.words.add(self.script_world, word):
            self.speech.speak(_("Palavra guardada: {word}").format(word=" ".join(word.split())), interrupt=True)
        else:
            self.speech.speak(_("Nenhuma palavra no cursor."), interrupt=True)

    def _typed_scripts(self) -> bool:
        return bool(self.config.data["scripts"].get("typed", False))

    # ----- conexão -----
    def connect(self, host: str, port: int, world: World | None = None) -> None:
        """Conecta a aba a um endereço, trocando os scripts se o mundo mudar."""
        self._stop_retry()
        self.walking.stop_walk(quiet=True)
        self.host, self.port, self.world = host, port, world
        if self.script_world != self._scripts_world:
            self.walking.cancel_record()  # o caminho começado era do outro mundo
            self.load_scripts()
        self.ansi.reset()
        self.frame.update_tab(self)
        self.start_log()
        self._start_autologin(world)
        self.start_server_sounds()
        conn = self.conn

        async def attempt():
            if await conn.connect(host, port):
                self._later(self._connected)()
        self.frame.net.submit(attempt())

    def reconnect(self) -> None:
        """Fecha a conexão desta aba (se houver) e conecta de novo ao mesmo mundo."""
        if not self.host:
            return
        self._stop_retry()
        self.ansi.reset()
        self.start_log()
        self._start_autologin(self.world)
        self.start_server_sounds()
        conn, host, port = self.conn, self.host, self.port

        async def again():
            if conn.connected:
                await conn.disconnect()
            if await conn.connect(host, port):
                self._later(self._connected)()
        self.frame.net.submit(again())

    def disconnect(self) -> None:
        """Desconecta a pedido do jogador e cancela as tentativas de reconexão."""
        was_retrying = self.retrying
        self.walking.stop_walk(quiet=True)
        self._stop_retry()
        self._drop_autologin()
        self.frame.sound.stop(owner=self)
        self.vip.hook("OnDisconnect")
        self.frame.net.submit(self.conn.disconnect())
        if was_retrying:
            self._on_status(_("Reconexão cancelada."))

    # ----- reconexão automática -----
    def _on_lost(self) -> None:
        """A conexão caiu sem o usuário pedir."""
        self.walking.stop_walk()
        self._drop_autologin()
        self.frame.sound.stop(owner=self)
        self.vip.hook("OnDisconnect")
        if self.config.ui.get("auto_reconnect", True):
            self._schedule_retry(self.reconnector.lost())

    def _schedule_retry(self, delay: int | None) -> None:
        if delay is None:
            if self.reconnector.attempts:
                self._on_status(_("Não foi possível reconectar. Use Reconectar para tentar de novo."))
            return
        self._on_status(_("Reconectando em {seconds} segundos.").format(seconds=delay))
        self._retry_timer = wx.CallLater(delay * 1000, self._later(self._retry))

    def _retry(self) -> None:
        self._retry_timer = None
        if not self.retrying or self.conn.connected:
            return
        conn, host, port = self.conn, self.host, self.port
        number = self.reconnector.attempts

        async def attempt():
            ok = await conn.connect(host, port)
            self._later(self._retry_done)(number, ok)
        self.frame.net.submit(attempt())

    def _retry_done(self, number: int, ok: bool) -> None:
        if not self.retrying or number != self.reconnector.attempts:
            return  # o usuário desconectou ou conectou por conta própria
        if not ok:
            self._schedule_retry(self.reconnector.failed())
            return
        self._connected()
        # Chega antes do primeiro texto do MUD: log novo e login automático começam agora.
        self.ansi.reset()
        self.start_log()
        self._start_autologin(self.world)
        self.start_server_sounds()
        self.frame.update_menu_state()

    def _stop_retry(self) -> None:
        if self._retry_timer is not None:
            self._retry_timer.Stop()
            self._retry_timer = None
        self.reconnector.reset()

    def cancel_retry(self) -> None:
        """A reconexão automática foi desligada no menu."""
        if self.retrying:
            self._stop_retry()
            self._on_status(_("Reconexão cancelada."))

    def set_encoding(self, name: str) -> None:
        """Troca a codificação da conexão, na thread da rede."""
        self.frame.net.call(self.conn.set_encoding, name)

    def _start_autologin(self, world: World | None) -> None:
        self._drop_autologin()
        if world and (world.character or world.password or world.commands):
            generation = self._login_generation

            def schedule(delay, fn):
                run = self._later(lambda: generation == self._login_generation and fn())
                wx.CallLater(int(delay * 1000), run)

            self.autologin = AutoLogin(world, world.password, self._send_auto, schedule)

    def _drop_autologin(self) -> None:
        self._login_generation += 1
        self.autologin = None

    def _send_auto(self, text: str, secret: bool) -> None:
        if not secret:
            self.append(text + "\n")
        self.frame.net.call(self.conn.send, text)

    # ----- texto recebido -----
    def _on_line(self, raw: str, is_prompt: bool = False) -> None:
        segments = self.ansi.parse(raw)  # sempre analisa, para manter o estado de cor
        text = "".join(seg.text for seg in segments)
        msp = parse_msp(text)
        if msp is not None:
            # Pedido de som do MUD: nunca aparece nem é falado, mesmo com os sons desligados.
            if self.server_sounds is not None:
                self.frame.sound.set_active(self.frame.session)
                self.server_sounds.msp(msp)
            return
        if self.autologin is not None:
            self.autologin.on_line(text, self.conn.server_echo)
            if self.autologin.state == "done":
                self.autologin = None
        line = process_line(text, [seg.style for seg in segments], scripts=self.scripts, guard=self.loop_guard,
                            gags=self.config.data.get("gags", []), vip=self.vip,
                            triggers_on=self.config.data["scripts"].get("triggers_on", True),
                            now=time.monotonic(), skip_blank=self.config.ui.get("skip_blank", True))
        if line.replaced:
            segments = [Segment(line.text)]
        if not line.hide:
            self._show_line(segments, line.text, is_prompt, silent=line.silent, spoken=line.spoken)
        self._apply_triggers(line.triggers)

    def _show_line(self, segments, text: str, is_prompt: bool, silent: bool, spoken: str | None = None) -> None:
        """Mostra uma linha recebida e, se não estiver silenciada, fala."""
        read_prompt = self.speech.settings.get("read_prompt", False)
        if not is_prompt or read_prompt:
            self.recent.add(text)
        self.seen.append(text)
        if self.config.ui.get("colors", False):
            theme = self.config.ui.get("theme", "dark")
            for seg in segments:
                self.append(seg.text, foreground(seg.style, theme))
            self.append("\n")
        else:
            self.append(text + "\n")
        if not self.active:
            # Aba em segundo plano: não fala, só marca que tem texto novo.
            if text.strip() and not self.unread:
                self.unread = True
                self.frame.update_tab(self)
            return
        if silent:
            return  # linha silenciada: aparece, mas não é falada
        # Prompt marcado pelo MUD (GA/EOR): aparece na tela, mas só é falado se o usuário quiser.
        if not is_prompt or read_prompt:
            self.speech.speak_incoming(text if spoken is None else spoken)

    def _apply_triggers(self, result: TriggerResult) -> None:
        """Executa o que os triggers pediram: som, fala e comandos."""
        report_trigger_problems(result, self._on_status, self.frame.scripts.save, self.runner)
        if result.stop_sounds:
            self.frame.sound.stop(owner=self)
        if self.active or self.config.data["sound"].get("background", True):
            for t in result.sounds:
                self.frame.play_sound(self, t)
        if self.active:
            for message in result.speak:
                self.speech.speak_incoming(message)
        self.runner.run_all(result.commands)

    def _send_typed(self, command: str) -> None:
        """Envia um comando da linha digitada (a linha já está na saída)."""
        self.reconnector.sent(command)
        self.frame.net.call(self.conn.send, command)

    def _send_shown(self, command: str) -> None:
        """Envia um comando gerado por script, mostrando-o na saída."""
        self.append(command + "\n")
        self._send_typed(command)

    def run_key(self, commands: list) -> None:
        """Comandos de uma key (podem usar aliases)."""
        scripts_only = all(is_script(c) for c in commands)
        if not self.conn.connected and not scripts_only:
            self.speech.speak(_("Não conectado."), interrupt=True)
            return
        if not self.conn.server_echo:
            self.runner.key(commands)

    def _on_gmcp(self, package: str, data) -> None:
        self.gmcp[package] = data
        if self.server_sounds is not None and package.lower().startswith("client.media."):
            self.frame.sound.set_active(self.frame.session)
            self.server_sounds.gmcp(package, data)

    # ----- sons pedidos pelo MUD -----
    def start_server_sounds(self) -> None:
        """Liga ou desliga os sons do MUD conforme o mundo salvo, avisando o servidor."""
        w = self.saved_world
        on = bool(w is not None and w.server_sounds)
        self.frame.net.call(self.conn.set_server_sounds, on)
        if not on:
            if self.server_sounds is not None:
                self.frame.sound.stop(owner=self)
            self.server_sounds = None
            return
        self.server_sounds = ServerSounds(
            self.frame.sound, self, world_sounds_dir(w.name),
            audible=lambda: self.active or self.config.data["sound"].get("background", True),
            on_missing=lambda: self._on_status(
                _("Este mundo pediu sons que não estão na pasta. Veja em Sons > Sons pedidos pelo MUD.")),
            downloader=self.frame.downloader_for(self),
        )

    def _on_status(self, msg: str) -> None:
        self.append(f"[{msg}]\n")
        if self.active:
            self.frame.SetStatusText(msg)
            self.speech.speak(msg)
        else:
            self.frame.SetStatusText(f"{self.title}: {msg}")
            self.speech.speak(f"{self.title}: {msg}")
        self.frame.update_menu_state()

    def append(self, text: str, color: tuple[int, int, int] | None = None) -> None:
        """Acrescenta texto à saída e ao log, sem tirar do lugar o cursor de quem está lendo."""
        if not text:
            return
        if self.log is not None and not self.log.write(text):
            error = self.log.error
            self.log = None  # avisa uma vez só e segue sem log
            wx.CallAfter(self._on_status, _("Não foi possível gravar o log: {error}").format(error=error))
        out = self.output
        reading = out.HasFocus()
        if reading:
            pos = out.GetInsertionPoint()
            sel = out.GetSelection()
        bg, fg = self.frame.theme_colors()
        start = out.GetLastPosition()
        out.AppendText(text)
        # A cor é aplicada no trecho já inserido: no macOS, o SetDefaultStyle é ignorado
        # quando o cursor não está no fim (quem estava lendo a saída ficava sem cores).
        style = wx.TextAttr(wx.Colour(*color) if color is not None else fg, bg)
        out.SetStyle(start, out.GetLastPosition(), style)
        if color is not None:
            self._color_runs.append((start, out.GetLastPosition(), color))
        if out.GetLastPosition() > MAX_OUTPUT_CHARS:
            cut = out.GetLastPosition() - TRIM_TO_CHARS
            out.Remove(0, cut)
            self._color_runs = [(max(a - cut, 0), b - cut, c) for a, b, c in self._color_runs if b > cut]
            if reading:
                pos = max(0, pos - cut)
                sel = (max(0, sel[0] - cut), max(0, sel[1] - cut))
        if reading:
            # Quem está lendo o histórico não perde o lugar.
            if sel[0] != sel[1]:
                out.SetSelection(*sel)
            else:
                out.SetInsertionPoint(pos)

    # ----- aparência -----
    def clear_output(self) -> None:
        """Apaga o texto da janela. O log não muda."""
        self.output.Clear()
        self._color_runs = []

    def apply_theme(self) -> None:
        """Aplica as cores do tema à aba."""
        bg, fg = self.frame.theme_colors()
        if self.config.ui.get("theme", "dark") == "light":
            self.SetBackgroundColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE))
        else:
            self.SetBackgroundColour(bg)
        for ctrl in (self.output, self.entry):
            ctrl.SetBackgroundColour(bg)
            ctrl.SetForegroundColour(fg)
            ctrl.SetDefaultStyle(wx.TextAttr(fg, bg))
        self.plain_colors()
        show_scrollbar(self.output, self.config.ui.get("theme", "dark") == "dark")
        self.Refresh()
        self.output.Refresh()
        self.entry.Refresh()

    def relabel(self) -> None:
        """Atualiza os nomes acessíveis depois que o idioma muda."""
        self.output.SetName(_("Saída do MUD"))
        self.entry.SetName(_("Comando"))

    def set_font_size(self, size: int) -> None:
        """Aplica a fonte escolhida no tamanho pedido à saída e à linha de comando."""
        info = wx.FontInfo(size).Family(wx.FONTFAMILY_TELETYPE)
        face = self.frame.font_face() or default_face(self.frame.mono_faces)
        if face:
            info = info.FaceName(face)
        mono = wx.Font(info)
        self._mono = mono
        self.output.SetFont(mono)
        self.entry.SetFont(mono)
        bg, fg = self.frame.theme_colors()
        attr = wx.TextAttr(fg, bg)
        attr.SetFont(mono)
        for ctrl in (self.output, self.entry):
            ctrl.SetDefaultStyle(attr)
        # O SetStyle troca o estilo todo do trecho (no GTK, apaga as cores): o texto volta às cores do
        # tema com a fonte nova, e os trechos coloridos recebem a cor de novo.
        self.output.SetStyle(0, self.output.GetLastPosition(), attr)
        self.entry.SetStyle(0, self.entry.GetLastPosition(), attr)
        for start, end, color in self._color_runs:
            run = wx.TextAttr(wx.Colour(*color), bg)
            run.SetFont(mono)
            self.output.SetStyle(start, end, run)
        lines = ENTRY_LINES
        height = self.entry.GetCharHeight() * lines + 12
        self.entry.SetMinSize(wx.Size(-1, height))
        self.Layout()

    def plain_colors(self) -> None:
        """Recolore todo o texto da saída e da linha de comando com as cores do tema."""
        bg, fg = self.frame.theme_colors()
        self._color_runs = []
        for ctrl in (self.output, self.entry):
            attr = wx.TextAttr(fg, bg)
            if self._mono is not None:
                attr.SetFont(self._mono)
            ctrl.SetStyle(0, ctrl.GetLastPosition(), attr)

    # ----- linha de comando -----
    def _send_entry(self) -> None:
        text = self.entry.GetValue().replace("\r\n", "\n").replace("\r", "\n")
        self.entry.Clear()
        self.speech.entered()  # a resposta não é cortada pelo eco do Enter no leitor de tela
        secret = self.conn.server_echo  # servidor pediu senha: não ecoar nem guardar
        if not secret and text and (not self.history or self.history[-1] != text):
            self.history.append(text)
            del self.history[:-HISTORY_SIZE]
        self.history_pos = len(self.history)
        # Várias linhas (Shift+Enter) viram vários comandos, na ordem.
        for line in text.split("\n"):
            if secret:
                self.frame.net.call(self.conn.send, line)  # a senha vai como foi digitada
                continue
            if line.strip() or not self.config.ui.get("skip_blank", True):
                self.append(line + "\n")  # a tela e o log guardam o que foi digitado
            self.runner.typed(line, separator_of(self.config.ui), self._typed_scripts())

    def _on_output_key_up(self, event) -> None:
        """Revisão da saída com voz própria, quando não está com o leitor de tela."""
        event.Skip()
        if self.speech.native("output"):
            return
        key = event.GetKeyCode()
        out = self.output
        ok, col, line_no = out.PositionToXY(out.GetInsertionPoint())
        if not ok:
            return
        if key in (wx.WXK_UP, wx.WXK_DOWN, wx.WXK_PAGEUP, wx.WXK_PAGEDOWN, wx.WXK_HOME, wx.WXK_END):
            line = out.GetLineText(line_no)
            self.speech.speak_as("output", line if line.strip() else _("em branco"), True)
        elif key in (wx.WXK_LEFT, wx.WXK_RIGHT):
            line = out.GetLineText(line_no)
            ch = line[col] if 0 <= col < len(line) else "\n"
            self.speech.speak_as("output", {" ": _("espaço"), "\n": _("fim da linha")}.get(ch, ch), True)

    def _on_entry_key(self, event) -> None:
        key = event.GetKeyCode()
        if key not in (wx.WXK_CONTROL, wx.WXK_RAW_CONTROL, wx.WXK_SHIFT, wx.WXK_ALT, wx.WXK_COMMAND):
            self.speech.on_typing()
        if key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            if event.ShiftDown():
                self.entry.WriteText("\n")  # Shift+Enter: nova linha no mesmo comando
            else:
                self._send_entry()
            return
        multiline = "\n" in self.entry.GetValue()
        if key in (wx.WXK_UP, wx.WXK_DOWN) and self.history and not multiline:
            step = -1 if key == wx.WXK_UP else 1
            self.history_pos = max(0, min(len(self.history), self.history_pos + step))
            value = self.history[self.history_pos] if self.history_pos < len(self.history) else ""
            self.entry.ChangeValue(value)
            self.entry.SetInsertionPointEnd()
            return
        event.Skip()
