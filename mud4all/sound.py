"""Sons: efeitos e música, vários ao mesmo tempo. WAV, MP3, OGG e FLAC.

Usa o `miniaudio`, importado só quando o primeiro som toca. Uma única saída de
áudio mistura tudo e é fechada depois de um tempo sem som.

- Efeitos são decodificados por inteiro numa thread de trabalho (a janela não
  trava) e guardados num cache, já com o volume aplicado.
- Música é lida do disco aos poucos (uma música de 5 minutos ocuparia 50 MB) e
  tem o volume aplicado na mistura, para mudar enquanto toca. Uma música por dono.
- Cada som tem um dono (a aba que pediu), para parar os sons de uma aba só.

Falha de som nunca derruba o programa: `play` devolve o problema, e o que só se
descobre na thread de trabalho vai para `on_error`.
"""

from __future__ import annotations

import itertools
import logging
import os
import random
import re
import shutil
import threading
import time
from array import array
from collections import deque
from pathlib import Path
from typing import Callable, Deque, Dict, List, Optional

from .config import config_dir
from .netthread import Worker

log = logging.getLogger(__name__)

SAMPLE_RATE = 44100
CHANNELS = 2
EFFECT, MUSIC = "effect", "music"
MAX_VOICES = 8  # efeitos ao mesmo tempo; passou disso, sai o de menor prioridade
MAX_FILE_BYTES = 20 * 1024 * 1024  # efeito, que é decodificado por inteiro
IDLE_SECONDS = 30.0  # sem som por esse tempo, a saída de áudio é fechada
CACHE_SIZE = 32
EXTENSIONS = (".wav", ".mp3", ".ogg", ".flac")
DEFAULT_PRIORITY = 50
DEFAULT_MUSIC_VOLUME = 50  # para a música não cobrir a fala
RATE_LIMIT = 20  # pedidos por segundo de um mesmo dono, nos sons enviados pelo MUD
_NUMBERED = re.compile(r"^(.*?)(\d*)$")


def sounds_dir() -> Path:
    """A pasta de sons do usuário."""
    return config_dir() / "sounds"


def resolve(name: str, root: Optional[Path] = None) -> Path:
    """O caminho do som: absoluto como veio, ou dentro da pasta de sons."""
    path = Path(name)
    return path if path.is_absolute() else (root or sounds_dir()) / path


def variants(path: Path) -> List[Path]:
    """Os arquivos numerados do mesmo som: espada1.wav, espada2.wav... Sem nenhum, só o próprio."""
    prefix = _NUMBERED.match(path.stem).group(1)
    pattern = re.compile(re.escape(prefix) + r"\d+" + re.escape(path.suffix), re.IGNORECASE)
    try:
        found = sorted(p for p in path.parent.iterdir() if pattern.fullmatch(p.name) and p.is_file())
    except OSError:
        found = []
    if path not in found and path.is_file():
        found.insert(0, path)
    return found or [path]


def _free_folder(base: Path, files: Dict[str, bytes]) -> Path:
    """`base` ou a primeira subpasta numerada onde os arquivos cabem sem sobrescrever outros."""
    number = 1
    while True:
        folder = base if number == 1 else base / str(number)
        clash = any((folder / name).exists() and (folder / name).read_bytes() != data
                    for name, data in files.items())
        if not clash:
            return folder
        number += 1


def import_sound(source: Path, with_variants: bool = False, root: Optional[Path] = None) -> str:
    """Copia o som para a pasta de sons e devolve o nome a guardar no trigger.

    Assim o trigger continua funcionando se o original for movido. Um arquivo
    diferente com o mesmo nome não é sobrescrito: a cópia vai para uma subpasta.
    """
    base = root or sounds_dir()
    source = Path(source)
    files = variants(source) if with_variants else [source]
    folder = _free_folder(base, {f.name: f.read_bytes() for f in files})
    folder.mkdir(parents=True, exist_ok=True)
    for f in files:
        if not (folder / f.name).exists():
            shutil.copyfile(f, folder / f.name)
    return (folder / source.name).relative_to(base).as_posix()


