"""Conexão telnet assíncrona para MUDs.

Trata a negociação de opções (IAC), recusa educadamente o que ainda não
suportamos, monta linhas completas e entrega texto já decodificado.
"""

from __future__ import annotations

import asyncio
import codecs
import errno
import json
import re
import socket
from typing import Any, Callable

from . import __version__
from .build import client_id
from .i18n import _

IAC, DONT, DO, WONT, WILL, SB, SE, GA, EOR = 255, 254, 253, 252, 251, 250, 240, 249, 239
OPT_ECHO = 1
OPT_SGA = 3
OPT_EOR = 25
OPT_TTYPE = 24
OPT_CHARSET = 42
OPT_GMCP = 201
OPT_MSP = 90
TTYPE_IS, TTYPE_SEND = 0, 1
CHARSET_REQUEST, CHARSET_ACCEPTED, CHARSET_REJECTED = 1, 2, 3

# Respostas sucessivas a TTYPE SEND (MTTS): nome do cliente, terminal e
# capacidades. MTTS 13 = ANSI (1) + UTF-8 (4) + 256 cores (8).
CLIENT_NAME = client_id()  # diz também a compilação (sistema e processador)
TERMINAL_TYPES = (CLIENT_NAME.encode("ascii"), b"XTERM-256COLOR", b"MTTS 13")
GMCP_SUPPORTS = ["Char 1", "Char.Vitals 1", "Char.Status 1", "Room 1", "Comm.Channel 1"]
MEDIA_SUPPORT = "Client.Media 1"  # sons por GMCP; só com os sons do MUD ligados no mundo

ENCODINGS = {
    "auto": "auto",
    "utf-8": "utf-8",
    "utf8": "utf-8",
    "iso-8859-1": "latin-1",
    "latin-1": "latin-1",
    "latin1": "latin-1",
    "cp1252": "cp1252",
    "windows-1252": "cp1252",
}


def normalize_encoding(name: str) -> str:
    """O nome canônico da codificação. ValueError se não for suportada."""
    key = name.strip().lower()
    if key not in ENCODINGS:
        raise ValueError(f"Codificação não suportada: {name}. Use auto, utf-8, iso-8859-1 ou cp1252.")
    return ENCODINGS[key]


class TextDecoder:
    """Decodifica o fluxo do MUD sem quebrar caracteres divididos entre pacotes.

    Em modo "auto" usa a codificação combinada com o servidor (CHARSET) e,
    enquanto não houver acordo, UTF-8.
    """

    def __init__(self, encoding: str = "auto") -> None:
        self.mode = normalize_encoding(encoding)
        self.current = "utf-8" if self.mode == "auto" else self.mode
        self._dec = codecs.getincrementaldecoder(self.current)(errors="replace")

    def lock(self, encoding: str) -> None:
        """Usa a codificação combinada com o servidor (negociação CHARSET)."""
        self.current = normalize_encoding(encoding)
        self._dec = codecs.getincrementaldecoder(self.current)(errors="replace")

    def decode(self, data: bytes) -> str:
        """Converte bytes do MUD em texto; um caractere cortado no fim espera o resto."""
        return self._dec.decode(data)

    def encode(self, text: str) -> bytes:
        """Converte o texto a enviar; o que a codificação não tem vira "?"."""
        return text.encode(self.current, errors="replace")


# Nomes que aceitamos na negociação CHARSET (RFC 2066), em ordem de preferência.
CHARSET_NAMES = {
    "utf-8": ("UTF-8", "UTF8"),
    "latin-1": ("ISO-8859-1", "ISO_8859-1", "ISO8859-1", "LATIN1", "LATIN-1"),
    "cp1252": ("WINDOWS-1252", "CP1252"),
}


