"""Expressões do VipMud (manual, seção 5.1.3) e texto com valores.

Precedência, da mais forte para a mais fraca: NOT e sinal, funções e parênteses, `^`,
`* / \\`, `+ -`, comparações (`= < > >= <= <> =*`), AND, OR, XOR. Lógico vale 1 ou 0.

Os números são inteiros, como no VipMud (a divisão corta as casas decimais). Texto
vai entre aspas; uma palavra solta também vale como texto. Nunca usa o `eval` do Python.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any, List, Optional, Tuple, Union

from ..i18n import _
from ..patterns import compile_pattern
from .parser import ESCAPE
from .text import Func, Literal, Param, SysVar, VarRef, compile_text, read_name, read_reference, unquote

Value = Union[int, float, str]

_INT = re.compile(r"^[+-]?\d+$")
_FLOAT = re.compile(r"^[+-]?(\d+\.\d*|\.\d+)$")


class ScriptError(Exception):
    """Erro ao executar um script; a mensagem já vem traduzida."""


def number(value: Value) -> Optional[Union[int, float]]:
    """O valor como número, ou None se não for um."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    text = str(value).strip()
    if _INT.match(text):
        return int(text)
    if _FLOAT.match(text):
        return float(text)
    return None


def fmt(value: Value) -> str:
    """O valor como o script o vê: verdadeiro vira "1" e números inteiros não têm casas decimais."""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return ("%.6f" % value).rstrip("0").rstrip(".")
    return str(value)


def truth(value: Value) -> bool:
    """Verdadeiro nos scripts: número diferente de zero ou texto não vazio."""
    n = number(value)
    if n is not None:
        return n != 0
    return bool(str(value).strip())


# ----- leitura da expressão -----
_TWO = (">=", "<=", "<>", "=*")
_ONE = "=<>+-*/\\^()"
_WORDS = {"and", "or", "xor", "not"}


def _reference_token(part) -> Tuple[str, Any]:
    if isinstance(part, VarRef):
        return "var", (part.name, part.source)
    if isinstance(part, Param):
        return "param", part.number
    if isinstance(part, Func):
        return "func", (part.name, part.args, part.source)
    return "sys", (part.name, part.source)


def _tokens(text: str) -> List[Tuple[str, Any]]:
    out: List[Tuple[str, Any]] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c == '"':
            end = text.find('"', i + 1)
            if end == -1:
                raise ScriptError(_("Aspas abertas e não fechadas: {text}").format(text=text))
            out.append(("str", text[i + 1:end]))
            i = end + 1
            continue
        if c.isdigit() or (c == "." and i + 1 < n and text[i + 1].isdigit()):
            j = i
            while j < n and (text[j].isdigit() or text[j] == "."):
                j += 1
            if j < n and (text[j].isalpha() or text[j] == "_"):  # "3abc": é uma palavra
                k = read_name(text, j)
                out.append(("word", (text[i:k], i, k)))
                i = k
                continue
            value = number(text[i:j])
            out.append(("num", value if value is not None else text[i:j]))
            i = j
            continue
        found = read_reference(text, i) if c in "@%#" else None
        if found is not None:
            out.append(_reference_token(found[0]))
            i = found[1]
            continue
        two = text[i:i + 2]
        if two in _TWO:
            out.append(("op", two))
            i += 2
            continue
        if c in _ONE:
            out.append(("op", c))
            i += 1
            continue
        if c == ESCAPE and i + 1 < n:
            out.append(("word", (text[i + 1], i, i + 2)))
            i += 2
            continue
        if c.isalpha() or c == "_":
            end = read_name(text, i)
            end = max(end, i + 1)
            word = text[i:end]
            out.append(("op", word.lower()) if word.lower() in _WORDS else ("word", (word, i, end)))
            i = end
            continue
        out.append(("word", (c, i, i + 1)))
        i += 1
    return out


class _Parser:
    def __init__(self, text: str) -> None:
        self.text = text
        self.tokens = _tokens(text)
        self.pos = 0

    def peek(self) -> Optional[Tuple[str, Any]]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take_op(self, *ops: str) -> Optional[str]:
        token = self.peek()
        if token and token[0] == "op" and token[1] in ops:
            self.pos += 1
            return token[1]
        return None

    def parse(self):
        if not self.tokens:
            return ("str", "")
        node = self.binary(0)
        if self.pos != len(self.tokens):
            raise ScriptError(_("Expressão inválida: {text}").format(text=self.text))
        return node

    LEVELS = (("xor",), ("or",), ("and",), ("=", "<", ">", ">=", "<=", "<>", "=*"), ("+", "-"), ("*", "/", "\\"))

    def binary(self, level: int):
        if level == len(self.LEVELS):
            return self.unary()
        node = self.binary(level + 1)
        while True:
            op = self.take_op(*self.LEVELS[level])
            if op is None:
                return node
            node = ("bin", op, node, self.binary(level + 1))

    def unary(self):
        op = self.take_op("not", "-", "+")
        if op:
            return ("un", op, self.unary())
        return self.power()

    def power(self):
        node = self.primary()
        if self.take_op("^"):
            return ("bin", "^", node, self.unary())
        return node

    def primary(self):
        token = self.peek()
        if token is None:
            raise ScriptError(_("Expressão inválida: {text}").format(text=self.text))
        self.pos += 1
        kind, value = token
        if kind == "op":
            if value == "(":
                node = self.binary(0)
                if not self.take_op(")"):
                    raise ScriptError(_("Parêntese aberto e não fechado: {text}").format(text=self.text))
                return node
            raise ScriptError(_("Expressão inválida: {text}").format(text=self.text))
        if kind == "word":
            # Palavras soltas seguidas viram um texto só ("A goblin" sem aspas).
            # O texto vem do original, com os espaços que tinha.
            first, last = value, value
            while self.peek() and self.peek()[0] == "word":
                last = self.tokens[self.pos][1]
                self.pos += 1
            if last is first:
                return ("str", first[0])
            return ("str", self.text[first[1]:last[2]])
        return (kind, value)