def store_sounds(files: Dict[str, bytes], root: Optional[Path] = None) -> Dict[str, str]:
    """Grava sons vindos de um pacote, sem sobrescrever outros. Devolve {nome no pacote: nome gravado}.

    Os nomes já precisam ter sido conferidos (sem caminho absoluto nem "..").
    Arquivos da mesma pasta ficam juntos, para o sorteio entre numerados continuar funcionando.
    """
    base = root or sounds_dir()
    groups: Dict[str, Dict[str, bytes]] = {}
    for name, data in files.items():
        parent, _sep, leaf = name.rpartition("/")
        groups.setdefault(parent, {})[leaf] = data
    renamed = {}
    for parent, group in groups.items():
        folder = _free_folder(base / parent if parent else base, group)
        folder.mkdir(parents=True, exist_ok=True)
        for leaf, data in group.items():
            if not (folder / leaf).exists():
                (folder / leaf).write_bytes(data)
            renamed[f"{parent}/{leaf}" if parent else leaf] = (folder / leaf).relative_to(base).as_posix()
    return renamed


def world_sounds_dir(world: str, root: Optional[Path] = None) -> Path:
    """Pasta dos sons que um MUD pede (MSP e GMCP)."""
    from .logs import safe_name

    return (root or sounds_dir()) / safe_name(world)


def rename_world_sounds(old: str, new: str, root: Optional[Path] = None) -> Optional[OSError]:
    """Leva os sons do mundo para a pasta do nome novo, sem sobrescrever nada."""
    source, target = world_sounds_dir(old, root), world_sounds_dir(new, root)
    if str(source) == str(target) or not source.is_dir():  # texto: no Windows, Path ignora maiúsculas
        return None
    try:
        if not target.exists() or os.path.samefile(source, target):
            source.rename(target)
            return None
        for path in sorted(source.rglob("*")):
            destination = target / path.relative_to(source)
            if path.is_file() and not destination.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                path.rename(destination)
    except OSError as e:
        return e
    return None


# ----- sons tocando -----
class Voice:
    """Um som tocando, ou esperando a decodificação."""

    _ids = itertools.count(1)

    def __init__(self, name: str = "", kind: str = EFFECT, owner=None, key: str = "", tag: str = "",
                 priority: int = DEFAULT_PRIORITY, loops: int = 1, volume: int = 100) -> None:
        self.id = next(Voice._ids)
        self.name = name  # como foi pedido (ex.: "clima/trovao.wav")
        self.path: Optional[Path] = None
        self.kind, self.owner, self.key, self.tag = kind, owner, key, tag
        self.priority = priority
        self.loops = loops  # vezes que ainda vai tocar, contando a atual; -1 = sem fim
        self.volume = volume
        self.gain = 1.0  # aplicado na mistura (música); efeitos já vêm com o volume
        self.pan = 0.0  # -1 = só à esquerda, 1 = só à direita (#pc ... pan dos scripts)
        self.muted = False  # música de aba em segundo plano: continua, sem som
        self.cancelled = False  # parado antes de terminar de carregar
        self.done = False

    @property
    def finished(self) -> bool:
        """True quando não há mais nada para tocar."""
        return self.done

    def _repeat(self) -> bool:
        """Chegou ao fim: True se deve tocar de novo."""
        if self.loops in (0, 1):
            return False
        if self.loops > 1:
            self.loops -= 1
        return True

    def read(self, wanted: int) -> array:
        """As próximas `wanted` amostras (intercaladas por canal); cada tipo de som implementa."""
        raise NotImplementedError


