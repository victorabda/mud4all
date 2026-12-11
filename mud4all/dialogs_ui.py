"""Preferências, busca na saída e sons pedidos pelo MUD."""

from __future__ import annotations

import sys
from pathlib import Path

import wx

from .i18n import AUTO, LANGUAGES, _
from .config import DEFAULTS
from .scripts import SEPARATORS
from .server_sounds import status_label
from .wxutil import ok_cancel_buttons, set_accessible_names
from .fonts import DEFAULT_FONT_SIZE, FONT_SIZES
from .wxutil import open_in_system


class PreferencesDialog(wx.Dialog):
    """Preferências gerais do programa: idioma, tamanho do texto, atalho da fala, separador e logs."""

    def __init__(self, parent, language: str, font_size: int, logs: dict, focus_logs: bool = False,
                 numpad_key: bool = True, separator: str = "", typed_scripts: bool = False) -> None:
        super().__init__(parent, title=_("Preferências"))
        self.codes = [AUTO] + list(LANGUAGES)
        labels = [_("Automático (idioma do sistema)")] + list(LANGUAGES.values())  # cada idioma no próprio idioma
        sizer = wx.BoxSizer(wx.VERTICAL)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label=_("&Idioma do programa:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.language = wx.Choice(self, choices=labels, name=_("Idioma do programa"))
        self.language.SetSelection(self.codes.index(language) if language in self.codes else 0)
        row.Add(self.language, 1)
        sizer.Add(row, 0, wx.EXPAND | wx.ALL, 16)
        if sys.platform == "darwin":
            note = wx.StaticText(self, label=_("Os menus do próprio macOS (Window, Hide, Quit) mudam de idioma "
                                               "ao reabrir o programa."))
            note.Wrap(420)
            sizer.Add(note, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 16)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label=_("&Tamanho do texto:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        sizes = [_("{size} pontos").format(size=x) + (_(" (padrão)") if x == DEFAULT_FONT_SIZE else "")
                 for x in FONT_SIZES]
        self.font_size = wx.Choice(self, choices=sizes, name=_("Tamanho do texto"))
        self.font_size.SetSelection(FONT_SIZES.index(font_size))
        row.Add(self.font_size, 1)
        sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 16)
        self.numpad_key = wx.CheckBox(self, label=_("O * do teclado &numérico liga e desliga a fala"))
        self.numpad_key.SetValue(numpad_key)
        sizer.Add(self.numpad_key, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 16)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(self, label=_("Se&parar comandos na linha digitada:")), 0,
                wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.separators = ["", *SEPARATORS]
        self.separator = wx.Choice(self, choices=[_("Desligado"), *SEPARATORS],
                                   name=_("Separar comandos na linha digitada"))
        self.separator.SetSelection(self.separators.index(separator))
        row.Add(self.separator, 1)
        sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 16)
        self.typed_scripts = wx.CheckBox(self, label=_("Executar &comandos de script (#) digitados"))
        self.typed_scripts.SetValue(typed_scripts)
        sizer.Add(self.typed_scripts, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 16)

        sizer.Add(wx.StaticText(self, label=_("Logs (valem para todos os mundos)")), 0, wx.LEFT | wx.RIGHT, 16)
        grid = wx.FlexGridSizer(0, 2, 10, 8)
        self.log_choices: dict[str, tuple[wx.Choice, list[int]]] = {}

        def choice(key, label, name, options, text, zero):
            try:
                current = max(0, int(logs.get(key, DEFAULTS["logs"][key])))
            except (TypeError, ValueError):
                current = DEFAULTS["logs"][key]
            # Um valor escrito à mão no config.json aparece na lista, para não ser perdido.
            values = sorted(set(options) | {current}, key=lambda v: (v == 0, v))
            grid.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            ctrl = wx.Choice(self, choices=[text.format(number=v) if v else zero for v in values], name=name)
            ctrl.SetSelection(values.index(current))
            grid.Add(ctrl, 1, wx.EXPAND)
            self.log_choices[key] = (ctrl, values)

        choice("max_file_mb", _("Tamanho má&ximo de cada arquivo:"), _("Tamanho máximo de cada arquivo"),
               (1, 5, 10, 20, 0), "{number} MB", _("Sem limite"))
        choice("max_total_mb", _("Li&mite por mundo (apaga os mais antigos):"), _("Limite por mundo"),
               (25, 50, 100, 200, 0), "{number} MB", _("Sem limite"))
        choice("keep_days", _("&Apagar logs com mais de:"), _("Apagar logs com mais de"),
               (7, 30, 90, 365, 0), _("{number} dias"), _("Nunca apagar por idade"))
        grid.AddGrowableCol(1)
        sizer.Add(grid, 0, wx.EXPAND | wx.ALL, 16)
        self.timestamps = wx.CheckBox(self, label=_("Gravar a &data e o horário em cada linha"))
        self.timestamps.SetValue(bool(logs.get("timestamps")))
        sizer.Add(self.timestamps, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 16)

        buttons = ok_cancel_buttons(self, _("Salvar"))
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        set_accessible_names(self)
        (self.log_choices["max_file_mb"][0] if focus_logs else self.language).SetFocus()

    def selected_language(self) -> str:
        """O código do idioma escolhido."""
        return self.codes[self.language.GetSelection()]

    def selected_font_size(self) -> int:
        """O tamanho de texto escolhido."""
        return FONT_SIZES[self.font_size.GetSelection()]

    def selected_separator(self) -> str:
        """O separador de comandos escolhido."""
        return self.separators[self.separator.GetSelection()]

    def selected_logs(self) -> dict:
        """Os limites dos logs e a opção de horário, no formato do config.json."""
        chosen = {key: values[ctrl.GetSelection()] for key, (ctrl, values) in self.log_choices.items()}
        chosen["timestamps"] = self.timestamps.GetValue()
        return chosen