@lru_cache(maxsize=4096)
def compile_expr(text: str):
    """Transforma a expressão numa árvore para evaluate(). ScriptError se for inválida."""
    return _Parser(text).parse()


# ----- cálculo -----
def _compare(op: str, a: Value, b: Value) -> bool:
    if op == "=*":
        return compile_pattern(fmt(b), True).fullmatch(fmt(a).strip()) is not None
    na, nb = number(a), number(b)
    if na is not None and nb is not None:
        left, right = na, nb
    else:
        left, right = fmt(a).casefold(), fmt(b).casefold()
    return {"=": left == right, "<>": left != right, "<": left < right, ">": left > right,
            "<=": left <= right, ">=": left >= right}[op]


def _arith(op: str, a: Value, b: Value, explicit: bool) -> Value:
    na, nb = number(a), number(b)
    if op == "+" and (na is None or nb is None):
        return fmt(a) + fmt(b)
    if na is None or nb is None:
        if explicit:
            raise ScriptError(_("Conta com texto: {a} {op} {b}").format(a=fmt(a), op=op, b=fmt(b)))
        na = 0 if na is None else na
        nb = 0 if nb is None else nb
    if op == "+":
        return na + nb
    if op == "-":
        return na - nb
    if op == "*":
        return na * nb
    if op in ("/", "\\"):
        if nb == 0:
            raise ScriptError(_("Divisão por zero."))
        if isinstance(na, int) and isinstance(nb, int):
            quotient = abs(na) // abs(nb)  # corta as casas decimais, como no VipMud (sem passar por float)
            if (na < 0) != (nb < 0):
                quotient = -quotient
            return quotient if op == "/" else na - nb * quotient
        return na / nb if op == "/" else na % nb
    if op == "^":
        if isinstance(na, int) and isinstance(nb, int) and nb >= 0:
            if nb > 64 and abs(na) > 1:
                raise ScriptError(_("Número grande demais."))
            return na ** nb
        return float(na) ** float(nb)
    raise ScriptError(op)


def evaluate(node, env) -> Value:
    """Calcula a árvore de compile_expr(); `env` dá as variáveis, os parâmetros e as funções."""
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "str":
        return node[1]
    if kind == "var":
        name, source = node[1]
        value = env.var(name)
        if value is None:
            if env.explicit:
                raise ScriptError(_("Variável não definida: {name}").format(name=source))
            return ""
        return unquote(value)
    if kind == "param":
        return env.param(node[1])
    if kind == "sys":
        name, source = node[1]
        value = env.sysvar(name)
        return source if value is None else value
    if kind == "func":
        name, args, source = node[1]
        return env.call(name, args)
    if kind == "un":
        op, inner = node[1], evaluate(node[2], env)
        if op == "not":
            return 0 if truth(inner) else 1
        n = number(inner)
        if n is None:
            n = 0
        return -n if op == "-" else n
    op, left = node[1], evaluate(node[2], env)
    if op in ("and", "or", "xor"):
        right = evaluate(node[3], env)
        a, b = truth(left), truth(right)
        return int(a and b if op == "and" else a or b if op == "or" else a != b)
    right = evaluate(node[3], env)
    if op in ("=", "<", ">", ">=", "<=", "<>", "=*"):
        return int(_compare(op, left, right))
    return _arith(op, left, right, env.explicit)


def eval_text(text: str, env) -> Value:
    """Calcula uma expressão escrita como texto."""
    return evaluate(compile_expr(text), env)


def render(text: str, env) -> str:
    """Texto com os valores no lugar de `@x`, `%1`, `%função()`... Variável que não existe fica como escrita."""
    out: List[str] = []
    for part in compile_text(text):
        if isinstance(part, Literal):
            out.append(part.text)
        elif isinstance(part, VarRef):
            value = env.var(part.name)
            out.append(part.source if value is None else value)
        elif isinstance(part, Param):
            out.append(env.param(part.number))
        elif isinstance(part, SysVar):
            value = env.sysvar(part.name)
            out.append(part.source if value is None else value)
        elif isinstance(part, Func):
            out.append(fmt(env.call(part.name, part.args)))
    return "".join(out)
