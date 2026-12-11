"""Sons pedidos pelo MUD: GMCP Client.Media e MSP (!!SOUND e !!MUSIC). Sem wx.

Os arquivos ficam em `sounds/<mundo>/` (ver `sound.world_sounds_dir`). Tudo o que vem
do servidor é tratado como suspeito: nome de arquivo com caminho absoluto, letra de
unidade, "\\" ou ".." é recusado, e o arquivo achado precisa estar dentro da pasta.

Especificações:
- GMCP: https://wiki.mudlet.org/w/Standards:MUD_Client_Media_Protocol (versão 1)
- MSP: https://zuggsoft.com/zmud/msp.htm
"""

from __future__ import annotations

import os
import random
import re
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Deque, Dict, List, Optional, Tuple

from .sound import DEFAULT_PRIORITY, EFFECT, EXTENSIONS, MUSIC

HISTORY = 50  # pedidos guardados para Sons > Sons pedidos pelo MUD
MAX_NAME = 200
DEFAULT_EXTENSION = {EFFECT: ".wav", MUSIC: ".mid"}  # padrão do MSP quando o nome vem sem extensão
UNPLAYABLE = (".mid", ".midi")  # o miniaudio não toca MIDI
LATE_EFFECT = 3.0  # efeito baixado depois disso não toca mais (só fica para a próxima vez)

# Situação de cada pedido, para a lista de sons pedidos.
PLAYED, MISSING, REFUSED, MIDI, LIMITED, DOWNLOADING, FAILED = (
    "played", "missing", "refused", "midi", "limited", "downloading", "failed")

_MSP = re.compile(r"^!!(SOUND|MUSIC)\(([^()]*)\)\s*$")


def clean_name(name) -> Optional[str]:
    """O nome relativo, com "/", ou None se ele tenta sair da pasta."""
    if not isinstance(name, str):
        return None
    name = name.strip()
    if not name or len(name) > MAX_NAME or "\\" in name or ":" in name or name.startswith("/"):
        return None
    if any(ord(c) < 32 for c in name):
        return None
    parts = [p for p in name.split("/") if p not in ("", ".")]
    if not parts or ".." in parts:
        return None
    return "/".join(parts)


def child_path(directory: Path, part: str) -> Optional[Path]:
    """`directory/part` sem diferenciar maiúsculas (o Linux diferencia; o servidor pode não saber)."""
    exact = directory / part
    if exact.exists():
        return exact
    try:
        return next((p for p in directory.iterdir() if p.name.lower() == part.lower()), None)
    except OSError:
        return None


def _leaf_pattern(stem: str, extension: str) -> re.Pattern:
    """Curingas do MSP no nome do arquivo: * é o resto do nome, ? um caractere."""
    text = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in stem)
    return re.compile(text + re.escape(extension), re.IGNORECASE)


def inside(path: Path, folder: Path) -> bool:
    """O arquivo, com os atalhos resolvidos, fica dentro da pasta? (Path.is_relative_to é do 3.9.)"""
    try:
        path.resolve().relative_to(folder.resolve())
    except (OSError, ValueError):
        return False
    return True


def find_sound(folder: Path, name: str, default_extension: str = ".wav",
               choose: Callable = random.choice) -> Tuple[Optional[Path], str]:
    """(arquivo, PLAYED) ou (None, motivo). `name` já passou por `clean_name`.

    Aceita outra extensão tocável com o mesmo nome (o jogador pode ter convertido
    o .wav ou o .mid). Com curingas, sorteia entre os arquivos que casam.
    """
    parts = name.split("/")
    directory: Optional[Path] = folder
    for part in parts[:-1]:
        directory = child_path(directory, part)
        if directory is None or not directory.is_dir():
            return None, MISSING
    leaf = parts[-1]
    stem, extension = os.path.splitext(leaf)
    extension = extension.lower()
    if extension not in EXTENSIONS + UNPLAYABLE:
        stem, extension = leaf, ""
    first = extension or default_extension
    order = [e for e in (first,) + EXTENSIONS if e in EXTENSIONS]
    try:
        files = sorted(p for p in directory.iterdir() if p.is_file())
    except OSError:
        return None, MISSING
    for ext in dict.fromkeys(order):
        pattern = _leaf_pattern(stem, ext)
        found = [p for p in files if pattern.fullmatch(p.name) and inside(p, folder)]
        if found:
            return choose(found), PLAYED
    if first in UNPLAYABLE and any(_leaf_pattern(stem, e).fullmatch(p.name) for p in files for e in UNPLAYABLE):
        return None, MIDI
    return None, MISSING


