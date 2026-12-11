"""Arquivos dos scripts (#file, #read, #write, #close, #delfile, #send, %endoffile).

Só dentro de uma pasta própria por mundo: nada de caminho absoluto fora dela, `..` ou
atalho (link) que leve para fora. Handles 1 a 5 são arquivos de texto lidos ou escritos
em sequência; 6 a 10 têm registros de tamanho fixo, lidos e escritos em qualquer ordem.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Dict, List, Optional

from ..i18n import _
from .expr import ScriptError

EOF = "[EOF]"
DEFAULT_RECORD = 120
MAX_FILE_BYTES = 5 * 1024 * 1024


class FileTable:
    """Os arquivos abertos por um interpretador com #file, sempre dentro da pasta do mundo.

    Os de número 1 a 5 são lidos e escritos em sequência; os de 6 a 10, por registro (linha) numerado.
    """

    def __init__(self, folder: Callable[[], Optional[Path]]) -> None:
        self.folder = folder
        self.handles: Dict[int, dict] = {}

    def path(self, name: str) -> Path:
        """O caminho do arquivo dentro da pasta, criando-a. ScriptError se o nome tentar sair dela."""
        base = self.folder()
        if base is None:
            raise ScriptError(_("Os scripts desta aba não têm pasta de arquivos."))
        base = Path(base)
        base.mkdir(parents=True, exist_ok=True)
        name = name.replace("\\", "/").strip()
        if not name:
            raise ScriptError(_("Falta o nome do arquivo."))
        candidate = Path(name)
        if not candidate.is_absolute():
            candidate = base / candidate
        real_base = os.path.realpath(base)
        real = os.path.realpath(candidate)
        if os.path.commonpath([real_base, real]) != real_base or real == real_base:
            raise ScriptError(_("Os scripts só podem usar arquivos da própria pasta: {name}").format(name=name))
        return Path(real)

    def open(self, handle: int, name: str, record: int = 0) -> None:
        """Associa um número de 1 a 10 a um arquivo (#file)."""
        if not 1 <= handle <= 10:
            raise ScriptError(_("Número de arquivo inválido: {value}").format(value=handle))
        self.close(handle)
        self.handles[handle] = {"path": self.path(name), "record": record or DEFAULT_RECORD, "lines": None,
                                "position": 0, "mode": ""}

    def _get(self, handle: int) -> dict:
        entry = self.handles.get(handle)
        if entry is None:
            raise ScriptError(_("Arquivo {value} não foi aberto com #file.").format(value=handle))
        return entry

    def _lines(self, entry: dict) -> List[str]:
        if entry["lines"] is None:
            try:
                data = entry["path"].read_bytes()[:MAX_FILE_BYTES]
                entry["lines"] = data.decode("utf-8", "replace").splitlines()
            except OSError:
                entry["lines"] = []
        return entry["lines"]

    def read(self, handle: int, record: Optional[int] = None) -> str:
        """A próxima linha, ou a do registro pedido (arquivos 6 a 10)."""
        entry = self._get(handle)
        lines = self._lines(entry)
        if handle >= 6:
            index = (record or 1) - 1
            return lines[index].rstrip() if 0 <= index < len(lines) else ""
        if entry["position"] >= len(lines):
            return EOF
        entry["position"] += 1
        return lines[entry["position"] - 1]

    def end_of_file(self, handle: int) -> bool:
        """True se não há mais linhas, ou se o número não está aberto."""
        entry = self.handles.get(handle)
        if entry is None:
            return True
        return entry["position"] >= len(self._lines(entry))

    def write(self, handle: int, value: str, record: Optional[int] = None, newline: bool = True) -> None:
        """Acrescenta ao fim, ou grava no registro pedido (arquivos 6 a 10), respeitando o tamanho máximo."""
        entry = self._get(handle)
        path = entry["path"]
        try:
            if handle >= 6:
                lines = self._lines(entry)
                index = max((record or len(lines) + 1) - 1, 0)
                if (index + 1) * (entry["record"] + 1) > MAX_FILE_BYTES:
                    raise ScriptError(_("O arquivo {name} ficou grande demais.").format(name=path.name))
                while len(lines) <= index:
                    lines.append("")
                lines[index] = value[:entry["record"]].ljust(entry["record"])
                path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                return
            if path.exists() and path.stat().st_size > MAX_FILE_BYTES:
                raise ScriptError(_("O arquivo {name} ficou grande demais.").format(name=path.name))
            with open(path, "a", encoding="utf-8") as f:
                f.write(value + ("\n" if newline else ""))
            entry["lines"] = None
        except OSError as e:
            raise ScriptError(_("Não foi possível gravar {name}: {error}").format(name=path.name, error=e)) from e

    def close(self, handle: int) -> None:
        """Libera o número; não é erro se já estiver fechado."""
        self.handles.pop(handle, None)

    def close_all(self) -> None:
        """Libera todos os números."""
        self.handles.clear()

    def delete(self, name: str) -> None:
        """Fecha e apaga o arquivo; não é erro se ele não existir."""
        path = self.path(name)
        for handle in [h for h, e in self.handles.items() if e["path"] == path]:
            self.close(handle)
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            raise ScriptError(_("Não foi possível apagar {name}: {error}").format(name=path.name, error=e)) from e

    def lines(self, name: str) -> List[str]:
        """Todas as linhas do arquivo. ScriptError se não der para ler."""
        path = self.path(name)
        try:
            return path.read_bytes()[:MAX_FILE_BYTES].decode("utf-8", "replace").splitlines()
        except OSError as e:
            raise ScriptError(_("Arquivo não encontrado: {name}").format(name=path.name)) from e
