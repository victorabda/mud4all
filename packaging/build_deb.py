"""Gera o pacote .deb para Debian 12, Ubuntu 24.04 e mais novos (64 bits, Intel/AMD ou ARM).

Uso, num Linux com dpkg-deb e internet:
    python3 packaging/build_deb.py
    python3 packaging/build_deb.py --arch arm64

Resultado: dist/MUD4all-<versão>-Linux.deb (amd64) ou -Linux-ARM.deb (arm64). Sem --arch, a da máquina em que roda.

O pacote leva o código do MUD4all e as bibliotecas que a distribuição não tem. O resto (Python,
wxPython e a fala) vem dos pacotes do sistema, instalados junto pelo apt.
Com --stage-only, só monta a pasta, sem precisar do dpkg-deb.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys

from build_windows import ROOT, build_key, installer_name, read_version
from linux_common import ARCHITECTURES, add_libraries, set_permissions, stage_files, write

STAGE = ROOT / "build" / "deb"
CONTROL = """Package: mud4all
Version: {version}
Section: games
Priority: optional
Architecture: {arch}
Maintainer: Victor Augusto Borges Dias de Almeida <victorabda@users.noreply.github.com>
Installed-Size: {size}
Depends: python3 (>= 3.11), python3-wxgtk4.0 (>= 4.2), python3-speechd, speech-dispatcher, python3-cffi-backend, python3-platformdirs, xdg-utils
Homepage: https://github.com/victorabda/mud4all
Description: Cliente de MUD acessível para leitores de tela
 O MUD4all é um cliente de MUD (jogo de texto multiusuário pela rede) feito
 para quem joga com leitor de tela. Fala o texto do jogo pelo leitor de tela
 (como o Orca) ou pela voz do sistema, e tudo funciona pelo teclado.
 .
 Recursos principais:
  - mundos salvos, com login automático e uma aba para cada um;
  - aliases, triggers, teclas e speedwalk;
  - scripts do VipMud, importados sem alteração;
  - sons e músicas pedidos pelo MUD, e logs das sessões;
  - reconexão automática;
  - interface em português, espanhol e inglês;
  - modo terminal, para o console e para SSH.
 .
 Inspirado no VipMud 2.0 e escrito do zero. Um projeto BrMUD Engine.
Bugs: https://github.com/victorabda/mud4all/issues
"""

COPYRIGHT = """Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: mud4all
Upstream-Contact: Victor Augusto Borges Dias de Almeida <victorabda@users.noreply.github.com>
Source: https://github.com/victorabda/mud4all

Files: *
Copyright: 2026 Victor Augusto Borges Dias de Almeida
License: GPL-3+ with screen reader libraries exception
 This program is free software: you can redistribute it and/or modify it under
 the terms of the GNU General Public License as published by the Free Software
 Foundation, either version 3 of the License, or (at your option) any later
 version.
 .
 As an additional permission under section 7 of the GNU GPL version 3, you may
 link or combine MUD4all, or any work based on it, with the libraries used to
 communicate with screen readers and speech systems, and convey the resulting
 work. See EXCEPTION.md in this directory for the full text.
 .
 On Debian systems, the complete text of the GNU General Public License
 version 3 can be found in /usr/share/common-licenses/GPL-3.

Files: usr/lib/mud4all/vendor/*
Copyright: see THIRD-PARTY.md, in this directory
License: MIT
 The libraries accessible_output3, libloader, platform_utils and miniaudio
 (pyminiaudio) are distributed under the MIT license by their authors. Their
 licenses and copyright notices are listed in THIRD-PARTY.md, in this directory.
"""

def host_architecture() -> str:
    return "arm64" if platform.machine().lower() in ("aarch64", "arm64") else "amd64"


def read_architecture(args: list) -> str:
    if "--arch" not in args:
        return host_architecture()
    value = args[args.index("--arch") + 1:][:1]
    if not value or value[0] not in ARCHITECTURES:
        sys.exit("Use --arch amd64 ou --arch arm64.")
    return value[0]


def stage(version: str, arch: str) -> None:
    """Monta a pasta com os arquivos nos lugares onde ficarão instalados."""
    shutil.rmtree(STAGE, ignore_errors=True)
    stage_files(STAGE, version, None)
    add_libraries(STAGE / "usr" / "lib" / "mud4all" / "vendor", arch)
    doc = STAGE / "usr" / "share" / "doc" / "mud4all"
    write(doc / "copyright", COPYRIGHT)
    for name in ("EXCEPTION.md", "THIRD-PARTY.md"):  # o texto completo fica ao lado do copyright
        write(doc / name, (ROOT / name).read_text(encoding="utf-8"))
    set_permissions(STAGE, STAGE / "usr" / "bin" / "mud4all")
    size = sum(p.stat().st_size for p in STAGE.rglob("*") if p.is_file()) // 1024
    write(STAGE / "DEBIAN" / "control", CONTROL.format(version=version, arch=arch, size=size))


def main() -> None:
    stage_only = "--stage-only" in sys.argv[1:]
    if not stage_only and shutil.which("dpkg-deb") is None:
        sys.exit("O dpkg-deb não foi encontrado: gere o pacote num Debian ou Ubuntu.")
    arch = read_architecture(sys.argv[1:])
    version = read_version()
    print(f"MUD4all {version} para Debian e Ubuntu ({arch})", flush=True)
    print("Etapa 1 de 2: juntando o programa e as bibliotecas...", flush=True)
    stage(version, arch)
    if stage_only:
        print(f"Pasta montada em {STAGE.relative_to(ROOT)}")
        return
    target = ROOT / "dist" / installer_name(version, "deb", build_key("linux", ARCHITECTURES[arch]))
    target.parent.mkdir(exist_ok=True)
    print("Etapa 2 de 2: criando o pacote...", flush=True)
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(STAGE), str(target)], check=True)
    print(f"Pacote criado em {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