def choose_charset(offered: list[str], encoding: str = "auto") -> tuple[str, str] | None:
    """Escolhe, entre os nomes oferecidos pelo servidor, (nome enviado, codificação).

    Em "auto" preferimos UTF-8, depois ISO-8859-1 e Windows-1252. Com uma
    codificação escolhida pelo usuário, só aceitamos essa.
    """
    mode = normalize_encoding(encoding)
    wanted = list(CHARSET_NAMES) if mode == "auto" else [mode]
    upper = {name.strip().upper(): name.strip() for name in offered if name.strip()}
    for enc in wanted:
        for alias in CHARSET_NAMES.get(enc, ()):
            if alias in upper:
                return upper[alias], enc
    return None


def gmcp_message(package: str, data: Any = None) -> bytes:
    """Os bytes de uma mensagem GMCP, prontos para enviar."""
    body = package if data is None else f"{package} {json.dumps(data, ensure_ascii=False)}"
    return bytes([IAC, SB, OPT_GMCP]) + escape_iac(body.encode("utf-8")) + bytes([IAC, SE])


def parse_gmcp(payload: bytes) -> tuple[str, Any]:
    """Separa o pacote do dado. O dado vem do JSON; se não for JSON válido, vem como texto."""
    text = payload.decode("utf-8", errors="replace").strip()
    package, _sep, rest = text.partition(" ")
    rest = rest.strip()
    if not rest:
        return package, None
    try:
        return package, json.loads(rest)
    except json.JSONDecodeError:
        return package, rest


