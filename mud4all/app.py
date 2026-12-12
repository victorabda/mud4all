"""Janela principal: saída do MUD em cima, linha de comando embaixo.

Só controles nativos do wx, para que NVDA, JAWS, VoiceOver e Orca
leiam tudo sem configuração extra.
"""

from __future__ import annotations

import asyncio
import copy
import logging
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

import wx
import wx.adv  # importado antes do wx.App, senão o wx avisa de handlers de imagem duplicados

from . import __version__, updates
from .completion import WordStore
from .i18n import AUTO, LANGUAGES, _, app_name, get_language, set_language
from .colors import LIGHT_BACKGROUND, LIGHT_TEXT
from .config import Config
from .fonts import chosen_face, default_face, usable_faces, DEFAULT_FONT_SIZE, FONT_SIZES
from .help_ui import HelpDialog
from .logs import logs_dir, safe_name
from .netthread import NetThread
from .search import find_line, utf16_length
from .scripts import SEPARATORS, ScriptStore, Trigger, combo_problem, separator_of
from .session import rename_world_data
from .packs import PackError, describe, export_pack, install_pack, read_pack
from .scripts_ui import ExportDialog, ImportDialog, ScriptsDialog, TriggerDialog, combo_from_event
from .vip.manager import ScriptManager
from .vip.library import collect_vipmud_folder, import_sounds, sounds_folder_near
from .vip_ui import FilesDialog, ImportVipDialog, LinesDialog, VariablesDialog
from .downloads import Downloader
from .sound import EFFECT, MUSIC, SoundPlayer, sounds_dir, world_sounds_dir
from .speech import Speech, save_global_engines, use_global_engines, voiceover_refused_message
from .telnet import normalize_encoding
from .tools_ui import FinishPathDialog, PathsDialog, WordsDialog
from .walk import PathStore, Walking
from .worlds import World, WorldStore
from .wxutil import set_accessible_names, ICON_PATH, open_in_system
from .voices import MENU_LANGUAGES, SPEEDS, engine_label, speed_label, step_speed, group_by_language, pick_default
from .about_ui import AboutDialog
from .dialogs_ui import PreferencesDialog, SearchDialog, ServerSoundsDialog
from .speech_ui import GagsDialog, VoiceTypesDialog
from .worlds_ui import WorldDialog, WorldsDialog
from .session_ui import Session

log = logging.getLogger(__name__)


def load_icons() -> wx.IconBundle:
    """Ícone do programa em vários tamanhos, a partir do PNG de 512 px."""
    bundle = wx.IconBundle()
    if ICON_PATH.exists():
        image = wx.Image(str(ICON_PATH), wx.BITMAP_TYPE_PNG)
        for size in (16, 24, 32, 48, 64, 128, 256, 512):
            bundle.AddIcon(wx.Icon(image.Scale(size, size, wx.IMAGE_QUALITY_HIGH).ConvertToBitmap()))
    return bundle


THEMES = {
    "light": (wx.Colour(*LIGHT_BACKGROUND), wx.Colour(*LIGHT_TEXT)),  # creme bem leve, texto quase preto
    "dark": (wx.BLACK, wx.WHITE),  # fundo preto, letras brancas
}
ENCODING_LABELS = {"auto": "Automático", "utf-8": "UTF-8", "latin-1": "ISO-8859-1", "cp1252": "Windows-1252"}

APP_NAME = "MUD4all"
SOUND_VOLUMES = (100, 80, 60, 40, 20)
MUSIC_VOLUMES = tuple(range(100, 0, -10))
MUSIC_STEP = 10
MAX_TAB_SHORTCUTS = 9
ENGINE_CHECK_SECONDS = 2  # de quanto em quanto tempo o menu Fala vê se um leitor de tela abriu ou fechou


