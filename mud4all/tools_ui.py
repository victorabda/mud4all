"""Janelas dos caminhos gravados e das palavras guardadas. A lógica fica em walk.py e completion.py."""

from __future__ import annotations

import sys
from typing import Callable, Optional

import wx

from .completion import WordStore
from .i18n import _
from .walk import PathStore, valid_name
from .wxutil import field_name, ok_cancel_buttons, set_accessible_help, set_accessible_names


def _mod() -> str:
    return "Cmd" if sys.platform == "darwin" else "Ctrl"


class FinishPathDialog(wx.Dialog):
    """Termina a gravação: o nome do caminho e como limpar os passos."""

    def __init__(self, parent, count: int) -> None:
        super().__init__(parent, title=_("Terminar gravação"))
        sizer = wx.BoxSizer(wx.VERTICAL)
        label = _("&Nome do caminho ({count} passos gravados):").format(count=count)
        sizer.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.name = wx.TextCtrl(self, size=(420, -1), name=field_name(label))
        sizer.Add(self.name, 0, wx.ALL | wx.EXPAND, 12)
        self.shorten = wx.CheckBox(self, label=_("&Remover idas e voltas inúteis"))
        self.shorten.SetValue(True)
        sizer.Add(self.shorten, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.directions = wx.CheckBox(self, label=_("Guardar &só as direções"))
        sizer.Add(self.directions, 0, wx.LEFT | wx.RIGHT, 12)
        sizer.Add(ok_cancel_buttons(self, _("Gravar")), 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.Bind(wx.EVT_BUTTON, self._ok, id=wx.ID_OK)
        set_accessible_names(self)
        self.name.SetFocus()

    def _ok(self, event) -> None:
        if not valid_name(self.name.GetValue().strip().lstrip(".")):
            wx.MessageBox(_("Dê um nome de uma palavra só ao caminho."), self.GetTitle(),
                          wx.OK | wx.ICON_WARNING, self)
            self.name.SetFocus()
            return
        event.Skip()


class PathDialog(wx.Dialog):
    """Cria ou edita um caminho: o nome e um passo por linha."""

    def __init__(self, parent, name: str, steps: list) -> None:
        super().__init__(parent, title=_("Caminho"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        sizer = wx.BoxSizer(wx.VERTICAL)
        label = _("&Nome do caminho:")
        sizer.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.name = wx.TextCtrl(self, value=name, size=(420, -1), name=field_name(label))
        sizer.Add(self.name, 0, wx.ALL | wx.EXPAND, 12)
        label = _("&Passos (um por linha):")
        sizer.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT, 12)
        self.steps = wx.TextCtrl(self, value="\n".join(steps), size=(420, 200), style=wx.TE_MULTILINE,
                                 name=field_name(label))
        sizer.Add(self.steps, 1, wx.ALL | wx.EXPAND, 12)
        sizer.Add(ok_cancel_buttons(self, _("Salvar")), 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.Bind(wx.EVT_BUTTON, self._ok, id=wx.ID_OK)
        set_accessible_names(self)
        self.name.SetFocus()

    def values(self):
        """(nome, passos) como estão nos campos, sem o ponto inicial do nome."""
        steps = [line.strip() for line in self.steps.GetValue().splitlines() if line.strip()]
        return self.name.GetValue().strip().lstrip("."), steps

    def _ok(self, event) -> None:
        name, steps = self.values()
        problem = None
        if not valid_name(name):
            problem, field = _("Dê um nome de uma palavra só ao caminho."), self.name
        elif not steps:
            problem, field = _("Escreva ao menos um passo."), self.steps
        if problem:
            wx.MessageBox(problem, self.GetTitle(), wx.OK | wx.ICON_WARNING, self)
            field.SetFocus()
            return
        event.Skip()


class _ListDialog(wx.Dialog):
    """Uma lista com as ações pelo teclado e por botões."""

    def __init__(self, parent, title: str, label: str, hint: str, buttons: list) -> None:
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.list = wx.ListBox(self, size=(560, 240), name=field_name(label))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        text = wx.StaticText(self, label=hint)
        text.Wrap(560)
        sizer.Add(text, 0, wx.LEFT | wx.RIGHT, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        for caption, action in buttons:
            button = wx.Button(self, label=caption)
            button.Bind(wx.EVT_BUTTON, lambda e, action=action: action())
            row.Add(button, 0, wx.RIGHT, 8)
        row.AddStretchSpacer()
        row.Add(wx.Button(self, wx.ID_CANCEL, _("&Fechar")))
        sizer.Add(row, 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.hint = hint

    def _ready(self) -> None:
        set_accessible_names(self)
        set_accessible_help(self.list, self.hint)
        self.list.SetFocus()

    def _fill(self, labels: list, select: int = 0) -> None:
        self.list.Set(labels)
        if labels:
            self.list.SetSelection(max(0, min(select, len(labels) - 1)))

    def _on_key(self, event) -> None:
        code = event.GetKeyCode()
        if code == wx.WXK_ESCAPE:
            self.EndModal(wx.ID_CANCEL)
        elif not self.list.HasFocus():
            event.Skip()
        elif code == wx.WXK_INSERT or (event.CmdDown() and code == ord("N")):
            self.new()
        elif code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.edit()
        elif code in (wx.WXK_DELETE, wx.WXK_BACK, wx.WXK_NUMPAD_DELETE):
            self.delete()
        else:
            event.Skip()

    def new(self) -> None:
        raise NotImplementedError

    def edit(self) -> None:
        raise NotImplementedError

    def delete(self) -> None:
        raise NotImplementedError


class PathsDialog(_ListDialog):
    """Os caminhos do mundo da aba. Cada mudança é salva na hora."""

    def __init__(self, parent, store: PathStore, world: Optional[str], speak: Callable[[str], None]) -> None:
        hint = _("Na lista: Enter edita, {mod}+N cria, Delete exclui e Esc fecha. Para andar, digite um ponto "
                 "e o nome; com dois pontos, você volta.").format(mod=_mod())
        super().__init__(parent, _("Meus caminhos"), _("&Caminhos:"), hint,
                         [(_("&Novo..."), self.new), (_("&Editar..."), self.edit), (_("E&xcluir"), self.delete)])
        self.store, self.world, self.speak = store, world, speak
        self.names: list = []
        self._refresh()
        self._ready()

    def _refresh(self, select: Optional[str] = None) -> None:
        previous = self.list.GetSelection()
        paths = self.store.paths(self.world)
        self.names = sorted(paths, key=str.casefold)
        index = self.names.index(select) if select in self.names else previous
        self._fill([f".{name}: {', '.join(paths[name])}" for name in self.names], index)

    def _current(self) -> Optional[str]:
        i = self.list.GetSelection()
        return self.names[i] if 0 <= i < len(self.names) else None

    def _open(self, old: Optional[str]) -> None:
        with PathDialog(self, old or "", self.store.paths(self.world).get(old, [])) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                name, steps = dlg.values()
                other = self.store.find(self.world, name)
                if other is None or other == old or wx.MessageBox(
                    _("Já existe o caminho {name}. Substituir?").format(name=other), _("Caminho"),
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self,
                ) == wx.YES:
                    self.store.put(self.world, name, steps, replacing=old)
                    self._refresh(name)
                    self.speak(_("Salvo."))
        self.list.SetFocus()

    def new(self) -> None:
        """Cria um caminho."""
        self._open(None)

    def edit(self) -> None:
        """Edita o caminho escolhido."""
        name = self._current()
        self._open(name)

    def delete(self) -> None:
        """Apaga o caminho escolhido, depois de confirmar."""
        name = self._current()
        if name is not None and wx.MessageBox(
            _("Excluir {name}?").format(name=name), _("Excluir"), wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self,
        ) == wx.YES:
            self.store.remove(self.world, name)
            self._refresh()
            self.speak(_("{name} excluído.").format(name=name))
        self.list.SetFocus()


class WordsDialog(_ListDialog):
    """As palavras guardadas do mundo da aba."""

    def __init__(self, parent, store: WordStore, world: Optional[str], speak: Callable[[str], None]) -> None:
        hint = _("Na lista: {mod}+N adiciona, Enter edita, Delete exclui e Esc fecha.").format(mod=_mod())
        super().__init__(parent, _("Palavras guardadas"), _("&Palavras:"), hint,
                         [(_("&Novo..."), self.new), (_("&Editar..."), self.edit), (_("E&xcluir"), self.delete)])
        self.store, self.world, self.speak = store, world, speak
        self._refresh()
        self._ready()

    def _refresh(self, select: int = 0) -> None:
        self._fill(self.store.words(self.world), select)

    def _current(self) -> Optional[str]:
        i = self.list.GetSelection()
        words = self.store.words(self.world)
        return words[i] if 0 <= i < len(words) else None

    def _open(self, old: Optional[str]) -> None:
        with wx.TextEntryDialog(self, _("Palavra ou frase:"), _("Palavras guardadas"), old or "") as dlg:
            if dlg.ShowModal() == wx.ID_OK and dlg.GetValue().strip():
                if old is not None:
                    self.store.remove(self.world, old)
                if self.store.add(self.world, dlg.GetValue()):
                    self._refresh()
                    self.speak(_("Salvo."))
        self.list.SetFocus()

    def new(self) -> None:
        """Guarda uma palavra nova."""
        self._open(None)

    def edit(self) -> None:
        """Edita a palavra escolhida."""
        self._open(self._current())

    def delete(self) -> None:
        """Apaga a palavra escolhida."""
        word = self._current()
        if word is not None:
            index = self.list.GetSelection()
            self.store.remove(self.world, word)
            self._refresh(index)
            self.speak(_("{name} excluído.").format(name=word))
        self.list.SetFocus()
