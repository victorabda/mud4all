"""Monta os arquivos do MUD4all numa pasta, nos lugares em que ficam instalados no Linux.

Usado pelo PKGBUILD do AUR: python3 packaging/stage_linux.py PASTA
As bibliotecas que a distribuição não tem vão em PASTA/usr/lib/mud4all/vendor, por conta de quem chama.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from build_windows import ROOT, read_version
from linux_common import set_permissions, stage_files


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Uso: python3 packaging/stage_linux.py PASTA")
    root = Path(sys.argv[1]).resolve()
    stage_files(root, read_version(), None)
    licenses = root / "usr" / "share" / "licenses" / "mud4all"
    licenses.mkdir(parents=True)
    for name in ("LICENSE", "EXCEPTION.md", "THIRD-PARTY.md"):
        shutil.copyfile(ROOT / name, licenses / name)
    set_permissions(root, root / "usr" / "bin" / "mud4all")


if __name__ == "__main__":
    main()