class BufferVoice(Voice):
    """Som já decodificado na memória."""

    def __init__(self, samples: Optional[array] = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.samples = samples if samples is not None else array("h")
        self.position = 0

    def read(self, wanted: int) -> array:
        """Amostras tiradas da memória, voltando ao começo enquanto houver repetições."""
        out = array("h")
        while len(out) < wanted and not self.done:
            if not self.samples:
                self.done = True
                break
            piece = self.samples[self.position:self.position + wanted - len(out)]
            out.extend(piece)
            self.position += len(piece)
            if self.position >= len(self.samples):
                if self._repeat():
                    self.position = 0
                else:
                    self.done = True
        return out


class StreamVoice(Voice):
    """Som lido do disco aos poucos (música)."""

    def __init__(self, opener: Callable, **kwargs) -> None:
        super().__init__(**kwargs)
        self.opener = opener  # devolve um iterador de blocos de amostras
        self._chunks = None
        self._fresh = False
        self._buffer = array("h")

    @property
    def finished(self) -> bool:
        """True quando o arquivo acabou e não sobrou nada no buffer."""
        return self.done and not self._buffer

    def read(self, wanted: int) -> array:
        """Amostras lidas do arquivo aos poucos, reabrindo-o a cada repetição."""
        while len(self._buffer) < wanted and not self.done:
            if self._chunks is None:
                try:
                    self._chunks = iter(self.opener())
                except Exception as e:
                    log.warning("Não foi possível abrir %s: %s", self.name, e)
                    self.done = True
                    break
                self._fresh = True
            try:
                chunk = next(self._chunks)
            except StopIteration:
                self._chunks = None
                # Arquivo sem nenhum som não repete, para não girar sem fim.
                if self._fresh or not self._repeat():
                    self.done = True
                continue
            except Exception as e:
                log.warning("Erro ao tocar %s: %s", self.name, e)
                self.done = True
                break
            self._fresh = False
            self._buffer.extend(chunk)
        out = self._buffer[:wanted]
        del self._buffer[:wanted]
        return out


def _panned(chunk: array, pan: float) -> array:
    """Balanço entre os canais (as amostras alternam esquerda e direita)."""
    left, right = min(1.0, 1.0 - pan), min(1.0, 1.0 + pan)
    out = array("h", chunk)
    out[0::2] = array("h", [int(v * left) for v in chunk[0::2]])
    out[1::2] = array("h", [int(v * right) for v in chunk[1::2]])
    return out


class Mixer:
    """Soma os sons que estão tocando. Amostras de 16 bits, dois canais."""

    def __init__(self) -> None:
        self._voices: List[Voice] = []
        self._lock = threading.Lock()  # a saída de áudio lê em outra thread

    def add(self, voice: Voice) -> None:
        """Acrescenta um som. Passando de MAX_VOICES efeitos, sai o de menor prioridade."""
        with self._lock:
            self._voices.append(voice)
            effects = [v for v in self._voices if v.kind == EFFECT]
            if len(effects) > MAX_VOICES:
                # Sai o de menor prioridade; entre iguais, o mais antigo (min devolve o primeiro).
                self._voices.remove(min(effects, key=lambda v: v.priority))

    def remove(self, match: Callable[[Voice], bool]) -> List[Voice]:
        """Tira os sons para os quais `match` é verdadeiro e os devolve."""
        with self._lock:
            removed = [v for v in self._voices if match(v)]
            self._voices = [v for v in self._voices if not match(v)]
        return removed

    def voices(self) -> List[Voice]:
        """Cópia da lista de sons tocando."""
        with self._lock:
            return list(self._voices)

    def clear(self) -> None:
        """Tira todos os sons."""
        with self._lock:
            self._voices = []

    @property
    def busy(self) -> bool:
        """True se há algum som tocando."""
        return bool(self._voices)

    def read(self, frames: int) -> array:
        """Mistura os próximos `frames` quadros de todos os sons. Chamado pela thread de áudio."""
        wanted = frames * CHANNELS
        with self._lock:
            chunks = []
            for voice in self._voices:
                chunk = voice.read(wanted)
                if voice.muted or voice.gain <= 0:
                    continue
                if voice.gain < 1:
                    gain = voice.gain
                    chunk = array("h", [int(v * gain) for v in chunk])
                if voice.pan:
                    chunk = _panned(chunk, voice.pan)
                chunks.append(chunk)
            self._voices = [v for v in self._voices if not v.finished]
        silence = array("h", bytes(2 * wanted))
        if len(chunks) == 1:
            silence[:len(chunks[0])] = chunks[0]
            return silence
        for chunk in chunks:
            for i, value in enumerate(chunk):
                total = silence[i] + value
                silence[i] = 32767 if total > 32767 else -32768 if total < -32768 else total
        return silence


class MiniaudioEngine:
    """Decodifica e toca com o miniaudio."""

    def __init__(self) -> None:
        self._device = None
        self._lock = threading.Lock()
        self.mixer = Mixer()

    def decode(self, data: bytes) -> array:
        """Decodifica um arquivo de som inteiro para amostras de 16 bits."""
        import miniaudio

        return miniaudio.decode(data, miniaudio.SampleFormat.SIGNED16, CHANNELS, SAMPLE_RATE).samples

    def stream(self, path: Path):
        """Abre o arquivo para ser decodificado aos poucos."""
        import miniaudio

        return miniaudio.stream_file(str(path), miniaudio.SampleFormat.SIGNED16, CHANNELS, SAMPLE_RATE)

    def check(self, path: Path) -> None:
        """Erro se o arquivo não for um som que dá para tocar."""
        import miniaudio

        miniaudio.get_file_info(str(path))

    def add(self, voice: Voice) -> None:
        """Põe o som para tocar, abrindo o dispositivo de áudio se ainda estiver fechado."""
        self.mixer.add(voice)
        with self._lock:
            if self._device is not None:
                return
            import miniaudio

            def stream(mixer):
                frames = yield b""
                while True:
                    frames = yield mixer.read(frames)

            device = miniaudio.PlaybackDevice(miniaudio.SampleFormat.SIGNED16, CHANNELS, SAMPLE_RATE,
                                              buffersize_msec=80, app_name="MUD4all")
            generator = stream(self.mixer)
            next(generator)
            device.start(generator)
            self._device = device

    @property
    def busy(self) -> bool:
        """True se há algum som tocando."""
        return self.mixer.busy

    def stop(self) -> None:
        """Para todos os sons, mantendo o dispositivo aberto."""
        self.mixer.clear()

    def close(self) -> None:
        """Para os sons e fecha o dispositivo de áudio."""
        self.mixer.clear()
        with self._lock:
            device, self._device = self._device, None
        if device is not None:
            device.close()


class SoundPlayer:
    """Toca efeitos e música com os volumes gerais.

    `settings` é a seção "sound" da configuração, lida a cada uso: `on`, `volume`
    (efeitos), `music_volume` e `background`.
    """

    def __init__(
        self,
        settings: dict,
        engine=None,
        root: Optional[Path] = None,
        now: Callable[[], float] = time.monotonic,
        choose: Callable = random.choice,
        runner: Optional[Callable[[Callable], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.settings = settings
        self.engine = engine or MiniaudioEngine()
        self.root = root
        self.now = now
        self.choose = choose
        self.on_error = on_error or (lambda message: None)  # chamado na thread de trabalho
        self._runner = runner or Worker("mud4all-sons").submit
        self._lock = threading.Lock()
        self._pending: List[Voice] = []
        self._cache: dict = {}
        self._last = 0.0
        self._used = False
        self.active_owner = None  # a aba à frente: a música das outras fica muda
        self._requests: Dict[int, Deque[float]] = {}

    # ----- volumes -----
    @staticmethod
    def _percent(value, default: int) -> int:
        try:
            return max(0, min(int(value), 100))
        except (TypeError, ValueError):
            return default

    def _effect_level(self, volume: int) -> float:
        general = self._percent(self.settings.get("volume", 100), 100)
        return general / 100 * self._percent(volume, 100) / 100

    def _music_gain(self, volume: int) -> float:
        general = self._percent(self.settings.get("music_volume", DEFAULT_MUSIC_VOLUME), DEFAULT_MUSIC_VOLUME)
        return general / 100 * self._percent(volume, 100) / 100

    def set_music_volume(self, value: int) -> None:
        """Muda o volume da música, inclusive a que está tocando."""
        self.settings["music_volume"] = self._percent(value, DEFAULT_MUSIC_VOLUME)
        for voice in self.engine.mixer.voices():
            if voice.kind == MUSIC:
                voice.gain = self._music_gain(voice.volume)

    # ----- abas -----
    def _hidden(self, owner) -> bool:
        return owner is not None and self.active_owner is not None and owner is not self.active_owner

    def set_active(self, owner) -> None:
        """A aba escolhida: só a música dela se ouve."""
        self.active_owner = owner
        for voice in self.engine.mixer.voices():
            if voice.kind == MUSIC:
                voice.muted = self._hidden(voice.owner)

    def allow(self, owner) -> bool:
        """Limite de pedidos por segundo de um dono (contra um servidor com defeito)."""
        times = self._requests.setdefault(id(owner), deque())
        now = self.now()
        while times and now - times[0] >= 1.0:
            times.popleft()
        if len(times) >= RATE_LIMIT:
            return False
        times.append(now)
        return True

    # ----- tocar -----
    def play(self, name: str = "", volume: int = 100, random_variant: bool = False, *,
             path: Optional[Path] = None, loops: int = 1, kind: str = EFFECT, owner=None, key: str = "",
             tag: str = "", priority: int = DEFAULT_PRIORITY, keep_music: bool = True) -> Optional[str]:
        """Toca um som. Devolve None, ou o motivo de não ter tocado.

        `path` é um arquivo já encontrado; sem ele, `name` é procurado na pasta de sons.
        Com o som desligado não faz nada.
        """
        if not self.settings.get("on", True):
            return None
        if path is None:
            path = resolve(name, self.root)
            if random_variant:
                path = self.choose(variants(path))
        if not path.is_file():
            return str(path)
        options = dict(name=name or path.name, owner=owner, key=key, tag=tag, priority=priority,
                       loops=loops, volume=volume)
        self._used = True
        self._last = self.now()
        if kind == MUSIC:
            return self._play_music(path, keep_music, options)
        level = self._effect_level(volume)
        if level <= 0:
            return None
        voice = BufferVoice(kind=EFFECT, **options)
        voice.path = path
        with self._lock:
            self._pending.append(voice)
        self._runner(lambda: self._load_and_play(voice, level))
        return None

    def _play_music(self, path: Path, keep: bool, options: dict) -> Optional[str]:
        owner = options["owner"]
        for voice in self.engine.mixer.voices():
            if voice.kind == MUSIC and voice.owner is owner and keep and voice.path == path:
                # A mesma música continua de onde está; vale o pedido novo de volume e repetição.
                voice.loops, voice.volume = options["loops"], options["volume"]
                voice.gain = self._music_gain(voice.volume)
                return None
        self.engine.mixer.remove(lambda v: v.kind == MUSIC and v.owner is owner)
        voice = StreamVoice(lambda: self.engine.stream(path), kind=MUSIC, **options)
        voice.path = path
        voice.gain = self._music_gain(voice.volume)
        voice.muted = self._hidden(owner)
        try:
            self.engine.add(voice)
        except Exception as e:  # sem placa de som, miniaudio ausente...
            log.warning("Não foi possível tocar %s: %s", path, e)
            return f"{path.name}: {e}"
        return None

    def _load_and_play(self, voice: Voice, level: float) -> None:
        try:
            if voice.cancelled:
                return
            try:
                voice.samples = self._load(voice.path, level)
            except Exception as e:  # arquivo estragado, miniaudio ausente...
                log.warning("Não foi possível tocar %s: %s", voice.path, e)
                self.on_error(f"{voice.path.name}: {e}")
                return
            with self._lock:
                if voice.cancelled:
                    return
                try:
                    self.engine.add(voice)
                except Exception as e:  # sem placa de som
                    log.warning("Não foi possível tocar %s: %s", voice.path, e)
                    self.on_error(f"{voice.path.name}: {e}")
        finally:
            with self._lock:
                if voice in self._pending:
                    self._pending.remove(voice)

    def _load(self, path: Path, level: float) -> array:
        info = path.stat()
        if info.st_size > MAX_FILE_BYTES:
            raise ValueError(f"{info.st_size // (1024 * 1024)} MB")
        key = (str(path), info.st_mtime, level)
        samples = self._cache.pop(key, None)
        if samples is None:
            samples = self.engine.decode(path.read_bytes())
            if level < 1:
                samples = array("h", (int(v * level) for v in samples))
        self._cache[key] = samples  # o usado por último fica no fim
        while len(self._cache) > CACHE_SIZE:
            del self._cache[next(iter(self._cache))]
        return samples

    # ----- parar -----
    def stop(self, *, owner=None, kind: Optional[str] = None, key: Optional[str] = None,
             tag: Optional[str] = None, name: Optional[str] = None, max_priority: Optional[int] = None,
             voice_id: Optional[int] = None) -> int:
        """Para os sons que combinam com tudo o que foi dado; sem nada, para todos. Devolve quantos."""

        def match(v: Voice) -> bool:
            return ((owner is None or v.owner is owner)
                    and (kind is None or v.kind == kind)
                    and (key is None or v.key == key)
                    and (tag is None or v.tag.lower() == tag.lower())
                    and (name is None or v.name.lower() == name.lower()
                         or (v.path is not None and v.path.name.lower() == name.lower()))
                    and (max_priority is None or v.priority <= max_priority)
                    and (voice_id is None or v.id == voice_id))

        with self._lock:
            pending = [v for v in self._pending if match(v)]
            for v in pending:
                v.cancelled = True
            removed = self.engine.mixer.remove(match)
        return len(pending) + len(removed)

    def playing(self, owner=None, kind: Optional[str] = None) -> List[Voice]:
        """Os sons tocando, filtrados por dono e tipo se forem dados."""
        return [v for v in self.engine.mixer.voices()
                if (owner is None or v.owner is owner) and (kind is None or v.kind == kind)]

    @property
    def busy(self) -> bool:
        """True se há som tocando ou ainda sendo carregado."""
        return self.engine.busy or bool(self._pending)

    def check(self, path: Path) -> None:
        """Erro se o arquivo não for um som que dá para tocar."""
        self.engine.check(path)

    def pump(self) -> None:
        """Chamado de tempos em tempos: fecha a saída de áudio quando ela fica parada."""
        if not self._used:
            return
        if self.busy:
            self._last = self.now()
        elif self.now() - self._last > IDLE_SECONDS:
            self.close()

    def close(self) -> None:
        """Fecha o áudio ao sair do programa; erros só vão para o log."""
        self._used = False
        try:
            self.engine.close()
        except Exception as e:
            log.warning("Erro ao fechar o áudio: %s", e)
