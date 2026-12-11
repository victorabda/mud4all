"""Preferências do usuário, guardadas em JSON na pasta de configuração do sistema."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "speech": {
        "engine": "auto",  # "auto" ou o nome de um motor (ex.: "MacSpeech", "sapi5")
        "voice": None,  # id da voz; None = primeira voz em português
        "read_prompt": False,  # falar o prompt marcado pelo MUD com GA/EOR
        "speed": 1.0,  # múltiplo da velocidade normal (0,5x a 3x)
    },
    "ui": {
        "language": "auto",  # "auto" (idioma do sistema), "pt", "es" ou "en"
        "theme": "dark",  # "dark" (escuro, padrão) ou "light" (claro)
        "colors": False,  # exibir cores ANSI do MUD
        "font_size": 12,  # tamanho do texto da saída e da linha de comando
        "font_face": "",  # fonte monoespaçada; "" = a padrão do programa
        "wrap": True,  # quebrar linhas longas na saída
        "skip_blank": True,  # não mostrar as linhas em branco que o MUD manda
        "auto_reconnect": True,  # conectar de novo quando a conexão cair
        "check_updates": True,  # avisar ao abrir se há versão nova
        "numpad_speech_key": True,  # * do teclado numérico liga e desliga a fala
        "separator_on": False,  # separar comandos na linha digitada
        "separator": ";;",  # ";;" ou "|"
        "encoding": "auto",  # "auto" (padrão: combina com o servidor, senão UTF-8), "utf-8" ou "iso-8859-1"
    },
    "walk": {"safe": False},  # speedwalk: esperar o #ok antes de cada passo
    "gags": [],  # linhas silenciadas: {"pattern": "...", "hide": bool}
    # Aliases, triggers e keys ficam em scripts.json; "typed": executar os comandos # digitados.
    "scripts": {"triggers_on": True, "typed": False},
    # volume: efeitos; music_volume: música (começa baixa para não cobrir a fala); background: tocar em abas escondidas
    "sound": {"on": True, "volume": 100, "music_volume": 50, "background": True},
    "logs": {  # vale para todos os mundos; ligar e desligar é por mundo (worlds.json)
        "max_file_mb": 5,  # passou disso, continua em outro arquivo; 0 = sem limite
        "max_total_mb": 200,  # por mundo; passou disso, apaga os mais antigos; 0 = sem limite
        "keep_days": 0,  # apaga logs com mais de N dias; 0 = nunca
        "timestamps": False,  # data e horário no começo de cada linha
    },
}


def config_dir() -> Path:
    """A pasta dos arquivos do usuário neste sistema (não cria a pasta)."""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "mud4all"


def backup_broken(path: Path) -> Path | None:
    """Copia um arquivo com defeito antes que o próximo salvamento o sobrescreva.

    Devolve o caminho da cópia, ou None se não deu para copiar. Não cria outra
    cópia se já houver uma com o mesmo conteúdo, nem apaga as anteriores.
    """
    try:
        content = path.read_bytes()
        target = path.with_name(path.name + ".corrompido")
        number = 1
        while target.exists():
            if target.read_bytes() == content:
                return target
            number += 1
            target = path.with_name(f"{path.name}.corrompido{number}")
        target.touch(mode=0o600)  # pode conter senhas: só o dono lê
        target.write_bytes(content)
    except OSError:
        return None
    return target


class Broken(Exception):
    """O arquivo existe, mas não dá para usar o conteúdo."""


def read_json(path: Path) -> Any:
    """O conteúdo do arquivo; None se ele não existe ou não pôde ser lido.

    Levanta `Broken` se o conteúdo não é JSON (quem chama faz a cópia com `backup_broken`).
    """
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError:
        return None
    except ValueError as e:
        raise Broken(str(e)) from e


def write_json(path: Path, data: Any, private: bool = False) -> None:
    """Grava por inteiro ou não grava: escreve num arquivo temporário e troca no fim.

    `private`: só o dono lê (senhas, conversas, comandos). O temporário já nasce assim.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600 if private else 0o666)
    with open(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2))
    if private:
        try:
            os.chmod(tmp, 0o600)  # um temporário que sobrou de antes pode ter outra permissão
        except OSError:
            pass
    tmp.replace(path)


class Config:
    """O config.json: os valores padrão completados pelo que o usuário mudou."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (config_dir() / "config.json")
        self.data: dict[str, Any] = json.loads(json.dumps(DEFAULTS))
        self.backup: Path | None = None  # cópia feita porque o arquivo estava com defeito
        self.load()

    def load(self) -> None:
        """Lê o config.json por cima dos padrões. Se estiver com defeito, guarda uma cópia em `backup`."""
        try:
            saved = read_json(self.path)
        except Broken:
            self.backup = backup_broken(self.path)
            return
        if saved is None:
            return
        if not isinstance(saved, dict):
            self.backup = backup_broken(self.path)
            return
        for section, values in saved.items():
            default = self.data.get(section)
            if default is not None and not isinstance(values, type(default)):
                self.backup = backup_broken(self.path)  # seção com formato errado: fica o padrão
            elif isinstance(default, dict):
                default.update(values)
            else:
                self.data[section] = values

    def save(self) -> None:
        """Grava todas as preferências no config.json."""
        write_json(self.path, self.data)

    @property
    def speech(self) -> dict[str, Any]:
        """As preferências de fala. É o próprio dicionário: alterá-lo altera a configuração."""
        return self.data["speech"]

    @property
    def ui(self) -> dict[str, Any]:
        """As preferências da interface. É o próprio dicionário: alterá-lo altera a configuração."""
        return self.data["ui"]