class TelnetParser:
    """Máquina de estados que separa dados de comandos telnet.

    `feed` recebe bytes crus e devolve (dados, respostas): os bytes de texto
    e os bytes de negociação que devem voltar ao servidor.
    """

    def __init__(self, encoding: str = "auto", server_sounds: bool = False) -> None:
        self.encoding = encoding  # preferência do usuário para a negociação CHARSET
        self.server_sounds = server_sounds  # aceitar sons do MUD (MSP e Client.Media)
        self.msp_offered = False  # o servidor mandou WILL MSP
        self.charset: str | None = None  # codificação combinada com o servidor
        self._state = "data"
        self._cmd = 0
        self._sb: bytearray = bytearray()
        self.server_echo = False  # servidor vai ecoar (ex.: ao pedir senha)
        self.prompt_marks = 0  # GA/EOR recebidos: fim de prompt
        self.mark_offsets: list[int] = []  # posições, nos dados do último feed, onde veio GA/EOR
        self.gmcp_enabled = False
        self._ttype_index = 0
        self.gmcp: list[tuple[str, Any]] = []  # mensagens GMCP ainda não lidas

    def _negotiate(self, cmd: int, opt: int) -> bytes:
        if cmd == WILL:
            if opt == OPT_ECHO:
                self.server_echo = True
                return bytes([IAC, DO, opt])
            if opt in (OPT_SGA, OPT_EOR, OPT_CHARSET):
                return bytes([IAC, DO, opt])
            if opt == OPT_GMCP:
                first = not self.gmcp_enabled
                self.gmcp_enabled = True
                reply = bytes([IAC, DO, opt])
                if first:
                    reply += gmcp_message("Core.Hello", {"client": CLIENT_NAME, "version": __version__})
                    reply += gmcp_message("Core.Supports.Set", self.supports())
                return reply
            if opt == OPT_MSP:
                self.msp_offered = True
                return bytes([IAC, DO if self.server_sounds else DONT, opt])
            return bytes([IAC, DONT, opt])
        if cmd == WONT:
            if opt == OPT_ECHO:
                self.server_echo = False
            if opt == OPT_GMCP:
                self.gmcp_enabled = False
            if opt == OPT_MSP:
                self.msp_offered = False
            return bytes([IAC, DONT, opt])
        if cmd == DO:
            if opt in (OPT_TTYPE, OPT_CHARSET):
                return bytes([IAC, WILL, opt])
            return bytes([IAC, WONT, opt])
        if cmd == DONT:
            return bytes([IAC, WONT, opt])
        return b""

    def supports(self) -> list[str]:
        """Os pacotes GMCP anunciados ao servidor, com o de sons só quando ligados."""
        return GMCP_SUPPORTS + ([MEDIA_SUPPORT] if self.server_sounds else [])

    def _subnegotiation(self, data: bytes) -> bytes:
        if len(data) >= 2 and data[0] == OPT_TTYPE and data[1] == TTYPE_SEND:
            name = TERMINAL_TYPES[min(self._ttype_index, len(TERMINAL_TYPES) - 1)]
            self._ttype_index += 1
            return bytes([IAC, SB, OPT_TTYPE, TTYPE_IS]) + name + bytes([IAC, SE])
        if len(data) >= 3 and data[0] == OPT_CHARSET and data[1] == CHARSET_REQUEST:
            return self._charset_request(data[2:])
        if data[:1] == bytes([OPT_GMCP]):
            self.gmcp.append(parse_gmcp(data[1:]))
        return b""

    def _charset_request(self, body: bytes) -> bytes:
        if body.startswith(b"[TTABLE]"):
            body = body[9:]  # versão da tabela de tradução: não usamos
        if not body:
            return bytes([IAC, SB, OPT_CHARSET, CHARSET_REJECTED, IAC, SE])
        sep, names = body[:1], body[1:]
        offered = names.decode("ascii", errors="ignore").split(sep.decode("latin-1"))
        choice = choose_charset(offered, self.encoding)
        if choice is None:
            return bytes([IAC, SB, OPT_CHARSET, CHARSET_REJECTED, IAC, SE])
        name, self.charset = choice
        return bytes([IAC, SB, OPT_CHARSET, CHARSET_ACCEPTED]) + name.encode("ascii") + bytes([IAC, SE])

    def feed(self, chunk: bytes) -> tuple[bytes, bytes]:
        """Separa um pedaço recebido em (texto, resposta a enviar ao servidor).

        Uma sequência telnet cortada no meio continua no pedaço seguinte.
        """
        out = bytearray()
        replies = bytearray()
        self.mark_offsets = []
        for b in chunk:
            st = self._state
            if st == "data":
                if b == IAC:
                    self._state = "iac"
                else:
                    out.append(b)
            elif st == "iac":
                if b == IAC:
                    out.append(IAC)
                    self._state = "data"
                elif b in (WILL, WONT, DO, DONT):
                    self._cmd = b
                    self._state = "opt"
                elif b == SB:
                    self._sb.clear()
                    self._state = "sb"
                else:
                    if b in (GA, EOR):
                        self.prompt_marks += 1
                        self.mark_offsets.append(len(out))
                    self._state = "data"
            elif st == "opt":
                replies += self._negotiate(self._cmd, b)
                self._state = "data"
            elif st == "sb":
                if b == IAC:
                    self._state = "sb_iac"
                else:
                    self._sb.append(b)
            elif st == "sb_iac":
                if b == SE:
                    replies += self._subnegotiation(bytes(self._sb))
                    self._state = "data"
                else:
                    self._sb.append(b)  # IAC IAC dentro de SB
                    self._state = "sb"
        return bytes(out), bytes(replies)


def escape_iac(data: bytes) -> bytes:
    """Duplica o byte IAC, para ele não ser lido como comando telnet."""
    return data.replace(bytes([IAC]), bytes([IAC, IAC]))


class LineBuffer:
    """Junta texto em linhas. Texto sem quebra é tratado como prompt
    quando chega um GA/EOR ou quando o servidor para de mandar dados."""

    def __init__(self) -> None:
        self._partial = ""

    def feed(self, text: str) -> list[str]:
        """Junta o texto ao que sobrou e devolve as linhas completas."""
        text = text.replace("\r\n", "\n").replace("\n\r", "\n").replace("\r", "")
        parts = (self._partial + text).split("\n")
        self._partial = parts.pop()
        return parts

    def flush(self) -> str | None:
        """Entrega a linha incompleta (um prompt, por exemplo) e a esquece; None se não houver."""
        if self._partial:
            line, self._partial = self._partial, ""
            return line
        return None


# Números de erro (do sistema e, no Windows, do Winsock) de quando a conexão não abre.
_REFUSED = {errno.ECONNREFUSED, 1225, 10061}
_NO_ANSWER = {errno.ETIMEDOUT, 121, 10060}
_NO_ROUTE = {errno.ENETDOWN, errno.ENETUNREACH, errno.EHOSTUNREACH, 1231, 1232, 10050, 10051, 10065}


