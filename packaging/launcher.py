"""Ponto de entrada do programa empacotado com o PyInstaller."""

import os
import sys

from mud4all.__main__ import main

# No .app do macOS o Python procura os certificados onde só existem na máquina que o gerou.
# Sem isto, o aviso de versão nova e o download de sons por https falham.
if sys.platform == "darwin" and os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

main()
