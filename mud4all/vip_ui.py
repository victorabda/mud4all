"""A linguagem do VipMud na janela: a ponte de cada aba com o interpretador e as janelas
de importar arquivos, ver os arquivos carregados e as variáveis. A lógica fica em mud4all/vip.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Optional, Tuple

import wx

from .i18n import _
from .logs import open_path
from .scripts_ui import _modifier_names
from .vip.bridge import Bridge
from .vip.interpreter import Ask
from .vip.library import ScriptFile, guess_world
from .vip.manager import ScriptManager
from .wxutil import field_name, ok_cancel_buttons, set_accessible_help, set_accessible_names


def make_bridge(session) -> Bridge:
    """Ponte entre o interpretador e uma aba (Session de session_ui.py)."""
    frame = session.frame
    alive = session._alive

    def schedule(seconds: float, fn):
        def run() -> None:
            if alive["alive"]:
                fn()

        return wx.CallLater(max(int(seconds * 1000), 1), run)

    def cancel(handle) -> None:
        try:
            if handle.IsRunning():
                handle.Stop()
        except Exception:
            pass

    def send(command: str) -> None:
        if not session.conn.server_echo:  # nunca responder sozinho a um pedido de senha
            session._send_shown(command)

    def speak(text: str, kind: str, force: bool) -> None:
        if kind == "incoming":
            session.speech.speak_incoming(text)
        else:
            session.speech.speak_as(kind, text)

    def ask(request: Ask, answer) -> None:
        if request.kind == "pick":
            answer(pick(request.title, request.items, request.selected))
            return
        with wx.TextEntryDialog(frame, request.title, _("Pergunta do script")) as dlg:
            value = dlg.GetValue() if dlg.ShowModal() == wx.ID_OK else None
        frame._focus_entry()
        answer(value)

    def pick(title: str, items: tuple, selected: int) -> Optional[str]:
        captions = [caption for caption, _value in items]
        with wx.SingleChoiceDialog(frame, title or _("Escolha um item:"), _("Pergunta do script"), captions) as dlg:
            dlg.SetSelection(min(max(selected, 0), len(captions) - 1))
            value = items[dlg.GetSelection()][1] if dlg.ShowModal() == wx.ID_OK else None
        frame._focus_entry()
        return value

    def clipboard(text: Optional[str] = None) -> str:
        if not wx.TheClipboard.Open():
            return ""
        try:
            if text is not None:
                wx.TheClipboard.SetData(wx.TextDataObject(text))
                return text
            data = wx.TextDataObject()
            return data.GetText() if wx.TheClipboard.GetData(data) else ""
        finally:
            wx.TheClipboard.Close()

    return Bridge(
        frame.vip, frame.sound, session,
        send=send, show=session.append, speak=speak, status=session._on_status,
        active=lambda: session.active, schedule=schedule, cancel=cancel,
        world=lambda: session.script_world, character=lambda: session.world.character if session.world else "",
        is_connected=lambda: session.conn.connected, recent=session.recent.get, gmcp=lambda: session.gmcp,
        output_text=session.output.GetValue, window_alias=session.runner.window_alias, ask=ask, pick_now=pick,
        bell=wx.Bell, clipboard=clipboard, set_speech=frame.script_speech, execute_on=frame.execute_on,
        reload=session.load_scripts, tool=session.script_tool,
    )


# ----- janelas -----


def _label(widget_parent, text: str) -> wx.StaticText:
    return wx.StaticText(widget_parent, label=text)


class ImportVipDialog(wx.Dialog):
    """Escolhe para qual mundo vale cada arquivo .set antes de importar.

    Na lista, Espaço (ou as setas para os lados) troca o mundo do arquivo, sem precisar de botão.
    """

    def __init__(self, parent, paths: List[Path], worlds: List[str], current: str | None, typed_on: bool,
                 speak: Callable[[str], None]) -> None:
        super().__init__(parent, title=_("Importar do VipMud"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.paths, self.speak = paths, speak
        self.scopes: List[str | None] = [None] + list(worlds)
        self.chosen = [guess_world(p, worlds, current) for p in paths]
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(_label(self, _("&Arquivos e para quem valem:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.list = wx.ListBox(self, size=(560, 200), name=_("Arquivos e para quem valem"))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        self.hint = _("Na lista, Espaço troca para qual mundo o arquivo vale. Enter importa.")
        hint = _label(self, self.hint)
        hint.Wrap(560)
        sizer.Add(hint, 0, wx.LEFT | wx.RIGHT, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(_label(self, _("&Vale para:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.scope = wx.Choice(self, choices=[self._scope_name(w) for w in self.scopes], name=_("Vale para"))
        row.Add(self.scope, 1)
        sizer.Add(row, 0, wx.ALL | wx.EXPAND, 12)
        self.typed = wx.CheckBox(self, label=_("Executar &comandos de script (#) digitados"))
        self.typed.SetValue(typed_on)
        sizer.Add(self.typed, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        sizer.Add(ok_cancel_buttons(self, _("Importar")), 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self._refresh(0)
        self.list.Bind(wx.EVT_LISTBOX, lambda e: self._sync_choice())
        self.scope.Bind(wx.EVT_CHOICE, lambda e: self._set_scope(self.scope.GetSelection()))
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        set_accessible_names(self)
        set_accessible_help(self.list, self.hint)
        self.list.SetFocus()

    @staticmethod
    def _scope_name(world: str | None) -> str:
        return world if world else _("todos os mundos")

    def _item(self, i: int) -> str:
        return _("{file}: {scope}").format(file=self.paths[i].name, scope=self._scope_name(self.chosen[i]))

    def _refresh(self, select: int) -> None:
        self.list.Set([self._item(i) for i in range(len(self.paths))])
        if self.paths:
            self.list.SetSelection(select)
        self._sync_choice()

    def _sync_choice(self) -> None:
        i = self.list.GetSelection()
        if i != wx.NOT_FOUND:
            self.scope.SetSelection(self.scopes.index(self.chosen[i]))

    def _set_scope(self, index: int) -> None:
        i = self.list.GetSelection()
        if i == wx.NOT_FOUND:
            return
        self.chosen[i] = self.scopes[index % len(self.scopes)]
        self._refresh(i)
        self.speak(self._item(i))

    def _on_key(self, event) -> None:
        code = event.GetKeyCode()
        if self.list.HasFocus() and code in (wx.WXK_SPACE, wx.WXK_RIGHT, wx.WXK_LEFT):
            i = self.list.GetSelection()
            if i != wx.NOT_FOUND:
                step = -1 if code == wx.WXK_LEFT else 1
                self._set_scope(self.scopes.index(self.chosen[i]) + step)
            return
        if self.list.HasFocus() and code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.EndModal(wx.ID_OK)
            return
        event.Skip()

    def choices(self) -> List[Tuple[Path, str | None]]:
        """Cada arquivo a importar com o mundo escolhido para ele (None = todos)."""
        return list(zip(self.paths, self.chosen))


class LinesDialog(wx.Dialog):
    """Uma lista de linhas para ler com as setas (relatório de importação)."""

    def __init__(self, parent, title: str, label: str, lines: List[str]) -> None:
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(_label(self, label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.list = wx.ListBox(self, choices=lines or [_("Nada a relatar.")], size=(680, 320),
                               name=field_name(label))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        close = wx.Button(self, wx.ID_CANCEL, _("&Fechar"))
        sizer.Add(close, 0, wx.ALIGN_RIGHT | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.list.SetSelection(0)
        set_accessible_names(self)
        self.list.SetFocus()


def report_lines(manager: ScriptManager, f: ScriptFile, numpad_speech_key: bool) -> List[str]:
    """Resumo, erros da última carga e os itens do relatório de um arquivo."""
    try:
        report = manager.library.report(f, numpad_speech_key)
    except OSError as e:
        return [_("Não foi possível ler {name}: {error}").format(name=f.name, error=e)]
    lines = [report.summary()]
    for line, message in manager.errors.get(f.source, []):
        text = _("{kind}, linha {line}: {text}").format(kind=_("Erro"), line=line, text=message)
        if text not in lines:
            lines.append(text)
    return lines + [line for line in report.lines() if line not in lines]


class FilesDialog(wx.Dialog):
    """Arquivos do VipMud importados: ligar, desligar, ver o relatório, permitir #exec, abrir, recarregar e excluir."""

    def __init__(self, parent, manager: ScriptManager, speak: Callable[[str], None], reload: Callable[[], None],
                 numpad_speech_key: bool) -> None:
        super().__init__(parent, title=_("Arquivos do VipMud"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.manager, self.speak_message, self.reload = manager, speak, reload
        self.numpad_speech_key = numpad_speech_key
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(_label(self, _("&Arquivos importados:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.list = wx.ListBox(self, size=(680, 240), name=_("Arquivos importados"))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        mod = _modifier_names()[0]
        self.hint = _("Na lista: Enter mostra o relatório, Espaço liga ou desliga, {mod}+E permite ou proíbe "
                      "#exec vindo do jogo, {mod}+O abre no editor, {mod}+R recarrega todos e Delete exclui. "
                      "Arquivo desligado só carrega por #load.").format(mod=mod)
        hint = _label(self, self.hint)
        hint.Wrap(680)
        sizer.Add(hint, 0, wx.LEFT | wx.RIGHT, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        buttons = [
            (_("&Relatório..."), self._report), (_("&Ligar ou desligar"), self._toggle),
            (_("Permitir #&exec"), self._toggle_exec), (_("Abrir no edit&or"), self._open),
            (_("Re&carregar"), self._reload), (_("E&xcluir"), self._delete),
        ]
        for label, handler in buttons:
            button = wx.Button(self, label=label)
            button.Bind(wx.EVT_BUTTON, lambda e, h=handler: h())
            row.Add(button, 0, wx.RIGHT, 6)
        row.AddStretchSpacer()
        row.Add(wx.Button(self, wx.ID_CANCEL, _("&Fechar")))
        sizer.Add(row, 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self._report())
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self._refresh()
        set_accessible_names(self)
        set_accessible_help(self.list, self.hint)
        self.list.SetFocus()

    def _label_of(self, f: ScriptFile) -> str:
        parts = [f.name, f.world or _("todos os mundos"), _("ligado") if f.enabled else _("desligado")]
        if f.allow_exec:
            parts.append(_("#exec do jogo permitido"))
        errors = len(self.manager.errors.get(f.source, []))
        if errors:
            parts.append(_("erros: {count}").format(count=errors))
        return "; ".join(parts)

    def _refresh(self, select: int | None = None) -> None:
        previous = self.list.GetSelection() if select is None else select
        files = self.manager.library.files
        self.list.Set([self._label_of(f) for f in files] or [_("Nenhum arquivo importado.")])
        self.list.SetSelection(min(max(previous, 0), max(len(files) - 1, 0)))

    def _current(self) -> ScriptFile | None:
        i = self.list.GetSelection()
        files = self.manager.library.files
        return files[i] if 0 <= i < len(files) else None

    def _on_key(self, event) -> None:
        if not self.list.HasFocus():
            event.Skip()
            return
        code = event.GetKeyCode()
        command = event.CmdDown() and not event.AltDown()
        if code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self._report()
        elif code == wx.WXK_SPACE and not command:
            self._toggle()
        elif command and code == ord("E"):
            self._toggle_exec()
        elif command and code == ord("O"):
            self._open()
        elif command and code == ord("R"):
            self._reload()
        elif code in (wx.WXK_DELETE, wx.WXK_BACK, wx.WXK_NUMPAD_DELETE):
            self._delete()
        elif code == wx.WXK_ESCAPE:
            self.EndModal(wx.ID_CANCEL)
        else:
            event.Skip()

    def _changed(self, message: str) -> None:
        self.manager.library.save()
        self.manager.sync_permissions()
        self._refresh()
        self.speak_message(message)
        self.list.SetFocus()

    def _report(self) -> None:
        f = self._current()
        if f is None:
            return
        lines = report_lines(self.manager, f, self.numpad_speech_key)
        with LinesDialog(self, _("Relatório de {name}").format(name=f.name), _("&Relatório:"), lines) as dlg:
            dlg.ShowModal()
        self.list.SetFocus()

    def _toggle(self) -> None:
        f = self._current()
        if f is not None:
            f.enabled = not f.enabled
            self._changed((_("{name} ligado.") if f.enabled else _("{name} desligado.")).format(name=f.name))

    def _toggle_exec(self) -> None:
        f = self._current()
        if f is None:
            return
        if not f.allow_exec and wx.MessageBox(
            _("Permitir que {name} execute, com #exec, texto que outra pessoa escreveu no jogo? Quem souber "
              "disso pode mandar seu personagem fazer qualquer coisa.").format(name=f.name),
            _("Permitir #exec"), wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING, self,
        ) != wx.YES:
            self.list.SetFocus()
            return
        f.allow_exec = not f.allow_exec
        self._changed((_("#exec do jogo permitido em {name}.") if f.allow_exec
                       else _("#exec do jogo bloqueado em {name}.")).format(name=f.name))

    def _open(self) -> None:
        f = self._current()
        if f is not None:
            try:
                open_path(self.manager.library.file_path(f))
            except OSError as e:
                wx.MessageBox(str(e), _("Abrir no editor"), wx.OK | wx.ICON_WARNING, self)
            self.speak_message(_("Depois de salvar no editor, recarregue com {mod}+R.").format(
                mod=_modifier_names()[0]))

    def _reload(self) -> None:
        self.reload()
        self._refresh()
        self.speak_message(_("Scripts recarregados."))
        self.list.SetFocus()

    def _delete(self) -> None:
        f = self._current()
        if f is not None and wx.MessageBox(
            _("Excluir {name}? A cópia guardada no MUD4all é apagada; o arquivo original não muda.").format(
                name=f.name), _("Excluir"), wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) == wx.YES:
            self.manager.library.remove(f)
            self.reload()
            self._changed(_("{name} excluído.").format(name=f.name))
        else:
            self.list.SetFocus()


class VariablesDialog(wx.Dialog):
    """Variáveis dos scripts: as desta aba (do mundo) e as de todos os mundos."""

    def __init__(self, parent, interp, manager: ScriptManager, speak: Callable[[str], None]) -> None:
        super().__init__(parent, title=_("Variáveis dos scripts"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.interp, self.manager, self.speak_message = interp, manager, speak
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(_label(self, _("&Variáveis:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.list = wx.ListBox(self, size=(560, 240), name=_("Variáveis"))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(_label(self, _("Va&lor:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.value = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER, name=_("Valor"))
        row.Add(self.value, 1)
        sizer.Add(row, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 12)
        self.hint = _("Enter no valor salva. Na lista, Delete exclui a variável.")
        hint = _label(self, self.hint)
        hint.Wrap(560)
        sizer.Add(hint, 0, wx.ALL, 12)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in ((_("&Salvar valor"), self._save), (_("E&xcluir"), self._delete),
                               (_("&Restaurar os valores padrão deste mundo"), self._reset)):
            button = wx.Button(self, label=label)
            button.Bind(wx.EVT_BUTTON, lambda e, h=handler: h())
            buttons.Add(button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer()
        buttons.Add(wx.Button(self, wx.ID_CANCEL, _("&Fechar")))
        sizer.Add(buttons, 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.entries: list = []
        self.list.Bind(wx.EVT_LISTBOX, lambda e: self._show())
        self.value.Bind(wx.EVT_TEXT_ENTER, lambda e: self._save())
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self._refresh()
        set_accessible_names(self)
        set_accessible_help(self.list, self.hint)
        self.list.SetFocus()

    def _refresh(self, select: int | None = None) -> None:
        previous = self.list.GetSelection() if select is None else select
        self.entries = [(name, value, self.interp.locals) for name, value, _d in self.interp.locals.items()]
        self.entries += [(name, value, self.manager.runtime.globals)
                         for name, value, _d in self.manager.runtime.globals.items()
                         if name not in self.interp.locals]
        labels = [_("@{name} = {value} ({scope})").format(
            name=name, value=value, scope=_("este mundo") if table is self.interp.locals else _("todos os mundos"))
            for name, value, table in self.entries]
        self.list.Set(labels or [_("Nenhuma variável.")])
        self.list.SetSelection(min(max(previous, 0), max(len(self.entries) - 1, 0)))
        self._show()

    def _current(self):
        i = self.list.GetSelection()
        return self.entries[i] if 0 <= i < len(self.entries) else None

    def _show(self) -> None:
        entry = self._current()
        self.value.ChangeValue(entry[1] if entry else "")

    def _on_key(self, event) -> None:
        if self.list.HasFocus() and event.GetKeyCode() in (wx.WXK_DELETE, wx.WXK_BACK, wx.WXK_NUMPAD_DELETE):
            self._delete()
            return
        event.Skip()

    def _save(self) -> None:
        entry = self._current()
        if entry is None:
            self.speak_message(_("Nenhuma variável."))
            return
        name, _value, table = entry
        table.set(name, self.value.GetValue())
        self.manager.save_variables(force=True)
        self._refresh()
        self.speak_message(_("@{name} salva.").format(name=name))

    def _delete(self) -> None:
        entry = self._current()
        if entry is None:
            return
        name, _value, table = entry
        if not self._confirm(_("Excluir a variável @{name}?").format(name=name), _("Excluir")):
            return
        table.remove(name)
        self.manager.save_variables(force=True)
        self._refresh()
        self.speak_message(_("@{name} excluída.").format(name=name))
        self.list.SetFocus()

    def _confirm(self, question: str, title: str) -> bool:
        answer = wx.MessageBox(question, title, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self)
        if answer != wx.YES:
            self.list.SetFocus()
        return answer == wx.YES

    def _reset(self) -> None:
        if not self._confirm(_("Voltar todas as variáveis deste mundo ao valor que os arquivos dão a elas? "
                               "Os valores atuais são perdidos."), _("Restaurar os valores padrão")):
            return
        self.interp.locals.reset()
        self.manager.save_variables(force=True)
        self._refresh()
        self.speak_message(_("Valores padrão restaurados."))
        self.list.SetFocus()
