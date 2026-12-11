"""Aviso de versão nova: pergunta ao GitHub qual é a última versão publicada.

Só lê uma página pública; não envia nada sobre o usuário nem baixa o programa.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Optional, Tuple

from . import __version__

REPOSITORY = "https://github.com/victorabda/mud4all"
LATEST_URL = "https://api.github.com/repos/victorabda/mud4all/releases/latest"
TIMEOUT = 10


class UpdateError(Exception):
    """Não deu para saber se há versão nova."""


@dataclass
class Release:
    """Uma versão publicada."""

    version: str
    url: str  # página da versão, para o usuário baixar


def version_numbers(text: str) -> Optional[Tuple[int, ...]]:
    """"v0.2.1" vira (0, 2, 1, 0); None se não parecer uma versão."""
    found = re.match(r"\s*v?(\d+(?:\.\d+)*)", text, re.IGNORECASE)
    if not found:
        return None
    numbers = [int(n) for n in found.group(1).split(".")]
    return tuple(numbers + [0] * (4 - len(numbers)))


def is_newer(candidate: str, current: str = __version__) -> bool:
    """True se `candidate` é uma versão posterior; False também quando não dá para comparar."""
    new, old = version_numbers(candidate), version_numbers(current)
    return new is not None and old is not None and new > old


def parse_release(data: bytes) -> Optional[Release]:
    """A versão publicada, se for mais nova que esta; None se já estamos em dia."""
    try:
        info = json.loads(data.decode("utf-8"))
        tag = str(info["tag_name"])
    except (ValueError, KeyError, TypeError) as e:
        raise UpdateError(str(e)) from e
    if not is_newer(tag):
        return None
    url = str(info.get("html_url") or "")
    if not url.startswith(REPOSITORY + "/"):  # nunca abrir um endereço de fora do projeto
        url = REPOSITORY + "/releases"
    return Release(tag.lstrip("vV"), url)


def check(opener=urllib.request.urlopen) -> Optional[Release]:
    """Consulta o GitHub. Demora; chame fora da thread da interface."""
    request = urllib.request.Request(LATEST_URL, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "MUD4all",
    })
    try:
        with opener(request, timeout=TIMEOUT) as response:
            data = response.read(1_000_000)
    except urllib.error.HTTPError as e:
        if getattr(e, "fp", None) is not None:
            e.close()  # a resposta de erro fica aberta; sem isto o Python avisa ao descartá-la
        if e.code == 404:  # nenhuma versão publicada ainda
            return None
        raise UpdateError(str(e)) from e
    except (OSError, ValueError) as e:
        raise UpdateError(str(e)) from e
    return parse_release(data)
