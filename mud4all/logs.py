"""Logs das sessões: um arquivo de texto por conexão, numa pasta por mundo.

    logs/<nome do mundo>/AAAA-MM-DD-HHMMSS-<personagem>.txt

Para os logs não crescerem sem fim (rodízio):

- um arquivo que chega ao tamanho máximo continua em outro;
- quando a pasta do mundo passa do limite total, os logs mais antigos são apagados;
- opcionalmente, logs com mais de N dias são apagados.

Só são apagados arquivos com o nome que o próprio programa cria; nunca o log
que está sendo gravado.

Quando um mundo é renomeado, os logs vão junto (`rename_world_logs`).
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import time
import weakref
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Optional

from .config import DEFAULTS, config_dir
from .i18n import get_language

log = logging.getLogger(__name__)

MB = 1024 * 1024
# Nomes que o programa cria. Arquivos renomeados ou postos ali pelo usuário não são apagados.
_OUR_FILE = re.compile(r"\d{4}-\d{2}-\d{2}-\d{6}(-.*)?\.txt")
_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WINDOWS_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)), *(f"lpt{i}" for i in range(10))}
# Logs abertos agora (por qualquer aba): a limpeza não mexe neles.
_ACTIVE: set[Path] = set()
# Todos os SessionLog em uso, para acompanharem um mundo renomeado.
_SESSIONS: weakref.WeakSet = weakref.WeakSet()


def logs_dir() -> Path:
    """A pasta que guarda os logs, com uma subpasta por mundo."""
    return config_dir() / "logs"


def safe_name(name: str, fallback: str = "mundo") -> str:
    """Nome de mundo ou personagem transformado em nome de arquivo válido nos três sistemas."""
    clean = _FORBIDDEN.sub("_", name).strip(" .")[:60].rstrip(" .")
    if not clean:
        return fallback
    if clean.split(".")[0].lower() in _WINDOWS_RESERVED:
        clean = "_" + clean
    return clean


def timestamp(when: datetime) -> str:
    """Data e horário de uma linha: dia/mês/ano em português e espanhol, ano-mês-dia em inglês."""
    date = "%Y-%m-%d" if get_language() == "en" else "%d/%m/%Y"
    return when.strftime(f"{date} %H:%M:%S")


def _number(settings: dict, key: str) -> int:
    """Valor inteiro não negativo da configuração; o padrão se estiver inválido. 0 = sem limite."""
    try:
        return max(0, int(settings.get(key, DEFAULTS["logs"][key])))
    except (TypeError, ValueError):
        return DEFAULTS["logs"][key]


def cleanup(folder: Path, max_total_bytes: int = 0, keep_days: int = 0, now: float | None = None) -> list[Path]:
    """Apaga logs antigos da pasta, do mais velho para o mais novo. Devolve o que apagou."""
    files = []
    try:
        for path in folder.iterdir():
            if _OUR_FILE.fullmatch(path.name) and path.is_file() and not path.is_symlink():
                info = path.stat()
                files.append((info.st_mtime, path.name, info.st_size, path))
    except OSError:
        return []
    files.sort()
    total = sum(size for _, _, size, _ in files)
    limit_age = (now if now is not None else time.time()) - keep_days * 86400
    removed = []
    for mtime, _, size, path in files:
        too_old = keep_days > 0 and mtime < limit_age
        too_big = max_total_bytes > 0 and total > max_total_bytes
        if path in _ACTIVE or not (too_old or too_big):
            continue
        try:
            path.unlink()
        except OSError as e:
            log.warning("Não foi possível apagar o log %s: %s", path, e)
            continue
        total -= size
        removed.append(path)
    return removed


class SessionLog:
    """Log de uma conexão. O arquivo só é criado quando chega o primeiro texto.

    `settings` é a seção "logs" da configuração, lida a cada uso: mudar nas
    Preferências vale na hora.
    """

    def __init__(
        self,
        world: str,
        character: str = "",
        settings: dict | None = None,
        secret: str = "",
        root: Path | None = None,
        now: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.folder = (root or logs_dir()) / safe_name(world)
        self.character = safe_name(character, "") if character.strip() else ""
        self.settings = settings if settings is not None else dict(DEFAULTS["logs"])
        self.secret = secret  # senha do mundo: nunca vai para o arquivo
        self.now = now
        self.path: Path | None = None
        self.error: OSError | None = None
        self._file = None
        self._size = 0
        self._line_start = True
        _SESSIONS.add(self)

    def write(self, text: str) -> bool:
        """Acrescenta o texto. Devolve False se o disco falhou (o motivo fica em `error`)."""
        if self.error is not None:
            return False
        try:
            for piece in text.splitlines(keepends=True):
                self._write_piece(piece)
            if self._file is not None:
                self._file.flush()
        except OSError as e:
            self.error = e
            self.close()
            return False
        return True

    def _write_piece(self, piece: str) -> None:
        """Um pedaço de no máximo uma linha."""
        if self.secret and piece.rstrip("\r\n") == self.secret:
            piece = "********\n"
        limit = _number(self.settings, "max_file_mb") * MB
        # Troca de arquivo só no começo de uma linha, para não cortar frases ao meio.
        if self._file is not None and self._line_start and limit and self._size >= limit:
            self.close()
        if self._file is None:
            self._open()
        if self._line_start and self.settings.get("timestamps"):
            piece = f"[{timestamp(self.now())}] {piece}"
        self._file.write(piece)
        self._size += len(piece.encode("utf-8", errors="replace"))
        self._line_start = piece.endswith(("\n", "\r"))

    def _open(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        base = f"{self.now():%Y-%m-%d-%H%M%S}"
        if self.character:
            base += f"-{self.character}"
        number = 1
        while True:
            path = self.folder / (f"{base}.txt" if number == 1 else f"{base}-{number}.txt")
            try:
                # 0o600: o log tem conversas particulares, só o dono lê.
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                break
            except FileExistsError:
                number += 1
        self._file = open(fd, "w", encoding="utf-8", errors="replace")
        self.path = path
        self._size = 0
        self._line_start = True
        _ACTIVE.add(path)
        cleanup(self.folder, _number(self.settings, "max_total_mb") * MB, _number(self.settings, "keep_days"))

    def _resume(self) -> None:
        """Volta a gravar no mesmo arquivo, depois que ele mudou de pasta."""
        try:
            self._file = open(self.path, "a", encoding="utf-8", errors="replace")
        except OSError as e:
            self.error = e
            return
        _ACTIVE.add(self.path)

    def close(self) -> None:
        """Fecha o arquivo, se estiver aberto, e o libera para o rodízio poder apagá-lo."""
        if self._file is None:
            return
        try:
            self._file.close()
        except OSError:
            pass
        self._file = None
        _ACTIVE.discard(self.path)


def _free_path(path: Path) -> Path:
    """O próprio caminho ou, se já existe, o mesmo nome com um número no fim."""
    candidate, number = path, 1
    while candidate.exists():
        number += 1
        candidate = path.with_name(f"{path.stem}-{number}{path.suffix}")
    return candidate


def rename_world_logs(
    old: str, new: str, other_worlds: Iterable[str] = (), root: Path | None = None
) -> Optional[OSError]:
    """Leva os logs do mundo `old` para a pasta de `new`, sem sobrescrever nada.

    Se a pasta nova já existe, os arquivos são juntados. Se a pasta antiga também
    é de outro mundo (nomes que viram o mesmo nome de pasta), nada é movido.
    Logs abertos continuam no mesmo arquivo. Devolve o erro, se houver.
    """
    base = root or logs_dir()
    source, target = base / safe_name(old), base / safe_name(new)
    shared = {safe_name(name).lower() for name in other_worlds}
    # Compara o texto: no Windows, Path("mud") == Path("MUD"), e mudar maiúsculas precisa renomear.
    if str(source) == str(target) or safe_name(old).lower() in shared:
        return None
    logs = [item for item in _SESSIONS if item.folder == source]
    was_open = [item for item in logs if item._file is not None]
    for item in was_open:
        item.close()  # o Windows não move arquivo aberto
    moved: dict[Path, Path] = {}
    error = None
    try:
        if source.is_dir():
            # samefile: só mudaram maiúsculas, num disco que não as diferencia.
            if not target.exists() or os.path.samefile(source, target):
                source.rename(target)
                moved = {item.path: target / item.path.name for item in logs if item.path}
            else:
                for path in sorted(source.iterdir()):
                    destination = _free_path(target / path.name)
                    path.rename(destination)
                    moved[path] = destination
                source.rmdir()
    except OSError as e:
        log.warning("Não foi possível mover os logs de %s: %s", source, e)
        error = e
    for item in logs:
        item.path = moved.get(item.path, item.path)
        if error is None:
            item.folder = target
    for item in was_open:
        item._resume()
    return error


def open_path(path: Path) -> None:
    """Abre uma pasta ou arquivo no programa do sistema (Finder, Explorador, gerenciador do Linux)."""
    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
        return
    command = "open" if sys.platform == "darwin" else "xdg-open"
    subprocess.Popen([command, str(path)])
