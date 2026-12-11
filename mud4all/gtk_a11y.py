"""Nome dos campos para o Orca, no Linux (WCAG 4.1.2 e 1.3.1).

O `name=` do wx não chega à acessibilidade do GTK, que liga a cada campo o
rótulo vizinho e erra. Aqui o nome vai direto para o objeto ATK do controle.
Usa só ctypes, com as bibliotecas que o wxPython do GTK já carrega.
"""

from __future__ import annotations

import ctypes
from functools import lru_cache

_LABELLED_BY = 4  # ATK_RELATION_LABELLED_BY


@lru_cache(maxsize=1)
def _libraries():
    gtk = ctypes.CDLL("libgtk-3.so.0")
    atk = ctypes.CDLL("libatk-1.0.so.0")
    gobject = ctypes.CDLL("libgobject-2.0.so.0")
    pointer, size = ctypes.c_void_p, ctypes.c_size_t
    for library, name, result, arguments in (
        (gtk, "gtk_scrolled_window_get_type", size, []),
        (gtk, "gtk_bin_get_child", pointer, [pointer]),
        (gtk, "gtk_widget_get_accessible", pointer, [pointer]),
        (gobject, "g_type_check_instance_is_a", ctypes.c_int, [pointer, size]),
        (gobject, "g_object_unref", None, [pointer]),
        (atk, "atk_object_set_name", None, [pointer, ctypes.c_char_p]),
        (atk, "atk_object_ref_relation_set", pointer, [pointer]),
        (atk, "atk_relation_set_get_relation_by_type", pointer, [pointer, ctypes.c_int]),
        (atk, "atk_relation_set_remove", None, [pointer, pointer]),
    ):
        function = getattr(library, name)
        function.restype, function.argtypes = result, arguments
    return gtk, atk, gobject


def set_name(widget: int, label: str) -> None:
    """Dá nome ao controle GTK cujo ponteiro é `widget` (o GetGtkWidget() do wx)."""
    gtk, atk, gobject = _libraries()
    # Texto de várias linhas e listas ficam dentro de uma área de rolagem.
    if gobject.g_type_check_instance_is_a(widget, gtk.gtk_scrolled_window_get_type()):
        widget = gtk.gtk_bin_get_child(widget) or widget
    accessible = gtk.gtk_widget_get_accessible(widget)
    if not accessible:
        return
    atk.atk_object_set_name(accessible, label.encode("utf-8"))
    relations = atk.atk_object_ref_relation_set(accessible)
    if relations:
        wrong = atk.atk_relation_set_get_relation_by_type(relations, _LABELLED_BY)
        if wrong:
            atk.atk_relation_set_remove(relations, wrong)  # descarta o rótulo adivinhado
        gobject.g_object_unref(relations)
