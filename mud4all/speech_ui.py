"""Janelas da fala: tipos de voz e linhas silenciadas."""

from __future__ import annotations

import wx

from .i18n import _
from .speech import MODE_LABELS, MODES, NATIVE, SAME, VOICE_TYPE_LABELS, VOICE_TYPES, Speech
from .wxutil import ok_cancel_buttons, set_accessible_names
from .voices import MENU_LANGUAGES, SPEEDS, engine_label, speed_label, step_speed, group_by_language, pick_default


class VoiceTypesDialog(wx.Dialog):
    """Configura cada tipo de voz: motor, voz, velocidade, modo e interrupções."""

    def __init__(self, parent, speech: Speech) -> None:
        super().__init__(parent, title=_("Tipos de voz"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.speech = speech
        self.original = speech.snapshot()
        self.kind = VOICE_TYPES[0]
        self._voices: list = []

        main = wx.BoxSizer(wx.HORIZONTAL)
        left = wx.BoxSizer(wx.VERTICAL)
        left.Add(wx.StaticText(self, label=_("&Tipo de voz:")), 0, wx.BOTTOM, 6)
        self.types = wx.ListBox(self, choices=[_(VOICE_TYPE_LABELS[k]) for k in VOICE_TYPES],
                                size=(200, 200), name=_("Tipo de voz"))
        left.Add(self.types, 1, wx.EXPAND)
        main.Add(left, 0, wx.ALL | wx.EXPAND, 12)

        grid = wx.FlexGridSizer(0, 2, 10, 10)

        def row(label, ctrl):
            grid.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(ctrl, 1, wx.EXPAND)
            return ctrl

        self.engine = row(_("&Motor de fala:"), wx.Choice(self, name=_("Motor de fala")))
        self.voice = row(_("&Voz:"), wx.Choice(self, name=_("Voz")))
        self.speed = row(_("Ve&locidade:"), wx.Choice(self, choices=[speed_label(x) for x in SPEEDS],
                                                   name=_("Velocidade")))
        self.mode = row(_("&Modo:"), wx.Choice(self, choices=[_(MODE_LABELS[m]) for m in MODES], name=_("Modo")))
        grid.AddGrowableCol(1)
        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(grid, 0, wx.EXPAND)
        self.stop_on_typing = wx.CheckBox(self, label=_("&Calar esta voz quando eu digitar"))
        self.note = wx.StaticText(self, label="")
        right.Add(self.stop_on_typing, 0, wx.TOP, 12)
        right.Add(self.note, 0, wx.TOP, 12)
        test = wx.Button(self, label=_("&Testar"))
        right.Add(test, 0, wx.TOP, 12)
        main.Add(right, 1, wx.ALL | wx.EXPAND, 12)

        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(main, 1, wx.EXPAND)
        buttons = ok_cancel_buttons(self, _("Salvar"))
        outer.Add(buttons, 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(outer)
        self.SetMinSize((max(self.GetSize().width, 760), self.GetSize().height))
        self.SetSize(self.GetMinSize())
        self.CentreOnParent()

        self.types.Bind(wx.EVT_LISTBOX, self._on_type)
        self.engine.Bind(wx.EVT_CHOICE, lambda e: self._on_engine())
        test.Bind(wx.EVT_BUTTON, lambda e: self._test())
        self.Bind(wx.EVT_BUTTON, self._on_cancel, id=wx.ID_CANCEL)
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self.types.SetSelection(0)
        self._load()
        set_accessible_names(self)
        self.types.SetFocus()

    # opções de motor para o tipo atual
    def _engine_options(self) -> list[str]:
        opts = [] if self.kind == "incoming" else [SAME]
        if self.kind == "output":
            opts.append(NATIVE)
        return opts + ["auto"] + self.speech.engines()

    @staticmethod
    def _engine_text(name: str) -> str:
        return {SAME: _("Igual ao texto do MUD"), NATIVE: _("Deixar com o leitor de tela"),
                "auto": _("Automático")}.get(name, _(engine_label(name)))

    def _load(self) -> None:
        st = self.speech.type_settings(self.kind)
        self._engines = self._engine_options()
        self.engine.Set([self._engine_text(e) for e in self._engines])
        current = st.get("engine", "auto")
        if current not in self._engines:
            current = "auto"  # motor que não está aberto (ou o speech-dispatcher puro): vale o automático
        self.engine.SetSelection(self._engines.index(current))
        self.speed.SetSelection(SPEEDS.index(step_speed(float(st.get("speed", 1.0)), 0)))
        self.mode.SetSelection(MODES.index(st.get("mode", "queue")) if st.get("mode") in MODES else 0)
        self.stop_on_typing.SetValue(bool(st.get("stop_on_typing")))
        self._on_engine(st.get("voice"))

    def _on_engine(self, saved_voice=None) -> None:
        engine = self._engines[self.engine.GetSelection()]
        own = engine not in (SAME, NATIVE)
        self._voices = [v for _lang, g in group_by_language(self.speech.voices(engine), only=MENU_LANGUAGES,
                                                         keep=saved_voice or self.speech.type_settings(self.kind).get("voice"))
                        for v in g] if own else []
        self.voice.Set([v.label for v in self._voices] or [_("(sem escolha de voz)")])
        self.voice.Enable(bool(self._voices))
        self.speed.Enable(own)
        self.mode.Enable(engine != NATIVE)
        # Com o leitor de tela, quem decide quando calar é ele: a caixa não teria efeito.
        self.stop_on_typing.Enable(engine != NATIVE)
        if engine == NATIVE:
            self.note.SetLabel(_("O leitor de tela lê esta parte sozinho; o programa não fala."))
        elif engine == SAME:
            self.note.SetLabel(_("Usa o motor, a voz e a velocidade do texto do MUD."))
        elif not self._voices:
            self.note.SetLabel(_("Este motor usa a voz configurada no próprio leitor de tela."))
        else:
            self.note.SetLabel("")
        if self._voices:
            saved = saved_voice if saved_voice is not None else self.speech.type_settings(self.kind).get("voice")
            idx = next((i for i, v in enumerate(self._voices) if v.id == saved), None)
            if idx is None:
                default = pick_default(self._voices)
                idx = self._voices.index(default) if default else 0
            self.voice.SetSelection(idx)
        else:
            self.voice.SetSelection(0)
        self.Layout()

    def _store(self) -> None:
        st = self.speech.type_settings(self.kind)
        st["engine"] = self._engines[self.engine.GetSelection()]
        sel = self.voice.GetSelection()
        st["voice"] = self._voices[sel].id if self._voices and sel != wx.NOT_FOUND else st.get("voice")
        st["speed"] = SPEEDS[self.speed.GetSelection()]
        st["mode"] = MODES[self.mode.GetSelection()]
        st["stop_on_typing"] = self.stop_on_typing.GetValue()

    def _on_type(self, event) -> None:
        self._store()
        self.kind = VOICE_TYPES[self.types.GetSelection()]
        self._load()

    def _test(self) -> None:
        self._store()
        self.speech.apply_settings()
        if self.speech.native(self.kind):
            self.speech.speak(_("Esta voz fica com o leitor de tela."), interrupt=True)
        else:
            self.speech.speak_as(self.kind, _("Esta é a voz de {kind}.").format(kind=_(VOICE_TYPE_LABELS[self.kind]).lower()), True)

    def _on_ok(self, event) -> None:
        self._store()
        self.speech.apply_settings()
        event.Skip()

    def _on_cancel(self, event) -> None:
        self.speech.restore(self.original)
        event.Skip()


class GagsDialog(wx.Dialog):
    """Linhas que não devem ser faladas (ou nem mostradas), com curingas do VipMud."""

    ACTIONS = ("Não falar", "Não falar nem mostrar")

    def __init__(self, parent, gags: list[dict]) -> None:
        super().__init__(parent, title=_("Linhas silenciadas"), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.gags = [dict(g) for g in gags]
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=_("&Linhas silenciadas:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)
        self.list = wx.ListBox(self, size=(640, 200), name=_("Linhas silenciadas"))
        sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 12)

        grid = wx.FlexGridSizer(0, 2, 10, 10)
        grid.Add(wx.StaticText(self, label=_("&Padrão:")), 0, wx.ALIGN_CENTER_VERTICAL)
        self.pattern = wx.TextCtrl(self, name=_("Padrão"))
        self.pattern.SetHint(_("ex.: * diz: *   (curingas: * ? # % [abc] [!abc])"))
        grid.Add(self.pattern, 1, wx.EXPAND)
        grid.Add(wx.StaticText(self, label=_("&Ação:")), 0, wx.ALIGN_CENTER_VERTICAL)
        self.action = wx.Choice(self, choices=[_(a) for a in self.ACTIONS], name=_("Ação"))
        self.action.SetSelection(0)
        grid.Add(self.action, 1, wx.EXPAND)
        grid.AddGrowableCol(1)
        sizer.Add(grid, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 12)
        sizer.Add(wx.StaticText(self, label=_("O padrão vale para a linha inteira: use * antes ou depois do texto. "
                                              "Maiúsculas e minúsculas são iguais.")), 0, wx.ALL, 12)

        row = wx.BoxSizer(wx.HORIZONTAL)
        add = wx.Button(self, label=_("A&dicionar"))
        self.btn_update = wx.Button(self, label=_("Al&terar"))
        self.btn_remove = wx.Button(self, label=_("&Remover"))
        for b in (add, self.btn_update, self.btn_remove):
            row.Add(b, 0, wx.RIGHT, 8)
        sizer.Add(row, 0, wx.LEFT | wx.RIGHT, 12)
        buttons = ok_cancel_buttons(self, _("Salvar"))
        sizer.Add(buttons, 0, wx.ALL | wx.EXPAND, 12)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()

        add.Bind(wx.EVT_BUTTON, lambda e: self._add())
        self.btn_update.Bind(wx.EVT_BUTTON, lambda e: self._update())
        self.btn_remove.Bind(wx.EVT_BUTTON, lambda e: self._remove())
        self.list.Bind(wx.EVT_LISTBOX, lambda e: self._select())
        self._refresh()
        set_accessible_names(self)
        self.pattern.SetFocus()

    def _label(self, g: dict) -> str:
        return f"{g['pattern']}  ({_(self.ACTIONS[1]) if g.get('hide') else _(self.ACTIONS[0])})"

    def _refresh(self, select: int | None = None) -> None:
        self.list.Set([self._label(g) for g in self.gags])
        if self.gags:
            self.list.SetSelection(select if select is not None else 0)
            self._select()
        for b in (self.btn_update, self.btn_remove):
            b.Enable(bool(self.gags))

    def _select(self) -> None:
        i = self.list.GetSelection()
        if i != wx.NOT_FOUND:
            self.pattern.SetValue(self.gags[i]["pattern"])
            self.action.SetSelection(1 if self.gags[i].get("hide") else 0)

    def _entry(self) -> dict | None:
        pattern = self.pattern.GetValue().strip()
        if not pattern:
            wx.MessageBox(_("Digite o padrão da linha."), _("Falta o padrão"), wx.OK | wx.ICON_WARNING, self)
            self.pattern.SetFocus()
            return None
        return {"pattern": pattern, "hide": self.action.GetSelection() == 1}

    def _add(self) -> None:
        g = self._entry()
        if g:
            self.gags.append(g)
            self._refresh(len(self.gags) - 1)
            self.pattern.SetFocus()

    def _update(self) -> None:
        i = self.list.GetSelection()
        g = self._entry()
        if g and i != wx.NOT_FOUND:
            self.gags[i] = g
            self._refresh(i)

    def _remove(self) -> None:
        i = self.list.GetSelection()
        if i != wx.NOT_FOUND:
            del self.gags[i]
            self._refresh(max(0, i - 1) if self.gags else None)
            self.list.SetFocus()
