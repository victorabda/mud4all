"""Padrões com os curingas do VipMud, usados para silenciar linhas e nos triggers.

    *      zero ou mais caracteres
    ?      um caractere qualquer
    #      um dígito (0 a 9)
    %      uma letra
    [abc]  um dos caracteres listados; aceita faixas: [a-c]
    [!abc] qualquer caractere menos os listados
    [?]    o caractere ? literal (vale para qualquer curinga entre colchetes)

O padrão precisa casar com a linha inteira: use * no começo ou no fim
quando houver texto antes ou depois.
"""

from __future__ import annotations

import re
from functools import lru_cache


def to_regex(pattern: str, capture: bool = False) -> str:
    """Com `capture`, o texto que cada * pegar vira um grupo."""
    out = []
    i, n = 0, len(pattern)
    while i < n:
        c = pattern[i]
        if c == "*":
            out.append("(.*?)" if capture else ".*")
        elif c == "?":
            out.append(".")
        elif c == "#":
            out.append("[0-9]")
        elif c == "%":
            out.append("[^\\W\\d_]")  # letra, inclusive acentuada
        elif c == "[":
            end = pattern.find("]", i + 2 if pattern[i + 1:i + 2] == "!" else i + 1)
            if end in (-1, i + 1):  # sem fechar, ou "[]" vazio: o colchete é texto
                out.append(re.escape(c))
            else:
                body = pattern[i + 1:end]
                negate = body.startswith("!") and len(body) > 1
                if negate:
                    body = body[1:]
                # "[" também é escapado: "[[]" (colchete literal) não pode virar um conjunto dentro de outro.
                chars = "".join("\\" + ch if ch in "\\^][" else ch for ch in body)
                out.append(("[^" if negate else "[") + chars + "]")
                i = end
        else:
            out.append(re.escape(c))
        i += 1
    return "".join(out)


def escape(text: str) -> str:
    """Texto que casa só com ele mesmo: cada curinga vira literal ([*], [?], [#], [%], [[])."""
    return "".join(f"[{c}]" if c in "*?#%[" else c for c in text)


# Precisa caber todos os padrões em uso: como cada linha passa por todos, em ordem, um cache
# menor que isso não acerta nenhum, e cada linha recompila tudo.
@lru_cache(maxsize=8192)
def compile_pattern(pattern: str, anycase: bool = True, capture: bool = False) -> re.Pattern:
    """Transforma um padrão com curingas do VipMud em expressão regular compilada."""
    return re.compile(to_regex(pattern, capture), re.IGNORECASE if anycase else 0)


def matches(pattern: str, line: str, anycase: bool = True) -> bool:
    """True se o padrão casa com a linha inteira, ignorando os espaços das pontas."""
    return compile_pattern(pattern, anycase).fullmatch(line.strip()) is not None
