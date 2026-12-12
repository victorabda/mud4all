"""Gera o PKGBUILD do AUR, com a soma SHA256 do código da versão.

Uso, depois de a tag estar no GitHub:
    python3 packaging/build_aur.py
Para testar antes da tag, com um código empacotado à mão:
    python3 packaging/build_aur.py --tarball mud4all-<versão>.tar.gz

Resultado: dist/aur/PKGBUILD. O .SRCINFO, que o AUR também pede, é gerado no Arch com
"makepkg --printsrcinfo > .SRCINFO" (o workflow dos instaladores faz isso).
"""

from __future__ import annotations

import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

from build_windows import PACKAGING, ROOT, read_version

URL = "https://github.com/victorabda/mud4all/archive/refs/tags/v{version}.tar.gz"


def main() -> None:
    version = read_version()
    out = ROOT / "dist" / "aur"
    out.mkdir(parents=True, exist_ok=True)
    if "--tarball" in sys.argv[1:]:
        tarball = Path(sys.argv[sys.argv.index("--tarball") + 1])
        data = tarball.read_bytes()
        shutil.copyfile(tarball, out / f"mud4all-{version}.tar.gz")  # o makepkg usa o que já está na pasta
    else:
        try:
            with urllib.request.urlopen(URL.format(version=version), timeout=60) as answer:
                data = answer.read()
        except OSError as error:
            sys.exit(f"Não foi possível baixar o código da versão {version}. A tag v{version} já está no GitHub? ({error})")
    template = (PACKAGING / "aur" / "PKGBUILD.in").read_text(encoding="utf-8")
    text = template.replace("@VERSION@", version).replace("@SHA256@", hashlib.sha256(data).hexdigest())
    (out / "PKGBUILD").write_text(text, encoding="utf-8", newline="\n")
    print(f"PKGBUILD da versão {version} criado em dist/aur")


if __name__ == "__main__":
    main()
