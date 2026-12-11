"""Pacotes de scripts e sons: um .zip para passar aliases, triggers, keys e sons a outro jogador.

Formato:

    mud4all-scripts.json   {"version": 1, "aliases": [...], "triggers": [...], "keys": [...]}
    sons/<nome>            os sons usados pelos triggers, com o nome guardado no trigger

O pacote vem de outra pessoa, então a leitura desconfia de tudo: só aceita os nomes
acima, recusa caminhos que saiam da pasta, conta o tamanho real de cada arquivo ao
descompactar (sem acreditar no que o .zip declara) e não grava nada antes de o
jogador ver o que cada item envia ao MUD.
"""

from __future__ import annotations

import json
import os
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .scripts import KINDS, ScriptStore, _read_item
from .server_sounds import clean_name
from .sound import EXTENSIONS, resolve, sounds_dir, store_sounds, variants

SCRIPTS_FILE = "mud4all-scripts.json"
SOUNDS_FOLDER = "sons/"
VERSION = 1
MAX_SOUND_BYTES = 20 * 1024 * 1024
MAX_TOTAL_BYTES = 200 * 1024 * 1024
MAX_SCRIPTS_BYTES = 2 * 1024 * 1024
MAX_FILES = 2000


class PackError(Exception):
    """O pacote não pode ser usado; a mensagem diz por quê."""


@dataclass
class Pack:
    """O conteúdo de um pacote .zip, já lido e conferido, antes de ser instalado."""

    items: Dict[str, list] = field(default_factory=lambda: {kind: [] for kind in KINDS})
    sounds: Dict[str, bytes] = field(default_factory=dict)  # nome usado nos triggers: conteúdo
    ignored: List[str] = field(default_factory=list)  # arquivos do .zip que não foram aceitos

    @property
    def empty(self) -> bool:
        """True se o pacote não tem nenhum alias, trigger ou key."""
        return not any(self.items.values())


# ----- exportar -----
def _sound_files(name: str, random_variant: bool, root: Optional[Path]) -> Dict[str, Path]:
    """{nome dentro do pacote: arquivo} de um som, com os numerados quando há sorteio."""
    path = resolve(name, root)
    files = variants(path) if random_variant else [path]
    base = root or sounds_dir()
    found = {}
    for f in files:
        if not f.is_file():
            continue
        try:
            inside = f.relative_to(base).as_posix()
        except ValueError:
            inside = f.name  # som com caminho absoluto: vai só com o nome
        found[inside] = f
    return found


