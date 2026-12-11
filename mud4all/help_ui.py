"""Janela de ajuda: busca, a lista de assuntos e o texto do assunto escolhido."""

from __future__ import annotations

import wx

from .help import search, topics
from .i18n import _, get_language
from .wxutil import set_accessible_names

ANNOUNCE_AFTER_MS = 800  # fala quantos assuntos achou só depois que a pessoa para de digitar


class HelpDialog(wx.Dialog):
    """Setas escolhem o assunto; Enter ou Tab vão para o texto; Esc fecha.

    `topic` é o nome do assunto que abre escolhido; `speak(mensagem)` anuncia o resultado da busca.
    """

    def __init__(self, parent, topic: str = "start", speak=None) -> None:
        super().__init__(parent, title=_("Ajuda do MUD4all"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.all_topics = topics(get_language())
        self.shown = list(self.all_topics)
        self.speak_message = speak
        self._announce_timer = None
        sizer = wx.BoxSizer(wx.VERTICAL)

        query = wx.BoxSizer(wx.HORIZONTAL)
        query.Add(wx.StaticText(self, label=_("&Buscar na ajuda:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.query = wx.TextCtrl(self, name=_("Buscar na ajuda"))
        query.Add(self.query, 1)
        sizer.Add(query, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 12)

        panes = wx.BoxSizer(wx.HORIZONTAL)
        left = wx.BoxSizer(wx.VERTICAL)
        left.Add(wx.StaticText(self, label=_("&Assuntos:")), 0, wx.BOTTOM, 4)
        self.list = wx.ListBox(self, choices=[t.title for t in self.shown], size=(270, 380), name=_("Assuntos"))
        left.Add(self.list, 1, wx.EXPAND)
        panes.Add(left, 0, wx.EXPAND | wx.RIGHT, 12)

        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(wx.StaticText(self, label=_("&Texto:")), 0, wx.BOTTOM, 4)
        self.text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP | wx.TE_RICH2,
                                size=(520, 380), name=_("Texto"))
        right.Add(self.text, 1, wx.EXPAND)
        panes.Add(right, 1, wx.EXPAND)
        sizer.Add(panes, 1, wx.EXPAND | wx.ALL, 12)

        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(wx.Button(self, wx.ID_OK, _("Fechar")))
        buttons.Realize()
        sizer.Add(buttons, 0, wx.ALIGN_RIGHT | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.SetEscapeId(wx.ID_OK)

        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.list.Bind(wx.EVT_LISTBOX, lambda e: self._show(self.list.GetSelection()))
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.text.SetFocus())
        self.query.Bind(wx.EVT_TEXT, lambda e: self._search())
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroy)
        start = next((i for i, t in enumerate(self.shown) if t.name == topic), 0)
        self.list.SetSelection(start)
        self._show(start)
        set_accessible_names(self)
        self.list.SetFocus()

    def _show(self, index: int) -> None:
        if 0 <= index < len(self.shown):
            topic = self.shown[index]
            self.text.SetValue(f"{topic.title}\n\n{topic.body}")
        else:
            self.text.SetValue(_("Nenhum assunto encontrado."))
        self.text.SetInsertionPoint(0)

    def _search(self) -> None:
        self.shown = search(self.all_topics, self.query.GetValue())
        self.list.Set([t.title for t in self.shown])
        if self.shown:
            self.list.SetSelection(0)
        self._show(0)
        if self.speak_message is None:
            return
        self._stop_timer()
        self._announce_timer = wx.CallLater(ANNOUNCE_AFTER_MS, self._announce)

    def _announce(self) -> None:
        if not self.shown:
            self.speak_message(_("Nenhum assunto encontrado."))
        else:
            self.speak_message(_("Assuntos encontrados: {count}.").format(count=len(self.shown)))

    def _stop_timer(self) -> None:
        if self._announce_timer is not None:
            self._announce_timer.Stop()
            self._announce_timer = None

    def _on_destroy(self, event) -> None:
        if event.GetEventObject() is self:
            self._stop_timer()
        event.Skip()

    def _on_key(self, event) -> None:
        code = event.GetKeyCode()
        enter = code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
        focus = wx.Window.FindFocus()
        if focus is self.query and (enter or code == wx.WXK_DOWN):
            self.list.SetFocus()
            return
        if enter and focus is self.list:
            self.text.SetFocus()
            return
        event.Skip()
