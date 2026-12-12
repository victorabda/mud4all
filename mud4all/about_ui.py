"""Janela Sobre."""

from __future__ import annotations

import io

import wx
import wx.adv

from . import __version__, apng
from .build import version_text
from .i18n import ABOUT_TEXT, _, app_name
from .wxutil import set_accessible_names
from .wxutil import ICON_PATH


ABOUT_AUTHOR = "Victor Augusto Borges Dias de Almeida"
ABOUT_URL = "https://github.com/victorabda/mud4all"


def brmud_logo(dark: bool, width: int = 360) -> list[tuple[wx.BitmapBundle, int]]:
    """Quadros do logo da BrMUD Engine (fundo claro ou escuro), nítidos também em telas Retina."""
    path = ICON_PATH.with_name("brmud-engine-escuro.png" if dark else "brmud-engine-claro.png")
    if not path.exists():
        return []
    result = []
    for png, delay in apng.frames(path.read_bytes()):
        image = wx.Image(io.BytesIO(png), wx.BITMAP_TYPE_PNG)
        height = round(width * image.GetHeight() / image.GetWidth())
        bundle = wx.BitmapBundle.FromBitmaps(
            [wx.Bitmap(image.Scale(width * k, height * k, wx.IMAGE_QUALITY_HIGH)) for k in (1, 2)])
        result.append((bundle, delay))
    return result


ABOUT_SPEECH_DELAY = 800  # milissegundos


class AboutDialog(wx.Dialog):
    """Janela Sobre: logo, nome, versão e um texto, falado inteiro ao abrir e que dá para reler com as setas."""

    def __init__(self, parent) -> None:
        super().__init__(parent, title=_("Sobre o {app}").format(app=app_name()))
        sizer = wx.BoxSizer(wx.VERTICAL)

        self.logo_step = 0
        self.logo_dark = wx.SystemSettings.GetAppearance().IsDark()
        self.logo_frames = brmud_logo(self.logo_dark)
        if self.logo_frames:
            self.logo = wx.StaticBitmap(self, bitmap=self.logo_frames[0][0])
            sizer.Add(self.logo, 0, wx.ALIGN_CENTER_HORIZONTAL | wx.ALL, 16)

        names = wx.BoxSizer(wx.VERTICAL)
        title = wx.StaticText(self, label=app_name())
        title.SetFont(title.GetFont().Scaled(2.0).Bold())
        names.Add(title, 0, wx.ALIGN_CENTER_HORIZONTAL | wx.BOTTOM, 4)
        names.Add(wx.StaticText(self, label=_("Cliente de MUD acessível")), 0, wx.ALIGN_CENTER_HORIZONTAL | wx.BOTTOM, 2)
        names.Add(wx.StaticText(self, label=_("Versão {version}").format(version=version_text(__version__))), 0, wx.ALIGN_CENTER_HORIZONTAL)
        sizer.Add(names, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)

        # Texto num campo somente leitura: o leitor de tela lê e navega por linhas e palavras.
        body = _(ABOUT_TEXT).format(author=ABOUT_AUTHOR)
        self.text = wx.TextCtrl(self, value=_("{app}, versão {version}.").format(app=app_name(), version=version_text(__version__)) + "\n\n" + body,
                                style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP | wx.TE_RICH2,
                                size=(520, 260), name=_("Sobre"))
        sizer.Add(self.text, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)

        source = wx.BoxSizer(wx.HORIZONTAL)
        source.Add(wx.StaticText(self, label=_("Código-fonte:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        link = wx.adv.HyperlinkCtrl(self, label=ABOUT_URL.replace("https://", "", 1), url=ABOUT_URL)
        source.Add(link, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer.Add(source, 0, wx.ALL, 12)

        buttons = wx.StdDialogButtonSizer()
        close = wx.Button(self, wx.ID_OK, _("Fechar"))
        close.SetDefault()
        buttons.AddButton(close)
        buttons.Realize()
        sizer.Add(buttons, 0, wx.ALIGN_RIGHT | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        self.SetEscapeId(wx.ID_OK)

        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.text.SetInsertionPoint(0)
        set_accessible_names(self)
        self.text.SetFocus()
        self._animate_logo()
        self.Bind(wx.EVT_SYS_COLOUR_CHANGED, self._on_system_colours)
        self.speech = parent.speech
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        # Espera o leitor de tela anunciar a janela; senão o anúncio cortaria o texto.
        wx.CallLater(ABOUT_SPEECH_DELAY, self._speak_all)

    def _speak_all(self) -> None:
        if self and self.IsShown():
            self.speech.speak(self.text.GetValue(), interrupt=True)

    def _on_key(self, event) -> None:
        if event.GetKeyCode() in (wx.WXK_CONTROL, wx.WXK_RAW_CONTROL):
            self.speech.silence()
        event.Skip()

    def _on_system_colours(self, event) -> None:
        event.Skip()
        wx.CallAfter(self._update_logo)  # a aparência nova já vale depois do evento

    def _update_logo(self) -> None:
        """Troca o logo quando o sistema muda entre claro e escuro com a janela aberta."""
        if not self:  # a janela já foi fechada
            return
        dark = wx.SystemSettings.GetAppearance().IsDark()
        if dark == self.logo_dark or not self.logo_frames:
            return
        self.logo_dark = dark
        self.logo_frames = brmud_logo(dark)
        self.logo.SetBitmap(self.logo_frames[self.logo_step % len(self.logo_frames)][0])

    def _animate_logo(self) -> None:
        """Pisca o cursor do logo e para antes de 5 segundos (WCAG 2.2.2, Pausar, parar, ocultar)."""
        count = len(self.logo_frames)
        if count < 2:
            return
        delay = max(self.logo_frames[0][1], 100)
        steps = (5000 // delay) // count * count  # ciclos completos: termina no primeiro quadro
        self.timer = wx.Timer(self)

        def advance(event) -> None:
            self.logo_step += 1
            self.logo.SetBitmap(self.logo_frames[self.logo_step % count][0])
            if self.logo_step >= steps:
                self.timer.Stop()

        def closing(event) -> None:
            self.timer.Stop()
            event.Skip()

        self.Bind(wx.EVT_TIMER, advance, self.timer)
        self.Bind(wx.EVT_WINDOW_DESTROY, closing)
        self.timer.Start(delay)
