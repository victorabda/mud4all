"""Janelas dos mundos: a lista e o formulário, que também faz a conexão rápida."""

from __future__ import annotations

import wx

from .i18n import _
from .worlds import DOWNLOAD_CHOICES, World, WorldStore, download_choice
from .wxutil import ok_cancel_buttons, set_accessible_names


class WorldDialog(wx.Dialog):
    """Cria ou edita um mundo. Também serve para a conexão rápida (sem salvar)."""

    def __init__(self, parent, world: World | None = None, quick: bool = False) -> None:
        title = _("Conexão rápida") if quick else (_("Editar mundo") if world else _("Novo mundo"))
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        w = world or World("", "", 4000)
        grid = wx.FlexGridSizer(0, 2, 10, 10)

        def row(label, ctrl):
            grid.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(ctrl, 1, wx.EXPAND)
            return ctrl

        self.name = row(_("&Nome do mundo:"), wx.TextCtrl(self, value=w.name, size=(460, -1), name=_("Nome do mundo")))
        self.host = row(_("&Endereço:"), wx.TextCtrl(self, value=w.host, size=(460, -1), name=_("Endereço")))
        self.port = row(_("&Porta:"), wx.SpinCtrl(self, min=1, max=65535, initial=w.port, name=_("Porta")))
        self.character = row(_("Nome do pe&rsonagem (opcional):"),
                             wx.TextCtrl(self, value=w.character, name=_("Nome do personagem")))
        self.password = row(_("&Senha (opcional):"),
                            wx.TextCtrl(self, value=w.password, style=wx.TE_PASSWORD, name=_("Senha")))
        self.name_prompt = row(_("&Texto que pede o nome (opcional):"),
                               wx.TextCtrl(self, value=w.name_prompt, name=_("Texto que pede o nome")))
        self.name_prompt.SetHint(_("ex.: Nome do personagem:  (vazio = detectar sozinho)"))
        self.login_delay = row(_("Espera antes do &login (segundos):"),
                               wx.SpinCtrl(self, min=0, max=60, initial=int(w.login_delay),
                                           name=_("Espera antes do login em segundos")))
        self.commands = row(_("&Comandos ao conectar (um por linha):"),
                            wx.TextCtrl(self, value="\n".join(w.commands), style=wx.TE_MULTILINE,
                                        size=(460, 100), name=_("Comandos ao conectar")))
        grid.Add((0, 0))
        self.server_sounds = wx.CheckBox(self, label=_("Tocar os s&ons enviados pelo MUD"))
        self.server_sounds.SetValue(w.server_sounds)
        grid.Add(self.server_sounds)
        download_label = wx.StaticText(self, label=_("&Baixar os sons que faltam:"))
        grid.Add(download_label, 0, wx.ALIGN_CENTER_VERTICAL)
        self.download = wx.Choice(self, choices=[_("Perguntar antes"), _("Sempre"), _("Nunca")],
                                  name=_("Baixar os sons que faltam"))
        self.download.SetSelection(DOWNLOAD_CHOICES.index(download_choice(w.download_sounds)))
        grid.Add(self.download, 1, wx.EXPAND)
        grid.AddGrowableCol(1)
        grid.AddGrowableRow(7)
        if quick:
            self.name.Hide()
            grid.GetItem(0).Show(False)
            self.server_sounds.Hide()  # conexão rápida não fica salva: sem sons do MUD
            download_label.Hide()
            self.download.Hide()

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(grid, 1, wx.ALL | wx.EXPAND, 16)
        buttons = ok_cancel_buttons(self, _("Conectar") if quick else _("Salvar"))
        sizer.Add(buttons, 0, wx.ALL | wx.EXPAND, 16)
        self.SetSizerAndFit(sizer)
        self.SetMinSize((max(self.GetSize().width, 680), self.GetSize().height))
        self.SetSize(self.GetMinSize())
        self.CentreOnParent()
        self.quick = quick
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        set_accessible_names(self)
        (self.host if quick else self.name).SetFocus()

    def _on_ok(self, event) -> None:
        if not self.host.GetValue().strip():
            wx.MessageBox(_("Informe o endereço do MUD."), _("Falta o endereço"), wx.OK | wx.ICON_WARNING, self)
            self.host.SetFocus()
            return
        if not self.quick and not self.name.GetValue().strip():
            self.name.SetValue(self.host.GetValue().strip())
        event.Skip()

    def world(self) -> World:
        """O mundo montado com o que está nos campos."""
        commands = [c for c in self.commands.GetValue().splitlines() if c.strip()]
        host = self.host.GetValue().strip()
        return World(self.name.GetValue().strip() or host, host, self.port.GetValue(),
                     self.character.GetValue().strip(), commands, self.password.GetValue(),
                     self.name_prompt.GetValue().strip(), float(self.login_delay.GetValue()),
                     server_sounds=self.server_sounds.GetValue(),
                     download_sounds=DOWNLOAD_CHOICES[self.download.GetSelection()])


