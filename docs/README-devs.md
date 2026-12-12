# MUD4all: para desenvolvedores

**Português** · [English](README-devs-en.md) · [Español](README-devs-es.md)

Detalhes internos do projeto. Para instalar e jogar, veja o [README.md](../README.md).
A [documentação do código](https://victorabda.github.io/mud4all/) é gerada das docstrings.

MUD4all é escrito do zero em Python (3.8 ou mais novo) com wxPython. É inspirado nos recursos do VipMud,
mas não usa nem copia código dele.

## Sumário

- [Instalar pelo código-fonte](#instalar-pelo-código-fonte)
- [Rodando pelo código](#rodando-pelo-código)
- [Recursos técnicos](#recursos-técnicos)
- [Preparando seu servidor de MUD para o MUD4all](#preparando-seu-servidor-de-mud-para-o-mud4all)
- [Modo terminal](#modo-terminal)
- [Estrutura](#estrutura)
- [Arquivos de dados](#arquivos-de-dados)
- [Traduções](#traduções)
- [Instaladores](#instaladores)
- [Roteiro](#roteiro)
- [Como contribuir](#como-contribuir)

## Instalar pelo código-fonte

Para macOS, Linux, ou para quem prefere rodar o código no Windows. Não precisa compilar nada: você instala o
Python, baixa o programa e roda alguns comandos. Precisa de internet durante a instalação. Digite um comando
por vez, aperte Enter e espere ele terminar.

### Windows pelo código-fonte

Recomendado: Windows 10 ou 11.

**1. Instale o Python e o Git.** Abra o menu Iniciar, digite `PowerShell`, aperte Enter e rode:

```powershell
winget install Python.Python.3.13
```

```powershell
winget install Git.Git
```

Se o `winget` não existir no seu computador, baixe os instaladores em
[python.org](https://www.python.org/downloads/windows/) (marque "Add python.exe to PATH") e em
[git-scm.com](https://git-scm.com/downloads/win).

**2. Feche o PowerShell e abra de novo**, para ele encontrar os programas instalados.

**3. Baixe o MUD4all e instale:**

```powershell
git clone https://github.com/victorabda/mud4all.git
```

```powershell
cd mud4all
```

```powershell
py -3.13 -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -e .
```

**4. Abra o programa:**

```powershell
.venv\Scripts\python -m mud4all
```

Nas próximas vezes, abra o PowerShell e rode:

```powershell
cd mud4all
```

```powershell
.venv\Scripts\python -m mud4all
```

Sobre os leitores de tela:

- NVDA, JAWS e as vozes SAPI 5 funcionam direto. Para o NVDA, o accessible_output3 já traz a biblioteca
  de controle.
- O Narrador não tem integração: ele lê os menus e campos, e o texto do MUD sai pela voz SAPI 5.
- Dolphin (SuperNova) e System Access só funcionam com o Python de 32 bits.
- Em computadores com processador ARM, use o Python x64: não há biblioteca do NVDA para ARM.

### Windows 7

Funciona em caráter experimental, sem garantia: ainda não foi testado, e nem o Windows 7 nem o Python 3.8
recebem mais correções de segurança. No Windows 8.1, use um Python até o 3.12.

1. Instale a atualização KB2533623 do Windows.
2. Instale o [Python 3.8.10](https://www.python.org/downloads/release/python-3810/), marcando
   "Add Python 3.8 to PATH". O `winget` não existe no Windows 7.
3. [Baixe o código em ZIP](#sem-o-git) e extraia.
4. Abra o Prompt de Comando, entre na pasta extraída com `cd` e siga os passos 3 e 4 do [Windows pelo código-fonte](#windows-pelo-código-fonte),
   a partir da criação do `.venv`, usando `py -3.8` no lugar de `py -3.13`. Antes de instalar, atualize o
   `pip` com `.venv\Scripts\python -m pip install --upgrade pip`. Ele escolhe sozinho o wxPython 4.2.2.

Quem usa o NVDA precisa de uma versão anterior à 2024.1.

### macOS

**1. Instale o Python.** Baixe o instalador do Python 3.13 em
[python.org](https://www.python.org/downloads/macos/), abra o arquivo e siga os passos.

**2. Instale o Git.** Abra o Terminal (Cmd+Espaço, digite `Terminal` e aperte Enter) e rode:

```bash
xcode-select --install
```

Confirme na janela que aparece. Se ele avisar que as ferramentas já estão instaladas, siga em frente.

**3. Baixe o MUD4all e instale:**

```bash
git clone https://github.com/victorabda/mud4all.git
```

```bash
cd mud4all
```

```bash
python3.13 -m venv .venv
```

```bash
.venv/bin/python -m pip install -e .
```

**4. Abra o programa:**

```bash
.venv/bin/python -m mud4all
```

Nas próximas vezes, abra o Terminal e rode:

```bash
cd mud4all
```

```bash
.venv/bin/python -m mud4all
```

Sobre a fala e o teclado:

- Para falar pelo VoiceOver, abra o Utilitário do VoiceOver, vá em Geral e marque "Permitir que o VoiceOver
  seja controlado com AppleScript". Com o VoiceOver desligado, o MUD4all usa a voz do sistema.
- Para usar os diálogos só pelo teclado, sem VoiceOver, ligue "Navegação pelo teclado" em Ajustes do
  Sistema > Teclado.

### Linux

A fala usa o speech-dispatcher, o mesmo do Orca. O módulo dele (`speechd`) e o wxPython vêm dos pacotes
do sistema, então o `.venv` precisa ser criado com `--system-site-packages`; sem isso, o programa abre sem fala.

**1. Instale os pacotes do sistema**, conforme a sua distribuição.

Debian 12 ou mais novo, Ubuntu 24.04 ou mais novo:

```bash
sudo apt install git speech-dispatcher python3-speechd python3-wxgtk4.0 python3-venv
```

Fedora:

```bash
sudo dnf install git speech-dispatcher python3-speechd python3-wxpython4
```

Arch:

```bash
sudo pacman -S git speech-dispatcher python-wxpython
```

Em versões mais antigas (como o Ubuntu 22.04), o wxPython do sistema é velho demais. Instale um pacote pronto de
[extras.wxpython.org](https://extras.wxpython.org/wxPython4/extras/linux/) depois de criar o `.venv`; sem ele, o
`pip` tenta compilar o wxPython, o que demora muito.

**2. Baixe o MUD4all e instale:**

```bash
git clone https://github.com/victorabda/mud4all.git
```

```bash
cd mud4all
```

```bash
python3 -m venv --system-site-packages .venv
```

```bash
.venv/bin/python -m pip install -e .
```

**3. Abra o programa:**

```bash
.venv/bin/python -m mud4all
```

Nas próximas vezes, basta entrar na pasta com `cd mud4all` e repetir esse último comando.

### Sem o Git

Na [página do projeto](https://github.com/victorabda/mud4all), abra o botão **Code** e escolha
**Download ZIP**. Extraia o arquivo, entre na pasta `mud4all-main` pelo terminal com `cd` e siga os passos do
seu sistema a partir da criação do `.venv`.

### Atualizar quem instalou pelo código

Dentro da pasta do MUD4all, baixe a versão nova:

```bash
git pull
```

Depois repita o comando que termina em `-m pip install -e .`, do seu sistema. Quem baixou o ZIP baixa de novo e
refaz a instalação na pasta nova. Seus mundos e ajustes são mantidos, porque
[ficam em outra pasta](../README.md#onde-ficam-seus-arquivos).

### Desinstalar quem instalou pelo código

Apague a pasta do MUD4all. Para apagar também mundos, senhas, ajustes e logs, apague a
[pasta dos seus arquivos](../README.md#onde-ficam-seus-arquivos).

### Se algo der errado

| O que acontece | O que fazer |
| --- | --- |
| `python`, `py` ou `git` "não é reconhecido" ou "command not found" | Feche o terminal e abra de novo. Se continuar, reinstale o programa que falta. |
| O `pip` demora muito em "Building wheel for wxPython" | Aperte Ctrl+C. No Windows e no macOS, use o Python 3.13. No Linux, instale o wxPython do passo 1 e crie o `.venv` de novo. |
| "Não foi possível abrir a janela" | O wxPython não foi instalado. Repita a instalação, ou use o [modo terminal](#modo-terminal). |
| O programa abre, mas não fala no Linux | Apague a pasta `.venv` e crie de novo com `--system-site-packages`. |
| O programa não fala pelo VoiceOver | Marque a opção do AppleScript, na seção [macOS](#macos). |

## Rodando pelo código

Siga a [instalação](#instalar-pelo-código-fonte) do seu sistema e acrescente as dependências de desenvolvimento.
No Windows, troque `.venv/bin/python` por `.venv\Scripts\python`.

```bash
.venv/bin/python -m pip install -e ".[dev]"
```

```bash
.venv/bin/python -m pytest
```

Os testes não precisam do wxPython.

Opções da linha de comando:

```bash
.venv/bin/python -m mud4all play.brmud.com.br 4000
```

```bash
.venv/bin/python -m mud4all exemplo.com 4000 --encoding iso-8859-1
```

## Recursos técnicos

- Telnet com negociação de ECHO, SGA, EOR, TTYPE/MTTS, CHARSET e GMCP.
- Codificação automática combinada com o servidor (CHARSET), ou fixa em UTF-8 ou ISO-8859-1.
- Cores ANSI (8, 16, 256 e truecolor), com contraste mínimo de 4,5:1.
- Fala por [accessible_output3](https://pypi.org/project/accessible-output3/), com três tipos de voz.
- Sons com [miniaudio](https://pypi.org/project/miniaudio/): WAV, MP3, OGG e FLAC.
- Interface só com controles nativos, para que todo leitor de tela leia menus, campos e janelas.

## Preparando seu servidor de MUD para o MUD4all

O MUD4all funciona com qualquer MUD por telnet, mas o servidor pode deixar o jogo bem melhor para quem usa
leitor de tela. Em ordem de importância:

1. [Marque o prompt](#marque-o-prompt) com EOR ou GA, para ele não ser lido a cada comando.
2. [Avise quando pedir a senha](#avise-quando-pedir-a-senha) com `WILL ECHO`.
3. [Escreva para quem ouve](#escreva-para-quem-ouve): sem desenhos de texto e sem depender de cor.
4. [Combine a codificação](#codificação), ou use UTF-8.

### Marque o prompt

Sem marca nenhuma, o MUD4all não tem como saber o que é prompt: ele lê em voz alta
`<100hp 50m 80mv>` depois de cada comando. Com a marca, o prompt aparece na tela, mas não é falado nem entra
nas últimas linhas (Alt+1 a 9). Quem quiser ouvir liga **Fala > Ler prompt**.

Use `IAC EOR` (bytes 255 239) ou `IAC GA` (255 249). Para o EOR, ofereça a opção ao conectar:

```
servidor:  IAC WILL EOR                       255 251 25
cliente:   IAC DO EOR                         255 253 25
servidor:  <100hp 50m 80mv> IAC EOR           ...texto... 255 239
```

Cuidados:

- Mande a marca **logo depois do texto do prompt, sem quebra de linha no meio**. Em `prompt\r\n IAC EOR`, o
  prompt é tratado como uma linha comum e é lido.
- Só a última linha antes da marca conta como prompt. Se o seu tem duas linhas, junte em uma.
- **Não marque perguntas que o jogador precisa ouvir**, como o pedido de nome e senha, menus, confirmações
  (`Tem certeza? (s/n)`) e `[Enter para continuar]`. Com a marca, elas ficam mudas. Termine essas perguntas com
  quebra de linha ou envie sem a marca.
- Envie cada linha inteira de uma vez. Texto sem quebra de linha parado por 0,25 segundo é mostrado como uma
  linha, e uma frase enviada aos pedaços é lida cortada.

### Avise quando pedir a senha

Envie `IAC WILL ECHO` (255 251 1) antes de pedir a senha e `IAC WONT ECHO` (255 252 1) depois de recebê-la.
Enquanto isso, o MUD4all não mostra nem guarda no histórico o que for digitado, e os triggers e as keys não
enviam nada. Por isso, não deixe o ECHO ligado durante o jogo.

### Login automático

- Termine o pedido do nome com `:`, `?`, `>` ou `]` (`Nome do personagem:`), e evite linhas com esse final na
  tela de abertura.
- Use "senha", "password" ou "contraseña" no pedido da senha, além do `WILL ECHO`.

### Reconexão

Se a conexão cai, o MUD4all reconecta sozinho. Ele só entende que o jogador quis sair quando a conexão fecha
até 15 segundos depois de ele enviar `quit`, `sair`, `salir`, `logout`, `logoff` ou `0`. Aceite pelo menos um
desses comandos para sair do seu MUD.

### Codificação

Negocie com CHARSET ([RFC 2066](https://www.rfc-editor.org/rfc/rfc2066), opção 42). O MUD4all aceita UTF-8,
ISO-8859-1 e Windows-1252, nessa ordem de preferência:

```
servidor:  IAC WILL CHARSET
cliente:   IAC DO CHARSET
servidor:  IAC SB CHARSET REQUEST ";UTF-8;ISO-8859-1" IAC SE
cliente:   IAC SB CHARSET ACCEPTED "UTF-8" IAC SE
```

Sem negociação, o MUD4all assume UTF-8. Um servidor em ISO-8859-1 que não negocia aparece com os acentos
quebrados até o jogador trocar em **Exibição > Codificação**.

### Escreva para quem ouve

O leitor de tela lê o texto do começo ao fim, símbolo por símbolo.

- Ofereça um **modo leitor de tela** no seu MUD. O MUD4all se identifica no TTYPE (veja
  [abaixo](#como-reconhecer-o-mud4all)), então você pode ligar ou sugerir o modo sozinho.
- Nesse modo, tire desenhos em ASCII, molduras e linhas de enfeite (`=-=-=-=-=`).
- Troque o mapa desenhado por texto: `Saídas: norte, leste.`
- Troque barras e colunas por frases: `Vida: 50 de 100.` no lugar de `[#####-----]`.
- Comece a linha pelo que importa, porque o jogador costuma interromper a fala no meio.
- Não use só cor para dar uma informação: as cores vêm desligadas e não são faladas.
- Um acontecimento por linha, sempre com o mesmo texto. Os triggers e as linhas silenciadas comparam a linha
  inteira.
- Não quebre as linhas em 80 colunas: o MUD4all já quebra na largura da janela, e a frase partida é pior de
  ler e de usar em triggers.
- Deixe o jogador desligar a paginação e mensagens repetitivas.

### Cores

Use as cores ANSI comuns (SGR): 8, 16, 256 cores ou truecolor. As outras sequências, como posicionar o cursor
ou limpar a tela, são descartadas, então não monte barras de status fixas com elas.

### Sons

Os sons vêm ligados nos mundos salvos (o jogador pode desmarcar **Tocar os sons enviados pelo MUD** no
cadastro do mundo; na conexão rápida eles não tocam). Há duas formas de pedir um som:

- **GMCP**, o [Client.Media](https://wiki.mudlet.org/w/Standards:MUD_Client_Media_Protocol): `Play`, `Stop`,
  `Load` e `Default`. O MUD4all só anuncia `Client.Media 1` com os sons ligados, e pode anunciar depois, com
  `Core.Supports.Add`.
- **[MSP](https://zuggsoft.com/zmud/msp.htm)** (opção 90): `!!SOUND(espada.wav V=80)` e `!!MUSIC(taverna.ogg)`.
  O comando precisa estar sozinho na linha, desde o começo. Ofereça com `IAC WILL MSP` e envie só depois de
  receber `IAC DO MSP`. Essas linhas nunca aparecem nem são faladas.

Para os sons:

- Use WAV, OGG, MP3 ou FLAC. MIDI não toca.
- Use nomes relativos, com `/` para subpastas. Nomes com `..`, `\` ou `:` são recusados.
- Informe de onde baixar (`Client.Media.Default`, `url` no `Play`, ou `U=` no MSP): o MUD4all pergunta ao
  jogador na primeira vez e baixa o que faltar, só por `http` ou `https`, até 20 MB por arquivo e 200 MB por
  mundo. O arquivo só fica se der para tocar.
- Sem endereço, distribua um pacote para o jogador copiar na pasta de sons do mundo (**Sons > Sons pedidos pelo
  MUD**).
- Volume padrão: 50 no GMCP e 100 no MSP, como nas especificações. Os sons tocam juntos (até 8 efeitos); a
  prioridade decide qual sai quando passa disso.
- Passando de 20 pedidos por segundo, o excesso é ignorado.
- Não deixe texto de jogador começar uma linha, para ninguém disparar sons nos outros com `!!SOUND`.

### Como reconhecer o MUD4all

- **TTYPE:** envie `IAC DO TTYPE` e pergunte três vezes. As respostas são o nome do cliente (abaixo), `XTERM-256COLOR` e
  `MTTS 13` (ANSI, UTF-8 e 256 cores).
  O nome do cliente diz a compilação: `MUD4ALL-WIN`, `MUD4ALL-WIN-LEGACY`, `MUD4ALL-WIN-LEGACY-32`, `MUD4ALL-MACOS`, `MUD4ALL-MACOS-INTEL`, `MUD4ALL-LINUX`, `MUD4ALL-LINUX-ARM` (só `MUD4ALL` em outros sistemas). Para reconhecer o MUD4all, compare o começo, `MUD4ALL`.
- **GMCP** (opção 201): o MUD4all envia `Core.Hello {"client": "MUD4ALL-WIN", "version": "..."}` e
  `Core.Supports.Set` com `Char`, `Char.Vitals`, `Char.Status`, `Room` e `Comm.Channel`. Hoje, fora os sons,
  esses dados são só guardados: continue mandando a informação também em texto.

### O que o MUD4all recusa

MCCP (compressão), MXP, NAWS (tamanho da janela), MSDP e qualquer opção não citada aqui. O servidor
precisa aceitar a recusa e continuar mandando texto simples, sem marcas de MXP. A conexão com TLS também
ainda não é suportada.

## Modo terminal

Para o console do Linux e acesso por SSH, sem janela e sem wxPython:

```bash
python3 -m mud4all --terminal                          # mundo padrão, ou a lista de mundos
python3 -m mud4all --terminal play.brmud.com.br 4000   # conecta direto
python3 -m mud4all --terminal --world TormentaMUD      # mundo salvo
```

No Linux sem ambiente gráfico, o modo terminal abre sozinho. Para usar só ele, não precisa instalar nada:
rode os comandos acima dentro da pasta do código.

O texto do MUD sai linha a linha, para o leitor de tela do terminal (Speakup, BRLTTY, Orca) ler. A fala do
próprio MUD4all vem desligada, para não falar duas vezes; ligue com `--speech` ou `/fala` (precisa do
speech-dispatcher e de `pip install accessible_output3`, num `.venv` criado com `--system-site-packages`).

| Comando | Em inglês | Ação |
| --- | --- | --- |
| `/mundos` | `/worlds` | Lista os mundos salvos |
| `/conectar nome` ou `/conectar endereço porta` | `/connect` | Conecta |
| `/reconectar` | `/reconnect` | Conecta de novo |
| `/desconectar` | `/disconnect` | Fecha a conexão |
| `/novo` | `/new` | Cria um mundo, perguntando um campo por vez |
| `/editar nome` | `/edit` | Edita um mundo. Enter mantém o valor, `-` apaga |
| `/excluir nome` | `/delete` | Exclui um mundo, depois de confirmar |
| `/padrao nome` | `/default` | Liga e desliga a conexão automática ao abrir |
| `/cancelar` | `/cancel` | Desiste de criar ou editar |
| `/fala` | `/speech` | Liga e desliga a fala |
| `/log` | `/log` | Liga e desliga o log do mundo |
| `/scripts` | `/scripts` | Lista os arquivos do VipMud importados e os erros |
| `/importar caminho [mundo]` | `/import` | Importa um arquivo `.set` do VipMud |
| `/variaveis` | `/variables` | Lista as variáveis dos scripts |
| `/parar` | `/stop` | Para alarmes, esperas e o envio dos scripts |
| `/ajuda` | `/help` | Mostra os comandos |
| `/sair` ou Ctrl+D | `/quit` ou `/exit` | Fecha o programa |

Os dois nomes funcionam em qualquer idioma do programa.

O que não começa com `/` vai para o MUD (`//` envia uma linha começada por `/`). O modo terminal usa os
mesmos mundos, login automático, logs, linhas silenciadas e codificação da janela. Os aliases, triggers, sons e
o separador criados na janela também funcionam. Ele não tem abas, keys nem histórico pelas setas.

## Estrutura

| Arquivo | Papel |
| --- | --- |
| `mud4all/__main__.py` | Linha de comando e escolha entre janela e terminal |
| `mud4all/terminal.py` | Modo terminal |
| `mud4all/app.py` | Janela principal: menus, abas e atalhos |
| `mud4all/session_ui.py` | Cada aba (`Session`): conexão, saída e linha de comando |
| `mud4all/worlds_ui.py` | Janelas dos mundos |
| `mud4all/speech_ui.py` | Janelas dos tipos de voz e das linhas silenciadas |
| `mud4all/dialogs_ui.py` | Preferências, busca e sons pedidos pelo MUD |
| `mud4all/about_ui.py` | Janela Sobre |
| `mud4all/session.py` | O que a janela e o terminal fazem igual: a linha recebida (triggers, linhas silenciadas, scripts do VipMud), o caminho dos comandos até o MUD e renomear um mundo |
| `mud4all/telnet.py` | Conexão asyncio, negociação telnet, CHARSET, GMCP, decodificação e linhas |
| `mud4all/netthread.py` | Loop asyncio numa thread separada da interface e `Worker`, a fila de tarefas demoradas (sons, downloads) |
| `mud4all/ansi.py` | Leitura das cores ANSI (8, 16, 256 e truecolor) |
| `mud4all/apng.py` | Quadros do logo animado do Sobre |
| `mud4all/colors.py` | Paletas e contraste por tema |
| `mud4all/speech.py` | Tipos de voz, filas e regras de interrupção |
| `mud4all/voices.py` | Lista de vozes, velocidade e adaptadores por motor de fala |
| `mud4all/patterns.py` | Curingas do VipMud |
| `mud4all/scripts.py` | Separador, aliases, triggers e keys |
| `mud4all/scripts_ui.py` | Janelas dos scripts |
| `mud4all/walk.py` | Speedwalk: gravar, andar, voltar, escrita curta e `paths.json` |
| `mud4all/completion.py` | Completar palavras e `words.json` |
| `mud4all/tools_ui.py` | Janelas dos caminhos e das palavras guardadas |
| `mud4all/vip/` | Linguagem do VipMud, sem wx: `parser`, `text`, `expr`, `functions`, `variables`, `interpreter`, `commands`, `keys`, `report`, `files`, `library`, `manager`, `pacing` e `bridge` |
| `mud4all/vip_ui.py` | A ponte de cada aba com o interpretador e as janelas de importar, arquivos e variáveis |
| `mud4all/sound.py` | Motor de som: efeitos, música lida aos poucos, volumes e donos (abas) |
| `mud4all/server_sounds.py` | Sons pedidos pelo MUD (GMCP Client.Media e MSP) e nomes seguros |
| `mud4all/downloads.py` | Baixa os sons que faltam, com limites |
| `mud4all/packs.py` | Exportar e importar pacotes de scripts e sons |
| `mud4all/wxutil.py` | Ajudantes das janelas (nomes e instruções para o leitor de tela, `field_name`) |
| `mud4all/fonts.py` | Lista de fontes monoespaçadas |
| `mud4all/worlds.py` | Mundos salvos e login automático |
| `mud4all/reconnect.py` | Quando reconectar depois de uma queda |
| `mud4all/updates.py` | Aviso de versão nova (última Release no GitHub) |
| `mud4all/help/` | Texto da ajuda: um arquivo por idioma (`pt.py`, `es.py`, `en.py`) |
| `mud4all/help_ui.py` | Janela da ajuda, com busca |
| `mud4all/config.py` | Configuração em JSON; `read_json` e `write_json`, usados por todos os arquivos de dados |
| `mud4all/logs.py` | Logs por mundo, rodízio e limpeza |
| `mud4all/i18n.py` | Traduções (o texto original é em português) |
| `mud4all/assets/` | Ícone em PNG, ICO e ICNS; logo da BrMUD Engine (fundo claro e escuro) |

## Arquivos de dados

Ficam na [pasta do usuário](../README.md#onde-ficam-seus-arquivos) (no Linux, `$XDG_CONFIG_HOME/mud4all/` se a
variável estiver definida).

- `config.json`: idioma, tema, cores, fonte, tamanho do texto, codificação, fala padrão e linhas silenciadas.
- `worlds.json`: mundos salvos, mundo padrão, a fala de cada mundo, se ele grava log, se toca os sons do MUD e
  se baixa os que faltam.
- `scripts.json`: aliases, triggers e keys.
- `paths.json`: caminhos gravados (speedwalk), por mundo.
- `words.json`: palavras guardadas para completar, por mundo.
- `vipmud/`: cópias dos arquivos `.set` importados (`_todos/` e uma pasta por mundo), `vipmud.json` (ligado,
  mundo, `#exec` permitido) e `arquivos/<mundo>/`, a única pasta onde `#file` e `#write` mexem.
- `variables.json`: variáveis dos scripts, as de todos os mundos e as de cada mundo, com valor e padrão.
- `sounds/`: os sons escolhidos nos triggers; `sounds/<mundo>/`, os sons pedidos pelo MUD.
- `logs/`: os logs, uma pasta por mundo.

Apagar a pasta volta tudo ao padrão. Se um desses arquivos estiver com defeito, o MUD4all avisa ao abrir e
guarda uma cópia dele na mesma pasta, com o final `.corrompido`.

## Traduções

Todo texto da interface passa por `_()` e é escrito em português. As traduções ficam nos dicionários
`ES` e `EN` de `mud4all/i18n.py`. O teste `tests/test_i18n.py` falha se algum texto ficar sem tradução,
então adicione a tradução junto com o texto novo.

## Instaladores

O fluxo [installers.yml](../.github/workflows/installers.yml) gera todos no GitHub. Rode em
**Actions > Instaladores > Run workflow** e baixe o resultado na página da execução, que mostra o nome, o tamanho
e o SHA256 de cada um. Ao enviar uma tag como `v0.2.0`, ele também cria um rascunho em Releases com todos.

| Para | Arquivo | Como é feito | Estado |
| --- | --- | --- | --- |
| Windows 10 e 11 | `MUD4all-<versão>-Win.exe` | PyInstaller 6 e Inno Setup, Python 3.13 | Testado |
| Windows 7 e 8 | `...-Win-Legacy.exe` | PyInstaller 5, Python 3.8 | Experimental |
| Windows 32 bits | `...-Win-Legacy-32.exe` | PyInstaller 5, Python 3.8 de 32 bits | Experimental |
| macOS Apple Silicon | `MUD4all-<versão>-macOS.dmg` | PyInstaller 6, assinatura local | Testado |
| macOS Intel | `MUD4all-<versão>-macOS-Intel.dmg` | PyInstaller 6, assinatura local | Experimental |
| Debian 12, Ubuntu 24.04+ | `MUD4all-<versão>-Linux.deb` e `...-Linux-ARM.deb` | Código mais as bibliotecas que a distribuição não tem | Testado |
| Fedora | `MUD4all-<versão>-Linux.rpm`, `...-Linux-ARM.rpm` | Código mais as bibliotecas que a distribuição não tem | Experimental |
| Linux (x86_64) | `MUD4all-<versão>-Linux.AppImage` | PyInstaller num Ubuntu 20.04 | Experimental |
| Arch (AUR) | `PKGBUILD` | `packaging/build_aur.py` | Experimental |

**Fedora, AppImage e AUR** (experimentais): o `.rpm` é gerado num Fedora e o AppImage num Ubuntu 20.04, a base
mais antiga com wxPython 4.2 pronto:

```bash
python3 packaging/build_rpm.py
```

```bash
docker run --rm --platform linux/amd64 -v "$PWD":/src -w /src ubuntu:20.04 sh packaging/appimage.sh
```

Para o AUR, depois de a tag estar no GitHub, rode `python3 packaging/build_aur.py` (ou baixe o artefato
`aur-pkgbuild` do workflow, que já traz o `.SRCINFO`) e envie o `PKGBUILD` e o `.SRCINFO` ao repositório
`ssh://aur@aur.archlinux.org/mud4all.git`. É preciso ter conta no AUR com a sua chave SSH.

`python3 packaging/check_linux.py mud4all` confere um pacote instalado: a janela abre e o speech-dispatcher
recebe o texto do MUD. Não substitui o teste com o Orca.

Se um experimental falhar, os outros são publicados do mesmo jeito. Cada um precisa ser gerado no próprio sistema,
na pasta do projeto, com ele já [instalado](#instalar-pelo-código-fonte).

**Windows** (precisa do Inno Setup):

```powershell
winget install JRSoftware.InnoSetup
```

```powershell
.venv\Scripts\python -m pip install -e ".[build]"
```

```powershell
.venv\Scripts\python packaging\build_windows.py
```

Para o Windows 7 e 8, use um `.venv` com Python 3.8 e acrescente `--legacy`; com o Python 3.8 de 32 bits, sai o de
32 bits. O instalador não é assinado, então o SmartScreen avisa: **Mais informações > Executar assim mesmo**. O
modo terminal não funciona no programa empacotado do Windows.

**macOS:**

```bash
.venv/bin/python -m pip install -e ".[build]"
```

```bash
.venv/bin/python packaging/build_macos.py
```

O app recebe só uma assinatura local. Sem a conta de desenvolvedor da Apple (assinatura e notarização), o macOS
bloqueia na primeira abertura. O script gera para o processador do Mac em que roda.

**Linux** (precisa do `dpkg-deb` e de internet):

```bash
python3 packaging/build_deb.py
```

O pacote instala em `/usr/lib/mud4all`. Python, wxPython e speech-dispatcher vêm da distribuição, como
dependências do pacote; o `accessible_output3` e o `miniaudio` vão dentro dele.

Antes de publicar, instale e confira:

- a fala com o leitor de tela aberto (NVDA, VoiceOver ou Orca) e fechado (voz do sistema);
- o som de um trigger;
- o idioma, o ícone e o logo na janela Sobre;
- instalar por cima da versão anterior e desinstalar.

## Roteiro

- [x] Conexão telnet, GMCP, CHARSET, ANSI e 256 cores
- [x] Fala completa: tipos de voz, interrupção, linhas silenciadas e fala por mundo
- [x] Mundos salvos, login automático, abas e três idiomas
- [x] Separador de comandos, aliases, triggers, keys e sons
- [x] Linguagem de script compatível com os arquivos `.set` do VipMud
- [x] Sons por MSP e GMCP, música, repetição, pacotes e download
- [x] Logs por mundo, com rodízio
- [x] Speedwalk e completar palavras
- [x] Instalador para Windows 10 e 11 e para macOS com Apple Silicon
- [x] Instalador para Linux (.deb)
- [x] Instaladores experimentais para Windows 7, 8 e 32 bits e macOS com Intel
- [ ] Testar os experimentais em máquinas de verdade

## Como contribuir

Para enviar código, rode os testes antes do pull request, mantenha a interface só com controles nativos e
traduza os textos novos.
