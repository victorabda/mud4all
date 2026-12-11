"""Texto da ajuda do programa (menu Ajuda), nos três idiomas.

Cada arquivo (`pt.py`, `es.py`, `en.py`) tem a lista `TOPICS` de (nome, título, texto), com os mesmos
nomes e na mesma ordem. Ao mudar um recurso ou atalho, atualize os três.

No texto:

- `{mod}` vira "Cmd" no macOS e "Ctrl" nos outros sistemas; `{alt}` vira "Option" ou "Alt".
- `{word}` é a tecla de completar palavras: "Option" no macOS (Cmd+Espaço é do Spotlight), "Ctrl" nos outros.
  Só esses três são trocados: os exemplos de script usam chaves à vontade.
- Uma linha de exemplo que começa com quatro espaços e `#` é um comando de script. Os testes rodam
  todas elas, para a ajuda nunca ensinar algo que não funciona.
"""

from __future__ import annotations

import sys
from typing import List, NamedTuple

from ..i18n import localize_name
from ..search import fold
from . import en, es, pt

LANGUAGES = {"pt": pt.TOPICS, "es": es.TOPICS, "en": en.TOPICS}


class Topic(NamedTuple):
    """Um assunto da ajuda."""

    name: str  # fixo, igual em todos os idiomas
    title: str
    body: str


def topics(language: str, platform: str = sys.platform) -> List[Topic]:
    """Os assuntos da ajuda no idioma pedido (português se não houver), com os nomes das teclas do sistema."""
    mac = platform == "darwin"
    mod, alt, word = ("Cmd", "Option", "Option") if mac else ("Ctrl", "Alt", "Ctrl")
    if language not in LANGUAGES:
        language = "pt"

    def fill(body: str) -> str:
        body = body.replace("{mod}", mod).replace("{alt}", alt).replace("{word}", word)
        return localize_name(body, language)

    return [Topic(name, localize_name(title, language), fill(body)) for name, title, body in LANGUAGES[language]]


def search(items: List[Topic], query: str) -> List[Topic]:
    """Assuntos que têm todas as palavras, sem diferenciar acentos. Os achados pelo título vêm primeiro."""
    words = fold(query).split()
    if not words:
        return list(items)
    in_title, in_body = [], []
    for topic in items:
        title = fold(topic.title)
        if all(w in title for w in words):
            in_title.append(topic)
        elif all(w in title or w in fold(topic.body) for w in words):
            in_body.append(topic)
    return in_title + in_body
