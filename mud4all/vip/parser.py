"""Leitura dos scripts do VipMud: texto → comandos, com o número da linha de cada um.

Regras (manual, seção 5.1.2, e o que os arquivos de exemplo usam):

- `#nome arg arg...` é um comando; um argumento com espaço vai entre `{}`.
- `#5 {...}` repete; fora do início do comando, `#1` é o mesmo que `%1`.
- `;` separa comandos. No arquivo, `;` no início da linha (fora de chaves) é comentário.
- `//` começa um comentário até o fim da linha, até colado (`#dir u d// up`).
- Fora das chaves, a quebra de linha termina o comando; dentro, é só um espaço.
- `~` faz o próximo caractere valer como texto (o `~` fica no texto e sai na hora de usar).
- `>` no começo manda o resto da linha cru ao MUD; `>>` ... `<<` manda um bloco de linhas.
- `@nome = valor` atribui uma variável.

O resto é comando do MUD. Os argumentos ficam como texto: cada comando decide se
um argumento é um bloco de script, um texto com variáveis, uma expressão ou um padrão.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import List, Optional, Tuple, Union

from ..i18n import _

ESCAPE = "~"
COMMAND = "#"


@dataclass(frozen=True)
class Arg:
    """Um argumento de comando, ainda como texto."""

    text: str  # sem as chaves de fora
    braced: bool


@dataclass(frozen=True)
class Command:
    """Um comando `#nome` com os argumentos."""

    name: str  # como escrito, em minúsculas
    args: Tuple[Arg, ...]
    line: int


@dataclass(frozen=True)
class Repeat:
    """Um `#N`: repetir um bloco N vezes."""

    count: int
    args: Tuple[Arg, ...]
    line: int


@dataclass(frozen=True)
class Assign:
    """Uma atribuição de valor a uma variável."""

    target: str  # nome da variável (pode ter @ para indireção)
    value: str
    line: int


@dataclass(frozen=True)
class Send:
    """Um texto a enviar ao MUD."""

    text: str
    line: int
    raw: bool = False  # vai como está, sem variáveis nem alias


Statement = Union[Command, Repeat, Assign, Send]


@dataclass(frozen=True)
class ParseError:
    """Um erro de sintaxe encontrado na leitura."""

    line: int
    message: str  # já traduzida
    detail: str = ""


class SyntaxProblem(Exception):
    """Erro de sintaxe num comando; a leitura o transforma em ParseError."""

    def __init__(self, message: str, detail: str = "") -> None:
        super().__init__(message)
        self.message, self.detail = message, detail


_ASSIGN = re.compile(r"^@(\{[^{}]*\}|[A-Za-z][A-Za-z0-9_]*)\s*=(?![=*])\s*(.*)$", re.S)
_REPEAT = re.compile(r"^#(\d+)(?=\s|\{|$)")
_NAME = re.compile(r"^#([A-Za-z]+)")


def _comment_starts(text: str, i: int) -> bool:
    """`//` começa comentário, menos quando parece endereço (http://)."""
    return text.startswith("//", i) and not (i > 0 and text[i - 1] == ":")


def split_statements(source: str, file_mode: bool, first_line: int = 1) -> Tuple[List[Tuple[str, int, bool]], List[ParseError]]:
    """Divide o texto em comandos: (texto, linha, cru).

    `file_mode`: o texto é um arquivo (a quebra de linha fora das chaves termina o comando
    e `;` no começo da linha é comentário). Senão é o conteúdo de um bloco `{...}`.
    """
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    result: List[Tuple[str, int, bool]] = []
    errors: List[ParseError] = []
    buf: List[str] = []
    depth = 0
    line = first_line
    start_line = first_line
    opened_at: List[int] = []
    i, n = 0, len(source)
    raw_block = False
    fresh = True  # no começo de uma linha do arquivo, fora de chaves
    blank = True  # o comando em montagem ainda não tem texto (só espaços)

    def flush() -> None:
        nonlocal blank
        text = "".join(buf).strip()
        if text:
            result.append((text, start_line, False))
        buf.clear()
        blank = True

    while i < n:
        c = source[i]
        at_line_start = blank and depth == 0
        at_file_line = file_mode and fresh and depth == 0
        if raw_block:
            end = source.find("\n", i)
            end = n if end == -1 else end
            physical = source[i:end]
            if physical.strip().startswith("<<"):
                raw_block = False
            elif physical.strip():
                result.append((physical.rstrip(), line, True))
            i = end
            continue
        if at_line_start and c in " \t":
            i += 1
            continue
        if c == ">" and (at_file_line or (not file_mode and at_line_start)):
            end = source.find("\n", i)
            end = n if end == -1 else end
            physical = source[i:end]
            if file_mode and physical.startswith(">>"):
                raw_block = True
            elif file_mode:
                result.append((physical[1:].strip(), line, True))
            else:
                # Num bloco, a passagem direta vai até o próximo ";".
                stop = source.find(";", i)
                stop = end if stop == -1 or stop > end else stop
                result.append((source[i + 1:stop].strip(), line, True))
                end = stop
            i = end
            continue
        if at_file_line and c == ";":
            end = source.find("\n", i)
            i = n if end == -1 else end
            continue
        if c == ESCAPE and i + 1 < n:
            if blank:
                start_line = line
            blank = False
            buf.append(source[i:i + 2])
            if source[i + 1] == "\n":
                line += 1
            i += 2
            continue
        if _comment_starts(source, i):
            end = source.find("\n", i)
            i = n if end == -1 else end
            continue
        if c == "{":
            if depth == 0 and blank:
                start_line = line
            depth += 1
            opened_at.append(line)
        elif c == "}":
            if depth == 0:
                errors.append(ParseError(line, _("Chave fechada sem ter sido aberta.")))
                i += 1
                continue
            depth -= 1
            opened_at.pop()
        elif c == ";" and depth == 0:
            flush()
            fresh = False
            i += 1
            continue
        elif c == "\n":
            line += 1
            if depth == 0 and file_mode:
                flush()
                fresh = True
                i += 1
                continue
            buf.append(" " if depth == 0 else "\n")
            i += 1
            continue
        if blank and not c.isspace():
            start_line = line
            blank = False
        buf.append(c)
        fresh = False
        i += 1
    if depth:
        errors.append(ParseError(opened_at[0], _("Chave aberta e não fechada.")))
    flush()
    return result, errors


def split_args(text: str) -> Tuple[Arg, ...]:
    """Argumentos de um comando: `{...}` é um argumento; sem chaves, uma palavra."""
    args: List[Arg] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c == "{":
            depth, j = 0, i
            while j < n:
                ch = text[j]
                if ch == ESCAPE:
                    j += 2
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if depth:
                raise SyntaxProblem(_("Chave aberta e não fechada."))
            args.append(Arg(text[i + 1:j], True))
            i = j + 1
            continue
        braces = parens = 0
        j = i
        while j < n:
            ch = text[j]
            if ch == ESCAPE:
                j += 2
                continue
            if ch.isspace() and braces <= 0 and parens <= 0:
                break
            if ch == "{":
                braces += 1
            elif ch == "}":
                braces -= 1
            elif ch == "(":
                parens += 1
            elif ch == ")":
                parens -= 1
            j += 1
        args.append(Arg(text[i:j], False))
        i = j
    return tuple(args)


def parse_statement(text: str, line: int, raw: bool = False) -> Optional[Statement]:
    """Interpreta um comando já separado. None se não houver o que fazer.

    Com `raw`, o texto vai ao MUD como está.
    """
    text = text.strip()
    if raw:
        return Send(text, line, True)
    if not text:
        return None
    if text.startswith(COMMAND):
        repeat = _REPEAT.match(text)
        if repeat:
            args = split_args(text[repeat.end():])
            if args:
                return Repeat(int(repeat.group(1)), args, line)
            return Send(text, line)  # "#1" sozinho é o parâmetro 1
        name = _NAME.match(text)
        if name:
            return Command(name.group(1).lower(), split_args(text[name.end():]), line)
        return Send(text, line)
    assign = _ASSIGN.match(text)
    if assign:
        target = assign.group(1)
        if target.startswith("{"):
            target = target[1:-1]
        return Assign(target, assign.group(2).strip(), line)
    return Send(text, line)


def parse_script(source: str, file_mode: bool = False, first_line: int = 1) -> Tuple[List[Statement], List[ParseError]]:
    """Lê um script inteiro. Devolve (comandos, erros): um comando com erro não impede os outros."""
    parts, errors = split_statements(source, file_mode, first_line)
    statements: List[Statement] = []
    for text, line, raw in parts:
        try:
            statement = parse_statement(text, line, raw)
        except SyntaxProblem as e:
            error = ParseError(line, e.message, e.detail)
            if error not in errors:
                errors.append(error)
            continue
        if statement is not None:
            statements.append(statement)
    errors.sort(key=lambda e: e.line)
    return statements, errors


@lru_cache(maxsize=4096)
def parse_block(source: str) -> Tuple[Statement, ...]:
    """Conteúdo de um bloco `{...}`, já dividido em comandos (guardado para não reler)."""
    statements, _errors = parse_script(source, False)
    return tuple(statements)


def read_file_text(data: bytes) -> str:
    """Arquivos do VipMud vêm do Windows: UTF-8 se for válido (ou tiver BOM), senão cp1252."""
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", "replace")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")