class WorldsDialog(wx.Dialog):
    """Lista de mundos salvos: conectar, criar, editar e excluir."""

    def __init__(self, parent, store: WorldStore) -> None:
        super().__init__(parent, title=_("Mundos"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.store = store
        self.selected: World | None = None
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=_("&Mundos salvos:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 16)
        self.list = wx.ListBox(self, size=(640, 260), name=_("Mundos salvos"))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 16)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_connect = wx.Button(self, label=_("&Conectar"))
        btn_new = wx.Button(self, label=_("&Novo..."))
        self.btn_edit = wx.Button(self, label=_("&Editar..."))
        self.btn_delete = wx.Button(self, label=_("E&xcluir"))
        self.btn_default = wx.Button(self, label=_("Definir como &padrão"))
        for b in (self.btn_connect, btn_new, self.btn_edit, self.btn_delete, self.btn_default):
            buttons.Add(b, 0, wx.RIGHT, 8)
        buttons.AddStretchSpacer()
        buttons.Add(wx.Button(self, wx.ID_CANCEL, _("&Fechar")))
        sizer.Add(buttons, 0, wx.ALL | wx.EXPAND, 16)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()

        self.btn_connect.SetDefault()
        self.btn_connect.Bind(wx.EVT_BUTTON, lambda e: self._connect())
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self._connect())
        btn_new.Bind(wx.EVT_BUTTON, lambda e: self._edit(None))
        self.btn_edit.Bind(wx.EVT_BUTTON, lambda e: self._edit(self._current()))
        self.btn_delete.Bind(wx.EVT_BUTTON, lambda e: self._delete())
        self.btn_default.Bind(wx.EVT_BUTTON, lambda e: self._toggle_default())
        self.list.Bind(wx.EVT_LISTBOX, lambda e: self._update_default_button())
        self._refresh()
        set_accessible_names(self)
        (self.list if self.store.worlds else btn_new).SetFocus()

    def _current(self) -> World | None:
        i = self.list.GetSelection()
        return self.store.worlds[i] if i != wx.NOT_FOUND else None

    def _refresh(self, select: World | None = None) -> None:
        default = self.store.default
        self.list.Set([w.label + (_(" (padrão)") if w is default else "") for w in self.store.worlds])
        if self.store.worlds:
            idx = self.store.worlds.index(select) if select in self.store.worlds else 0
            self.list.SetSelection(idx)
        has = bool(self.store.worlds)
        for b in (self.btn_connect, self.btn_edit, self.btn_delete, self.btn_default):
            b.Enable(has)
        self._update_default_button()

    def _update_default_button(self) -> None:
        w = self._current()
        is_default = w is not None and w is self.store.default
        self.btn_default.SetLabel(_("Remover &padrão") if is_default else _("Definir como &padrão"))
        self.Layout()

    def _toggle_default(self) -> None:
        w = self._current()
        if w is None:
            return
        if w is self.store.default:
            self.store.set_default(None)
            msg = _("{name} não conecta mais ao abrir o programa.").format(name=w.name)
        else:
            self.store.set_default(w)
            msg = _("{name} vai conectar ao abrir o programa.").format(name=w.name)
        self._refresh(w)
        speech = getattr(self.GetParent(), "speech", None)
        if speech is not None:
            speech.speak(msg, interrupt=True)
        self.list.SetFocus()

    def _edit(self, world: World | None) -> None:
        with WorldDialog(self, world) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                new = dlg.world()
                self.store.put(new, replacing=world)
                if world is not None and world.name != new.name:
                    self.GetParent().world_renamed(world.name, new)
                self.GetParent().world_saved(new)
                self._refresh(new)
        self.list.SetFocus()

    def _delete(self) -> None:
        w = self._current()
        if w and wx.MessageBox(_("Excluir o mundo {name}?").format(name=w.name), _("Excluir mundo"),
                               wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) == wx.YES:
            self.store.remove(w)
            self._refresh()
        self.list.SetFocus()

    def _connect(self) -> None:
        w = self._current()
        if w:
            self.selected = w
            self.EndModal(wx.ID_OK)
