"""Ponto de entrada: python -m mud4all [host] [porta]"""

from __future__ import annotations

import argparse
import os
import sys


def has_display() -> bool:
    """No Linux, diz se há ambiente gráfico. Nos outros sistemas há sempre."""
    if not sys.platform.startswith("linux"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def main(argv: list | None = None) -> None:
    """Lê a linha de comando e abre a janela ou o modo terminal."""
    p = argparse.ArgumentParser(prog="mud4all", description="Cliente de MUD acessível")
    p.add_argument("host", nargs="?", help="endereço do MUD")
    p.add_argument("port", nargs="?", type=int, default=4000, help="porta (padrão 4000)")
    p.add_argument(
        "--encoding",
        default=None,
        help="utf-8, iso-8859-1, cp1252 ou auto; sem esta opção, vale a escolha do menu Exibição > Codificação",
    )
    p.add_argument("-t", "--terminal", action="store_true",
                   help="modo terminal, sem janela (automático no Linux sem ambiente gráfico)")
    p.add_argument("-m", "--world", help="modo terminal: conecta a um mundo salvo, pelo nome")
    p.add_argument("-s", "--speech", action="store_true", help="modo terminal: liga a fala do MUD4all")
    args = p.parse_args(argv)
    from .telnet import normalize_encoding

    if args.encoding is not None:
        try:
            normalize_encoding(args.encoding)
        except ValueError as e:
            p.error(str(e))

    terminal = args.terminal or not has_display()
    if not terminal and (args.world or args.speech):
        p.error("--world e --speech só valem no modo terminal (--terminal)")

    if terminal:
        from .terminal import run as run_terminal

        run_terminal(args.host, args.port, args.encoding, args.world, args.speech)
        return

    try:
        from .app import run
    except ImportError as e:
        sys.exit(f"Não foi possível abrir a janela ({e}).\nPara usar no terminal: mud4all --terminal")

    run(args.host, args.port, args.encoding)


if __name__ == "__main__":
    main()