def connect_problem(error: BaseException) -> str:
    """Diz em palavras por que a conexão não abriu, no lugar do texto cru do sistema."""
    if isinstance(error, socket.gaierror):
        return _("o endereço não foi encontrado. Confira o endereço e a sua internet.")
    codes = {getattr(error, "errno", None), getattr(error, "winerror", None)}
    # Com mais de um endereço (IPv4 e IPv6), o asyncio junta os erros num texto só.
    codes.update(int(n) for n in re.findall(r"\[(?:Errno|WinError) (\d+)\]", str(error)))
    if codes & _REFUSED:
        return _("o servidor recusou a conexão. O MUD pode estar desligado, ou a porta está errada.")
    if isinstance(error, asyncio.TimeoutError) or codes & _NO_ANSWER:
        return _("o servidor não respondeu. Confira a sua internet ou tente mais tarde.")
    if codes & _NO_ROUTE:
        return _("não há caminho até o servidor. Confira a sua internet.")
    return str(error)


class TelnetConnection:
    """Conexão com um MUD. Os callbacks são chamados na thread do loop asyncio."""

    PROMPT_IDLE = 0.25  # segundos sem dados até tratar texto parcial como prompt

    def __init__(
        self,
        on_line: Callable[[str], None],
        on_status: Callable[[str], None],
        encoding: str = "auto",
        on_gmcp: Callable[[str, Any], None] | None = None,
        on_prompt: Callable[[str], None] | None = None,
        on_lost: Callable[[], None] | None = None,
    ) -> None:
        self.on_line = on_line
        # Chamado só quando a conexão cai sozinha, não quando é o programa que desconecta.
        self.on_lost = on_lost
        # Prompt marcado pelo MUD com GA/EOR. Sem este callback, vai para on_line.
        self.on_prompt = on_prompt or on_line
        self.on_status = on_status
        self.on_gmcp = on_gmcp
        self.encoding = normalize_encoding(encoding)
        self.server_sounds = False  # aceitar sons do MUD; mude com set_server_sounds
        self._decoder = TextDecoder(self.encoding)
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._parser = TelnetParser(self.encoding)
        self._lines = LineBuffer()
        self._task: asyncio.Task | None = None
        self._attempt = 0  # muda a cada conectar ou desconectar, para largar tentativas antigas

    @property
    def connected(self) -> bool:
        """True se há conexão aberta."""
        return self._writer is not None and not self._writer.is_closing()

    @property
    def server_echo(self) -> bool:
        """True quando o servidor assume o eco, o que nos MUDs significa que pede a senha."""
        return self._parser.server_echo

    async def connect(self, host: str, port: int) -> bool:
        """Conecta. Devolve False se falhou ou se a tentativa foi cancelada no meio."""
        self._attempt += 1
        attempt = self._attempt
        self.on_status(_("Conectando a {host} porta {port}...").format(host=host, port=port))
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port), timeout=15
            )
        except (OSError, asyncio.TimeoutError) as e:
            if attempt == self._attempt:
                self.on_status(_("Falha ao conectar: {error}").format(error=connect_problem(e)))
            return False
        if attempt != self._attempt:  # o usuário desconectou ou pediu outra conexão enquanto isso
            writer.close()
            return False
        await self._stop_reading()  # uma conexão anterior ainda aberta não continua lendo
        self._reader, self._writer = reader, writer
        self._parser = TelnetParser(self.encoding, self.server_sounds)
        self._lines = LineBuffer()
        self._decoder = TextDecoder(self.encoding)
        self.on_status(_("Conectado a {host}.").format(host=host))
        self._task = asyncio.create_task(self._read_loop())
        return True

    async def _read_loop(self) -> None:
        assert self._reader is not None
        reader, writer = self._reader, self._writer  # a conexão desta leitura (pode ser trocada ao reconectar)
        dropped = True
        try:
            while True:
                try:
                    chunk = await asyncio.wait_for(reader.read(8192), self.PROMPT_IDLE)
                except asyncio.TimeoutError:
                    self._emit_partial()
                    continue
                if not chunk:
                    break
                agreed = self._parser.charset
                data, replies = self._parser.feed(chunk)
                if replies and self._writer:
                    self._writer.write(replies)
                if self._parser.charset != agreed:
                    self._use_charset(self._parser.charset)
                # Corta os dados em cada GA/EOR: o texto antes da marca é o prompt.
                start = 0
                for offset in self._parser.mark_offsets:
                    self._feed_text(data[start:offset])
                    self._emit_partial(prompt=True)
                    start = offset
                self._feed_text(data[start:])
                while self._parser.gmcp:
                    package, payload = self._parser.gmcp.pop(0)
                    if self.on_gmcp:
                        self.on_gmcp(package, payload)
        except OSError:
            pass
        except asyncio.CancelledError:
            dropped = False
        finally:
            self._emit_partial()
            if writer is not None:
                writer.close()
            if self._writer is writer:
                self._writer = None
            self.on_status(_("Desconectado."))
            if dropped and self.on_lost:
                self.on_lost()

    def set_server_sounds(self, on: bool) -> None:
        """Liga ou desliga os sons do MUD, avisando o servidor se a conexão estiver aberta."""
        if on == self.server_sounds:
            return
        self.server_sounds = self._parser.server_sounds = on
        if not self.connected:
            return
        assert self._writer is not None
        if self._parser.gmcp_enabled:
            self._writer.write(gmcp_message("Core.Supports.Add" if on else "Core.Supports.Remove", [MEDIA_SUPPORT]))
        if self._parser.msp_offered:
            self._writer.write(bytes([IAC, DO if on else DONT, OPT_MSP]))

    def set_encoding(self, encoding: str) -> None:
        """Troca a codificação na hora, inclusive com a conexão aberta."""
        self.encoding = normalize_encoding(encoding)
        self._parser.encoding = self.encoding
        self._decoder = TextDecoder(self.encoding)
        if self.encoding == "auto" and self._parser.charset:
            self._decoder.lock(self._parser.charset)

    def _use_charset(self, encoding: str | None) -> None:
        if encoding is None:
            return
        self._decoder.lock(encoding)
        label = {"utf-8": "UTF-8", "latin-1": "ISO-8859-1", "cp1252": "Windows-1252"}.get(encoding, encoding)
        self.on_status(_("Codificação combinada com o servidor: {label}.").format(label=label))

    def _feed_text(self, data: bytes) -> None:
        if not data:
            return
        text = self._decoder.decode(data)
        for line in self._lines.feed(text):
            self.on_line(line)

    def _emit_partial(self, prompt: bool = False) -> None:
        line = self._lines.flush()
        if line is not None:
            (self.on_prompt if prompt else self.on_line)(line)

    def send(self, text: str) -> None:
        """Envia uma linha ao MUD. Só pode ser chamado na thread da rede."""
        if not self.connected:
            self.on_status(_("Não conectado."))
            return
        assert self._writer is not None
        data = self._decoder.encode(text)
        self._writer.write(escape_iac(data) + b"\r\n")

    def send_gmcp(self, package: str, data: Any = None) -> None:
        """Envia uma mensagem GMCP, se o servidor aceitou GMCP. Só na thread da rede."""
        if self.connected and self._parser.gmcp_enabled:
            assert self._writer is not None
            self._writer.write(gmcp_message(package, data))

    def _close_writer(self) -> None:
        if self._writer is not None:
            self._writer.close()
            self._writer = None

    async def disconnect(self) -> None:
        """Fecha a conexão a pedido do programa; cancela uma conexão em andamento e não chama on_lost."""
        self._attempt += 1
        await self._stop_reading()

    async def _stop_reading(self) -> None:
        """Para a leitura e fecha a conexão atual, sem avisar queda."""
        task, self._task = self._task, None
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self._close_writer()