def export_pack(target: Path, items: Dict[str, list], root: Optional[Path] = None) -> List[str]:
    """Grava o pacote. Devolve os sons que não foram achados (o trigger vai sem eles)."""
    data = {"version": VERSION}
    files: Dict[str, Path] = {}
    missing: List[str] = []
    for kind in KINDS:
        exported = []
        for item in items.get(kind, []):
            raw = asdict(item)
            if kind == "triggers" and item.sound:
                found = _sound_files(item.sound, item.random_sound, root)
                if not found:
                    missing.append(item.sound)
                    raw["sound"] = ""
                else:
                    files.update(found)
                    main = resolve(item.sound, root)
                    raw["sound"] = next((k for k, f in found.items() if f == main), next(iter(found)))
            exported.append(raw)
        data[kind] = exported
    tmp = target.with_name(target.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(SCRIPTS_FILE, json.dumps(data, ensure_ascii=False, indent=2))
        for inside, path in sorted(files.items()):
            zf.write(path, SOUNDS_FOLDER + inside)
    os.replace(tmp, target)
    return missing


# ----- importar -----
def _read_limited(zf: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int) -> bytes:
    """Lê no máximo `limit` bytes de verdade: o tamanho declarado no .zip pode ser mentira."""
    from .i18n import _

    with zf.open(info) as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise PackError(_("Arquivo grande demais no pacote: {name}").format(name=info.filename))
    return data


def read_pack(source: Path) -> Pack:
    """Lê e confere o pacote, sem gravar nada."""
    from .i18n import _

    try:
        zf = zipfile.ZipFile(source)
    except (OSError, zipfile.BadZipFile) as e:
        raise PackError(_("O arquivo não é um pacote do MUD4all: {error}").format(error=e)) from e
    pack = Pack()
    total = 0
    with zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        if len(infos) > MAX_FILES:
            raise PackError(_("O pacote tem arquivos demais."))
        raw_scripts = None
        try:
            for info in infos:
                name = info.filename
                if name == SCRIPTS_FILE:
                    raw_scripts = _read_limited(zf, info, MAX_SCRIPTS_BYTES)
                    continue
                inside = clean_name(name[len(SOUNDS_FOLDER):]) if name.startswith(SOUNDS_FOLDER) else None
                if inside is None or os.path.splitext(inside)[1].lower() not in EXTENSIONS:
                    pack.ignored.append(name)
                    continue
                data = _read_limited(zf, info, MAX_SOUND_BYTES)
                total += len(data)
                if total > MAX_TOTAL_BYTES:
                    raise PackError(_("Os sons do pacote passam de {size} MB.").format(
                        size=MAX_TOTAL_BYTES // (1024 * 1024)))
                pack.sounds[inside] = data
        except (OSError, zipfile.BadZipFile, RuntimeError, EOFError) as e:  # .zip estragado ou com senha
            raise PackError(_("O arquivo não é um pacote do MUD4all: {error}").format(error=e)) from e
    if raw_scripts is None:
        raise PackError(_("O arquivo não é um pacote do MUD4all: {error}").format(error=SCRIPTS_FILE))
    try:
        data = json.loads(raw_scripts.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError
        for kind, cls in KINDS.items():
            entries = data.get(kind, [])
            if not isinstance(entries, list):
                raise ValueError
            for entry in entries:
                item = _read_item(cls, entry)
                if kind == "triggers" and item.sound:
                    item.sound = clean_name(item.sound) or ""
                    if item.sound not in pack.sounds:
                        item.sound = ""  # som que não veio no pacote: o trigger fica sem som
                pack.items[kind].append(item)
    except (ValueError, TypeError, AttributeError, UnicodeDecodeError) as e:
        raise PackError(_("O arquivo não é um pacote do MUD4all: {error}").format(
            error=str(e) or SCRIPTS_FILE)) from e
    return pack


@dataclass
class InstallResult:
    """Quantos itens entraram, foram substituídos ou ficaram como estavam na instalação."""

    added: int = 0
    replaced: int = 0
    kept: int = 0  # já existiam e não foram substituídos


def install_pack(pack: Pack, store: ScriptStore, world: Optional[str], replace: bool,
                 root: Optional[Path] = None) -> InstallResult:
    """Grava os sons (sem sobrescrever outros) e os itens no mundo dado, ou em todos (None)."""
    renamed = store_sounds(pack.sounds, root) if pack.sounds else {}
    result = InstallResult()
    bucket = store.bucket(world)
    for kind in KINDS:
        items = getattr(bucket, kind)
        for item in pack.items[kind]:
            if kind == "triggers" and item.sound:
                item.sound = renamed.get(item.sound, item.sound)
            existing = next((i for i in items if i.key == item.key), None)
            if existing is not None and not replace:
                result.kept += 1
                continue
            if existing is not None:
                items.remove(existing)
                result.replaced += 1
            else:
                result.added += 1
            items.append(item)
    store.save()
    return result


def describe(pack: Pack) -> List[str]:
    """Uma linha por item, com o que ele envia ao MUD, para o jogador conferir antes de importar."""
    from .i18n import _

    lines = []
    for alias in pack.items["aliases"]:
        lines.append(_("Alias {name}: envia {commands}").format(
            name=alias.name, commands=" | ".join(alias.commands) or "-"))
    for trigger in pack.items["triggers"]:
        does = []
        if trigger.commands:
            does.append(_("envia {commands}").format(commands=" | ".join(trigger.commands)))
        if trigger.sound:
            does.append(_("toca {sound}").format(sound=trigger.sound))
        if trigger.speak:
            does.append(_("fala {text}").format(text=trigger.speak))
        lines.append(_("Trigger {name}: {actions}").format(
            name=trigger.name or trigger.pattern, actions="; ".join(does) or "-"))
    for key in pack.items["keys"]:
        lines.append(_("Key {name}: envia {commands}").format(
            name=key.combo, commands=" | ".join(key.commands) or "-"))
    return lines
