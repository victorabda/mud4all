"""As funções `%nome(...)` do VipMud (manual, seção 5.3).

Cada argumento é uma expressão (e) ou um texto (t). O texto tem os valores trocados,
os espaços das pontas tirados e, se estiver todo entre aspas, as aspas tiradas.
"""

from __future__ import annotations

import random
from typing import Callable, Dict, List, Tuple

from ..i18n import _
from .expr import ScriptError, Value, eval_text, fmt, number, render, truth
from .text import unquote

LIST = "|"


def items(text: str) -> List[str]:
    """Os itens de uma lista do VipMud; texto vazio é uma lista sem itens."""
    return text.split(LIST) if text != "" else []


def _int(value: Value) -> int:
    n = number(value)
    return int(n) if n is not None else 0


def text_arg(raw: str, env) -> str:
    """Um argumento como texto: com os valores já trocados e sem aspas."""
    return unquote(render(raw, env).strip())


def _word(s: str, delimiter: str, n: Value) -> str:
    delimiter = delimiter or " "
    words = s.split(delimiter) if delimiter != " " else s.split()
    if not words:
        return ""
    index = _int(n)
    if index <= 0:
        return ""
    return words[min(index, len(words)) - 1]


def _numwords(s: str, delimiter: str = " ") -> int:
    delimiter = delimiter or " "
    if delimiter == " ":
        return len(s.split())
    return len(s.split(delimiter)) if s else 0


def _copy(s: str, start: Value, count: Value) -> str:
    begin = max(_int(start), 1) - 1
    return s[begin:begin + max(_int(count), 0)]


def _delete(s: str, start: Value, count: Value) -> str:
    begin = max(_int(start), 1) - 1
    return s[:begin] + s[begin + max(_int(count), 0):]


def _pos(needle: str, haystack: str) -> int:
    return haystack.casefold().find(needle.casefold()) + 1 if needle else 0


def _case(env, value: Value, *choices: str) -> str:
    index = _int(value)
    return choices[index - 1] if 1 <= index <= len(choices) else ""


def _sort(s: str, direction: Value = 0) -> str:
    return LIST.join(sorted(items(s), key=str.casefold, reverse=truth(direction)))


def _delnitem(s: str, n: Value) -> str:
    found = items(s)
    index = _int(n)
    if 1 <= index <= len(found):
        del found[index - 1]
    return LIST.join(found)


def _delitem(s: str, value: str) -> str:
    found = items(s)
    for i, item in enumerate(found):
        if value.casefold() in item.casefold():
            del found[i]
            break
    return LIST.join(found)


def _ifword(word: str, s: str, delimiter: str = " ") -> int:
    delimiter = delimiter or " "
    words = s.split() if delimiter == " " else s.split(delimiter)
    return int(word.casefold() in (w.strip().casefold() for w in words))


def _push(s: str, value: str) -> str:
    return value if s == "" else value + LIST + s


def _random(low: Value, high: Value) -> int:
    a, b = _int(low), _int(high)
    return random.randint(min(a, b), max(a, b))


def _chr(code: Value) -> str:
    n = _int(code)
    return chr(n) if 1 <= n <= 0x10FFFF else ""


def _numeric(values: Tuple[Value, ...], pick) -> Value:
    numbers = [number(v) for v in values]
    numbers = [n for n in numbers if n is not None]
    return pick(numbers) if numbers else 0


# nome: (tipos dos argumentos, função). "*" repete o tipo anterior. Funções com "env" recebem o ambiente.
FUNCTIONS: Dict[str, Tuple[str, Callable, bool]] = {
    "eval": ("e", lambda v: v, False),
    "if": ("ett", lambda c, a="", b="": a if truth(c) else b, False),
    "case": ("et*", _case, True),
    "min": ("e*", lambda *v: _numeric(v, min), False),
    "max": ("e*", lambda *v: _numeric(v, max), False),
    "random": ("ee", _random, False),
    "copy": ("tee", _copy, False),
    "delete": ("tee", _delete, False),
    "left": ("te", lambda s, n: s[:max(_int(n), 0)], False),
    "right": ("te", lambda s, n: s[len(s) - max(_int(n), 0):] if _int(n) > 0 else "", False),
    "length": ("t", len, False),
    "ltrim": ("t", str.lstrip, False),
    "rtrim": ("t", str.rstrip, False),
    "trim": ("t", str.strip, False),
    "pos": ("tt", _pos, False),
    "proper": ("t", lambda s: s[:1].upper() + s[1:].lower(), False),
    "replace": ("ttt", lambda s, a, b: s.replace(a, b) if a else s, False),
    "reverselist": ("t", lambda s: LIST.join(reversed(items(s))), False),
    "sort": ("te", _sort, False),
    "word": ("tte", _word, False),
    "numwords": ("tt", _numwords, False),
    "ifword": ("ttt", _ifword, False),
    "isnumber": ("t", lambda s: int(number(s) is not None), False),
    "push": ("tt", _push, False),
    "delnitem": ("te", _delnitem, False),
    "delitem": ("tt", _delitem, False),
    "chr": ("e", _chr, False),
    "expand": ("t", lambda s: s, False),
}

# Funções que dependem do estado do programa: o ambiente responde (ver Context em interpreter.py).
ENV_FUNCTIONS = {
    "defined": "t", "var": "t", "pop": "t", "lastline": "e", "connected": "t", "charinfo": "t",
    "endoffile": "e", "switchdirection": "t", "pick": "t", "gmcp": "tt",
}


def _kinds(spec: str, count: int) -> str:
    if spec.endswith("*"):
        base = spec[:-1]
        return (base + base[-1] * count)[:count] if base else ""
    return spec[:count]


def evaluate_args(spec: str, args: Tuple[str, ...], env) -> List[Value]:
    """Os valores dos argumentos. Expressão vazia vale texto vazio (`%length()`)."""
    values: List[Value] = []
    for kind, raw in zip(_kinds(spec, len(args)), args):
        if kind == "e":
            values.append(eval_text(raw, env) if raw.strip() else "")
        else:
            values.append(text_arg(raw, env))
    return values


def call(name: str, args: Tuple[str, ...], env) -> Value:
    """Executa a função `%nome(...)`. ScriptError se o número de argumentos estiver errado."""
    if name in FUNCTIONS:
        spec, function, wants_env = FUNCTIONS[name]
        values = evaluate_args(spec, args, env)
        try:
            return function(env, *values) if wants_env else function(*values)
        except TypeError as e:
            raise ScriptError(_("Número errado de valores em %{name}().").format(name=name)) from e
    if name in ENV_FUNCTIONS:
        return env.special(name, evaluate_args(ENV_FUNCTIONS[name] + "*", args, env))
    raise ScriptError(_("Função desconhecida: %{name}()").format(name=name))


def known(name: str) -> bool:
    """True se a função existe no MUD4all."""
    return name in FUNCTIONS or name in ENV_FUNCTIONS


__all__ = ["call", "known", "items", "text_arg", "fmt", "LIST"]
