"""Os arquivos `.set` importados: cópias guardadas na pasta de configuração.

    vipmud/_todos/start.set          vale para todos os mundos
    vipmud/<mundo>/valhalla.set      só para um mundo
    vipmud/arquivos/<mundo>/         pasta dos comandos #file, #write...
    vipmud/vipmud.json               lista: nome, mundo, ligado, #exec permitido

Os originais não mudam. Um arquivo desligado não é carregado ao conectar, mas um
script ainda pode carregá-lo com #load (ex.: os triggers de uma área).
"""

from __future__ import annotations

import os
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from ..config import Broken, backup_broken, read_json, write_json
from ..logs import safe_name
from ..server_sounds import child_path, inside
from ..sound import EXTENSIONS
from .parser import read_file_text
from .report import Report, analyze

ALL = "_todos"


@dataclass
class ScriptFile:
    """Um arquivo `.set` importado e as opções dele."""

    name: str
    world: Optional[str] = None  # None = todos os mundos
    enabled: bool = True
    allow_exec: bool = False

    @property
    def scope(self) -> str:
        """O nome da pasta do arquivo: a do mundo, ou a de todos."""
        return safe_name(self.world) if self.world else ALL

    @property
    def source(self) -> str:
        """Identificador usado pelo interpretador (definições, permissões)."""
        return f"{self.scope}/{self.name}"


class Library:
    """Os arquivos importados e a lista deles (vipmud.json)."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.path = self.root / "vipmud.json"  # a lista dos arquivos
        self.files: List[ScriptFile] = []
        self.backup: Optional[Path] = None
        self.load()

    # ----- lista -----
    def load(self) -> None:
        """Lê o vipmud.json. Se estiver com defeito, guarda uma cópia em `backup`."""
        self.files = []
        try:
            raw = read_json(self.path)
        except Broken:
            self.backup = backup_broken(self.path)
            return
        if raw is None:
            return
        items = raw.get("files", []) if isinstance(raw, dict) else None
        if not isinstance(items, list):
            self.backup = backup_broken(self.path)
            return
        for item in items:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                world = item.get("world")
                self.files.append(ScriptFile(item["name"], world if isinstance(world, str) and world else None,
                                             bool(item.get("enabled", True)), bool(item.get("allow_exec", False))))

    def save(self) -> None:
        """Grava o vipmud.json."""
        write_json(self.path, {"files": [asdict(f) for f in self.files]}, private=True)

    def file_path(self, f: ScriptFile) -> Path:
        """Onde está a cópia do arquivo."""
        return self.root / f.scope / f.name

    def read(self, f: ScriptFile) -> str:
        """O texto do arquivo, na codificação em que ele estiver."""
        return read_file_text(self.file_path(f).read_bytes())

    def find(self, name: str, world: Optional[str]) -> Optional[ScriptFile]:
        """Um arquivo pelo nome, primeiro os do mundo e depois os de todos (ligado ou não)."""
        name = Path(name.replace("\\", "/")).name.lower()
        if not name.endswith(".set"):
            name += ".set"
        for f in self.files:
            if f.name.lower() == name and f.world == world and world:
                return f
        return next((f for f in self.files if f.name.lower() == name and f.world is None), None)

    def applicable(self, world: Optional[str]) -> List[ScriptFile]:
        """Os que carregam ao conectar: primeiro os de todos os mundos, depois os do mundo, na ordem importada."""
        shared = [f for f in self.files if f.enabled and f.world is None]
        own = [f for f in self.files if f.enabled and world and f.world == world]
        return shared + own

    # ----- importar e remover -----
    def import_file(self, source: Path, world: Optional[str], numpad_speech_key: bool = True) -> Tuple[ScriptFile, Report]:
        """Copia o arquivo para a pasta do programa, no lugar do de mesmo nome, e devolve o relatório dele."""
        data = Path(source).read_bytes()
        f = next((x for x in self.files if x.name.lower() == Path(source).name.lower() and x.world == world), None)
        if f is None:
            f = ScriptFile(Path(source).name, world)
            self.files.append(f)
        target = self.file_path(f)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
        self.save()
        return f, self.report(f, numpad_speech_key)

    def report(self, f: ScriptFile, numpad_speech_key: bool = True) -> Report:
        """Analisa o arquivo sem executar nada."""
        return analyze(f.name, self.read(f), numpad_speech_key)

    def remove(self, f: ScriptFile) -> None:
        """Apaga a cópia e a tira da lista."""
        if f in self.files:
            self.files.remove(f)
        try:
            self.file_path(f).unlink()
        except OSError:
            pass
        self.save()

    def files_dir(self, world: Optional[str]) -> Path:
        """A pasta onde os scripts do mundo podem ler e escrever arquivos."""
        return self.root / "arquivos" / (safe_name(world) if world else ALL)

    def rename_world(self, old: str, new: str) -> None:
        """Passa os arquivos importados e os dados para o novo nome do mundo."""
        moved = False
        for f in self.files:
            if f.world == old:
                source = self.file_path(f)
                f.world = new
                target = self.file_path(f)
                if source.exists() and not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    source.rename(target)
                moved = True
        if moved:
            self.save()


def guess_world(path: Path, worlds: List[str], current: Optional[str]) -> Optional[str]:
    """Para qual mundo um arquivo parece ser: start.set vale para todos; valhalla/x.set, para o mundo "Valhalla"."""
    path = Path(path)
    if path.name.lower() in ("start.set", "vipmud.set"):
        return None
    names = {w.lower(): w for w in worlds}
    for candidate in (path.stem.lower(), path.parent.name.lower()):
        if candidate in names:
            return names[candidate]
    return current


def collect_vipmud_folder(folder: Path) -> List[Path]:
    """Arquivos .set de uma pasta do VipMud: os da raiz (start.set) e os das pastas dos MUDs."""
    found = sorted(p for p in Path(folder).glob("*.set") if p.name.lower() != "vipmud.set")
    found += sorted(p for p in Path(folder).glob("*/*.set") if not p.stem.lower().endswith("-var"))
    return found


def sounds_folder_near(paths: List[Path]) -> Optional[Path]:
    """A pasta Sounds do VipMud, perto dos arquivos escolhidos."""
    for path in paths:
        for parent in (path.parent, path.parent.parent):
            for name in ("Sounds", "sounds", "Sons"):
                if (parent / name).is_dir():
                    return parent / name
    return None


def import_sounds(folder: Path, target: Path) -> Tuple[int, int]:
    """Copia os sons de uma pasta (com subpastas) para a pasta de sons, sem sobrescrever outro arquivo.

    Devolve (copiados, pulados).
    """
    copied = skipped = 0
    folder = Path(folder)
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        destination = target / path.relative_to(folder)
        if destination.exists():
            skipped += destination.read_bytes() != path.read_bytes()
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        copied += 1
    return copied, skipped


def find_sound(name: str, root: Path) -> Optional[Path]:
    """Um som pelo nome, como o VipMud acha: `Valhalla\\welcom.wav`, sem diferenciar maiúsculas."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or ".." in parts or Path(name).is_absolute():
        return None
    current: Optional[Path] = Path(root)
    for part in parts:
        current = child_path(current, part)
        if current is None:
            return None
    return current if current.is_file() and inside(current, Path(root)) else None

