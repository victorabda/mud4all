"""Ponto de entrada: python -m mud4all [host] [porta]"""

from __future__ import annotations

import argparse
import os
import sys


DESCRIPTION = """\
MUD4all: cliente de MUD acessível para leitores de tela, para Windows, macOS e Linux.

Fala o texto do jogo pelo leitor de tela (VoiceOver, NVDA, JAWS, Orca e outros) ou pela
voz do sistema. Tem mundos salvos com login automático, abas, aliases, triggers, teclas,
sons, logs e scripts do VipMud. Tudo funciona pelo teclado, em português, espanhol e inglês.

Sem argumentos, abre a janela. Com um endereço, já conecta a ele."""

EPILOG = """\
exemplos:
  mud4all                                   abre a janela
  mud4all play.brmud.com.br 4000            abre a janela e conecta a este endereço
  mud4all --terminal -m TormentaMUD         modo terminal, conectado a um mundo salvo
  mud4all -t -s play.brmud.com.br           modo terminal, com a fala do MUD ligada

Dentro do programa, a ajuda fica no menu Ajuda (janela) ou no comando /ajuda (terminal).
Os mundos, scripts e logs ficam na pasta de configuração do seu usuário."""


def has_display() -> bool:
    """No Linux, diz se há ambiente gráfico. Nos outros sistemas há sempre."""
    if not sys.platform.startswith("linux"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def main(argv: list | None = None) -> None:
    """Lê a linha de comando e abre a janela ou o modo terminal."""
    p = argparse.ArgumentParser(
        prog="mud4all",
        description=DESCRIPTION,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        add_help=False,
    )
    p.add_argument("-h", "--help", action="help", help="mostra esta ajuda e sai")
    p.add_argument("host", nargs="?",
                   help="endereço do MUD (ex.: play.brmud.com.br). Sem ele, abre sem conectar, ou conecta ao "
                        "mundo padrão, se houver um")
    p.add_argument("port", nargs="?", type=int, default=4000, help="porta do MUD (padrão: 4000)")
    p.add_argument(
        "--encoding",
        default=None,
        help="codificação do texto: utf-8, iso-8859-1, cp1252 ou auto (combina com o servidor). Sem esta "
             "opção, vale a escolha do menu Exibição > Codificação",
    )
    p.add_argument("-t", "--terminal", action="store_true",
                   help="usa o modo terminal, sem janela, para o console e para SSH. É automático no Linux "
                        "sem ambiente gráfico")
    p.add_argument("-m", "--world", metavar="MUNDO",
                   help="modo terminal: conecta a um mundo salvo, pelo nome ou pelo número da lista")
    p.add_argument("-s", "--speech", action="store_true",
                   help="modo terminal: fala o texto do MUD com o leitor de tela ou a voz do sistema")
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