class SearchDialog(wx.Dialog):
    """Pergunta o texto a buscar na saída."""

    def __init__(self, parent, query: str) -> None:
        super().__init__(parent, title=_("Buscar na tela"))
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=_("&Texto a buscar:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.query = wx.TextCtrl(self, value=query, size=(420, -1), name=_("Texto a buscar"))
        sizer.Add(self.query, 0, wx.ALL | wx.EXPAND, 12)
        sizer.Add(ok_cancel_buttons(self, _("Buscar")), 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        set_accessible_names(self)
        self.query.SetFocus()
        self.query.SelectAll()


class ServerSoundsDialog(wx.Dialog):
    """Os últimos sons que o MUD pediu e se foram achados na pasta do mundo."""

    def __init__(self, parent, world: str, history: list, folder: Path) -> None:
        super().__init__(parent, title=_("Sons pedidos pelo MUD"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.folder = folder
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=_("Ú&ltimos pedidos de {name}, do mais novo ao mais antigo:").format(
            name=world)), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        items = [f"{name}: {status_label(status)}" for name, status in reversed(history)]
        self.list = wx.ListBox(self, choices=items or [_("Nenhum pedido nesta conexão.")], size=(600, 240),
                               name=_("Últimos pedidos"))
        self.list.SetSelection(0)
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)
        note = wx.StaticText(self, label=_("Para ouvir um som que falta, coloque o arquivo na pasta deste mundo "
                                           "com o mesmo nome. OGG e MP3 servem no lugar de WAV e MIDI."))
        note.Wrap(600)
        sizer.Add(note, 0, wx.LEFT | wx.RIGHT, 12)
        row = wx.BoxSizer(wx.HORIZONTAL)
        folder_button = wx.Button(self, label=_("Abrir a &pasta deste mundo"))
        row.Add(folder_button, 0, wx.RIGHT, 8)
        row.AddStretchSpacer()
        row.Add(wx.Button(self, wx.ID_CANCEL, _("&Fechar")))
        sizer.Add(row, 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        folder_button.Bind(wx.EVT_BUTTON, lambda e: open_in_system(self, self.folder, _("Som")))
        set_accessible_names(self)
        self.list.SetFocus()
