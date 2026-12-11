"""A parte do `Host` que é igual na janela e no modo terminal: envio com fila, sons,
pastas, arquivos e o que vem da aba. O resto (agendar, perguntar, falar) cada um passa.
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, Dict, List, Optional

from ..i18n import _
from ..logs import logs_dir
from ..search import find_line
from ..sound import EFFECT, MUSIC, sounds_dir
from .interpreter import Ask, Host
from .library import find_sound
from .manager import ScriptManager
from .pacing import SendQueue

_STREAMED = (".mp3", ".ogg", ".flac")


class Bridge(Host):
    """Liga o interpretador de uma aba ao programa.

    `tab` é a aba (dona dos sons); as funções dizem o que fazer com cada pedido.
    """

    def __init__(self, manager: ScriptManager, player, tab, *,
                 send: Callable[[str], None], show: Callable[[str], None],
                 speak: Callable[[str, str, bool], None], status: Callable[[str], None],
                 active: Callable[[], bool], schedule: Callable[[float, Callable[[], None]], Any],
                 cancel: Callable[[Any], None], world: Callable[[], Optional[str]],
                 character: Callable[[], str], is_connected: Callable[[], bool],
                 recent: Callable[[int], Optional[str]], gmcp: Callable[[], Dict[str, Any]],
                 output_text: Callable[[], str] = lambda: "",
                 window_alias: Callable[[str], bool] = lambda line: False,
                 ask: Optional[Callable[[Ask, Callable[[Optional[str]], None]], None]] = None,
                 pick_now: Optional[Callable[[str, tuple, int], Optional[str]]] = None,
                 bell: Callable[[], None] = lambda: None,
                 clipboard: Callable[[Optional[str]], str] = lambda text=None: "",
                 set_speech: Callable[[str, str], None] = lambda kind, mode: None,
                 execute_on: Callable[[str, str], bool] = lambda target, script: False,
                 reload: Callable[[], None] = lambda: None,
                 tool: Callable[[str, Any], None] = lambda action, value: None,
                 now: Callable[[], float] = time.monotonic) -> None:
        self.manager, self.player, self.tab = manager, player, tab
        self._send_now, self._show, self._speak, self._status = send, show, speak, status
        self._active, self._schedule, self._cancel = active, schedule, cancel
        self._world, self._character, self._is_connected = world, character, is_connected
        self._recent, self._gmcp, self._output_text = recent, gmcp, output_text
        self._window_alias, self._ask, self._pick_now = window_alias, ask, pick_now
        self._bell, self._clipboard, self._set_speech, self._execute_on = bell, clipboard, set_speech, execute_on
        self._reload = reload
        self._tool = tool
        self.queue = SendQueue(self._deliver, schedule, cancel, now)
        self.interp = None  # o interpretador desta aba (para #load)
        self._next_sound = 0
        self._sound_errors: set = set()
        self._warned_offline = False

    # ----- identidade -----
    @property
    def world(self) -> str:
        """O nome do mundo da aba, ou texto vazio."""
        return self._world() or ""

    @property
    def character(self) -> str:
        """O nome do personagem da aba, ou texto vazio."""
        return self._character() or ""

    # ----- envio -----
    def send(self, command: str) -> None:
        self.queue.put(command)

    def _deliver(self, command: str) -> None:
        if not self._is_connected():
            if not self._warned_offline:
                self._warned_offline = True
                self._status(_("Não conectado."))
            return
        self._warned_offline = False
        self._send_now(command)

    def stop(self) -> None:
        """Descarta os comandos que ainda estão na fila de envio."""
        self.queue.clear()

    # ----- tela e fala -----
    def show(self, text: str, newline: bool = True) -> None:
        self._show(text + ("\n" if newline else ""))

    def say(self, text: str, kind: str, display: bool, voice: bool, force: bool, newline: bool) -> None:
        if display:
            self._show(text + ("\n" if newline else ""))
        if voice and (force or self._active()):
            self._speak(text, kind, force)

    def status(self, message: str) -> None:
        self._status(message)

    def schedule(self, seconds: float, fn: Callable[[], None]):
        return self._schedule(seconds, fn)

    def cancel(self, handle) -> None:
        if handle is not None:
            self._cancel(handle)

    def connected(self, reference: Optional[str] = None) -> bool:
        if reference is None or reference.lower() in (self.world.lower(), self.character.lower()):
            return self._is_connected()
        return any(i.host.connected() for i in self.manager.runtime.interpreters
                   if reference.lower() in (i.host.world.lower(), i.host.character.lower()))

    def recent_line(self, number: int) -> str:
        return self._recent(number) or ""

    def find(self, text: str, flags: str) -> str:
        found = find_line(self._output_text(), text, None, "forward" not in flags)
        return found.line if found else ""

    def ask(self, request: Ask, answer) -> None:
        if self._ask is None:
            self._status(_("Esta forma do MUD4all não pode fazer perguntas."))
            answer(None)
            return
        self._ask(request, answer)

    def pick_now(self, title: str, items: tuple, selected: int) -> Optional[str]:
        if self._pick_now is None:
            self._status(_("Esta forma do MUD4all não pode fazer perguntas."))
            return None
        return self._pick_now(title, items, selected)

    def bell(self) -> None:
        self._bell()

    def clipboard(self, text: Optional[str] = None) -> str:
        return self._clipboard(text)

    def set_speech(self, kind: str, mode: str) -> None:
        self._set_speech(kind, mode)

    def gmcp(self, package: str) -> Any:
        data = self._gmcp() or {}
        return next((v for k, v in data.items() if k.lower() == package.lower()), None)

    def execute_on(self, target: str, script: str) -> bool:
        return self._execute_on(target, script)

    def window_alias(self, line: str) -> bool:
        return self._window_alias(line)

    def tool(self, action: str, value: Any = None) -> None:
        self._tool(action, value)

    # ----- sons -----
    def play(self, name: str, volume: int, loop: bool) -> int:
        path = find_sound(name, self.player.root or sounds_dir())
        if path is None:
            self._sound_error(name)
            return 0
        self._next_sound += 1
        tag = f"vip:{id(self.tab)}:{self._next_sound}"
        music = loop and path.suffix.lower() in _STREAMED
        error = self.player.play(path.name, volume, path=path, loops=-1 if loop else 1,
                                 kind=MUSIC if music else EFFECT, owner=self.tab, tag=tag)
        if error:
            self._sound_error(error)
            return 0
        return self._next_sound

    def _sound_error(self, message: str) -> None:
        if message not in self._sound_errors:
            self._sound_errors.add(message)
            self._status(_("Não foi possível tocar o som: {error}").format(error=message))

    def _voices(self, handle: int) -> List:
        tag = f"vip:{id(self.tab)}:{handle}"
        return [v for v in self.player.playing(owner=self.tab) if v.tag == tag]

    def sound(self, handle: int, action: str, value: float = 0) -> Any:
        if action == "stop":
            if handle <= 0:
                return self.player.stop(owner=self.tab)
            return self.player.stop(owner=self.tab, tag=f"vip:{id(self.tab)}:{handle}")
        voices = self._voices(handle)
        if action == "playing":
            return int(bool(voices))
        for voice in voices:
            if action == "volume":
                if voice.kind == MUSIC:
                    voice.volume = int(value)
                    voice.gain = self.player._music_gain(voice.volume)
                else:
                    # Efeitos já vêm com o volume aplicado: a mudança é relativa ao volume pedido.
                    voice.gain = min(1.0, value / voice.volume) if voice.volume else 0.0
            elif action == "pan":
                voice.pan = value
        return 0

    # ----- arquivos -----
    def load_file(self, name: str) -> bool:
        return self.interp is not None and self.manager.load_named(self.interp, self._world(), name)

    def unload_file(self, name: str) -> bool:
        return self.interp is not None and self.manager.unload_named(self.interp, self._world(), name)

    def reload_files(self) -> None:
        self._reload()

    def files_dir(self):
        return self.manager.files_dir(self._world())

    def folders(self) -> Dict[str, str]:
        def folder(path) -> str:
            return str(path) + os.sep

        return {"home": folder(self.manager.files_dir(None)), "mud": folder(self.files_dir()),
                "sounds": folder(self.player.root or sounds_dir()), "logs": folder(logs_dir())}
