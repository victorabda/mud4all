"""Mundos salvos: endereço, porta, personagem, senha e comandos ao conectar.

Tudo fica em worlds.json na pasta de configuração, inclusive a senha, em texto
simples (escolha do usuário). O arquivo é criado só com permissão do dono.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Callable

from .config import Broken, backup_broken, config_dir, read_json, write_json


@dataclass
class World:
    """Um MUD salvo, com o login e as preferências dele."""

    name: str
    host: str
    port: int = 4000
    character: str = ""
    commands: list[str] = field(default_factory=list)  # enviados depois do login
    password: str = field(default="", repr=False)
    name_prompt: str = ""  # texto que o MUD usa para pedir o nome; vazio = detectar sozinho
    login_delay: float = 5.0  # segundos mínimos entre conectar e enviar o nome
    speech: dict = field(default_factory=dict, repr=False)  # fala própria do mundo; vazio = fala padrão
    log: bool = True  # gravar o log das sessões deste mundo
    server_sounds: bool = True  # tocar os sons que o MUD pede (MSP e GMCP Client.Media)
    download_sounds: str = "ask"  # sons que faltam: "ask" (perguntar), "yes" (baixar) ou "no"

    @property
    def label(self) -> str:
        """O texto do mundo nas listas: nome, endereço, porta e personagem."""
        who = f", {self.character}" if self.character else ""
        return f"{self.name} ({self.host} {self.port}{who})"


DOWNLOAD_CHOICES = ("ask", "yes", "no")


def download_choice(value) -> str:
    """Valida a escolha de baixar sons; qualquer valor desconhecido vira "ask"."""
    return value if value in DOWNLOAD_CHOICES else "ask"


# Mundos já cadastrados na primeira vez que o programa abre (sem personagem e sem ser padrão).
STARTER_WORLDS = (World("TormentaMUD", "play.brmud.com.br", 4000),)


class WorldStore:
    """Os mundos salvos no worlds.json."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (config_dir() / "worlds.json")
        self.worlds: list[World] = []
        self.default_name: str | None = None  # mundo que conecta ao abrir o programa
        self.backup: Path | None = None  # cópia feita porque o arquivo estava com defeito
        self.load()

    @property
    def default(self) -> World | None:
        """O mundo que conecta ao abrir o programa, ou None."""
        return next((w for w in self.worlds if w.name == self.default_name), None)

    def set_default(self, world: World | None) -> None:
        """Escolhe (ou, com None, tira) o mundo padrão e grava."""
        self.default_name = world.name if world else None
        self.save()

    def load(self) -> None:
        """Lê o worlds.json. Na primeira execução, começa com os mundos de exemplo."""
        self.worlds = []
        self.default_name = None
        if not self.path.exists():
            # Primeira vez: começa com os mundos de exemplo. Se o usuário apagar, não voltam.
            self.worlds = [replace(w, commands=list(w.commands)) for w in STARTER_WORLDS]
            return
        try:
            raw = read_json(self.path)
        except Broken:
            self.backup = backup_broken(self.path)
            return
        if raw is None:
            return
        if not isinstance(raw, dict) or not isinstance(raw.get("worlds", []), list):
            self.backup = backup_broken(self.path)
            return
        default = raw.get("default")
        self.default_name = str(default) if default else None
        # Arquivo sem "version" é de quando os sons do MUD vinham desligados: o False gravado
        # nele era o padrão antigo, não uma escolha do jogador.
        keep_sounds = "version" in raw
        for item in raw.get("worlds", []):
            try:
                self.worlds.append(
                    World(
                        name=str(item["name"]),
                        host=str(item["host"]),
                        port=int(item.get("port", 4000)),
                        character=str(item.get("character", "")),
                        commands=[str(c) for c in item.get("commands", [])],
                        password=str(item.get("password", "")),
                        name_prompt=str(item.get("name_prompt", "")),
                        login_delay=float(item.get("login_delay", 5.0)),
                        speech=dict(item["speech"]) if isinstance(item.get("speech"), dict) else {},
                        log=bool(item.get("log", True)),
                        server_sounds=bool(item.get("server_sounds", True)) if keep_sounds else True,
                        download_sounds=download_choice(item.get("download_sounds")),
                    )
                )
            except (KeyError, TypeError, ValueError, AttributeError):
                self.backup = backup_broken(self.path)  # este mundo sumiria no próximo salvamento
                continue

    def save(self) -> None:
        """Grava o worlds.json, que tem senhas, legível só pelo dono."""
        data = {"version": 2, "default": self.default_name, "worlds": [asdict(w) for w in self.worlds]}
        write_json(self.path, data, private=True)  # tem senhas: só o dono lê (sem efeito no Windows)

    def put(self, world: World, replacing: World | None = None) -> None:
        """Adiciona ou substitui um mundo (pelo objeto editado ou pelo nome)."""
        if replacing is not None and replacing.name == self.default_name:
            self.default_name = world.name  # renomear mantém o padrão
        if replacing is not None and not world.speech:
            world.speech = replacing.speech  # editar o mundo não perde a fala dele
        if replacing is not None:
            world.log = replacing.log  # o diálogo de edição não mexe nos logs
        self.worlds = [w for w in self.worlds if w is not replacing and w.name != world.name]
        self.worlds.append(world)
        self.worlds.sort(key=lambda w: w.name.lower())
        self.save()

    def find(self, name: str) -> World | None:
        """O mundo com esse nome, ou None."""
        return next((w for w in self.worlds if w.name == name), None)

    def remove(self, world: World) -> None:
        """Apaga o mundo e grava."""
        if world.name == self.default_name:
            self.default_name = None
        self.worlds = [w for w in self.worlds if w is not world]
        self.save()


