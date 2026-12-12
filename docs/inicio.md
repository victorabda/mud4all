## Um cliente de MUD feito para leitores de tela

MUD4all roda no Windows, macOS e Linux, em português, espanhol e inglês. Ele fala o texto do jogo pelo
NVDA, JAWS, VoiceOver, Orca ou pela voz do sistema, usa só controles nativos e carrega os scripts `.set`
do VipMud. É escrito em Python (3.8 ou mais novo) com wxPython.

Esta é a documentação do código, para quem quer entender ou contribuir.

- [MUD4all no GitHub](https://github.com/victorabda/mud4all): o código, os problemas relatados e as versões.
- [README](https://github.com/victorabda/mud4all/blob/main/README.md): como instalar e jogar.
- [README para desenvolvedores](https://github.com/victorabda/mud4all/blob/main/docs/README-devs.md): detalhes internos e como contribuir.

## Por onde começar

| Quero entender... | Comece por |
| --- | --- |
| O caminho de uma linha recebida até a tela e a fala | `mud4all.session` |
| A conexão com o MUD | `mud4all.telnet` |
| A fala | `mud4all.speech` |
| Aliases, triggers e keys | `mud4all.scripts` |
| Os scripts do VipMud | `mud4all.vip.interpreter` |
| A janela principal | `mud4all.app` |

## Como uma linha chega ao jogador

1. `mud4all.telnet` recebe os dados numa thread separada, trata os comandos telnet e monta as linhas.
2. A aba (`mud4all.session_ui` na janela, `mud4all.terminal` no terminal) recebe cada linha e lê as cores com `mud4all.ansi`.
3. `mud4all.session` roda os triggers e aplica as linhas silenciadas.
4. A linha aparece na saída, vai para o log (`mud4all.logs`) e é falada (`mud4all.speech`).

Na volta, o que o jogador digita passa por `mud4all.session.CommandRunner`, que resolve aliases, caminhos e
scripts antes de enviar.

## Módulos por assunto

**Rede**

- `mud4all.telnet`: conexão, negociação telnet, codificação e GMCP.
- `mud4all.netthread`: as threads de trabalho.
- `mud4all.reconnect`: quando reconectar depois de uma queda.

**Fala**

- `mud4all.speech`: tipos de voz, filas e interrupções.
- `mud4all.voices`: vozes e velocidade de cada sistema.
- `mud4all.review`: releitura das últimas linhas.

**Automação**

- `mud4all.scripts`: separador de comandos, aliases, triggers e keys.
- `mud4all.build`: qual compilação está rodando (nome enviado ao MUD e nome dos instaladores).
- `mud4all.walk`: caminhos gravados (speedwalk).
- `mud4all.completion`: completar palavras.
- `mud4all.patterns`: os curingas usados nos padrões.
- `mud4all.vip`: a linguagem de script do VipMud.

**Sons**

- `mud4all.sound`: efeitos e música.
- `mud4all.server_sounds`: sons pedidos pelo MUD.
- `mud4all.downloads`: baixa os sons que faltam.
- `mud4all.packs`: pacotes de scripts e sons.

**Dados do jogador**

- `mud4all.config`: preferências.
- `mud4all.worlds`: mundos salvos e login automático.
- `mud4all.logs`: logs das sessões.

**Interface**

- `mud4all.app` e `mud4all.session_ui`: janela principal e abas.
- `mud4all.terminal`: modo sem janela.
- Os módulos terminados em `_ui` são as janelas de cada recurso.

## Rodando pelo código

```bash
python -m pip install -e ".[dev]"
```

```bash
python -m mud4all
```

```bash
python -m pytest
```

## Contribuindo

- Use só controles nativos do wx, porque o leitor de tela não lê componentes desenhados à mão.
- Todo texto da interface passa por `_()`, com tradução para espanhol e inglês.
- Todo arquivo, classe e função pública precisa de docstring.
- Rode os testes antes de abrir um pull request.

O código está no [GitHub](https://github.com/victorabda/mud4all), sob a licença GPLv3 ou posterior. Um projeto BrMUD Engine.
