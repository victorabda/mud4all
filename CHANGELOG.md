# Changelog

Mudanças do MUD4all, versão por versão.

## 0.2.0 (12/12/2026)

Foco no Linux, na fala e na identificação de cada versão.

### Fala

- **Fala > Parar de falar agora** (Cmd/Ctrl+Shift+P), o primeiro item do menu, cala a voz e esvazia a fila.
- Ao trocar o motor de fala, o motor antigo para de falar na hora.
- Ao fechar o programa, a fala para na hora.
- No Linux, cada sintetizador do speech-dispatcher (eSpeak NG, RHVoice, Piper...) é um motor de fala, com as vozes dele. "Voz do sistema (speech-dispatcher)" saiu da lista: é o que o Automático já usa.
- No Linux, a fala volta sozinha quando o speech-dispatcher é reiniciado (como o Pied faz ao trocar de voz), sem precisar fechar o programa.
- No Linux, fechar o programa não mostra mais mensagens de erro no terminal.
- Se o motor não tem voz em português, a primeira em inglês (ou espanhol) aparece marcada no menu Voz.

### Conexão

- **Conexão > Salvar mundo**, para uma conexão rápida: abre o formulário preenchido para conferir e salvar.
- A reconexão automática tenta em 10, 30 e 60 segundos; depois disso, para.
- O nome enviado ao MUD diz o sistema e o processador (`MUD4ALL-WIN`, `MUD4ALL-MACOS-INTEL`, `MUD4ALL-LINUX-ARM` etc.). Quem tem scripts no servidor que comparam o nome exato `MUD4ALL` precisa comparar só o começo.

### Exibição e modo terminal

- No Linux, a fonte padrão é a Monospace, e as fontes Noto Color Emoji e Noto Sans SignWriting saíram da lista.
- Trocar a fonte não tira mais as cores do texto que já estava na janela.
- O **Sobre** mostra a versão e para qual sistema ela foi feita.
- No modo terminal, a lista de comandos aparece ao abrir e está alinhada. A ajuda de `mud4all --help` ficou mais completa.

### Instalação

- O instalador para Debian e Ubuntu (`.deb`) deixou de ser experimental, ganhou a versão para ARM e traz descrição, licença e dados do desenvolvedor para as lojas de aplicativos.
- Pacote `.rpm` para Fedora (Intel/AMD e ARM) e AppImage para outras distribuições (Intel/AMD), experimentais. A receita para o AUR (Arch) também está pronta.
- Os instaladores têm nomes padronizados: `MUD4all-<versão>-<sistema>`, como `MUD4all-0.2.0-Win.exe` ou `MUD4all-0.2.0-Linux-ARM.deb`.

## 0.1.0 (11/12/2026)

Primeira versão: um cliente de MUD gratuito (licença GPLv3), feito para quem joga com leitor de tela, no
Windows, no macOS e no Linux.

### Instalação

- Instalador para Windows 10 e 11, em português, espanhol e inglês. Não precisa de Python nem de senha de
  administrador. Como ainda não tem assinatura digital, o Windows mostra um aviso ao abrir: **Mais informações >
  Executar assim mesmo**.
- Instalador para macOS com Apple Silicon (`.dmg`).
- Instaladores experimentais para Windows 7 e 8, Windows de 32 bits, macOS com Intel (`.dmg`) e Debian e Ubuntu
  (`.deb`).
- O desinstalador do Windows pergunta se apaga também os mundos, scripts e logs. A resposta padrão é Não.
- Em qualquer sistema, o programa também roda a partir do código-fonte.

### Conexão

- Telnet com GMCP, CHARSET, TTYPE/MTTS e detecção de prompt.
- Codificação Automática (padrão), UTF-8 ou ISO-8859-1.
- Cores ANSI (16, 256 e truecolor), desligadas por padrão.
- Mundos salvos, com login automático, comandos ao conectar e mundo padrão. O TormentaMUD já vem cadastrado.
- Conexão rápida, sem salvar o mundo.
- Reconexão automática quando a conexão cai.
- Se a conexão falha, o aviso diz o motivo em palavras: servidor que recusou, endereço não encontrado,
  sem resposta ou sem rede.
- Um mundo por aba.

### Fala

- Leitores de tela (VoiceOver, NVDA, JAWS, Orca e outros) ou voz do sistema.
- Escolha de motor, voz e velocidade; vozes em português, espanhol e inglês.
- Tipos de voz separados: texto do MUD, avisos e revisão da saída. O eco da digitação fica com o leitor de tela.
- Fala própria para cada mundo, com o motor de fala valendo para o programa todo.
- Fila de fala ajustada para o VoiceOver não cortar uma frase com a seguinte.
- Digitar não cala a voz, a não ser que se marque a opção em Tipos de voz.
- Ctrl cala na hora; Ctrl+Shift+F liga e desliga a fala do texto do MUD; ler o prompt é opcional.
- Linhas silenciadas, com curingas.
- Alt+1 a Alt+9 repetem as últimas linhas recebidas.
- Aviso numa janela quando o VoiceOver recusa a fala, explicando o que ligar.
- Um leitor de tela ligado com o programa já aberto aparece no menu Fala, sem precisar reabrir.
- O programa não fica mais mudo quando é aberto junto com o VoiceOver.

