"""Ponto de entrada do programa empacotado com o PyInstaller."""

import os
import sys

from mud4all.__main__ import main

# No .app do macOS o Python procura os certificados onde só existem na máquina que o gerou.
# Sem isto, o aviso de versão nova e o download de sons por https falham.
if sys.platform == "darwin" and os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
    # No AppImage, o PyInstaller aponta o LD_LIBRARY_PATH para as bibliotecas dele. O que o programa
    # abre (speech-dispatcher, xdg-open) precisa receber o do sistema, senão pode não funcionar.
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if original is None:
        os.environ.pop("LD_LIBRARY_PATH", None)
    else:
        os.environ["LD_LIBRARY_PATH"] = original
    # Cada distribuição guarda os certificados num lugar, e o Python só conhece o do Ubuntu.
    for certificates in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt",
                         "/etc/ssl/ca-bundle.pem"):
        if os.path.exists(certificates):
            os.environ.setdefault("SSL_CERT_FILE", certificates)
            break

main()
