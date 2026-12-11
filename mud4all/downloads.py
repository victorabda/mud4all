"""Baixa os sons que um MUD pede e que ainda não estão na pasta do mundo. Sem wx.

Só com a permissão do jogador (por mundo). O endereço vem do servidor, então:
só http e https, só extensões de som, no máximo 20 MB por arquivo e 200 MB por
mundo, gravado só dentro da pasta do mundo, e o arquivo só fica se der para tocar.
Um nome que falhou não é tentado de novo até o programa reabrir.
"""

from __future__ import annotations

import logging
import os
import threading
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Optional, Set

from .netthread import Worker
from .server_sounds import UNPLAYABLE, clean_name
from .sound import EXTENSIONS

log = logging.getLogger(__name__)

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_WORLD_BYTES = 200 * 1024 * 1024
TIMEOUT = 15
CHUNK = 64 * 1024


def sound_url(base: str, name: str) -> Optional[str]:
    """Endereço do arquivo, ou None se não for http(s)."""
    url = base + urllib.parse.quote(name)
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return None
    return url


def folder_size(folder: Path) -> int:
    """Soma, em bytes, dos arquivos da pasta e das subpastas; os ilegíveis ficam de fora."""
    total = 0
    for path in folder.rglob("*"):
        try:
            if path.is_file():
                total += path.stat().st_size
        except OSError:
            continue
    return total


class Downloader:
    """Baixa um arquivo por vez, numa thread própria.

    `check(path)` dá erro se o arquivo não for um som; `deliver(fn)` chama `fn` na
    thread do programa (na janela, `wx.CallAfter`).
    """

    def __init__(self, folder: Path, check: Callable[[Path], None], deliver: Callable = lambda fn: fn(),
                 opener: Callable = urllib.request.urlopen,
                 runner: Optional[Callable[[Callable], None]] = None) -> None:
        self.folder, self.check, self.deliver, self.opener = folder, check, deliver, opener
        self._runner = runner or Worker("mud4all-downloads").submit
        self._lock = threading.Lock()
        self.in_flight: Set[str] = set()
        self.failed: Set[str] = set()

    def __call__(self, name: str, base_url: str, extension: str, done: Callable[[], None],
                 failed: Callable[[], None] = lambda: None) -> bool:
        """Pede o arquivo `name` (relativo à pasta). Devolve False se nem vai tentar.

        Depois chama `done` (o arquivo está na pasta) ou `failed`, na thread do programa.
        """
        clean = clean_name(name)
        if clean is None or "*" in clean or "?" in clean:
            return False  # curinga: não dá para saber qual arquivo pedir
        suffix = os.path.splitext(clean)[1].lower()
        if suffix in UNPLAYABLE:
            return False  # MIDI não toca: baixar não serviria
        if suffix not in EXTENSIONS:
            if extension not in EXTENSIONS:
                return False
            clean += extension
        url = sound_url(base_url, clean)
        key = clean.lower()
        with self._lock:
            if url is None or key in self.in_flight or key in self.failed:
                return False
            self.in_flight.add(key)
        self._runner(lambda: self._fetch(url, clean, key, done, failed))
        return True

    def _fetch(self, url: str, name: str, key: str, done: Callable[[], None], failed: Callable[[], None]) -> None:
        target = self.folder.joinpath(*name.split("/"))
        partial = target.with_name("." + target.stem + ".parte" + target.suffix)
        ok = False
        try:
            if folder_size(self.folder) >= MAX_WORLD_BYTES:
                raise OSError("limite da pasta do mundo")
            request = urllib.request.Request(url, headers={"User-Agent": "MUD4all"})
            with self.opener(request, timeout=TIMEOUT) as response:
                final = getattr(response, "geturl", lambda: url)()
                if urllib.parse.urlsplit(final).scheme.lower() not in ("http", "https"):
                    raise OSError("endereço recusado")
                data = bytearray()
                while True:
                    chunk = response.read(CHUNK)
                    if not chunk:
                        break
                    data += chunk
                    if len(data) > MAX_FILE_BYTES:
                        raise OSError("arquivo grande demais")
            target.parent.mkdir(parents=True, exist_ok=True)
            partial.write_bytes(bytes(data))
            self.check(partial)  # só fica se der para tocar
            if target.exists():
                partial.unlink()  # outro pedido chegou antes; não sobrescreve
            else:
                os.replace(partial, target)
            ok = True
        except Exception as e:
            log.warning("Não foi possível baixar %s: %s", url, e)
            try:
                partial.unlink()
            except OSError:
                pass
        with self._lock:
            self.in_flight.discard(key)
            if not ok:
                self.failed.add(key)
        self.deliver(done if ok else failed)