class MainFrame(wx.Frame):
    """A janela principal: menus, abas, atalhos globais e o que todas as abas dividem."""

    def __init__(self, host: str | None = None, port: int | None = None, encoding: str | None = None) -> None:
        super().__init__(None, title=app_name(), size=(900, 650))
        self.config = Config()
        self.encoding = encoding or self.config.ui.get("encoding", "auto")
        self.search_query = ""  # última busca, usada por F3
        self.speech = Speech(settings=self.config.speech)
        self.speech.on_refused = lambda: wx.CallAfter(self._voiceover_refused)
        self.net = NetThread()
        self.worlds = WorldStore()
        self.scripts = ScriptStore()
        self.paths = PathStore()  # caminhos gravados (speedwalk)
        self.words = WordStore()  # palavras guardadas para completar
        self.vip = ScriptManager()  # arquivos e variáveis dos scripts do VipMud
        self.sound = SoundPlayer(self.config.data["sound"],
                                 on_error=lambda error: wx.CallAfter(self._sound_problem, error))
        self._sound_errors: set[str] = set()  # cada problema de som é avisado uma vez
        self._downloaders: dict = {}  # um por mundo
        self._asking_download: set[str] = set()  # mundos que já perguntaram nesta execução
        self.last_host, self.last_port = host or "", port or 4000
        self.tab_ids = [wx.NewIdRef() for _number in range(MAX_TAB_SHORTCUTS)]
        self._skip_announce: Session | None = None
        self._closing = False
        self.mono_faces = usable_faces(wx.FontEnumerator.GetFacenames(fixedWidthOnly=True))

        self._set_app_icon()
        self.notebook = wx.Notebook(self, name=_("Mundos abertos"))
        self.notebook.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._on_tab_changed)
        for i, tab_id in enumerate(self.tab_ids):
            self.Bind(wx.EVT_MENU, lambda e, i=i: self.select_tab(i), id=tab_id)
        self._build_menu()
        self.CreateStatusBar()
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.speech_timer = wx.Timer(self)
        self._check_engines_at = 0.0
        self.Bind(wx.EVT_TIMER, self._on_timer, self.speech_timer)
        self.speech_timer.Start(80)

        self.new_session()
        engine = _("fala ativada") if self.speech.available else _("nenhum leitor de tela encontrado")
        self.session._on_status(f"{app_name()} {__version__}, {engine}.")
        if host:
            self._connect(host, port or 4000)
        elif self.worlds.default is not None:
            w = self.worlds.default
            self._connect(w.host, w.port, w)
        self._focus_entry()
        wx.CallAfter(self._warn_broken_files)
        if self.config.ui.get("check_updates", True):
            wx.CallLater(3000, self._check_updates)

    def _on_timer(self, event) -> None:
        self.speech.pump()
        self.sound.pump()
        self.vip.save_variables()
        if time.monotonic() >= self._check_engines_at:
            self._check_engines_at = time.monotonic() + ENGINE_CHECK_SECONDS
            self._update_engine_menu()

    def _update_engine_menu(self) -> None:
        """Um leitor de tela ligado ou fechado com o programa aberto entra no menu Fala ou sai dele."""
        if self.speech.engines() != self._menu_engines:
            self._fill_speech_menu()

    def _voiceover_refused(self) -> None:
        """O VoiceOver está ligado e não aceita a fala: avisa numa janela, que ele lê por conta própria."""
        if not self or self._closing:
            return
        msg = voiceover_refused_message() + " " + _("Ou escolha a voz do sistema em Fala, Motor de fala.")
        # A janela vem antes: escrever o aviso na saída tenta falá-lo, e o VoiceOver pode demorar a responder.
        title = _("O VoiceOver não está falando")
        wx.MessageBox(msg, title, wx.OK | wx.ICON_WARNING, self)
        if self.session is not None:
            self.session._on_status(msg)
        self.SetStatusText(title)  # o aviso inteiro não cabe na barra: fica na saída
        self._focus_entry()

    def _warn_broken_files(self) -> None:
        """Avisa que um arquivo de configuração estava com defeito e onde ficou a cópia."""
        for store in (self.config, self.worlds, self.scripts, self.paths, self.words, self.vip.library,
                      self.vip.variables):
            if store.backup is None:
                continue
            msg = _("O arquivo {file} está com defeito e não foi carregado por completo. "
                    "Uma cópia foi guardada em:\n{backup}").format(file=store.path.name, backup=store.backup)
            wx.MessageBox(msg, _("Arquivo com defeito"), wx.OK | wx.ICON_WARNING, self)
        self._focus_entry()

    # ----- abas -----
    @property
    def sessions(self) -> list[Session]:
        """As abas abertas, na ordem em que aparecem."""
        return [self.notebook.GetPage(i) for i in range(self.notebook.GetPageCount())]

    @property
    def session(self) -> Session | None:
        """A aba escolhida, ou None."""
        i = self.notebook.GetSelection()
        return self.notebook.GetPage(i) if i != wx.NOT_FOUND else None

    def new_session(self) -> Session:
        """Abre uma aba vazia e passa para ela."""
        s = Session(self, self.notebook, self.encoding)
        self._skip_announce = s  # aba nova: quem fala é o "Conectando..."
        self.notebook.AddPage(s, s.title, select=True)
        set_accessible_names(self)
        self.update_tab(s)
        return s

    def update_tab(self, s: Session) -> None:
        """Atualiza o título da aba, com um asterisco se houver texto não lido, e o menu das abas."""
        sessions = self.sessions
        if s not in sessions:
            return
        i = sessions.index(s)
        label = f"{i + 1}: {s.title}" + (" *" if s.unread else "")
        self.notebook.SetPageText(i, label)
        self._fill_tabs_menu()

    def select_tab(self, index: int) -> None:
        """Vai para a aba de índice `index` (a primeira é 0) e a anuncia."""
        self._skip_announce = None
        if index >= self.notebook.GetPageCount():
            self.speech.speak(_("Não há aba {number}").format(number=index + 1), interrupt=True)
            return
        if index == self.notebook.GetSelection():
            self._announce_tab()
        else:
            self.notebook.SetSelection(index)  # o evento de troca anuncia e põe o foco
        self._focus_entry()

    def _on_tab_changed(self, event) -> None:
        event.Skip()
        s = self.session
        if s is None or self._closing:
            return
        self.speech.silence()  # o texto da aba anterior não continua sendo lido
        old = event.GetOldSelection()
        if 0 <= old < self.notebook.GetPageCount() and self.notebook.GetPage(old) is not s:
            self.notebook.GetPage(old).vip.hook("SessionOff")
        s.vip.hook("SessionOn")
        if s.unread:
            s.unread = False
            self.update_tab(s)
        self.update_menu_state()
        self._activate_speech()
        self.sound.set_active(s)  # a música das outras abas fica muda
        wx.CallAfter(self._announce_tab)
        wx.CallAfter(self._focus_entry)

    def _announce_tab(self) -> None:
        s = self.session
        if s is None:
            return
        if self._skip_announce is s:
            self._skip_announce = None
            return
        number = self.notebook.GetSelection() + 1
        if s.idle:
            msg = _("Aba {number}, sem conexão").format(number=number)
        else:
            if s.conn.connected:
                state = _("conectado")
            else:
                state = _("reconectando") if s.retrying else _("desconectado")
            msg = _("Aba {number}, {title}, {state}").format(number=number, title=s.title, state=state)
        self.SetStatusText(msg)
        self.speech.speak(msg, interrupt=True)

    def close_tab(self) -> None:
        """Fecha a aba atual; a última é trocada por uma vazia."""
        s = self.session
        if s is None:
            return
        if self.notebook.GetPageCount() == 1:
            # A última aba não some: só desconecta e fica vazia.
            s.close()
            self.notebook.DeletePage(0)
            self.new_session()
            self.speech.speak(_("Aba fechada"), interrupt=True)
            self._focus_entry()
            return
        s.close()
        self._skip_announce = None
        self.notebook.DeletePage(self.notebook.GetSelection())  # dispara a troca de aba
        for other in self.sessions:
            self.update_tab(other)
        wx.CallAfter(self._focus_entry)

    def _preferences(self, focus_logs: bool = False) -> None:
        current = self.config.ui.get("language", AUTO)
        logs = self.config.data["logs"]
        numpad_key = bool(self.config.ui.get("numpad_speech_key", True))
        separator = separator_of(self.config.ui)
        typed = bool(self.config.data["scripts"].get("typed", False))
        with PreferencesDialog(self, current, self.font_size(), logs, focus_logs, numpad_key, separator,
                               typed) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                if dlg.typed_scripts.GetValue() != typed:
                    self.set_typed_scripts(dlg.typed_scripts.GetValue())
                if dlg.selected_separator() != separator:
                    self._set_separator(dlg.selected_separator())
                if dlg.numpad_key.GetValue() != numpad_key:
                    self.config.ui["numpad_speech_key"] = dlg.numpad_key.GetValue()
                    self.config.save()
                chosen = dlg.selected_logs()
                if any(logs.get(key) != value for key, value in chosen.items()):
                    logs.update(chosen)  # o mesmo dicionário que os logs abertos leem
                    self.config.save()
                    self.speech.speak(_("Opções dos logs salvas."), interrupt=True)
                if dlg.selected_font_size() != self.font_size():
                    self._set_font_size(dlg.selected_font_size())
                if dlg.selected_language() != current:
                    self.config.ui["language"] = dlg.selected_language()
                    self.config.save()
                    set_language(dlg.selected_language())
                    self._relabel()
                    self.speech.speak(_("Idioma: {name}").format(name=LANGUAGES[get_language()]), interrupt=True)
        self._focus_entry()

    def _relabel(self) -> None:
        """Troca o idioma da janela na hora: título, menus, abas e nomes dos campos."""
        self.SetTitle(app_name())
        self._build_menu()
        self.update_menu_state()
        for s in self.sessions:
            s.relabel()
            self.update_tab(s)
        self.notebook.SetName(_("Mundos abertos"))
        set_accessible_names(self)

    def _show_about(self) -> None:
        with AboutDialog(self) as dlg:
            dlg.ShowModal()
        self.speech.silence()  # fechou no meio da leitura
        self._focus_entry()

    def _show_help(self, topic: str = "start") -> None:
        with HelpDialog(self, topic, lambda message: self.speech.speak(message, interrupt=True)) as dlg:
            dlg.ShowModal()
        self._focus_entry()

    # ----- versão nova -----
    def _toggle_check_updates(self) -> None:
        on = not self.config.ui.get("check_updates", True)
        self.config.ui["check_updates"] = on
        self.config.save()
        self.item_check_updates.Check(on)
        self._announce(_("Aviso de versão nova ligado.") if on else _("Aviso de versão nova desligado."))

    def _check_updates(self, manual: bool = False) -> None:
        """Consulta em segundo plano. Ao abrir o programa, só fala se houver novidade."""
        if manual:
            self._announce(_("Verificando se há versão nova..."))

        def work() -> None:
            try:
                release, failed = updates.check(), False
            except updates.UpdateError as e:
                logging.getLogger(__name__).info("Não foi possível verificar a versão: %s", e)
                release, failed = None, True
            if not self._closing:
                wx.CallAfter(self._updates_checked, release, failed, manual)

        threading.Thread(target=work, name="mud4all-update", daemon=True).start()

    def _updates_checked(self, release, failed: bool, manual: bool) -> None:
        if not self or self._closing:
            return
        if not manual:
            # Sem janela que roube o foco: só um aviso na saída, que é falado.
            if release is not None and self.session is not None:
                self.session._on_status(_(
                    "Há uma versão nova do MUD4all: {version}. Para baixar, use Ajuda, Verificar se há versão nova."
                ).format(version=release.version))
            return
        title = _("Versão nova")
        if release is not None:
            question = _("Há uma versão nova do MUD4all: {version}. Você usa a {current}. Abrir a página para baixar?")
            answer = wx.MessageBox(question.format(version=release.version, current=__version__), title,
                                   wx.YES_NO | wx.ICON_INFORMATION, self)
            if answer == wx.YES:
                wx.LaunchDefaultBrowser(release.url)
        elif failed:
            wx.MessageBox(_("Não foi possível verificar se há versão nova. Confira a internet e tente de novo."),
                          title, wx.OK | wx.ICON_WARNING, self)
        else:
            wx.MessageBox(_("Você já tem a versão mais recente ({current}).").format(current=__version__),
                          title, wx.OK | wx.ICON_INFORMATION, self)
        self._focus_entry()

    def _focus_entry(self) -> None:
        s = self.session
        if s is not None:
            s.entry.SetFocus()

    # ----- menu -----
    def _build_menu(self) -> None:
        bar = wx.MenuBar()
        mac = sys.platform == "darwin"
        # Preferências e Sair: no Windows e no Linux ficam no menu Início. No macOS, o lugar deles é o
        # menu do app (MUD4all, ao lado da maçã), para onde o wx os leva sozinho, de onde quer que estejam.
        if not mac:
            start = wx.Menu()
            item_prefs = start.Append(wx.ID_PREFERENCES, _("&Preferências...\tCtrl+,"))
            start.AppendSeparator()
            item_quit = start.Append(wx.ID_EXIT, _("&Sair\tCtrl+Q"))
            bar.Append(start, _("&Início"))
        m = wx.Menu()
        item_connect = m.Append(wx.ID_ANY, _("&Mundos...\tCtrl+Shift+C"))
        item_quick = m.Append(wx.ID_ANY, _("Conexão &rápida...\tCtrl+Shift+R"))
        # "Ctrl" no wx vira Cmd no macOS.
        self.item_reconnect = m.Append(wx.ID_ANY, _("R&econectar\tCtrl+R"))
        self.item_reconnect.Enable(False)
        item_disc = m.Append(wx.ID_ANY, _("&Desconectar"))
        self.item_auto_reconnect = self._menu_item(
            m, _("Reconectar &automaticamente"), self._toggle_auto_reconnect, wx.ITEM_CHECK,
            bool(self.config.ui.get("auto_reconnect", True)))
        # Só vale para uma conexão rápida: o mundo ainda não está salvo.
        self.item_save_world = m.Append(wx.ID_ANY, _("&Salvar mundo..."))
        self.item_save_world.Enable(False)
        if mac:
            item_prefs = m.Append(wx.ID_PREFERENCES, _("&Preferências...\tCtrl+,"))
            item_quit = m.Append(wx.ID_EXIT, _("&Sair\tCtrl+Q"))
        bar.Append(m, _("&Conexão"))
        self.speech_menu = wx.Menu()
        bar.Append(self.speech_menu, _("&Fala"))
        # Exibição: Codificação, Cores do MUD, Fonte, Tamanho do texto e Tema (em ordem alfabética);
        # no final, Ignorar linhas em branco, Quebrar linhas longas e, por último, Limpar a janela.
        view = wx.Menu()
        enc = wx.Menu()
        current_enc = normalize_encoding(self.encoding)
        self._menu_item(enc, _("&Automático (combinar com o servidor)"), lambda: self._set_encoding("auto"),
                        wx.ITEM_RADIO, current_enc == "auto")
        self._menu_item(enc, "&ISO-8859-1", lambda: self._set_encoding("iso-8859-1"), wx.ITEM_RADIO,
                        current_enc == "latin-1")
        self._menu_item(enc, "&UTF-8", lambda: self._set_encoding("utf-8"), wx.ITEM_RADIO,
                        current_enc == "utf-8")
        view.AppendSubMenu(enc, _("C&odificação"))
        colors = wx.Menu()
        self._menu_item(colors, _("&Desligadas"), lambda: self._set_colors(False), wx.ITEM_RADIO,
                        not self.config.ui.get("colors", False))
        self._menu_item(colors, _("&Ligadas"), lambda: self._set_colors(True), wx.ITEM_RADIO,
                        bool(self.config.ui.get("colors", False)))
        view.AppendSubMenu(colors, _("&Cores do MUD"))
        font_menu = wx.Menu()
        face = self.font_face()
        default = default_face(self.mono_faces)
        label = _("&Padrão ({font})").format(font=default) if default else _("&Padrão do sistema")
        # A fonte padrão só aparece no primeiro item; quem a tinha escolhido pelo nome vê esse marcado.
        self._menu_item(font_menu, label, lambda: self._set_font_face(""),
                        wx.ITEM_RADIO, face in ("", default))
        for name in (n for n in self.mono_faces if n != default):
            self._menu_item(font_menu, name.replace("&", "&&"), lambda n=name: self._set_font_face(n),
                            wx.ITEM_RADIO, name == face)
        view.AppendSubMenu(font_menu, _("&Fonte"))
        size_menu = wx.Menu()
        self._menu_item(size_menu, _("&Padrão ({size} pontos)").format(size=DEFAULT_FONT_SIZE),
                        lambda: self._set_font_size(DEFAULT_FONT_SIZE))
        # Atalhos tratados em _on_char_hook (Cmd/Ctrl com + e -), que funcionam em qualquer teclado.
        mod = "Cmd" if sys.platform == "darwin" else "Ctrl"
        self._menu_item(size_menu, _("&Aumentar ({mod} +)").format(mod=mod), lambda: self._step_font_size(1))
        self._menu_item(size_menu, _("&Diminuir ({mod} -)").format(mod=mod), lambda: self._step_font_size(-1))
        view.AppendSubMenu(size_menu, _("Tamanho do te&xto"))
        theme = wx.Menu()
        current = self.config.ui.get("theme", "dark")
        self._menu_item(theme, _("&Claro"), lambda: self._set_theme("light"), wx.ITEM_RADIO, current == "light")
        self._menu_item(theme, _("&Escuro"), lambda: self._set_theme("dark"),
                        wx.ITEM_RADIO, current == "dark")
        view.AppendSubMenu(theme, _("&Tema"))
        self._menu_item(view, _("&Ignorar linhas em branco"), self._toggle_skip_blank, wx.ITEM_CHECK,
                        bool(self.config.ui.get("skip_blank", True)))
        self._menu_item(view, _("&Quebrar linhas longas"), self._toggle_wrap, wx.ITEM_CHECK,
                        bool(self.config.ui.get("wrap", True)))
        self._menu_item(view, _("&Limpar a janela\tCtrl+L"), self._clear_output)
        bar.Append(view, _("E&xibição"))
        logs_menu = wx.Menu()
        self._menu_item(logs_menu, _("&Buscar na tela...\tCtrl+F"), self._search)
        self._menu_item(logs_menu, _("Buscar a&nterior\tF3"), lambda: self._search_again(older=True))
        self._menu_item(logs_menu, _("Buscar &seguinte\tShift+F3"), lambda: self._search_again(older=False))
        logs_menu.AppendSeparator()
        self.item_log = self._menu_item(logs_menu, _("&Gravar log deste mundo"), self._toggle_log, wx.ITEM_CHECK)
        self.item_current_log = self._menu_item(logs_menu, _("Abrir o log &atual"), self._open_current_log)
        self.item_world_logs = self._menu_item(logs_menu, _("Abrir a pasta de logs deste &mundo"),
                                               self._open_world_logs)
        self._menu_item(logs_menu, _("Abrir a pasta de &todos os logs"), lambda: self._open_log_path(logs_dir()))
        logs_menu.AppendSeparator()
        self._menu_item(logs_menu, _("&Opções dos logs..."), lambda: self._preferences(focus_logs=True))
        for item in (self.item_log, self.item_current_log, self.item_world_logs):
            item.Enable(False)
        bar.Append(logs_menu, _("&Logs"))
        bar.Append(self._scripts_menu(), _("&Scripts"))
        bar.Append(self._sounds_menu(), _("So&ns"))
        self.tabs_menu = wx.Menu()
        bar.Append(self.tabs_menu, _("&Abas"))
        help_menu = wx.Menu()
        self._menu_item(help_menu, _("&Como usar o MUD4all...\tCtrl+Shift+H"), self._show_help)
        self._menu_item(help_menu, _("&Atalhos de teclado..."), lambda: self._show_help("shortcuts"))
        help_menu.AppendSeparator()
        self._menu_item(help_menu, _("&Verificar se há versão nova"), lambda: self._check_updates(manual=True))
        self.item_check_updates = self._menu_item(
            help_menu, _("A&visar sobre versão nova ao abrir"), self._toggle_check_updates, wx.ITEM_CHECK,
            bool(self.config.ui.get("check_updates", True)))
        help_menu.AppendSeparator()
        # Sobre é sempre o último item da Ajuda. No macOS há também o do menu do app: o item com
        # wx.ID_ABOUT é levado para lá, e por isso o da Ajuda usa outro número.
        if mac:
            app_about = help_menu.Append(wx.ID_ABOUT, _("Sobre o {app}").format(app=app_name()))
            self.Bind(wx.EVT_MENU, lambda e: self._show_about(), app_about)
        item_about = help_menu.Append(wx.ID_ANY if mac else wx.ID_ABOUT, _("&Sobre o {app}").format(app=app_name()))
        bar.Append(help_menu, _("A&juda"))
        self.SetMenuBar(bar)
        self.Bind(wx.EVT_MENU, lambda e: self._show_about(), item_about)
        self.Bind(wx.EVT_MENU, lambda e: self._open_worlds(), item_connect)
        self.Bind(wx.EVT_MENU, lambda e: self._quick_connect(), item_quick)
        self.Bind(wx.EVT_MENU, lambda e: self._reconnect(), self.item_reconnect)
        self.Bind(wx.EVT_MENU, lambda e: self._disconnect(), item_disc)
        self.Bind(wx.EVT_MENU, lambda e: self._save_world(), self.item_save_world)
        self.Bind(wx.EVT_MENU, lambda e: self.Close(), item_quit)
        self.Bind(wx.EVT_MENU, lambda e: self._preferences(), item_prefs)
        self._fill_speech_menu()

    def _scripts_menu(self) -> wx.Menu:
        menu = wx.Menu()
        self._menu_item(menu, _("&Aliases..."), lambda: self._open_scripts("aliases"))
        self._menu_item(menu, _("&Triggers..."), lambda: self._open_scripts("triggers"))
        self._menu_item(menu, _("&Keys..."), lambda: self._open_scripts("keys"))
        self._menu_item(menu, _("Novo trigger com a última &linha...\tCtrl+T"), self._trigger_from_line)
        menu.AppendSeparator()
        menu.AppendSubMenu(self._paths_menu(), _("&Caminhos (speedwalk)"))
        self._menu_item(menu, _("Palavras g&uardadas..."), self._edit_words)
        menu.AppendSeparator()
        self._menu_item(menu, _("E&xportar scripts e sons..."), self._export_pack)
        self._menu_item(menu, _("&Importar scripts e sons..."), self._import_pack)
        menu.AppendSeparator()
        self._menu_item(menu, _("Importar arquivos do &VipMud..."), lambda: self._import_vip(folder=False))
        self._menu_item(menu, _("Importar pasta do Vip&Mud..."), lambda: self._import_vip(folder=True))
        self._menu_item(menu, _("Ar&quivos do VipMud..."), self._vip_files)
        self._menu_item(menu, _("Va&riáveis dos scripts..."), self._vip_variables)
        menu.AppendSeparator()
        self.item_triggers = self._menu_item(
            menu, _("Triggers li&gados\tCtrl+Shift+T"), self._toggle_triggers, wx.ITEM_CHECK,
            bool(self.config.data["scripts"].get("triggers_on", True)))
        self._menu_item(menu, _("&Parar scripts\tCtrl+Shift+X"), self.stop_scripts)
        # As mesmas três opções das Preferências, com a atual no título.
        separators = wx.Menu()
        current = separator_of(self.config.ui)
        self.separator_items = {
            value: self._menu_item(separators, value or _("Desligado"), lambda v=value: self._set_separator(v),
                                   wx.ITEM_RADIO, value == current)
            for value in ("", *SEPARATORS)
        }
        self.item_separator = menu.AppendSubMenu(separators, self._separator_label())
        return menu

    def _paths_menu(self) -> wx.Menu:
        menu = wx.Menu()
        self._menu_item(menu, _("&Começar a gravar"), lambda: self._walking(lambda w: w.record()))
        self._menu_item(menu, _("&Terminar a gravação..."), self._finish_recording)
        self._menu_item(menu, _("&Apagar o último passo"), lambda: self._walking(self._erase_step))
        self._menu_item(menu, _("Ca&ncelar a gravação"), lambda: self._walking(lambda w: w.cancel_record()))
        menu.AppendSeparator()
        self._menu_item(menu, _("Pa&usar"), lambda: self._walking(lambda w: w.pause()))
        self._menu_item(menu, _("Co&ntinuar"), lambda: self._walking(lambda w: w.unpause()))
        self._menu_item(menu, _("&Parar a caminhada"), lambda: self._walking(self._stop_walk))
        self.item_safe_walk = self._menu_item(
            menu, _("Caminhada &segura (espera o #ok)"),
            lambda: self.set_safe_walk(not self.config.data["walk"].get("safe", False)), wx.ITEM_CHECK,
            bool(self.config.data["walk"].get("safe", False)))
        menu.AppendSeparator()
        self._menu_item(menu, _("&Meus caminhos..."), self._edit_paths)
        return menu

    def _walking(self, action) -> None:
        s = self.session
        if s is not None:
            action(s.walking)

    def _erase_step(self, walking: Walking) -> None:
        if walking.recording:
            walking.erase()
        else:
            walking.status(_("Não está gravando."))

    def _stop_walk(self, walking: Walking) -> None:
        if not walking.stop_walk():
            walking.status(_("Nenhuma caminhada em andamento."))

    def _finish_recording(self) -> None:
        s = self.session
        if s is None:
            return
        walking = s.walking
        if not walking.recording or not walking.recorded:
            walking.status(_("Nenhum passo para gravar.") if walking.recording else _("Não está gravando."))
            return
        with FinishPathDialog(self, len(walking.recorded)) as dlg:
            while dlg.ShowModal() == wx.ID_OK:
                name = dlg.name.GetValue().strip().lstrip(".")
                other = self.paths.find(s.script_world, name)
                if other is None or wx.MessageBox(
                    _("Já existe o caminho {name}. Substituir?").format(name=other), _("Caminho"),
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self,
                ) == wx.YES:
                    walking.end_record(name, dlg.shorten.GetValue(), dlg.directions.GetValue())
                    break
        self._focus_entry()

    def set_safe_walk(self, on: bool) -> None:
        """Liga ou desliga a caminhada segura, grava a escolha e a anuncia."""
        self.config.data["walk"]["safe"] = on
        self.config.save()
        self.item_safe_walk.Check(on)
        self._announce(_("Caminhada segura ligada: o próximo passo espera o #ok.") if on
                       else _("Caminhada segura desligada."))

    def _edit_paths(self) -> None:
        s = self.session
        with PathsDialog(self, self.paths, s.script_world if s else None, self._speak_now) as dlg:
            dlg.ShowModal()
        self._focus_entry()

    def _edit_words(self) -> None:
        s = self.session
        with WordsDialog(self, self.words, s.script_world if s else None, self._speak_now) as dlg:
            dlg.ShowModal()
        self._focus_entry()

    def _word_key(self, event) -> bool:
        """Ctrl+Espaço completa e Ctrl+Shift+Espaço guarda a palavra (no macOS, com Option)."""
        s = self.session
        if sys.platform == "darwin":  # Cmd+Espaço é do Spotlight
            held = event.AltDown() and not (event.CmdDown() or event.RawControlDown())
        else:
            held = event.ControlDown() and not event.AltDown()
        focused = wx.Window.FindFocus()
        if not held or s is None or focused not in (s.entry, s.output):
            return False
        if event.ShiftDown():
            s.save_word(focused)
        elif focused is s.entry:
            s.complete_word()
        else:
            return False
        return True

    def _sounds_menu(self) -> wx.Menu:
        menu = wx.Menu()
        sound = self.config.data["sound"]
        self.item_mute = self._menu_item(menu, _("&Silenciar os sons"), self._toggle_mute, wx.ITEM_CHECK,
                                         not sound.get("on", True))
        volume = wx.Menu()
        for value in SOUND_VOLUMES:
            self._menu_item(volume, f"{value}%", lambda v=value: self._set_volume(v), wx.ITEM_RADIO,
                            sound.get("volume", 100) == value)
        menu.AppendSubMenu(volume, _("Volume dos &efeitos"))
        music = wx.Menu()
        current = sound.get("music_volume", 50)
        self.music_items = {
            value: self._menu_item(music, f"{value}%", lambda v=value: self._set_music_volume(v),
                                   wx.ITEM_RADIO, current == value)
            for value in MUSIC_VOLUMES
        }
        # Alt+PageUp e Alt+PageDown são tratados em _on_char_hook.
        keys = "Option" if sys.platform == "darwin" else "Alt"
        menu.AppendSubMenu(music, _("Volume da &música ({keys}+PageUp e PageDown)").format(keys=keys))
        menu.AppendSeparator()
        self._menu_item(menu, _("Parar a m&úsica\tCtrl+Shift+M"), self._stop_music)
        self._menu_item(menu, _("Pa&rar os sons\tCtrl+Shift+S"), self._stop_sounds)
        menu.AppendSeparator()
        self._menu_item(menu, _("Tocar sons das abas em segundo &plano"), self._toggle_background_sound,
                        wx.ITEM_CHECK, bool(sound.get("background", True)))
        self._menu_item(menu, _("Abrir a pasta de s&ons"), self._open_sounds_folder)
        menu.AppendSeparator()
        self._menu_item(menu, _("Sons pe&didos pelo MUD..."), self._show_server_sounds)
        return menu

    def downloader_for(self, session: "Session"):
        """Quem baixa os sons que faltam para esta aba, conforme a escolha do mundo (lida a cada pedido)."""
        alive = session._alive

        def download(name: str, base: str, extension: str, done, failed=lambda: None) -> bool:
            w = session.saved_world
            if w is None or w.download_sounds == "no":
                return False
            if w.download_sounds != "yes":
                if w.name not in self._asking_download:
                    self._asking_download.add(w.name)
                    wx.CallAfter(self._confirm_download, w.name, base)
                return False
            downloader = self._downloaders.get(w.name)
            if downloader is None:
                downloader = Downloader(world_sounds_dir(w.name), self.sound.check, deliver=wx.CallAfter)
                self._downloaders[w.name] = downloader
            return downloader(name, base, extension, lambda: alive["alive"] and done(),
                              lambda: alive["alive"] and failed())
        return download

    def _confirm_download(self, world_name: str, base: str) -> None:
        """Primeira vez que um mundo quer baixar sons: o jogador decide, e a resposta fica no mundo."""
        w = self.worlds.find(world_name)
        if not self or w is None or w.download_sounds != "ask":
            return
        host = urlsplit(base).netloc or base
        dlg = wx.MessageDialog(self, _("{world} quer baixar os sons que faltam, do endereço {host}. Os arquivos "
                                       "ficam na pasta de sons deste mundo.\n\nBaixar os sons deste mundo?").format(
                                           world=world_name, host=host),
                               _("Baixar sons"), wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION)
        dlg.SetYesNoLabels(_("&Baixar"), _("&Não baixar"))
        allowed = dlg.ShowModal() == wx.ID_YES
        dlg.Destroy()
        w.download_sounds = "yes" if allowed else "no"
        self.worlds.save()
        self._announce(_("Sons deste mundo serão baixados. Dá para mudar em Conexão > Mundos > Editar.") if allowed
                       else _("Sons deste mundo não serão baixados. Dá para mudar em Conexão > Mundos > Editar."))
        self._focus_entry()

    def _show_server_sounds(self) -> None:
        s = self.session
        w = s.saved_world if s is not None else None
        if w is None:
            wx.MessageBox(_("Os sons do MUD funcionam com mundos salvos. Salve este mundo em Conexão > Mundos."),
                          _("Sons pedidos pelo MUD"), wx.OK | wx.ICON_INFORMATION, self)
        elif not w.server_sounds:
            wx.MessageBox(_("Os sons enviados pelo MUD estão desligados em {name}. "
                            "Ligue em Conexão > Mundos > Editar.").format(name=w.name),
                          _("Sons pedidos pelo MUD"), wx.OK | wx.ICON_INFORMATION, self)
        else:
            history = list(s.server_sounds.history) if s.server_sounds is not None else []
            with ServerSoundsDialog(self, w.name, history, world_sounds_dir(w.name)) as dlg:
                dlg.ShowModal()
        self._focus_entry()

    def _set_music_volume(self, value: int) -> None:
        value = max(MUSIC_VOLUMES[-1], min(value, MUSIC_VOLUMES[0]))
        self.sound.set_music_volume(value)
        self.config.save()
        if value in self.music_items:
            self.music_items[value].Check(True)
        self._announce(_("Volume da música: {value}%").format(value=value))

    def _stop_music(self) -> None:
        stopped = self.sound.stop(kind=MUSIC, owner=self.session)
        self._announce(_("Música parada") if stopped else _("Nenhuma música tocando"))

    def _stop_sounds(self) -> None:
        self.sound.stop()
        self._announce(_("Sons parados"))

    def _open_sounds_folder(self) -> None:
        open_in_system(self, sounds_dir(), _("Som"))

    def _sound_problem(self, error: str) -> None:
        """Problema descoberto ao carregar um som; cada um é avisado uma vez."""
        if not self or error in self._sound_errors:
            return
        self._sound_errors.add(error)
        self._announce(_("Não foi possível tocar o som: {error}").format(error=error))

    def _open_scripts(self, kind: str) -> None:
        s = self.session
        with ScriptsDialog(self, kind, self.scripts, s.script_world if s else None, self.sound,
                           lambda text: self.speech.speak(text, interrupt=True),
                           bool(self.config.ui.get("numpad_speech_key", True))) as dlg:
            dlg.ShowModal()
        self._focus_entry()

    def _trigger_from_line(self) -> None:
        """Abre um trigger novo com a última linha recebida (a mesma do Alt+1) já escrita."""
        s = self.session
        line = s.recent.get(1) if s is not None else None
        if not line:
            self._announce(_("Ainda não chegou nenhuma linha."))
            return
        world = s.script_world
        with TriggerDialog(self, self.scripts, item=Trigger("", line), scope=world, world=world, original=None,
                           player=self.sound, speak=lambda text: self.speech.speak(text, interrupt=True),
                           from_line=line) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                self.scripts.put("triggers", dlg.item, dlg.scope())
                self._announce(_("Trigger salvo."))
        self._focus_entry()

    # ----- pacotes -----
    def _export_pack(self) -> None:
        s = self.session
        world = s.script_world if s is not None else None
        with ExportDialog(self, world) as dlg:
            items = dlg.items(self.scripts) if dlg.ShowModal() == wx.ID_OK else None
        if items is not None and not any(items.values()):
            self._announce(_("Não há nada para exportar."))
            items = None
        if items is not None:
            name = safe_name(world or "mud4all") + "-scripts.zip"
            with wx.FileDialog(self, _("Salvar o pacote"), defaultFile=name, wildcard=_("Pacote") + " (*.zip)|*.zip",
                               style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as files:
                if files.ShowModal() == wx.ID_OK:
                    target = Path(files.GetPath())
                    if target.suffix.lower() != ".zip":
                        target = target.with_name(target.name + ".zip")
                    try:
                        missing = export_pack(target, items)
                    except OSError as e:
                        wx.MessageBox(_("Não foi possível salvar o pacote: {error}").format(error=e),
                                      _("Exportar"), wx.OK | wx.ICON_WARNING, self)
                    else:
                        message = _("Pacote salvo: {name}.").format(name=target.name)
                        if missing:
                            message += " " + _("Sons que não foram achados: {names}.").format(names=", ".join(missing))
                        self._announce(message)
        self._focus_entry()

    def _import_pack(self) -> None:
        s = self.session
        world = s.script_world if s is not None else None
        with wx.FileDialog(self, _("Escolher o pacote"), wildcard=_("Pacote") + " (*.zip)|*.zip",
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as files:
            path = Path(files.GetPath()) if files.ShowModal() == wx.ID_OK else None
        if path is not None:
            try:
                pack = read_pack(path)
                if pack.empty:
                    raise PackError(_("O pacote está vazio."))
            except PackError as e:
                wx.MessageBox(str(e), _("Importar"), wx.OK | wx.ICON_WARNING, self)
            else:
                with ImportDialog(self, describe(pack), len(pack.ignored), world) as dlg:
                    if dlg.ShowModal() == wx.ID_OK:
                        try:
                            result = install_pack(pack, self.scripts, dlg.target(), dlg.replace.GetValue())
                        except OSError as e:
                            wx.MessageBox(_("Não foi possível importar: {error}").format(error=e),
                                          _("Importar"), wx.OK | wx.ICON_WARNING, self)
                        else:
                            self._announce(_("Importados: {added}. Substituídos: {replaced}. "
                                             "Mantidos os que já existiam: {kept}.").format(
                                added=result.added, replaced=result.replaced, kept=result.kept))
        self._focus_entry()

    # ----- scripts do VipMud -----
    def reload_vip_scripts(self) -> None:
        """Carrega de novo os arquivos do VipMud em todas as abas."""
        for s in self.sessions:
            s.load_scripts()

    def _speak_now(self, text: str) -> None:
        self.speech.speak(text, interrupt=True)

    def _import_vip(self, folder: bool) -> None:
        if folder:
            with wx.DirDialog(self, _("Escolher a pasta do VipMud")) as dlg:
                root = Path(dlg.GetPath()) if dlg.ShowModal() == wx.ID_OK else None
            paths = collect_vipmud_folder(root) if root else []
            if root and not paths:
                wx.MessageBox(_("Não há arquivos .set nessa pasta nem nas pastas dentro dela."),
                              _("Importar do VipMud"), wx.OK | wx.ICON_WARNING, self)
        else:
            with wx.FileDialog(self, _("Escolher arquivos do VipMud"),
                               wildcard=_("Scripts do VipMud") + " (*.set)|*.set",
                               style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST | wx.FD_MULTIPLE) as dlg:
                paths = [Path(p) for p in dlg.GetPaths()] if dlg.ShowModal() == wx.ID_OK else []
        if not paths:
            self._focus_entry()
            return
        s = self.session
        typed = bool(self.config.data["scripts"].get("typed", False))
        with ImportVipDialog(self, paths, [w.name for w in self.worlds.worlds], s.script_world if s else None,
                             typed, self._speak_now) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                self._focus_entry()
                return
            choices, typed_now = dlg.choices(), dlg.typed.GetValue()
        lines = []
        numpad = bool(self.config.ui.get("numpad_speech_key", True))
        for path, world in choices:
            try:
                report = self.vip.library.import_file(path, world, numpad)[1]
            except OSError as e:
                lines.append(_("Não foi possível importar {name}: {error}").format(name=path.name, error=e))
                continue
            lines.append(report.summary())
            lines += ["    " + line for line in report.lines()]
        if typed_now != typed:
            self.set_typed_scripts(typed_now)
        sounds = sounds_folder_near(paths)
        if sounds is not None and wx.MessageBox(
            _("Copiar os sons de {folder} para a pasta de sons do MUD4all? Arquivos que já existem não são "
              "trocados.").format(folder=sounds), _("Importar do VipMud"), wx.YES_NO | wx.ICON_QUESTION,
            self,
        ) == wx.YES:
            try:
                copied, skipped = import_sounds(sounds, self.sound.root or sounds_dir())
            except OSError as e:
                lines.insert(0, _("Não foi possível copiar os sons: {error}").format(error=e))
            else:
                lines.insert(0, _("Sons copiados: {copied}. Já havia outro arquivo com o mesmo nome: {skipped}.").format(
                    copied=copied, skipped=skipped))
        self.reload_vip_scripts()
        with LinesDialog(self, _("Importar do VipMud"), _("&Relatório da importação:"), lines) as dlg:
            dlg.ShowModal()
        self._focus_entry()

    def _vip_files(self) -> None:
        with FilesDialog(self, self.vip, self._speak_now, self.reload_vip_scripts,
                         bool(self.config.ui.get("numpad_speech_key", True))) as dlg:
            dlg.ShowModal()
        self._focus_entry()

    def _vip_variables(self) -> None:
        s = self.session
        if s is None:
            return
        with VariablesDialog(self, s.vip, self.vip, self._speak_now) as dlg:
            dlg.ShowModal()
        self._focus_entry()

    def set_typed_scripts(self, on: bool) -> None:
        """Liga ou desliga os comandos `#` digitados, grava a escolha e a anuncia."""
        self.config.data["scripts"]["typed"] = on
        self.config.save()
        self._announce(_("Comandos de script digitados ligados.") if on
                       else _("Comandos de script digitados desligados: o que você digita vai direto ao MUD."))

    def _stop_speaking(self) -> None:
        """Cala a fala na hora e esvazia a fila. Só avisa na barra de status, para não falar de novo."""
        self.speech.silence()
        self.SetStatusText(_("Fala parada."))

    def stop_scripts(self) -> None:
        """Para alarmes, esperas, #gagon e a fila de envio dos scripts, em todas as abas."""
        for s in self.sessions:
            s.walking.stop_walk(quiet=True)
            s.vip.stop_all(quiet=True)
            s.vip_bridge.stop()
        self._announce(_("Scripts parados."))

    def execute_on(self, target: str, script: str) -> bool:
        """#exec em outra aba: pelo nome do mundo, do personagem, ou "all"."""
        name = target.lower()
        found = [s for s in self.sessions if name == "all" or name in (
            s.title.lower(), (s.world.character.lower() if s.world else ""))]
        for s in found:
            s.vip.run(script)
        return bool(found)

    def script_speech(self, kind: str, mode: str) -> None:
        """#setspeech: ligar e desligar a fala do MUD e calar a fala."""
        if mode == "stop":
            self.speech.silence()
        elif kind in ("incoming", "all") and mode in ("on", "off", "none", "sapi", "screenreader"):
            if self.speech.enabled != (mode not in ("off", "none")):
                self._toggle_speech()

    def _toggle_triggers(self) -> None:
        on = not self.config.data["scripts"].get("triggers_on", True)
        self.config.data["scripts"]["triggers_on"] = on
        self.config.save()
        self.item_triggers.Check(on)
        self._announce(_("Triggers ligados") if on else _("Triggers desligados"))

    def _separator_label(self) -> str:
        return _("Separar &comandos: {value}").format(value=separator_of(self.config.ui) or _("desligado"))

    def _set_separator(self, separator: str) -> None:
        """"" desliga."""
        self.config.ui["separator_on"] = bool(separator)
        if separator:
            self.config.ui["separator"] = separator
        self.config.save()
        self.item_separator.SetItemLabel(self._separator_label())
        self.separator_items[separator].Check(True)
        self._announce(_("Separador ligado: {separator}").format(separator=separator) if separator
                       else _("Separador desligado"))

    def _toggle_mute(self) -> None:
        sound = self.config.data["sound"]
        sound["on"] = not sound.get("on", True)
        self.config.save()
        if not sound["on"]:
            self.sound.stop()
        self.item_mute.Check(not sound["on"])
        self._announce(_("Sons ligados") if sound["on"] else _("Sons silenciados"))

    def _set_volume(self, value: int) -> None:
        self.config.data["sound"]["volume"] = value
        self.config.save()
        self._announce(_("Volume dos efeitos: {value}%").format(value=value))

    def _toggle_background_sound(self) -> None:
        sound = self.config.data["sound"]
        sound["background"] = not sound.get("background", True)
        self.config.save()
        self._announce(_("Abas em segundo plano tocam sons") if sound["background"]
                       else _("Abas em segundo plano ficam sem som"))

    def play_sound(self, session: Session, trigger) -> None:
        """Toca o som de um trigger para a aba; cada erro é avisado uma vez só."""
        self.sound.set_active(self.session)
        error = self.sound.play(trigger.sound, trigger.volume, trigger.random_sound, owner=session,
                                loops=-1 if trigger.loop else 1, kind=MUSIC if trigger.music else EFFECT)
        if error and error not in self._sound_errors:
            self._sound_errors.add(error)
            session._on_status(_("Não foi possível tocar o som: {error}").format(error=error))

    def _announce(self, message: str) -> None:
        self.SetStatusText(message)
        self.speech.speak(message, interrupt=True)

    def _run_key(self, event) -> bool:
        """Executa a key da tecla apertada, se houver. Só com o foco na saída ou na linha de comando."""
        s = self.session
        if s is None or wx.Window.FindFocus() not in (s.entry, s.output):
            return False
        combo = combo_from_event(event)
        if combo is None or combo_problem(combo, bool(self.config.ui.get("numpad_speech_key", True))):
            return False
        key = next((k for k in s.scripts("keys") if k.combo == combo), None)
        if key is None:
            return s.vip.key(combo)  # keys dos arquivos do VipMud
        s.run_key(key.commands)
        return True

    def _fill_tabs_menu(self) -> None:
        """Menu Abas: fechar a aba e uma entrada por mundo aberto (Ctrl/Cmd+1 a 9)."""
        menu = self.tabs_menu
        for item in list(menu.GetMenuItems()):
            menu.DestroyItem(item)
        self._menu_item(menu, _("&Fechar aba\tCtrl+W"), self.close_tab)
        menu.AppendSeparator()
        current = self.notebook.GetSelection()
        for i, s in enumerate(self.sessions[:MAX_TAB_SHORTCUTS]):
            label = f"{s.title}" + (_(" (texto novo)") if s.unread else "") + f"\tCtrl+{i + 1}"
            item = menu.Append(self.tab_ids[i], label, kind=wx.ITEM_RADIO)
            item.Check(i == current)

    def update_menu_state(self) -> None:
        """Habilita e marca os itens de menu conforme a aba atual."""
        s = self.session
        has_world = bool(s and s.host)
        self.item_reconnect.Enable(has_world)
        self.item_save_world.Enable(has_world and s.saved_world is None)
        self.item_log.Enable(has_world)
        self.item_log.Check(has_world and s.logging_on)
        self.item_world_logs.Enable(has_world)
        self.item_current_log.Enable(bool(s and s.log and s.log.path))

    def _menu_item(self, menu: wx.Menu, label: str, handler, kind=wx.ITEM_NORMAL, checked=False):
        item = menu.Append(wx.ID_ANY, label, kind=kind)
        if kind != wx.ITEM_NORMAL:
            item.Check(checked)
        self.Bind(wx.EVT_MENU, lambda e: handler(), item)
        return item

    def _fill_speech_menu(self) -> None:
        """Menu Fala: liga/desliga, submenus de motor, voz e velocidade."""
        menu = self.speech_menu
        for item in list(menu.GetMenuItems()):
            menu.DestroyItem(item)
        self._menu_item(menu, _("Parar de &falar agora\tCtrl+Shift+P"), self._stop_speaking)
        menu.AppendSeparator()
        st = self.speech.settings

        w = self._speech_world() if hasattr(self, "notebook") else None
        if w is None:
            info = menu.Append(wx.ID_ANY, _("Ajustes: fala padrão"))
        elif w.speech:
            info = menu.Append(wx.ID_ANY, _("Ajustes: fala própria de {name}").format(name=w.name))
        else:
            info = menu.Append(wx.ID_ANY, _("Ajustes: fala padrão (mudanças ficam em {name})").format(name=w.name))
        info.Enable(False)
        if w is not None and w.speech:
            self._menu_item(menu, _("Voltar à fala &padrão neste mundo"), self._reset_world_speech)
        menu.AppendSeparator()

        self.speech_toggle_item = self._menu_item(menu, _("Fala do MUD &ligada\tCtrl+Shift+F"), self._toggle_speech, wx.ITEM_CHECK)
        self._menu_item(menu, _("Re&petir a última linha\tAlt+1"), lambda: self._speak_recent(1))
        self._update_speech_toggle()
        self._menu_item(menu, _("Ler &prompt"), self._toggle_read_prompt, wx.ITEM_CHECK,
                        bool(st.get("read_prompt", False)))
        menu.AppendSeparator()

        self._menu_engines = self.speech.engines()
        engines = ["auto"] + self._menu_engines
        chosen = st.get("engine", "auto")
        if chosen not in engines:
            chosen = "auto"  # motor que não está aberto: o programa usa o automático
        sub = wx.Menu()
        for name in engines:
            label = _("Automático") if name == "auto" else _(engine_label(name))
            self._menu_item(sub, label, lambda n=name: self._set_speech(engine=n),
                            wx.ITEM_RADIO, chosen == name)
        menu.AppendSubMenu(sub, _("&Motor de fala"))

        voices = self.speech.voices()
        sub = wx.Menu()
        if not voices:
            item = sub.Append(wx.ID_ANY, _("Usa a voz do leitor de tela"))
            item.Enable(False)
        else:
            current = st.get("voice")
            if current not in {v.id for v in voices}:  # voz de outro motor: vale a padrão deste
                current = getattr(pick_default(voices), "id", None)
            groups = group_by_language(voices, only=MENU_LANGUAGES, keep=current)
            if not groups:
                item = sub.Append(wx.ID_ANY, _("Nenhuma voz em português, espanhol ou inglês"))
                item.Enable(False)
            for lang_label, group in groups:
                target = wx.Menu()
                label = _(lang_label)
                if any(v.id == current for v in group):
                    label = _("{language} (em uso)").format(language=label)
                sub.AppendSubMenu(target, label)
                for v in group:
                    # Item marcável, e não de opção: cada submenu seria um grupo à parte, e o wx
                    # deixaria uma voz marcada em cada idioma.
                    self._menu_item(target, v.name,
                                    lambda vid=v.id: self._set_speech(voice=vid),
                                    wx.ITEM_CHECK, v.id == current)
        menu.AppendSubMenu(sub, _("&Voz"))

        sub = wx.Menu()
        speed = step_speed(float(st.get("speed", 1.0)), 0)
        for x in SPEEDS:
            label = speed_label(x) + (_(" (normal)") if x == 1.0 else "")
            self._menu_item(sub, label, lambda x=x: self._set_speed(x), wx.ITEM_RADIO, x == speed)
        sub.AppendSeparator()
        self._menu_item(sub, _("Mais &rápida\tCtrl+Shift+Up"), lambda: self._set_speed(step_speed(self._speed(), 1)))
        self._menu_item(sub, _("Mais &lenta\tCtrl+Shift+Down"), lambda: self._set_speed(step_speed(self._speed(), -1)))
        menu.AppendSubMenu(sub, _("V&elocidade ({speed})").format(speed=speed_label(speed)))

        menu.AppendSeparator()
        self._menu_item(menu, _("&Tipos de voz...\tCtrl+Shift+V"), self._choose_voice)
        self._menu_item(menu, _("Linhas &silenciadas..."), self._edit_gags)

    def _set_app_icon(self) -> None:
        icons = load_icons()
        if icons.IsEmpty():
            return
        self.SetIcons(icons)  # janela e barra de tarefas no Windows e no Linux
        if sys.platform == "darwin":
            # Rodando como script, o Dock mostra o ícone do Python; trocamos pelo nosso.
            try:
                self._dock_icon = wx.adv.TaskBarIcon(iconType=wx.adv.TBI_DOCK)
                self._dock_icon.SetIcon(icons.GetIcon(wx.Size(512, 512)), APP_NAME)
            except Exception:
                self._dock_icon = None

    def _set_theme(self, name: str) -> None:
        self.config.ui["theme"] = name
        self.config.save()
        for s in self.sessions:
            s.apply_theme()
        self.speech.speak(_("Tema escuro") if name == "dark" else _("Tema claro"), interrupt=True)

    def theme_colors(self) -> tuple[wx.Colour, wx.Colour]:
        """(fundo, texto) do tema atual."""
        return THEMES.get(self.config.ui.get("theme", "dark"), THEMES["dark"])

    def _set_encoding(self, name: str) -> None:
        self.encoding = name
        self.config.ui["encoding"] = name
        self.config.save()
        for s in self.sessions:
            s.set_encoding(name)
        label = _(ENCODING_LABELS.get(normalize_encoding(name), name))
        self.SetStatusText(_("Codificação: {label}").format(label=label))
        self.speech.speak(_("Codificação {label}").format(label=label), interrupt=True)

    def font_face(self) -> str:
        """Fonte escolhida; "" = a padrão do programa."""
        return chosen_face(self.config.ui.get("font_face"), self.mono_faces)

    def _set_font_face(self, name: str) -> None:
        self.config.ui["font_face"] = name
        self.config.save()
        for s in self.sessions:
            s.set_font_size(self.font_size())
        default = default_face(self.mono_faces)
        fallback = _("Padrão ({font})").format(font=default) if default else _("Padrão do sistema")
        msg = _("Fonte: {name}").format(name=name or fallback)
        self.SetStatusText(msg)
        self.speech.speak(msg, interrupt=True)

    def font_size(self) -> int:
        """O tamanho do texto escolhido, sempre dentro dos limites."""
        try:
            size = int(self.config.ui.get("font_size", DEFAULT_FONT_SIZE))
        except (TypeError, ValueError):
            return DEFAULT_FONT_SIZE
        return min(max(size, FONT_SIZES[0]), FONT_SIZES[-1])

    def _set_font_size(self, size: int) -> None:
        self.config.ui["font_size"] = size
        self.config.save()
        for s in self.sessions:
            s.set_font_size(size)
        self.SetStatusText(_("Tamanho do texto: {size}").format(size=size))
        self.speech.speak(_("Texto {size}").format(size=size), interrupt=True)

    def _step_font_size(self, step: int) -> None:
        current = self.font_size()
        bigger = [x for x in FONT_SIZES if x > current]
        smaller = [x for x in FONT_SIZES if x < current]
        if step > 0 and bigger:
            self._set_font_size(bigger[0])
        elif step < 0 and smaller:
            self._set_font_size(smaller[-1])
        else:
            self.speech.speak(_("Tamanho máximo") if step > 0 else _("Tamanho mínimo"), interrupt=True)

    def _clear_output(self) -> None:
        s = self.session
        if s is None:
            return
        s.clear_output()
        self.speech.speak(_("Janela limpa"), interrupt=True)

    def _toggle_skip_blank(self) -> None:
        on = not self.config.ui.get("skip_blank", True)
        self.config.ui["skip_blank"] = on
        self.config.save()
        self.speech.speak(_("Linhas em branco ignoradas") if on else _("Linhas em branco mostradas"),
                          interrupt=True)

    def _toggle_wrap(self) -> None:
        on = not self.config.ui.get("wrap", True)
        self.config.ui["wrap"] = on
        self.config.save()
        for s in self.sessions:
            s.rebuild_output()
        self.speech.speak(_("Quebra de linha ligada") if on else _("Quebra de linha desligada"), interrupt=True)

    def _set_colors(self, on: bool) -> None:
        self.config.ui["colors"] = on
        self.config.save()
        if not on:
            for s in self.sessions:
                s.plain_colors()
        self.speech.speak(_("Cores ligadas") if on else _("Cores desligadas"), interrupt=True)

    def _set_speech(self, **changes) -> None:
        old_outputs = self.speech.outputs()
        engine_changed = "engine" in changes and changes["engine"] != self.speech.settings.get("engine")
        self.speech.settings.update(changes)
        if engine_changed:
            self.speech.stop_outputs(old_outputs)  # o motor antigo não continua falando o que já recebeu
        self.speech.apply_settings()
        self._save_speech()
        self.speech.speak(_("Olá! Esta é a voz que vai ler o MUD."), interrupt=True)
        if "engine" in changes:
            wx.CallAfter(self._fill_speech_menu)

    # ----- fala por mundo -----
    def _speech_world(self) -> World | None:
        """Mundo salvo da aba ativa, dono dos ajustes de fala; None = fala padrão."""
        s = self.session
        if s is None or s.world is None or not s.world.name:
            return None
        return self.worlds.find(s.world.name)

    def _activate_speech(self) -> None:
        """Carrega a fala da aba ativa: a do mundo, se ele tiver, senão a padrão."""
        w = self._speech_world()
        if w is None:
            settings = self.config.speech
        elif w.speech:
            settings = w.speech
        else:
            settings = copy.deepcopy(self.config.speech)  # só vira do mundo se o usuário mudar algo
        use_global_engines(settings, self.config.speech)  # o motor de fala é um só para todos os mundos
        if settings is not self.speech.settings:
            self.speech.use(settings)
        self._fill_speech_menu()

    def _save_speech(self) -> None:
        """Mudança de fala: fica no mundo da aba ativa; sem mundo salvo, vira a fala padrão.

        O motor de fala é a exceção: vale sempre para o programa todo.
        """
        w = self._speech_world()
        if w is None:
            if self.speech.settings is not self.config.speech:
                # O mundo desta aba foi excluído: a mudança vale para a fala padrão.
                self.config.speech.clear()
                self.config.speech.update(self.speech.settings)
                self.speech.use(self.config.speech)
            self.config.save()
        else:
            save_global_engines(self.speech.settings, self.config.speech)
            self.config.save()
            # Trocar só o motor não cria uma fala própria para o mundo.
            if w.speech or self.speech.settings != self._with_global_engines(self.config.speech):
                w.speech = self.speech.settings
                self.worlds.save()
        wx.CallAfter(self._fill_speech_menu)

    def _with_global_engines(self, settings: dict) -> dict:
        result = copy.deepcopy(settings)
        use_global_engines(result, self.config.speech)
        return result

    def _reset_world_speech(self) -> None:
        w = self._speech_world()
        if w is None or not w.speech:
            return
        w.speech = {}
        self.worlds.save()
        self._activate_speech()
        self.speech.speak(_("{name} voltou a usar a fala padrão.").format(name=w.name), interrupt=True)

    def _speed(self) -> float:
        return float(self.speech.settings.get("speed", 1.0))

    def _set_speed(self, speed: float) -> None:
        self.speech.settings["speed"] = speed
        self.speech.settings.pop("rate", None)  # formato antigo
        self.speech.apply_settings()
        self._save_speech()
        self.SetStatusText(_("Velocidade da fala: {speed}").format(speed=speed_label(speed)))
        self.speech.speak(_("Velocidade {speed}").format(speed=speed_label(speed)), interrupt=True)
        wx.CallAfter(self._fill_speech_menu)

    # ----- conexão -----
    def _open_worlds(self) -> None:
        with WorldsDialog(self, self.worlds) as dlg:
            if dlg.ShowModal() == wx.ID_OK and dlg.selected:
                world = dlg.selected
                self._connect(world.host, world.port, world)
        self.update_menu_state()  # um mundo excluído ou criado ali muda o "Salvar mundo"
        self._focus_entry()

    def world_renamed(self, old_name: str, world: World) -> None:
        """Leva os logs, os sons, os scripts e as abas abertas para o nome novo do mundo."""
        error = rename_world_data(old_name, world.name, self.worlds, self.scripts, self.vip, self.paths, self.words)
        for s in self.sessions:
            if s.world is not None and s.world.name == old_name:
                s.world = world
                s.load_scripts()
                self.update_tab(s)
        self.update_menu_state()
        if error is not None:
            wx.MessageBox(_("Não foi possível mover os logs: {error}").format(error=error),
                          _("Logs"), wx.OK | wx.ICON_WARNING, self)

    def world_saved(self, world: World) -> None:
        """Um mundo foi editado: as abas dele passam a usar a opção de sons nova."""
        for s in self.sessions:
            if s.world is not None and s.world.name == world.name and s.host:
                s.start_server_sounds()

    def _quick_connect(self) -> None:
        start = World("", self.last_host, self.last_port)
        with WorldDialog(self, start, quick=True) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                w = dlg.world()
                self._connect(w.host, w.port, w)
        self._focus_entry()

    def _save_world(self) -> None:
        """Salva o mundo de uma conexão rápida: abre o formulário já preenchido, para conferir e confirmar."""
        s = self.session
        if s is None or not s.host or s.saved_world is not None:
            return
        world = s.world or World("", s.host, s.port)
        draft = World(world.name or s.host, s.host, s.port, world.character, list(world.commands), world.password,
                      world.name_prompt, world.login_delay, server_sounds=world.server_sounds,
                      download_sounds=world.download_sounds)
        with WorldDialog(self, draft) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                new = dlg.world()
                self.worlds.put(new)
                for tab in self.sessions:
                    if tab.saved_world is None and (tab.host, tab.port) == (new.host, new.port):
                        tab.world = new
                        tab.load_scripts()
                        self.update_tab(tab)
                self.world_saved(new)
                self.speech.speak(_("Mundo {name} salvo.").format(name=new.name), interrupt=True)
        self.update_menu_state()
        self._focus_entry()

    def _connect(self, host: str, port: int, world: World | None = None) -> None:
        """Abre o mundo numa aba própria. Se ele já está aberto e conectado, só vai para a aba."""
        self.last_host, self.last_port = host, port
        for i, s in enumerate(self.sessions):
            same = (s.host, s.port) == (host, port) and (
                (s.world.name if s.world else "") == (world.name if world else ""))
            if same and (s.conn.connected or s.retrying):
                self.select_tab(i)
                if not s.conn.connected:
                    s.reconnect()  # não espera a próxima tentativa
                return
        current = self.session
        target = current if current is not None and current.idle else self.new_session()
        target.connect(host, port, world)
        self.update_menu_state()
        if target is self.session:
            self._activate_speech()

    def _reconnect(self) -> None:
        s = self.session
        if s is not None:
            s.reconnect()

    def _disconnect(self) -> None:
        s = self.session
        if s is not None:
            s.disconnect()

    def _toggle_auto_reconnect(self) -> None:
        on = not self.config.ui.get("auto_reconnect", True)
        self.config.ui["auto_reconnect"] = on
        self.config.save()
        self.item_auto_reconnect.Check(on)
        self._announce(_("Reconexão automática ligada.") if on else _("Reconexão automática desligada."))
        if not on:
            for s in self.sessions:
                s.cancel_retry()

    # ----- logs -----
    def _toggle_log(self) -> None:
        """Liga ou desliga o log do mundo da aba ativa (em todas as abas dele)."""
        s = self.session
        if s is None or not s.host:
            return
        on = not s.logging_on
        w = s.saved_world
        targets = [s]
        if w is not None:
            w.log = on
            self.worlds.save()
            targets = [x for x in self.sessions if x.saved_world is w]
        msg = (_("Log ligado em {name}.") if on else _("Log desligado em {name}.")).format(name=s.log_world)
        for t in targets:
            t.log_enabled = on
            if on:
                t.start_log()
                t.append(f"[{msg}]\n")
            else:
                t.append(f"[{msg}]\n")
                t.stop_log()
        self.SetStatusText(msg)
        self.speech.speak(msg, interrupt=True)
        self.update_menu_state()

    def _open_current_log(self) -> None:
        s = self.session
        if s is not None and s.log is not None and s.log.path is not None:
            self._open_log_path(s.log.path)

    def _open_world_logs(self) -> None:
        s = self.session
        if s is not None and s.host:
            self._open_log_path(logs_dir() / safe_name(s.log_world))

    def _open_log_path(self, path: Path) -> None:
        open_in_system(self, path, _("Logs"))

    # ----- teclado -----
    def _on_char_hook(self, event) -> None:
        key = event.GetKeyCode()
        s = self.session
        if key in (wx.WXK_CONTROL, wx.WXK_RAW_CONTROL):
            self.speech.silence()
        elif event.CmdDown() and not event.AltDown() and key in (ord("="), ord("+"), wx.WXK_NUMPAD_ADD):
            self._step_font_size(1)
            return
        elif event.CmdDown() and not event.AltDown() and key in (ord("-"), wx.WXK_NUMPAD_SUBTRACT):
            self._step_font_size(-1)
            return
        elif key == wx.WXK_NUMPAD_MULTIPLY and self.config.ui.get("numpad_speech_key", True):
            self._toggle_speech()
            return
        elif (event.AltDown() and not (event.ControlDown() or event.RawControlDown() or event.ShiftDown())
              and ord("1") <= key <= ord("9")):
            self._speak_recent(key - ord("0"))
            return
        elif event.CmdDown() and not event.AltDown() and key == ord("G"):
            # Cmd+G, o atalho de "buscar de novo" do macOS, onde as teclas F pedem fn.
            self._search_again(older=not event.ShiftDown())
            return
        elif (event.AltDown() and not (event.ControlDown() or event.RawControlDown() or event.ShiftDown())
              and key in (wx.WXK_PAGEUP, wx.WXK_PAGEDOWN, wx.WXK_NUMPAD_PAGEUP, wx.WXK_NUMPAD_PAGEDOWN)):
            step = MUSIC_STEP if key in (wx.WXK_PAGEUP, wx.WXK_NUMPAD_PAGEUP) else -MUSIC_STEP
            self._set_music_volume(int(self.config.data["sound"].get("music_volume", 50)) + step)
            return
        elif key == wx.WXK_SPACE and self._word_key(event):
            return
        elif self._run_key(event):
            return
        elif (key == wx.WXK_TAB and s is not None
              and not (event.ControlDown() or event.AltDown() or event.CmdDown())):
            # Tab e Shift+Tab: com só dois campos, os dois sentidos alternam entre eles.
            target = s.entry if s.output.HasFocus() else s.output
            target.SetFocus()
            if target is s.output:
                s.output.SetInsertionPointEnd()
            return
        event.Skip()

    def _choose_voice(self) -> None:
        old_outputs = self.speech.outputs()
        with VoiceTypesDialog(self, self.speech) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                if self.speech.outputs() != old_outputs:
                    self.speech.stop_outputs(old_outputs)  # troca de motor: o antigo para de falar
                self._save_speech()
                self._fill_speech_menu()
                self.speech.speak(_("Vozes salvas."), interrupt=True)
        self._focus_entry()

    def _edit_gags(self) -> None:
        with GagsDialog(self, self.config.data.setdefault("gags", [])) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                self.config.data["gags"] = dlg.gags
                self.config.save()
                self.speech.speak(_("Linhas silenciadas salvas."), interrupt=True)
        self._focus_entry()

    # ----- busca -----
    def _search(self) -> None:
        """Pergunta o texto e procura do fim para o começo."""
        with SearchDialog(self, self.search_query) as dlg:
            query = dlg.query.GetValue().strip() if dlg.ShowModal() == wx.ID_OK else ""
        if not query:
            self._focus_entry()
            return
        self.search_query = query
        if not self._show_match(older=True, from_end=True):
            self._focus_entry()

    def _search_again(self, older: bool) -> None:
        """F3 e Shift+F3: continua a partir da linha onde está o cursor da saída."""
        if not self.search_query:
            self._search()
            return
        s = self.session
        self._show_match(older, from_end=s is None or not s.output.HasFocus())

    def _show_match(self, older: bool, from_end: bool) -> bool:
        """Leva o cursor da saída até a linha achada e fala a linha."""
        s = self.session
        if s is None:
            return False
        out = s.output
        # O GTK conta as posições por caractere; o macOS e o Windows, em UTF-16.
        length = len if wx.Platform == "__WXGTK__" else utf16_length
        found = find_line(out.GetValue(), self.search_query, None if from_end else out.GetInsertionPoint(),
                          older, length)
        if found is None:
            self.speech.speak(_("Não encontrei {text}.").format(text=self.search_query), interrupt=True)
            return False
        out.SetFocus()
        out.SetInsertionPoint(found.start)
        out.ShowPosition(found.start)
        self.speech.speak(found.line, interrupt=True)
        return True

    def _speak_recent(self, number: int) -> None:
        """Fala de novo uma linha recebida na aba atual (1 = a última)."""
        s = self.session
        line = s.recent.get(number) if s is not None else None
        self.speech.speak(line or _("Não há tantas linhas recebidas."), interrupt=True)

    def _toggle_speech(self) -> None:
        on = self.speech.toggle()
        self._update_speech_toggle()
        self.speech.speak(_("Fala do MUD ligada") if on else _("Fala do MUD desligada"), interrupt=True)

    def _toggle_read_prompt(self) -> None:
        on = not self.speech.settings.get("read_prompt", False)
        self.speech.settings["read_prompt"] = on
        self._save_speech()
        self.speech.speak(_("Prompt será lido") if on else _("Prompt não será lido"), interrupt=True)

    def _update_speech_toggle(self) -> None:
        """Marca o item quando a fala está ligada; o texto acompanha o estado."""
        on = self.speech.enabled
        item = self.speech_toggle_item
        item.SetItemLabel(_("Fala do MUD &ligada\tCtrl+Shift+F") if on else _("Fala do MUD &desligada\tCtrl+Shift+F"))
        item.Check(on)

    def _on_close(self, event) -> None:
        self._closing = True
        self.vip.save_variables(force=True)
        self.speech_timer.Stop()
        self.speech.close()  # a voz não continua depois de o programa fechar
        self.sound.close()
        if getattr(self, "_dock_icon", None) is not None:
            self._dock_icon.Destroy()
        conns = [s.conn for s in self.sessions]
        for s in self.sessions:
            s._alive["alive"] = False
            s._stop_retry()
            s.stop_log()

        async def close_all():
            await asyncio.gather(*(c.disconnect() for c in conns), return_exceptions=True)
        self.net.stop(close_all())
        event.Skip()


def _set_macos_app_name() -> None:
    """No macOS, rodando como script, o menu do app mostra "Python".

    O nome vem do Info.plist do Python; trocamos o CFBundleName em memória
    antes de o wx.App iniciar o NSApplication.
    """
    if sys.platform != "darwin":
        return
    try:
        from Foundation import NSBundle

        bundle = NSBundle.mainBundle()
        for info in (bundle.localizedInfoDictionary(), bundle.infoDictionary()):
            if info is not None:
                info["CFBundleName"] = APP_NAME
                info["CFBundleDisplayName"] = APP_NAME
    except Exception:
        pass


WX_LANGUAGES = {"pt": "LANGUAGE_PORTUGUESE_BRAZILIAN", "es": "LANGUAGE_SPANISH", "en": "LANGUAGE_ENGLISH"}


def _wx_locale(language: str):
    """Idioma dos textos do próprio wx e do macOS (menu Window, Hide, Quit, botões padrão)."""
    try:
        locale_dir = Path(wx.__file__).parent / "locale"
        if locale_dir.is_dir():
            wx.Locale.AddCatalogLookupPathPrefix(str(locale_dir))
        quiet = wx.LogNull()  # sem janela de aviso se o sistema não tiver esse idioma
        loc = wx.Locale(getattr(wx, WX_LANGUAGES.get(language, "LANGUAGE_DEFAULT")))
        del quiet
        return loc if loc.IsOk() else None
    except Exception:
        return None


def run(host: str | None = None, port: int | None = None, encoding: str | None = None) -> None:
    """Abre a janela e só volta quando o programa é fechado."""
    _set_macos_app_name()
    app = wx.App()
    wx.Log.SetLogLevel(wx.LOG_Warning)  # sem mensagens de depuração do wx no terminal
    language = set_language(Config().ui.get("language", AUTO))
    app.locale = _wx_locale(language)
    app.SetAppName("mud4all")
    app.SetAppDisplayName(APP_NAME)
    frame = MainFrame(host, port, encoding)
    frame.Show()
    app.MainLoop()
