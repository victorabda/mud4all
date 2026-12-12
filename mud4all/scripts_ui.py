"""Janelas de aliases, triggers e keys. A lógica fica em scripts.py."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Optional

import wx

from .help_ui import HelpDialog
from .i18n import _
from .scripts import (
    CONTAINS, DIGITS, KEY_NAMES, LETTERS, WILDCARD, Alias, Key, ScriptStore, Trigger, combo_problem, make_combo,
    split_combo,
)
from .patterns import escape
from .sound import EFFECT, EXTENSIONS, MUSIC, SoundPlayer, import_sound
from .wxutil import field_name, ok_cancel_buttons, set_accessible_help, set_accessible_names

_WX_KEYS = {getattr(wx, f"WXK_F{i}"): f"F{i}" for i in range(1, 13)}
_WX_KEYS.update({getattr(wx, f"WXK_NUMPAD{i}"): f"Num{i}" for i in range(10)})
# Com o Num Lock desligado, o teclado numérico manda estas no lugar dos números.
_WX_KEYS.update({
    wx.WXK_NUMPAD_INSERT: "Num0", wx.WXK_NUMPAD_END: "Num1", wx.WXK_NUMPAD_DOWN: "Num2",
    wx.WXK_NUMPAD_PAGEDOWN: "Num3", wx.WXK_NUMPAD_LEFT: "Num4", wx.WXK_NUMPAD_BEGIN: "Num5",
    wx.WXK_NUMPAD_RIGHT: "Num6", wx.WXK_NUMPAD_HOME: "Num7", wx.WXK_NUMPAD_UP: "Num8",
    wx.WXK_NUMPAD_PAGEUP: "Num9", wx.WXK_NUMPAD_DELETE: "NumDecimal",
    wx.WXK_NUMPAD_ADD: "NumPlus", wx.WXK_NUMPAD_SUBTRACT: "NumMinus", wx.WXK_NUMPAD_MULTIPLY: "NumMultiply",
    wx.WXK_NUMPAD_DIVIDE: "NumDivide", wx.WXK_NUMPAD_DECIMAL: "NumDecimal",
    wx.WXK_UP: "Up", wx.WXK_DOWN: "Down", wx.WXK_LEFT: "Left", wx.WXK_RIGHT: "Right", wx.WXK_HOME: "Home",
    wx.WXK_END: "End", wx.WXK_PAGEUP: "PageUp", wx.WXK_PAGEDOWN: "PageDown", wx.WXK_INSERT: "Insert",
    wx.WXK_DELETE: "Delete",
})
_MODIFIER_CODES = (wx.WXK_CONTROL, wx.WXK_RAW_CONTROL, wx.WXK_SHIFT, wx.WXK_ALT, wx.WXK_COMMAND)


def combo_from_event(event: wx.KeyEvent) -> Optional[str]:
    """A tecla apertada como texto ("Ctrl-F1"), ou None se não pode ser uma key.

    "Ctrl" é o Cmd no macOS, como no resto do wx; a tecla Control do macOS fica de fora.
    """
    if sys.platform == "darwin" and event.RawControlDown():
        return None
    code = event.GetKeyCode()
    name = _WX_KEYS.get(code)
    if name is None and 0 < code < 128 and chr(code) in LETTERS + DIGITS:
        name = chr(code)
    if name is None:
        return None
    return make_combo(name, event.CmdDown(), event.AltDown(), event.ShiftDown())


def key_name_label(name: str) -> str:
    """Nome de uma tecla como o usuário a conhece."""
    if name.startswith("Num"):
        rest = name[3:]
        rest = {"Plus": "+", "Minus": "-", "Multiply": "*", "Divide": "/", "Decimal": _("vírgula")}.get(rest, rest)
        return _("Teclado numérico {key}").format(key=rest)
    translated = {
        "Up": _("Seta para cima"), "Down": _("Seta para baixo"), "Left": _("Seta para a esquerda"),
        "Right": _("Seta para a direita"),
    }
    return translated.get(name, name)


def _modifier_names() -> tuple:
    return ("Cmd", "Option", "Shift") if sys.platform == "darwin" else ("Ctrl", "Alt", "Shift")


def combo_label(combo: str) -> str:
    """A combinação de teclas como é mostrada, com os nomes traduzidos."""
    key, *flags = split_combo(combo)
    used = [name for name, on in zip(_modifier_names(), flags) if on]
    return "+".join(used + [key_name_label(key)])


def _summary(commands: list) -> str:
    text = ", ".join(c for c in commands if c.strip())
    return text if len(text) <= 60 else text[:57] + "..."


# O assunto da ajuda que cada janela abre.
HELP_TOPICS = {"aliases": "alias_first", "triggers": "trigger_first", "keys": "keys"}


def _is_help_key(event) -> bool:
    """Ctrl+Shift+H (Cmd no macOS), o mesmo atalho da ajuda na janela principal."""
    return event.CmdDown() and event.ShiftDown() and not event.AltDown() and event.GetKeyCode() == ord("H")


def _open_help(dialog: wx.Window, kind: str, speak) -> None:
    focus = wx.Window.FindFocus()
    with HelpDialog(dialog, HELP_TOPICS[kind], speak) as help_dialog:
        help_dialog.ShowModal()
    if focus:
        focus.SetFocus()  # volta para onde a pessoa estava


class ItemDialog(wx.Dialog):
    """Base das janelas de edição: campos, "vale para", "ativo" e os botões."""

    def __init__(self, parent, title: str, store: ScriptStore, kind: str, item, scope: Optional[str],
                 world: Optional[str], original) -> None:
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.store, self.kind, self.original, self.world = store, kind, original, world
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        self.grid = wx.FlexGridSizer(0, 2, 8, 10)
        self.grid.AddGrowableCol(1)
        self.sizer.Add(self.grid, 1, wx.ALL | wx.EXPAND, 16)
        self.item = item
        self._scope = scope
        self.help_texts: list = []
        self.help_speak = None  # para a ajuda anunciar o resultado da busca

    def row(self, label: str, ctrl):
        """Um campo com o rótulo antes dele (o rótulo precisa ser criado primeiro).

        O nome lido pelo leitor de tela é o próprio rótulo (WCAG 2.5.3).
        """
        text = wx.StaticText(self, label=label)
        control = ctrl()
        control.SetName(text.GetLabelText().rstrip(":"))
        self.grid.Add(text, 0, wx.ALIGN_CENTER_VERTICAL)
        self.grid.Add(control, 1, wx.EXPAND)
        return control

    def wide(self, ctrl):
        """Um controle que já traz o próprio texto (caixa de marcar ou botão)."""
        self.grid.Add((0, 0))
        self.grid.Add(ctrl, 0)
        return ctrl

    def commands_field(self, label: str, commands: list) -> wx.TextCtrl:
        """Cria o campo de várias linhas para os comandos, um por linha."""
        return self.row(label, lambda: wx.TextCtrl(self, value="\n".join(commands), style=wx.TE_MULTILINE,
                                                   size=(440, 90)))

    def instruction(self, text: str, field: wx.Window) -> None:
        """Instrução visível abaixo do campo, que o leitor de tela também lê nele."""
        label = self.wide(wx.StaticText(self, label=text))
        label.Wrap(440)
        self.help_texts.append((field, text))

    def finish(self, first: wx.Window) -> None:
        """Acrescenta o fim comum às janelas (escopo, ativo e botões) e põe o foco em `first`."""
        choices = [_("Todos os mundos")]
        if self.world:
            choices.append(_("Só em {name}").format(name=self.world))
        self.scope_choice = self.row(_("&Vale para:"), lambda: wx.Choice(self, choices=choices))
        self.scope_choice.SetSelection(1 if self._scope and self.world else 0)
        self.enabled = self.wide(wx.CheckBox(self, label=_("&Ativo")))
        self.enabled.SetValue(self.item.enabled)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        help_button = wx.Button(self, label=_("Ajuda"))
        help_button.Bind(wx.EVT_BUTTON, lambda e: _open_help(self, self.kind, self.help_speak))
        bottom.Add(help_button, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)
        bottom.Add(ok_cancel_buttons(self, _("Salvar")), 1, wx.EXPAND)
        self.sizer.Add(bottom, 0, wx.ALL | wx.EXPAND, 12)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_help_key)
        self.SetSizerAndFit(self.sizer)
        self.CentreOnParent()
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        set_accessible_names(self)
        for field, text in self.help_texts:
            set_accessible_help(field, text)
        first.SetFocus()

    def _on_help_key(self, event) -> None:
        if _is_help_key(event):
            _open_help(self, self.kind, self.help_speak)
        else:
            event.Skip()

    def scope(self) -> Optional[str]:
        """Onde o item vai valer: o nome do mundo, ou None para todos."""
        return self.world if self.scope_choice.GetSelection() == 1 else None

    def warn(self, message: str, field: wx.Window) -> None:
        """Mostra o que falta preencher e leva o foco ao campo."""
        wx.MessageBox(message, _("Falta uma informação"), wx.OK | wx.ICON_WARNING, self)
        field.SetFocus()

    def taken(self, key: str, field: wx.Window) -> bool:
        """True, depois de avisar, se já existe outro item igual no mesmo lugar."""
        found = self.store.find(self.kind, key, self.scope())
        if found is None or found is self.original:
            return False
        self.warn(_("Já existe um item igual aqui. Mude o nome ou a tecla, ou edite o que já existe."), field)
        return True

    def _on_ok(self, event) -> None:
        if self.validate_item():
            event.Skip()

    def validate_item(self) -> bool:
        """Confere os campos e preenche o item; False mantém a janela aberta."""
        raise NotImplementedError


def _lines(ctrl: wx.TextCtrl) -> list:
    return [line for line in ctrl.GetValue().splitlines() if line.strip()]


class AliasDialog(ItemDialog):
    """Janela de criar ou editar um alias."""

    def __init__(self, parent, store, item: Alias, scope, world, original, **unused) -> None:
        super().__init__(parent, _("Alias"), store, "aliases", item, scope, world, original)
        self.help_speak = unused.get("speak")
        self.name = self.row(_("Quando eu &digitar:"), lambda: wx.TextCtrl(self, value=item.name))
        self.commands = self.commands_field(_("&Enviar estes comandos (um por linha):"), item.commands)
        self.instruction(_("%1 é a primeira palavra digitada depois do alias, %2 a segunda, e %0 é tudo."),
                         self.commands)
        self.finish(self.name)

    def validate_item(self) -> bool:
        """Exige uma palavra só como nome e pelo menos um comando."""
        name = self.name.GetValue().strip()
        if not name or len(name.split()) > 1:
            self.warn(_("Escreva o alias como uma palavra só."), self.name)
            return False
        if not _lines(self.commands):
            self.warn(_("Escreva pelo menos um comando."), self.commands)
            return False
        if self.taken(name, self.name):
            return False
        self.item = Alias(name, _lines(self.commands), self.enabled.GetValue())
        return True


class TriggerDialog(ItemDialog):
    """Janela de criar ou editar um trigger."""

    MODES = (CONTAINS, WILDCARD)

    def __init__(self, parent, store, item: Trigger, scope, world, original, player: SoundPlayer,
                 speak, from_line: str = "", **unused) -> None:
        super().__init__(parent, _("Trigger"), store, "triggers", item, scope, world, original)
        self.player, self.speak_message = player, speak
        self.help_speak = speak
        self.sound = item.sound  # nome na pasta de sons, ou o caminho de um arquivo recém-escolhido
        self.new_sound = False
        self.name = self.row(_("&Nome (opcional):"), lambda: wx.TextCtrl(self, value=item.name))
        self.pattern = self.row(_("&Quando aparecer:"), lambda: wx.TextCtrl(self, value=item.pattern))
        self.mode = self.row(_("&Comparar:"), lambda: wx.Choice(
            self, choices=[_("A linha contém o texto"), _("A linha inteira, com curingas")]))
        self.mode.SetSelection(self.MODES.index(item.mode) if item.mode in self.MODES else 0)
        self.instruction(_("Curingas: * é qualquer texto, # um dígito, ? um caractere. "
                           "O que cada * pegar fica em %1, %2..."), self.pattern)
        self.commands = self.commands_field(_("&Enviar comandos (um por linha):"), item.commands)
        self.sound_field = self.row(_("Som:"), lambda: wx.TextCtrl(self, value=item.sound, style=wx.TE_READONLY))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        choose = wx.Button(self, label=_("Escol&her som..."))
        self.listen = wx.Button(self, label=_("&Ouvir"))
        self.clear = wx.Button(self, label=_("&Tirar o som"))
        for b in (choose, self.listen, self.clear):
            buttons.Add(b, 0, wx.RIGHT, 8)
        self.grid.Add((0, 0))
        self.grid.Add(buttons)
        self.volume = self.row(_("Vo&lume do som (0 a 100):"), lambda: wx.SpinCtrl(
            self, min=0, max=100, initial=item.volume))
        self.random = self.wide(wx.CheckBox(self, label=_("Sortear entre os arquivos n&umerados")))
        self.random.SetValue(item.random_sound)
        self.loop = self.wide(wx.CheckBox(self, label=_("Re&petir até eu parar")))
        self.loop.SetValue(item.loop)
        self.music = self.wide(wx.CheckBox(self, label=_("Tocar como &música de fundo")))
        self.music.SetValue(item.music)
        self.speak_text = self.row(_("&Falar outro texto:"), lambda: wx.TextCtrl(self, value=item.speak))
        self.gag = self.wide(wx.CheckBox(self, label=_("Não falar a l&inha")))
        self.gag.SetValue(item.gag)
        self.hide = self.wide(wx.CheckBox(self, label=_("Escon&der a linha")))
        self.hide.SetValue(item.hide)
        self.stop_sounds = self.wide(wx.CheckBox(self, label=_("Pa&rar os sons que estiverem tocando")))
        self.stop_sounds.SetValue(item.stop_sounds)
        # Criado a partir de uma linha recebida: ao comparar a linha inteira, os curingas dela viram literais.
        self.from_line = from_line
        if from_line:
            self.mode.Bind(wx.EVT_CHOICE, lambda e: self._mode_changed())
        choose.Bind(wx.EVT_BUTTON, lambda e: self._choose_sound())
        self.listen.Bind(wx.EVT_BUTTON, lambda e: self._listen())
        self.clear.Bind(wx.EVT_BUTTON, lambda e: self._clear_sound(choose))
        self._update_sound_buttons()
        self.finish(self.pattern)

    def _mode_changed(self) -> None:
        literal = escape(self.from_line)
        current = self.pattern.GetValue()
        if self.MODES[self.mode.GetSelection()] == WILDCARD and current == self.from_line:
            self.pattern.ChangeValue(literal)
        elif self.MODES[self.mode.GetSelection()] == CONTAINS and current == literal:
            self.pattern.ChangeValue(self.from_line)

    def _update_sound_buttons(self) -> None:
        for b in (self.listen, self.clear):
            b.Enable(bool(self.sound))

    def _choose_sound(self) -> None:
        kinds = ";".join(f"*{ext}" for ext in EXTENSIONS)
        with wx.FileDialog(self, _("Escolher som"), wildcard=_("Sons") + f" ({kinds})|{kinds}",
                           style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            self.sound = dlg.GetPath()
        self.new_sound = True
        self.sound_field.SetValue(Path(self.sound).name)
        self._update_sound_buttons()

    def _listen(self) -> None:
        if not self.player.settings.get("on", True):
            self.speak_message(_("Os sons estão silenciados."))
            return
        # Ouvir toca uma vez só, mesmo com "repetir" marcado.
        error = self.player.play(self.sound, self.volume.GetValue(), self.random.GetValue(),
                                 kind=MUSIC if self.music.GetValue() else EFFECT)
        if error:
            wx.MessageBox(_("Não foi possível tocar o som: {error}").format(error=error), _("Som"),
                          wx.OK | wx.ICON_WARNING, self)

    def _clear_sound(self, focus: wx.Window) -> None:
        self.sound, self.new_sound = "", False
        self.sound_field.SetValue("")
        focus.SetFocus()  # o botão em que estava fica desativado
        self._update_sound_buttons()
        self.speak_message(_("Som retirado."))

    def validate_item(self) -> bool:
        """Exige o texto que dispara e alguma ação."""
        pattern = self.pattern.GetValue().strip()
        if not pattern:
            self.warn(_("Escreva o texto que dispara o trigger."), self.pattern)
            return False
        commands = _lines(self.commands)
        speak = self.speak_text.GetValue().strip()
        if not (commands or self.sound or speak or self.gag.GetValue() or self.hide.GetValue()
                or self.stop_sounds.GetValue()):
            self.warn(_("Escolha o que o trigger faz: comandos, som, fala, calar a linha ou parar os sons."), self.commands)
            return False
        name = self.name.GetValue().strip()
        if self.taken(name or pattern, self.name):
            return False
        sound = self.sound
        if sound and self.new_sound:
            try:
                sound = import_sound(Path(sound), self.random.GetValue())
            except OSError as e:
                wx.MessageBox(_("Não foi possível copiar o som: {error}").format(error=e), _("Som"),
                              wx.OK | wx.ICON_WARNING, self)
                return False
        self.item = Trigger(
            name, pattern, self.MODES[self.mode.GetSelection()], commands, sound, self.volume.GetValue(),
            self.random.GetValue(), speak, self.gag.GetValue(), self.hide.GetValue(), self.enabled.GetValue(),
            self.loop.GetValue(), self.music.GetValue(), self.stop_sounds.GetValue())
        return True


class KeyDialog(ItemDialog):
    """A tecla é escolhida apertando-a num campo, ou pela lista e pelas caixas.

    A captura é um campo de texto, e não um botão, porque no macOS um botão não
    recebe o foco (nem as teclas) sem a "Navegação pelo teclado" ligada.
    Tab, Esc e Enter continuam funcionando no campo: ele não prende o foco.
    """

    def __init__(self, parent, store, item: Key, scope, world, original, speak, numpad_speech_key: bool,
                 **unused) -> None:
        super().__init__(parent, _("Key"), store, "keys", item, scope, world, original)
        self.speak_message, self.numpad_speech_key = speak, numpad_speech_key
        self.help_speak = speak
        # Não é somente leitura: no macOS um campo assim também não recebe o foco. O que for apertado
        # é tratado em _on_key e não chega a ser escrito.
        self.capture = self.row(_("Aperte a &tecla:"), lambda: wx.TextCtrl(self))
        hint = _("Com o cursor neste campo, aperte a tecla ou a combinação. Tab passa para o próximo.")
        if sys.platform == "darwin":
            hint += " " + _("No macOS, as teclas F podem pedir a tecla fn junto.")
        self.instruction(hint, self.capture)
        self.status = self.wide(wx.StaticText(self, label=""))  # o resultado, também para quem enxerga
        self.key = self.row(_("Ou escol&ha na lista:"), lambda: wx.Choice(
            self, choices=[key_name_label(k) for k in KEY_NAMES]))
        self.modifiers = [self.wide(wx.CheckBox(self, label=name)) for name in _modifier_names()]
        if item.combo:
            self._show(item.combo)
        else:
            self.key.SetSelection(wx.NOT_FOUND)  # senão a primeira da lista (F1) já viria escolhida
        self.commands = self.commands_field(_("&Enviar estes comandos (um por linha):"), item.commands)
        self.key.Bind(wx.EVT_CHOICE, lambda e: self._chosen())
        for box in self.modifiers:
            box.Bind(wx.EVT_CHECKBOX, lambda e: self._chosen())
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.finish(self.capture)

    def _show(self, combo: str) -> None:
        key, *flags = split_combo(combo)
        if key in KEY_NAMES:
            self.key.SetSelection(KEY_NAMES.index(key))
        for box, on in zip(self.modifiers, flags):
            box.SetValue(on)
        self.capture.ChangeValue(combo_label(combo))

    def combo(self) -> str:
        """A combinação escolhida, ou texto vazio se não há tecla."""
        i = self.key.GetSelection()
        if i == wx.NOT_FOUND:
            return ""
        return make_combo(KEY_NAMES[i], *(box.GetValue() for box in self.modifiers))

    def _chosen(self) -> None:
        """Escolha pela lista ou pelas caixas."""
        combo = self.combo()
        if combo:
            self.capture.ChangeValue(combo_label(combo))
            self._set_status(self._problem(combo) or "")

    def _set_status(self, message: str) -> None:
        self.status.SetLabel(message)
        self.status.Wrap(440)
        self.Layout()
        self.Fit()

    def _on_key(self, event) -> None:
        code = event.GetKeyCode()
        leaves = (wx.WXK_TAB, wx.WXK_ESCAPE, wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
        mac_control = sys.platform == "darwin" and event.RawControlDown()  # usada pelo VoiceOver
        if not self.capture.HasFocus() or code in _MODIFIER_CODES or code in leaves or mac_control:
            event.Skip()
            return
        self.press(combo_from_event(event))

    def press(self, combo: Optional[str]) -> None:
        """Uma tecla apertada no campo de captura; None se ela não pode ser usada."""
        if combo is None:
            message = _("Essa tecla não pode ser usada.")
            self._set_status(message)
        else:
            self._show(combo)
            problem = self._problem(combo)
            self._set_status(problem or "")
            message = problem or combo_label(combo)
        self.speak_message(message)

    def _problem(self, combo: str) -> Optional[str]:
        problem = combo_problem(combo, self.numpad_speech_key)
        if problem == "reserved":
            return _("{key} já é usada pelo programa.").format(key=combo_label(combo))
        if problem == "typing":
            return _("{key} serve para escrever ou ler o texto. Junte Ctrl ou Alt.").format(key=combo_label(combo))
        if problem:
            return _("Essa tecla não pode ser usada.")
        return None

    def validate_item(self) -> bool:
        """Exige uma tecla permitida e pelo menos um comando."""
        combo = self.combo()
        if not combo:
            self.warn(_("Escolha a tecla."), self.capture)
            return False
        problem = self._problem(combo)
        if problem:
            self.warn(problem, self.capture)
            return False
        if not _lines(self.commands):
            self.warn(_("Escreva pelo menos um comando."), self.commands)
            return False
        if self.taken(combo, self.capture):
            return False
        self.item = Key(combo, _lines(self.commands), self.enabled.GetValue())
        return True


class ScriptsDialog(wx.Dialog):
    """Lista de aliases, triggers ou keys: criar, editar, duplicar, ligar, desligar e excluir.

    Mostra os de todos os mundos e os do mundo da aba atual. Cada mudança é salva na hora.
    """

    EDITORS = {"aliases": AliasDialog, "triggers": TriggerDialog, "keys": KeyDialog}

    def __init__(self, parent, kind: str, store: ScriptStore, world: Optional[str], player: SoundPlayer,
                 speak, numpad_speech_key: bool = True) -> None:
        title = {"aliases": _("Aliases"), "triggers": _("Triggers"), "keys": _("Keys")}[kind]
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.kind, self.store, self.world = kind, store, world
        self.speak_message = speak
        self.extra = {"player": player, "speak": speak, "numpad_speech_key": numpad_speech_key}
        sizer = wx.BoxSizer(wx.VERTICAL)
        label = {"aliases": _("&Aliases:"), "triggers": _("&Triggers:"), "keys": _("&Keys:")}[kind]
        sizer.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.list = wx.ListBox(self, size=(680, 260), name=field_name(label))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        # Sem a "Navegação pelo teclado" do macOS, o Tab não chega aos botões: a lista faz tudo.
        hint = _("Na lista: Enter edita, {mod}+N cria, {mod}+D duplica, Espaço liga ou desliga, "
                 "Delete exclui e Esc fecha.").format(mod=_modifier_names()[0])
        hint += " " + _("{mod}+Shift+H abre a ajuda.").format(mod=_modifier_names()[0])
        help_label = wx.StaticText(self, label=hint)
        help_label.Wrap(680)
        sizer.Add(help_label, 0, wx.LEFT | wx.RIGHT, 12)
        self.hint = hint
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_new = wx.Button(self, label=_("&Novo..."))
        self.btn_edit = wx.Button(self, label=_("&Editar..."))
        self.btn_copy = wx.Button(self, label=_("D&uplicar..."))
        self.btn_toggle = wx.Button(self, label=_("&Ligar ou desligar"))
        self.btn_delete = wx.Button(self, label=_("E&xcluir"))
        for b in (self.btn_new, self.btn_edit, self.btn_copy, self.btn_toggle, self.btn_delete):
            row.Add(b, 0, wx.RIGHT, 8)
        row.AddStretchSpacer()
        self.btn_help = wx.Button(self, label=_("Ajuda"))
        row.Add(self.btn_help, 0, wx.RIGHT, 8)
        row.Add(wx.Button(self, wx.ID_CANCEL, _("&Fechar")))
        sizer.Add(row, 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.btn_help.Bind(wx.EVT_BUTTON, lambda e: _open_help(self, self.kind, self.speak_message))
        self.btn_new.Bind(wx.EVT_BUTTON, lambda e: self._new())
        self.btn_edit.Bind(wx.EVT_BUTTON, lambda e: self._edit())
        self.btn_copy.Bind(wx.EVT_BUTTON, lambda e: self._duplicate())
        self.btn_toggle.Bind(wx.EVT_BUTTON, lambda e: self._toggle())
        self.btn_delete.Bind(wx.EVT_BUTTON, lambda e: self._delete())
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self._edit())
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.entries: list = []
        self._refresh()
        set_accessible_names(self)
        set_accessible_help(self.list, self.hint)
        self.list.SetFocus()

    def _on_key(self, event) -> None:
        """Atalhos da lista, para fazer tudo sem precisar chegar aos botões."""
        if _is_help_key(event):
            _open_help(self, self.kind, self.speak_message)
            return
        if not self.list.HasFocus():
            event.Skip()
            return
        code = event.GetKeyCode()
        command = event.CmdDown() and not event.AltDown()
        if command and code == ord("N") or code == wx.WXK_INSERT:
            self._new()
        elif command and code == ord("D"):
            self._duplicate()
        elif code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            if self.entries:
                self._edit()
            else:
                self._new()
        elif code == wx.WXK_SPACE and not command:
            self._toggle()
        elif code in (wx.WXK_DELETE, wx.WXK_BACK, wx.WXK_NUMPAD_DELETE):
            self._delete()
        elif code == wx.WXK_ESCAPE:
            if self.IsModal():
                self.EndModal(wx.ID_CANCEL)
            else:
                self.Close()
        else:
            event.Skip()

    def _name(self, item) -> str:
        if self.kind == "keys":
            return combo_label(item.combo)
        if self.kind == "triggers":
            return item.name or item.pattern
        return item.name

    def _label(self, item, scope: Optional[str]) -> str:
        parts = [self._name(item)]
        if self.kind == "triggers":
            actions = []
            if item.commands:
                actions.append(_summary(item.commands))
            if item.stop_sounds:
                actions.append(_("para os sons"))
            if item.sound:
                actions.append(_("música") if item.music else _("som"))
                if item.loop:
                    actions.append(_("repete"))
            if item.speak:
                actions.append(_("fala"))
            if item.hide:
                actions.append(_("esconde"))
            elif item.gag:
                actions.append(_("cala"))
            parts.append(", ".join(actions))
        else:
            parts.append(_summary(item.commands))
        parts.append(_("só em {name}").format(name=scope) if scope else _("todos os mundos"))
        if not item.enabled:
            parts.append(_("desligado"))  # no final, para não separar o nome dos comandos
        return "; ".join(p for p in parts if p)

    def _refresh(self, select=None) -> None:
        previous = self.list.GetSelection()
        self.entries = self.store.listing(self.kind, self.world)
        self.list.Set([self._label(item, scope) for item, scope in self.entries])
        if self.entries:
            index = next((i for i, (item, _scope) in enumerate(self.entries) if item is select), None)
            if index is None:
                index = min(max(previous, 0), len(self.entries) - 1)
            self.list.SetSelection(index)
        for b in (self.btn_edit, self.btn_copy, self.btn_toggle, self.btn_delete):
            b.Enable(bool(self.entries))

    def _current(self):
        i = self.list.GetSelection()
        return self.entries[i] if i != wx.NOT_FOUND and i < len(self.entries) else (None, None)

    def _open_editor(self, item, scope: Optional[str], original, old_scope: Optional[str]) -> None:
        editor = self.EDITORS[self.kind]
        with editor(self, self.store, item=item, scope=scope, world=self.world, original=original,
                    **self.extra) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                self.store.put(self.kind, dlg.item, dlg.scope(), replacing=original, old_world=old_scope)
                self._refresh(dlg.item)
                self.speak_message(_("Salvo."))
        self.list.SetFocus()

    def _new(self) -> None:
        blank = {"aliases": Alias(""), "triggers": Trigger("", ""), "keys": Key("")}[self.kind]
        self._open_editor(blank, self.world, None, None)

    def _edit(self) -> None:
        item, scope = self._current()
        if item is not None:
            self._open_editor(item, scope, item, scope)

    def _duplicate(self) -> None:
        item, scope = self._current()
        if item is None:
            return
        clone = copy.deepcopy(item)
        if self.kind == "keys":
            clone.combo = ""
        else:
            clone.name = _("{name} (cópia)").format(name=self._name(item))
            if self.kind == "aliases":
                clone.name = item.name + "2"  # o alias precisa ser uma palavra só
        self._open_editor(clone, scope, None, None)

    def _toggle(self) -> None:
        item, _scope = self._current()
        if item is None:
            return
        item.enabled = not item.enabled
        self.store.save()
        self._refresh(item)
        message = _("{name} ligado.") if item.enabled else _("{name} desligado.")
        self.speak_message(message.format(name=self._name(item)))
        self.list.SetFocus()

    def _delete(self) -> None:
        item, scope = self._current()
        if item is not None and wx.MessageBox(
            _("Excluir {name}?").format(name=self._name(item)), _("Excluir"),
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self,
        ) == wx.YES:
            name = self._name(item)
            self.store.remove(self.kind, item, scope)
            self._refresh()
            self.speak_message(_("{name} excluído.").format(name=name))
        self.list.SetFocus()


class ExportDialog(wx.Dialog):
    """Escolhe o que vai no pacote: de onde e quais tipos."""

    def __init__(self, parent, world: Optional[str]) -> None:
        super().__init__(parent, title=_("Exportar scripts e sons"))
        self.world = world
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=_("&Exportar:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        choices = [_("Os que valem para todos os mundos")]
        if world:
            choices.append(_("Os de {name} e os de todos os mundos").format(name=world))
        self.scope = wx.Choice(self, choices=choices, name=_("Exportar"))
        self.scope.SetSelection(len(choices) - 1)
        sizer.Add(self.scope, 0, wx.ALL | wx.EXPAND, 12)
        self.kinds = {}
        for kind, label in (("aliases", _("&Aliases")), ("triggers", _("&Triggers, com os sons")),
                            ("keys", _("&Keys"))):
            box = wx.CheckBox(self, label=label)
            box.SetValue(True)
            sizer.Add(box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
            self.kinds[kind] = box
        sizer.Add(ok_cancel_buttons(self, _("Exportar...")), 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        set_accessible_names(self)
        self.scope.SetFocus()

    def items(self, store: ScriptStore) -> dict:
        """Os itens dos tipos marcados, no escopo escolhido."""
        world = self.world if self.scope.GetSelection() == 1 else None
        result = {}
        for kind, box in self.kinds.items():
            if box.GetValue():
                result[kind] = [item for item, _scope in store.listing(kind, world)]
        return result


class ImportDialog(wx.Dialog):
    """Mostra o que o pacote traz, com o que cada item envia ao MUD, antes de gravar."""

    def __init__(self, parent, lines: list, ignored: int, world: Optional[str]) -> None:
        super().__init__(parent, title=_("Importar scripts e sons"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.world = world
        sizer = wx.BoxSizer(wx.VERTICAL)
        warning = wx.StaticText(self, label=_("Confira o que cada item envia ao MUD antes de importar. "
                                              "Importe só pacotes de quem você confia."))
        warning.Wrap(640)
        sizer.Add(warning, 0, wx.ALL, 12)
        sizer.Add(wx.StaticText(self, label=_("&O pacote traz:")), 0, wx.LEFT | wx.RIGHT, 12)
        self.list = wx.ListBox(self, choices=lines, size=(640, 240), name=_("O pacote traz"))
        if lines:
            self.list.SetSelection(0)
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        if ignored:
            note = wx.StaticText(self, label=_("{count} arquivos do pacote foram ignorados: não são sons "
                                               "ou estão fora da pasta.").format(count=ignored))
            note.Wrap(640)
            sizer.Add(note, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        sizer.Add(wx.StaticText(self, label=_("Importar &para:")), 0, wx.LEFT | wx.RIGHT, 12)
        choices = [_("Todos os mundos")]
        if world:
            choices.append(_("Só em {name}").format(name=world))
        self.scope = wx.Choice(self, choices=choices, name=_("Importar para"))
        self.scope.SetSelection(len(choices) - 1)
        sizer.Add(self.scope, 0, wx.ALL | wx.EXPAND, 12)
        self.replace = wx.CheckBox(self, label=_("&Substituir os que têm o mesmo nome"))
        sizer.Add(self.replace, 0, wx.LEFT | wx.RIGHT, 12)
        sizer.Add(ok_cancel_buttons(self, _("Importar")), 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        set_accessible_names(self)
        self.list.SetFocus()

    def target(self) -> Optional[str]:
        """Para onde importar: o nome do mundo, ou None para todos."""
        return self.world if self.scope.GetSelection() == 1 else None
