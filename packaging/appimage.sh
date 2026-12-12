#!/bin/sh
# Prepara um Ubuntu 20.04 e gera o AppImage. Rode como root, na pasta do projeto, num contêiner descartável:
#   docker run --rm --platform linux/amd64 -v "$PWD":/src -w /src ubuntu:20.04 sh packaging/appimage.sh
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-dev python3-pip python3-speechd binutils file ca-certificates \
    libgtk-3-0 libjpeg8 libtiff5 libpng16-16 libsdl2-2.0-0 libnotify4 libsm6 libxtst6 libxss1 \
    libpcre2-32-0 >/dev/null
python3 -m venv --system-site-packages /tmp/venv
/tmp/venv/bin/pip install -q --upgrade pip
/tmp/venv/bin/pip install -q "https://extras.wxpython.org/wxPython4/extras/linux/gtk3/ubuntu-20.04/wxPython-4.2.1-cp38-cp38-linux_x86_64.whl"
/tmp/venv/bin/pip install -q accessible_output3 miniaudio pyinstaller
/tmp/venv/bin/python packaging/build_appimage.py