PROMPT_ENDINGS = (":", "?", ">", "]")
PASSWORD_WORDS = ("senha", "password", "passwd", "contrase")


def looks_like_prompt(line: str, expected: str = "") -> bool:
    """Linha que pede algo ao jogador, como 'Nome do personagem:'.

    Com `expected`, só aceita a linha que contém esse texto (sem diferenciar
    maiúsculas); sem ele, aceita qualquer linha terminada em ':', '?', '>' ou ']'.
    """
    if expected.strip():
        return expected.strip().lower() in line.lower()
    return line.rstrip().endswith(PROMPT_ENDINGS)


class AutoLogin:
    """Faz o login depois de conectar, guiado pelo que o MUD pede.

    1. Espera o MUD mostrar o pedido do nome (o texto configurado no mundo ou,
       sem ele, uma linha terminando em ':', '?' ou '>') e no mínimo
       `world.login_delay` segundos desde a conexão, para enviar o nome.
       Se nenhum pedido aparecer em NAME_FALLBACK segundos, envia mesmo assim.
    2. Envia a senha quando o MUD pede (linha com "senha"/"password" ou o
       servidor desligando o eco). Sem pedido, envia após PASSWORD_FALLBACK.
    3. Envia os comandos extras COMMANDS_DELAY segundos depois do login,
       um a cada COMMAND_GAP segundos.
    """

    NAME_FALLBACK = 10.0
    PASSWORD_FALLBACK = 6.0
    COMMANDS_DELAY = 2.0
    COMMAND_GAP = 0.5

    def __init__(
        self,
        world: World,
        password: str,
        send: Callable[[str, bool], None],  # (texto, é_segredo)
        schedule: Callable[[float, Callable[[], None]], None],
        now: Callable[[], float] | None = None,
    ) -> None:
        self.world = world
        self.password = password
        self.send = send
        self.schedule = schedule
        self.now = now or time.monotonic
        self.started = self.now()
        self.state = "waiting_name"
        self._name_scheduled = False
        self.schedule(max(self.NAME_FALLBACK, world.login_delay), self._send_name)

    def on_line(self, line: str, server_echo: bool) -> None:
        """Olha cada linha recebida para saber a hora de mandar o nome e a senha."""
        if (self.state == "waiting_name" and not self._name_scheduled
                and looks_like_prompt(line, self.world.name_prompt)):
            self._name_scheduled = True
            wait = max(0.0, self.world.login_delay - (self.now() - self.started))
            self.schedule(wait, self._send_name)
        elif self.state == "name_sent" and (
            server_echo or any(w in line.lower() for w in PASSWORD_WORDS)
        ):
            self._send_password()

    def _send_name(self) -> None:
        if self.state != "waiting_name":
            return
        if self.world.character:
            self.send(self.world.character, False)
        if self.password:
            self.state = "name_sent"
            self.schedule(self.PASSWORD_FALLBACK, self._send_password)
        else:
            self._logged_in()

    def _send_password(self) -> None:
        if self.state != "name_sent":
            return
        self.send(self.password, True)
        self._logged_in()

    def _logged_in(self) -> None:
        self.state = "done"
        for i, cmd in enumerate(c for c in self.world.commands if c.strip()):
            self.schedule(self.COMMANDS_DELAY + i * self.COMMAND_GAP, lambda c=cmd: self.send(c, False))