# ----- valores vindos do servidor -----
def _number(value, default: int, low: int, high: int) -> int:
    """Número dentro da faixa; aceita texto ("50"), como pede a especificação do GMCP."""
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return default
    return max(low, min(number, high))


def _flag(value, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "1", "yes", "sim"):
            return True
        if text in ("false", "0", "no", "não"):
            return False
    return default


def _loops(value, default: int = 1) -> int:
    number = _number(value, default, -1, 1000)
    return 1 if number == 0 else number


def _url(value) -> str:
    """Endereço base para baixar sons: só http e https, terminado em "/"."""
    if not isinstance(value, str):
        return ""
    url = value.strip().strip("\"'")
    if not re.match(r"^https?://[^\s/]+", url, re.IGNORECASE):
        return ""
    return url if url.endswith("/") else url + "/"


@dataclass
class MspCommand:
    """Uma linha !!SOUND ou !!MUSIC já separada em nome e parâmetros."""

    kind: str  # EFFECT ou MUSIC
    name: str
    params: Dict[str, str] = field(default_factory=dict)


def parse_msp(line: str) -> Optional[MspCommand]:
    """Uma linha !!SOUND(...) ou !!MUSIC(...) inteira, no começo da linha; senão None.

    No meio da linha é texto de jogador e não toca nada.
    """
    found = _MSP.match(line)
    if found is None:
        return None
    words = found.group(2).split()
    if not words or "=" in words[0]:
        return None
    params = {}
    for word in words[1:]:
        key, sep, value = word.partition("=")
        if sep and len(key) == 1 and key.isalpha():
            params[key.upper()] = value
    return MspCommand(MUSIC if found.group(1) == "MUSIC" else EFFECT, words[0], params)