### Interface

- Português, espanhol e inglês.
- Em português e espanhol o programa se chama "MUD para todos" nas janelas e na fala, para o leitor de tela
  ler o nome direito.
- Menu Início, com Preferências e Sair, no Windows e no Linux.
- A janela Sobre é falada inteira ao abrir.
- Fonte padrão: Consolas no Windows (mais legível que a Courier New) e Andale Mono no macOS.
- Tema escuro ou claro, fonte e tamanho do texto, quebra de linhas e limpar a janela.
- Linhas em branco ignoradas (ligado por padrão, no menu Exibição), para o leitor de tela não parar nelas.
- Busca no texto da tela, sem diferenciar maiúsculas nem acentos.
- Histórico de comandos e linha de comando com várias linhas.
- Preferências, aviso de versão nova e janela Sobre.
- Ajuda dentro do programa, com lições passo a passo de aliases, triggers, keys e comandos de script, busca e
  botão Ajuda nas janelas de scripts.
- Modo terminal, para o console do Linux ou SSH.

### Logs

- Um arquivo por conexão, separado por mundo. Vem ligado e pode ser desligado em cada mundo.
- Menu Logs para abrir o log atual e as pastas.
- Limites de tamanho e de idade, com limpeza automática.
- Data e horário em cada linha (opcional). A senha do mundo não é gravada.

### Scripts

- Aliases, triggers e keys criados em janelas, para todos os mundos ou só para um.
- Triggers que enviam comandos, tocam sons, falam outro texto, calam ou escondem a linha.
- Novo trigger a partir da última linha recebida (Ctrl+T) e Ctrl+Shift+T para desligar todos.
- Separador de comandos opcional (`;;` ou `|`).
- Proteção contra triggers em ciclo e contra comandos injetados por outros jogadores.
- Exportar e importar scripts e sons em um arquivo `.zip`.

### Speedwalk e completar palavras

- Escrita curta de caminhos: `.3n2e` anda três vezes ao norte e duas ao leste; `..3n2e` faz a volta.
- Gravação de caminhos (Scripts > Caminhos): `.nome` vai e `..nome` volta, com remoção de idas e voltas
  inúteis, parar, pausar e janela para editar. Cada mundo tem os seus.
- Caminhada segura, que só dá o próximo passo quando um script manda `#ok`.
- Ctrl+Espaço (Option+Espaço no Mac) completa a palavra com o que apareceu no jogo, e Ctrl+Shift+Espaço guarda
  palavras e frases.
- `#record`, `#endrecord`, `#erase`, `#stop`, `#pause`, `#unpause`, `#tab`, `#untab` e `#config SlowWalk` dos
  arquivos do VipMud passam a funcionar.

### Scripts do VipMud

- Importação dos arquivos `.set` sem alteração, com relatório do que funciona e do que foi ignorado.
- Quase todos os comandos e funções do manual, incluindo variáveis, alarmes, `#say` e `#play`.
- Janelas para ligar, desligar e recarregar arquivos e para ver as variáveis.
- `#exec` vindo do jogo bloqueado até o jogador permitir; no máximo 20 comandos por segundo.
- Parar scripts (Ctrl+Shift+X) interrompe alarmes, esperas e o envio.

### Sons

- WAV, MP3, OGG e FLAC, com efeitos, música de fundo e repetição.
- Menu Sons, com volumes separados para efeitos e música, silenciar, parar a música ou todos os sons e a
  opção de tocar os sons das abas em segundo plano.
- Sons enviados pelo MUD por GMCP (`Client.Media`) e MSP, ligados por padrão em cada mundo salvo.
- Download dos sons que faltam, com confirmação antes.
- Janela com os sons que o MUD pediu, mostrando quais faltam.

### Acessibilidade

- Tudo pode ser feito pelo teclado, só com controles nativos do sistema.
- Verificação pelos critérios da WCAG 2.2 AA: nomes dos campos para o leitor de tela, foco visível, contraste.
- Texto ampliável até 200% e atalhos Alt sem repetição nas janelas conferidas.
- Janelas mais novas conferidas com o VoiceOver ligado.

### Ainda não tem ou não foi testado

- Speedwalk e completar palavras.
- Os instaladores experimentais ainda não foram testados em máquinas de verdade.
- O Windows 7 é experimental e não foi testado.
- O Linux foi testado só em contêiner, sem ouvir o Orca.
