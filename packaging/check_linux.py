"""Confere um MUD4all instalado no Linux: a janela abre e o texto do MUD chega ao speech-dispatcher.

Uso (com speech-dispatcher, um sintetizador e xvfb instalados):
    python3 packaging/check_linux.py mud4all
    python3 packaging/check_linux.py ./MUD4all-0.2.0-Linux.AppImage --appimage-extract-and-run

Não substitui o teste com o Orca numa máquina de verdade: ninguém ouve nada aqui.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

LINE = "frase de conferencia do mud4all"


def serve(server: socket.socket) -> None:
    """Um "MUD" que manda uma linha e espera o cliente sair."""
    client, _ = server.accept()
    # Sem placa de som, a voz nunca avisa que terminou, e a linha ficaria na fila atrás dos avisos de
    # conexão. Depois de uns 15 segundos o programa solta a fila.
    time.sleep(20)
    client.sendall((LINE + "\r\n").encode("ascii"))
    client.settimeout(60)
    try:
        while client.recv(4096):
            pass
    except OSError:
        pass


def silent_sound(folder: Path) -> None:
    """Uma saída de som muda, só para este teste: sem placa de som (contêiner), o speech-dispatcher desiste."""
    system = Path("/etc/speech-dispatcher")
    if not system.is_dir() or Path("/dev/snd").is_dir():
        return
    target = folder / "config" / "speech-dispatcher"
    shutil.copytree(system, target)
    config = target / "speechd.conf"
    config.write_text(config.read_text(errors="replace") + '\nAudioOutputMethod "alsa"\n')
    (folder / ".asoundrc").write_text("pcm.!default { type null }\n")


def check_speech(command: list, env: dict, folder: Path) -> None:
    logs = folder / "spd"
    logs.mkdir()
    # O serviço é ligado aqui, com o registro completo, para dar para ver o que o programa mandou.
    subprocess.run(["speech-dispatcher", "-d", "-l", "5", "-L", str(logs)], env=env, check=True)
    time.sleep(2)
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    threading.Thread(target=serve, args=(server,), daemon=True).start()
    program = subprocess.Popen(command + ["--terminal", "--speech", "127.0.0.1", str(server.getsockname()[1])],
                               env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(32)
    output, _ = program.communicate(b"/sair\n", timeout=60)
    text = output.decode("utf-8", "replace")
    print(text)
    received = any(LINE in path.read_text(errors="replace") for path in logs.rglob("*") if path.is_file())
    if LINE not in text:
        sys.exit("FALHOU: a linha do MUD não apareceu no terminal.")
    if not received:
        sys.exit("FALHOU: o speech-dispatcher não recebeu o texto.")
    if "Traceback" in text or "PythonFinalizationError" in text:
        sys.exit("FALHOU: o programa mostrou um erro.")
    print("OK: o speech-dispatcher recebeu o texto do MUD.")


def check_window(command: list, env: dict) -> None:
    if shutil.which("xvfb-run") is None:
        sys.exit("FALHOU: falta o xvfb-run.")
    # O timeout encerra o programa depois de 25 segundos: o código 124 quer dizer que ele ficou aberto.
    result = subprocess.run(["timeout", "25", "xvfb-run", "-a"] + command, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout.decode("utf-8", "replace"))
    if result.returncode != 124:
        sys.exit(f"FALHOU: a janela fechou sozinha (código {result.returncode}).")
    if b"Traceback" in result.stdout:
        sys.exit("FALHOU: a janela mostrou um erro.")
    print("OK: a janela abriu e continuou aberta.")


def main() -> None:
    command = sys.argv[1:] or ["mud4all"]
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "run").mkdir(mode=0o700)
        env = dict(os.environ, XDG_CONFIG_HOME=str(folder / "config"), XDG_RUNTIME_DIR=str(folder / "run"),
                   XDG_CACHE_HOME=str(folder / "cache"), HOME=str(folder), LANG="C.UTF-8")
        silent_sound(folder)
        check_speech(command, env, folder)  # primeiro: a janela ligaria o serviço de fala sem o registro
        check_window(command, env)
        subprocess.run(["pkill", "-u", str(os.getuid()), "-x", "speech-dispatch"], check=False)


if __name__ == "__main__":
    main()
