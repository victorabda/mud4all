"""Nomes de tecla do VipMud ("Shift-Control-F5", "NumPad8", "Numpad*") no formato do MUD4all ("Ctrl-Shift-F5")."""

from __future__ import annotations

from typing import Optional

from ..scripts import EDIT_KEYS, make_combo

_MODIFIERS = {"control": "ctrl", "ctrl": "ctrl", "alt": "alt", "shift": "shift"}
_NUMPAD = {"*": "NumMultiply", "/": "NumDivide", "+": "NumPlus", "dash": "NumMinus", "-": "NumMinus",
           ".": "NumDecimal"}
_EDIT = {name.lower(): name for name in EDIT_KEYS}


def _key(name: str) -> Optional[str]:
    low = name.lower()
    if low.startswith("f") and low[1:].isdigit() and 1 <= int(low[1:]) <= 12:
        return "F" + low[1:]
    if low.startswith("numpad"):
        rest = low[6:]
        if rest.isdigit() and len(rest) == 1:
            return "Num" + rest
        return _NUMPAD.get(rest)
    if len(low) == 1 and (low.isalpha() and low.isascii() or low.isdigit()):
        return low.upper()
    return _EDIT.get(low)


def to_combo(name: str) -> Optional[str]:
    """A combinação no formato do MUD4all, ou None se o MUD4all não tem essa tecla."""
    name = name.strip()
    if not name:
        return None
    # "Numpad-" e "control--" não são separados no último hífen.
    parts = name.split("-")
    if name.endswith("-") and len(parts) > 1:
        parts = parts[:-2] + [parts[-2] + "-"]
    *mods, key = parts
    flags = {"ctrl": False, "alt": False, "shift": False}
    for mod in mods:
        flag = _MODIFIERS.get(mod.strip().lower())
        if flag is None:
            return None
        flags[flag] = True
    found = _key(key.strip())
    if found is None:
        return None
    return make_combo(found, flags["ctrl"], flags["alt"], flags["shift"])
