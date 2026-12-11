"""Texto com valores: `@nome`, `@{nome}`, `%1`, `#1`, `%função(...)`, `%sistema` e `~`.

O texto é dividido em partes uma vez só (e guardado). Na hora de usar, cada parte
recebe o seu valor, que entra como texto comum: o conteúdo de uma variável ou de
uma linha do MUD nunca é lido de novo como script.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import List, Optional, Tuple, Union

from .. import patterns
from .parser import ESCAPE


@dataclass(frozen=True)
class Literal:
    """Parte do texto que fica como está."""

    text: str


@dataclass(frozen=True)
class VarRef:
    """Uma referência `@nome` a trocar pelo valor da variável."""

    name: str
    source: str  # como estava escrito, para quando a variável não existe


@dataclass(frozen=True)
class Param:
    """Um parâmetro `%1`: o que um alias ou trigger recebeu."""

    number: int


@dataclass(frozen=True)
class Func:
    """Uma chamada `%função(...)`."""

    name: str
    args: Tuple[str, ...]
    source: str


@dataclass(frozen=True)
class SysVar:
    """Uma variável do sistema, como `%time`."""

    name: str
    source: str


Part = Union[Literal, VarRef, Param, Func, SysVar]


def _is_alpha(c: str) -> bool:
    return c.isalpha() and c.isascii()


def read_name(text: str, i: int) -> int:
    """Fim de um nome (letra seguida de letras, números ou _) que começa em i."""
    j = i
    while j < len(text) and (text[j].isascii() and (text[j].isalnum() or text[j] == "_")):
        j += 1
    return j


def matching_paren(text: str, i: int) -> int:
    """Posição do `)` que fecha o `(` em i, ou -1."""
    depth = 0
    quoted = False
    j = i
    while j < len(text):
        c = text[j]
        if c == ESCAPE:
            j += 2
            continue
        if c == '"':
            quoted = not quoted
        elif not quoted:
            if c in "({":
                depth += 1
            elif c in ")}":
                depth -= 1
                if depth == 0:
                    return j
        j += 1
    return -1


def split_func_args(text: str) -> Tuple[str, ...]:
    """Argumentos separados por vírgula, respeitando parênteses, chaves e aspas."""
    args: List[str] = []
    depth = 0
    quoted = False
    current: List[str] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == ESCAPE and i + 1 < len(text):
            current.append(text[i:i + 2])
            i += 2
            continue
        if c == '"':
            quoted = not quoted
        elif not quoted:
            if c in "({":
                depth += 1
            elif c in ")}":
                depth -= 1
            elif c == "," and depth == 0:
                args.append("".join(current))
                current = []
                i += 1
                continue
        current.append(c)
        i += 1
    args.append("".join(current))
    return tuple(args)


def read_reference(text: str, i: int) -> Optional[Tuple[Part, int]]:
    """O valor citado a partir de i (`@x`, `@{x}`, `%1`, `#1`, `%função(...)` ou `%sistema`) e onde
    a citação termina; None se ali não começa nenhuma. Usado pelo texto e pelas expressões."""
    n = len(text)
    c = text[i]
    if c == "@" and i + 1 < n:
        if text[i + 1] == "{":
            end = text.find("}", i + 2)
            if end != -1:
                return VarRef(text[i + 2:end], text[i:end + 1]), end + 1
        elif _is_alpha(text[i + 1]):
            end = read_name(text, i + 1)
            return VarRef(text[i + 1:end], text[i:end]), end
        return None
    if c in "%#" and i + 1 < n and text[i + 1].isdigit():
        end = i + 1
        while end < n and end < i + 3 and text[end].isdigit():
            end += 1
        return Param(int(text[i + 1:end])), end
    if c == "%" and i + 1 < n and _is_alpha(text[i + 1]):
        end = read_name(text, i + 1)
        name = text[i + 1:end].lower()
        if end < n and text[end] == "(":
            close = matching_paren(text, end)
            if close != -1:
                return Func(name, split_func_args(text[end + 1:close]), text[i:close + 1]), close + 1
        return SysVar(name, text[i:end]), end
    return None


@lru_cache(maxsize=8192)
def compile_text(text: str) -> Tuple[Part, ...]:
    """Separa o texto em partes fixas e partes a trocar por valores."""
    parts: List[Part] = []
    literal: List[str] = []

    def flush() -> None:
        if literal:
            parts.append(Literal("".join(literal)))
            literal.clear()

    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == ESCAPE and i + 1 < n:
            literal.append(text[i + 1])
            i += 2
            continue
        found = read_reference(text, i) if c in "@%#" else None
        if found is not None:
            flush()
            parts.append(found[0])
            i = found[1]
            continue
        literal.append(c)
        i += 1
    flush()
    return tuple(parts)


def unquote(value: str) -> str:
    """`"texto"` → `texto`. Só quando as aspas envolvem o valor inteiro."""
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"' and '"' not in value[1:-1]:
        return value[1:-1]
    return value


def escape_script(value: str) -> str:
    """Valor posto dentro de um script (por %expand): os caracteres especiais viram texto."""
    return "".join(ESCAPE + c if c in "{};@%#~" else c for c in value)


def escape_pattern(value: str) -> str:
    """Valor posto dentro de um padrão de trigger: os curingas viram texto."""
    return patterns.escape(value).replace("&", "[&]")
