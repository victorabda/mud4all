"""Ajudantes das janelas, usados por app.py e pelos arquivos *_ui.py."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import wx

from . import gtk_a11y
from .i18n import _
from .logs import open_path

ICON_PATH = Path(__file__).parent / "assets" / "icon.png"
log = logging.getLogger(__name__)


def open_in_system(parent: wx.Window, path: Path, title: str) -> None:
    """Abre um arquivo, ou uma pasta (criada se ainda não existe), no Finder, no Explorador ou no
    gerenciador do Linux. Se não der, avisa numa janela."""
    try:
        if not path.is_file():
            path.mkdir(parents=True, exist_ok=True)
        open_path(path)
    except OSError as e:
        wx.MessageBox(_("Não foi possível abrir:\n{path}\n\n{error}").format(path=path, error=e),
                      title, wx.OK | wx.ICON_WARNING, parent)


# Controles cujo nome (name=) precisa ser entregue ao leitor de tela; botões e caixas já têm o próprio texto.
NAMED_CONTROLS = (wx.TextCtrl, wx.Choice, wx.SpinCtrl, wx.ListBox, wx.Notebook)


def field_name(label: str) -> str:
    """O nome de um campo a partir do rótulo visível: sem o & do atalho e sem os dois-pontos (WCAG 2.5.3)."""
    return label.replace("&", "").rstrip(": ")


def set_accessible_names(window: wx.Window) -> None:
    """Entrega ao leitor de tela o nome de cada campo dentro da janela (WCAG 4.1.2 e 1.3.1).

    No macOS e no Linux o `name=` do wx não chega ao sistema, que adivinha o rótulo
    pelo texto vizinho e erra. Chame depois de criar os controles e quando o idioma mudar.
    """
    if sys.platform != "darwin" and "wxGTK" not in wx.PlatformInfo:
        return
    for child in window.GetChildren():
        if isinstance(child, NAMED_CONTROLS):
            _set_native_label(child, child.GetName())
        if not isinstance(child, (wx.SpinCtrl, wx.ListBox)):
            set_accessible_names(child)


def _set_native_label(ctrl: wx.Window, label: str) -> None:
    try:
        if sys.platform != "darwin":
            # GetHandle() no Linux é o número da janela do X; o controle GTK vem de GetGtkWidget().
            gtk_a11y.set_name(int(ctrl.GetGtkWidget()), label)
            return
        import objc

        view = objc.objc_object(c_void_p=ctrl.GetHandle())
        if view.respondsToSelector_(b"documentView") and view.documentView() is not None:
            # Texto de várias linhas e listas ficam dentro de uma rolagem. O cursor do VoiceOver
            # para na rolagem antes de entrar, então ela também precisa do nome.
            targets = [view.documentView(), view]
        elif isinstance(ctrl, wx.SpinCtrl):
            targets = [view, *view.subviews()]  # campo numérico: a caixa e as setinhas
            _say_spin_value(ctrl)
        else:
            targets = [view]
        for target in targets:
            # Em campos simples, quem o leitor de tela lê é a célula.
            cell = target.cell() if target.respondsToSelector_(b"cell") else None
            for element in (target, cell):
                if element is not None:
                    element.setAccessibilityTitleUIElement_(None)  # descarta o palpite do sistema
                    element.setAccessibilityLabel_(label)
    except Exception as e:
        log.warning("Não foi possível nomear o campo %r: %s", label, e)


def _say_spin_value(ctrl: wx.SpinCtrl) -> None:
    """Faz as setinhas de um campo numérico anunciarem o número (macOS, WCAG 4.1.2).

    O wx dá a elas uma escala própria (-32000 a 32000), e o VoiceOver lia a posição nessa
    escala como porcentagem: a porta 4000 virava "56%".
    """
    import objc

    steppers = [objc.objc_object(c_void_p=child.GetHandle())
                for child in ctrl.GetChildren() if isinstance(child, wx.SpinButton)]

    def update(event=None) -> None:
        if event is not None:
            event.Skip()
        for stepper in steppers:
            for element in (stepper, stepper.cell()):
                element.setAccessibilityValueDescription_(str(ctrl.GetValue()))

    update()
    # O foco entrando nas setinhas cobre o número digitado que o wx só confirma ao sair do campo.
    for event_type in (wx.EVT_SPINCTRL, wx.EVT_TEXT, wx.EVT_CHILD_FOCUS):
        ctrl.Bind(event_type, update)


def set_accessible_help(ctrl: wx.Window, text: str) -> None:
    """Liga uma instrução ao campo, para o leitor de tela ler junto (WCAG 3.3.2 e 1.3.1)."""
    ctrl.SetHelpText(text)
    if sys.platform != "darwin":
        return
    try:
        import objc

        view = objc.objc_object(c_void_p=ctrl.GetHandle())
        if view.respondsToSelector_(b"documentView") and view.documentView() is not None:
            view = view.documentView()
        cell = view.cell() if view.respondsToSelector_(b"cell") else None
        for element in (view, cell):
            if element is not None:
                element.setAccessibilityHelp_(text)
    except Exception as e:
        log.warning("Não foi possível ligar a instrução ao campo: %s", e)


def ok_cancel_buttons(dialog: wx.Dialog, ok_label: str) -> wx.Sizer:
    """Botões de confirmar e cancelar, na ordem do sistema.

    Os botões são achados pelo identificador: o sizer.GetAffirmativeButton() não
    existe em versões mais antigas do wxPython, como a 4.2.0 do Debian.
    """
    sizer = dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
    dialog.FindWindow(wx.ID_OK).SetLabel(ok_label)
    dialog.FindWindow(wx.ID_CANCEL).SetLabel(_("Cancelar"))
    return sizer