class ServerSounds:
    """Toca o que o MUD de uma aba pede, na pasta de sons do mundo.

    `downloader(name, url, done)` baixa um arquivo que falta e chama `done()` quando
    ele estiver na pasta; sem `downloader`, nada é baixado.
    """

    def __init__(self, player, owner, folder: Path, audible: Callable[[], bool] = lambda: True,
                 on_missing: Optional[Callable[[], None]] = None, downloader=None,
                 choose: Callable = random.choice, now: Callable[[], float] = time.monotonic) -> None:
        self.player, self.owner, self.folder = player, owner, folder
        self.audible = audible  # efeitos de aba em segundo plano podem estar sem som
        self.on_missing = on_missing
        self.downloader = downloader
        self.choose, self.now = choose, now
        self.base_url = ""
        self.history: Deque[Tuple[str, str]] = deque(maxlen=HISTORY)
        self._warned = False

    def _record(self, name: str, status: str) -> None:
        self.history.append((name, status))

    # ----- tocar e parar -----
    def play(self, name, kind: str = EFFECT, volume: int = 100, loops: int = 1,
             priority: int = DEFAULT_PRIORITY, key: str = "", tag: str = "", keep: bool = True,
             url: str = "", default_extension: Optional[str] = None, downloaded: bool = False) -> None:
        """Toca um som pedido pelo MUD, recusando nomes inseguros e pedidos em excesso.

        Se o arquivo falta e há endereço para baixar, baixa e toca depois; um efeito que chega tarde é
        ignorado. O resultado de cada pedido fica em `history`.
        """
        clean = clean_name(name)
        if clean is None:
            self._record(str(name)[:MAX_NAME], REFUSED)
            return
        if not self.player.allow(self.owner):
            self._record(clean, LIMITED)
            return
        if kind == EFFECT and not self.audible():
            return
        extension = default_extension or DEFAULT_EXTENSION[kind]
        path, status = find_sound(self.folder, clean, extension, self.choose)
        if path is None:
            base = url or self.base_url
            if status == MISSING and self.downloader is not None and base and not downloaded:
                asked = self.now()

                def done():
                    # Efeito que chega tarde demais não toca (fica para a próxima vez); música toca.
                    if kind == MUSIC or self.now() - asked <= LATE_EFFECT:
                        self.play(clean, kind, volume, loops, priority, key, tag, keep, "", extension, True)
                self._record(clean, DOWNLOADING)  # antes: o arquivo pode chegar na hora
                if self.downloader(clean, base, extension, done, lambda: self._record(clean, FAILED)) is not False:
                    return
                self.history.remove((clean, DOWNLOADING))
            self._record(clean, status)
            self._warn()
            return
        if key:
            # Mesma chave e outro nome: o novo toma o lugar.
            for voice in self.player.playing(owner=self.owner):
                if voice.key == key and voice.name.lower() != clean.lower():
                    self.player.stop(voice_id=voice.id)
        error = self.player.play(clean, volume, path=path, loops=loops, kind=kind, owner=self.owner,
                                 key=key, tag=tag, priority=priority, keep_music=keep)
        self._record(clean, FAILED if error else PLAYED)

    def _warn(self) -> None:
        if not self._warned and self.on_missing is not None:
            self._warned = True  # um aviso por conexão
            self.on_missing()

    def stop(self, **filters) -> int:
        """Para os sons desta aba que combinam com os filtros de SoundPlayer.stop. Devolve quantos."""
        return self.player.stop(owner=self.owner, **filters)

    # ----- GMCP -----
    def gmcp(self, package: str, data) -> bool:
        """Trata Client.Media.*; devolve False para outros pacotes."""
        name = package.lower()
        if not name.startswith("client.media."):
            return False
        data = data if isinstance(data, dict) else {}
        if name == "client.media.default":
            self.base_url = _url(data.get("url")) or self.base_url
        elif name == "client.media.load":
            self._load(data)
        elif name == "client.media.play":
            self._gmcp_play(data)
        elif name == "client.media.stop":
            self._gmcp_stop(data)
        return True

    def _gmcp_play(self, data: dict) -> None:
        media = str(data.get("type", "sound")).lower()
        if media not in ("sound", "music"):
            return  # vídeo não é tocado
        self.play(
            data.get("name"),
            kind=MUSIC if media == "music" else EFFECT,
            volume=_number(data.get("volume"), 50, 1, 100),
            loops=_loops(data.get("loops")),
            priority=_number(data.get("priority"), DEFAULT_PRIORITY, 1, 100),
            key=str(data.get("key") or ""),
            tag=str(data.get("tag") or ""),
            keep=_flag(data.get("continue"), True),
            url=_url(data.get("url")),
        )

    def _gmcp_stop(self, data: dict) -> None:
        filters = {}
        if data.get("name"):
            filters["name"] = str(data["name"]).strip()
        media = str(data.get("type", "")).lower()
        if media in ("sound", "music"):
            filters["kind"] = MUSIC if media == "music" else EFFECT
        elif media:
            return  # vídeo: nada a parar
        if data.get("tag"):
            filters["tag"] = str(data["tag"])
        if data.get("key"):
            filters["key"] = str(data["key"])
        if data.get("priority") is not None:
            filters["max_priority"] = _number(data.get("priority"), 100, 1, 100)
        self.stop(**filters)

    def _load(self, data: dict) -> None:
        """Baixa um arquivo antes de ele ser pedido (se baixar estiver permitido)."""
        clean = clean_name(data.get("name"))
        base = _url(data.get("url")) or self.base_url
        if clean is None or self.downloader is None or not base:
            return
        if find_sound(self.folder, clean, ".wav", self.choose)[0] is None:
            self._record(clean, DOWNLOADING)  # antes: uma falha pode ser avisada na hora
            if self.downloader(clean, base, ".wav", lambda: None, lambda: self._record(clean, FAILED)) is False:
                self.history.remove((clean, DOWNLOADING))

    # ----- MSP -----
    def msp(self, command: MspCommand) -> None:
        """Atende um comando MSP: toca, ou para quando o nome é Off."""
        params = command.params
        url = _url(params.get("U"))
        if command.name.lower() == "off":
            if url:
                self.base_url = url  # Off com U= só define o endereço padrão
            else:
                self.stop(kind=command.kind)
            return
        self.play(
            command.name,
            kind=command.kind,
            volume=_number(params.get("V"), 100, 0, 100),
            loops=_loops(params.get("L")),
            priority=_number(params.get("P"), DEFAULT_PRIORITY, 0, 100),
            tag=params.get("T", ""),
            keep=_flag(params.get("C"), True),
            url=url,
        )


def status_label(status: str) -> str:
    """Texto da situação de um pedido, para a lista de sons pedidos."""
    from .i18n import _

    return {
        PLAYED: _("tocou"),
        MISSING: _("não está na pasta"),
        REFUSED: _("nome recusado"),
        MIDI: _("MIDI não é tocado; converta para OGG ou MP3"),
        LIMITED: _("ignorado: pedidos demais"),
        DOWNLOADING: _("baixando"),
        FAILED: _("não tocou ou não foi baixado"),
    }.get(status, status)


def missing_names(history) -> List[str]:
    """Os sons pedidos que não tocaram por faltar o arquivo ou por serem MIDI, em ordem e sem repetir."""
    return sorted({name for name, status in history if status in (MISSING, MIDI)})
