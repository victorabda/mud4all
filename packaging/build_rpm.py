"""Gera o pacote .rpm para o Fedora (64 bits, Intel/AMD ou ARM). Precisa rodar num Linux com o rpmbuild.

Uso, na pasta do projeto, num Fedora com rpm-build e python3-pip:
    python3 packaging/build_rpm.py

Resultado: dist/MUD4all-<versão>-Linux.rpm (Intel/AMD) ou -Linux-ARM.rpm, conforme a máquina.

Como o .deb, leva o código do MUD4all e as bibliotecas que a distribuição não tem. O resto (Python,
wxPython e a fala) vem dos pacotes do sistema, instalados junto pelo dnf.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys

from build_windows import ROOT, build_key, installer_name, read_version
from linux_common import add_libraries, set_permissions, stage_files

WORK = ROOT / "build" / "rpm"
# Python de cada Fedora com suporte: 3.13 (42), 3.14 (43 e 44) e 3.15 (45).
PYTHONS = ("3.13", "3.14", "3.15")
REQUIRED = ("3.13", "3.14")

# As bibliotecas levadas junto não entram nas dependências automáticas nem são alteradas pelo rpmbuild.
SPEC = """%global debug_package %{{nil}}
%global __os_install_post %{{nil}}
AutoReqProv: no

Name: mud4all
Version: {version}
Release: 1
Summary: Cliente de MUD acessível para leitores de tela
License: GPL-3.0-or-later
URL: https://github.com/victorabda/mud4all
Requires: python3 >= 3.11, python3-wxpython4, python3-speechd, speech-dispatcher, python3-cffi, python3-platformdirs, xdg-utils

%description
O MUD4all é um cliente de MUD (jogo de texto multiusuário pela rede) feito para quem
joga com leitor de tela. Fala o texto do jogo pelo leitor de tela (como o Orca) ou pela
voz do sistema, e tudo funciona pelo teclado. Um projeto BrMUD Engine.

%install
cp -a {stage}/. %{{buildroot}}/

%files
%{{_bindir}}/mud4all
/usr/lib/mud4all
%{{_datadir}}/applications/mud4all.desktop
%{{_datadir}}/icons/hicolor/512x512/apps/mud4all.png
%{{_datadir}}/metainfo/io.github.victorabda.mud4all.metainfo.xml
%dir %{{_datadir}}/licenses/mud4all
%license %{{_datadir}}/licenses/mud4all/*
"""


def main() -> None:
    if shutil.which("rpmbuild") is None:
        sys.exit("O rpmbuild não foi encontrado: gere o pacote num Fedora (dnf install rpm-build).")
    version = read_version()
    arm = platform.machine().lower() in ("aarch64", "arm64")
    print(f"MUD4all {version} para Fedora ({platform.machine()})", flush=True)
    print("Etapa 1 de 2: juntando o programa e as bibliotecas...", flush=True)
    shutil.rmtree(WORK, ignore_errors=True)
    stage = WORK / "stage"
    stage_files(stage, version, None)
    add_libraries(stage / "usr" / "lib" / "mud4all" / "vendor", "arm64" if arm else "amd64", PYTHONS, REQUIRED)
    licenses = stage / "usr" / "share" / "licenses" / "mud4all"
    licenses.mkdir(parents=True)
    for name in ("LICENSE", "EXCEPTION.md", "THIRD-PARTY.md"):
        shutil.copyfile(ROOT / name, licenses / name)
    set_permissions(stage, stage / "usr" / "bin" / "mud4all")

    print("Etapa 2 de 2: criando o pacote...", flush=True)
    spec = WORK / "mud4all.spec"
    spec.write_text(SPEC.format(version=version, stage=stage), encoding="utf-8")
    subprocess.run(["rpmbuild", "-bb", "--define", f"_topdir {WORK / 'top'}", str(spec)], check=True)
    built = next((WORK / "top" / "RPMS").rglob("*.rpm"))
    target = ROOT / "dist" / installer_name(version, "rpm", build_key("linux", platform.machine()))
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(built, target)
    print(f"Pacote criado em {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
