<p align="center"><img src="media/social-preview.png" alt="MUD4all, cliente MUD. Acessível com leitor de tela. Windows, macOS e Linux." width="720"></p>

# MUD4all

**Português** · [English](docs/README-en.md) · [Español](docs/README-es.md)

**Cliente de MUD gratuito, feito para quem joga com leitor de tela.**
Roda no Windows, no macOS e no Linux, em Português, Español e English, e dá para usar tudo pelo teclado.

## Baixar a versão 0.2.0

| Seu sistema | Instalador |
| --- | --- |
| Windows 10 e 11 (64 bits) | [Baixar para Windows 10 e 11](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win.exe) |
| Windows 7 e 8 (64 bits) | [Baixar para Windows 7 e 8](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win-Legacy.exe) (experimental) |
| Windows de 32 bits | [Baixar para Windows 32 bits](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win-Legacy-32.exe) (experimental) |
| macOS com Apple Silicon (M1 ou mais novo) | [Baixar para macOS Apple Silicon](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-macOS.dmg) |
| macOS com processador Intel | [Baixar para macOS Intel](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-macOS-Intel.dmg) (experimental) |
| Debian e Ubuntu | [Baixar para Linux (.deb)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.deb) |
| Debian e Ubuntu em ARM | [Baixar para Linux ARM (.deb)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux-ARM.deb) |
| Fedora | [Baixar para Fedora (.rpm)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.rpm) (experimental) |
| Fedora em ARM | [Baixar para Fedora ARM (.rpm)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux-ARM.rpm) (experimental) |
| Outras distribuições | [Baixar para Linux (AppImage)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.AppImage) (experimental) |

Os marcados como experimentais foram pouco testados. Veja [como instalar](#instalação) ou
[todas as versões](https://github.com/victorabda/mud4all/releases).

> Criação e desenvolvimento: Victor Augusto Borges Dias de Almeida · Um projeto BrMUD Engine

## Sumário

- [O que ele faz](#o-que-ele-faz)
- [TormentaMUD](#tormentamud)
- [Instalação](#instalação)
- [Primeiros passos](#primeiros-passos)
- [Usando o MUD4all](#usando-o-mud4all)
- [Atalhos de teclado](#atalhos-de-teclado)
- [Modo terminal](#modo-terminal)
- [Onde ficam seus arquivos](#onde-ficam-seus-arquivos)
- [Teste e conte o que achou](#teste-e-conte-o-que-achou)
- [Para desenvolvedores](#para-desenvolvedores)
- [Licença](#licença)

## O que ele faz

- **Fala o jogo** pelo seu leitor de tela (VoiceOver, NVDA, JAWS ou Orca) ou pela voz do sistema, com a voz e
  a velocidade que você escolher, até uma diferente para cada MUD.
- **Salva seus mundos** e entra sozinho com o seu personagem. Cada mundo abre numa aba.
- **Aliases, triggers, keys e sons** criados em janelas, sem precisar programar.
- **Anda vários passos de uma vez** (speedwalk): `.3n2e`, ou um caminho gravado, com ida e volta.
- **Completa as palavras** que você começou a digitar, com os nomes que apareceram no jogo.
- **Reconecta sozinho** quando a conexão cai.
- **Tem ajuda no próprio programa**, no menu Ajuda, e avisa quando sai uma versão nova.
- **Grava logs** de tudo o que aconteceu no jogo, em arquivos de texto fáceis de abrir.
- **Se ajusta à sua visão:** tema claro ou escuro, cores do MUD, fonte e tamanho do texto.

## TormentaMUD

O [TormentaMUD](https://tormentamud.com.br/) é um mundo online jogado por texto, em português, no cenário de
Tormenta RPG: você explora Arton, luta, cumpre aventuras e joga junto com outras pessoas. É um projeto da BrMUD
Engine, e já vem cadastrado no MUD4all.

- **16 raças e 15 classes** para criar o seu personagem.
- **200 níveis** e renascimento (remort), com bônus permanentes.
- **29 reinos e territórios** para explorar, com centenas de áreas.
- **Habilidades e magias**, com nove escolas de magia.
- **Para jogar em grupo:** grupos, clãs com guerra entre eles, arena e canais de conversa.
- **Mundo persistente:** lojas, banco, leilões, casas, montarias, mascotes e clima.

Conheça o jogo em **[tormentamud.com.br](https://tormentamud.com.br/)**. Para jogar, escolha TormentaMUD na lista
de mundos do MUD4all, ou conecte em `play.brmud.com.br`, porta `4000`.

## Instalação

Baixe o **instalador** do seu sistema.

| Seu sistema | Instalador |
| --- | --- |
| Windows 10 ou 11 (64 bits) | [Windows](#windows-com-o-instalador) (recomendado) |
| Windows 7 ou 8, ou Windows de 32 bits | [Windows antigo](#windows-7-8-e-32-bits-com-o-instalador) (experimental) |
| macOS com Apple Silicon (M1 ou mais novo) | [macOS](#macos-com-o-instalador) |
| macOS com processador Intel | [macOS](#macos-com-o-instalador) (experimental) |
| Debian 12, Ubuntu 24.04 ou mais novos | [Pacote deb](#linux-com-o-pacote-deb) |
| Fedora | [Pacote rpm](#linux-com-o-pacote-rpm-fedora) (experimental) |
| Outras distribuições de Linux | [AppImage](#linux-com-o-appimage) (experimental) |

"Experimental" quer dizer que o instalador é novo e foi pouco testado. Se algo falhar,
[conte o que aconteceu](https://github.com/victorabda/mud4all/issues).

Em outras distribuições Linux, ou para rodar o código, veja como
[instalar pelo código-fonte](docs/README-devs.md#instalar-pelo-código-fonte).

### Windows com o instalador

Para Windows 10 ou 11 de 64 bits.

1. Abra a [página da versão mais recente](https://github.com/victorabda/mud4all/releases/latest) e, em
   **Assets**, baixe o arquivo terminado em `-Win.exe`, como `MUD4all-0.2.0-Win.exe`.
2. Abra o arquivo baixado.
3. Se o Windows mostrar "O Windows protegeu o computador", escolha **Mais informações** e depois
   **Executar assim mesmo**. O aviso aparece porque o instalador ainda não tem assinatura digital. Baixe o
   MUD4all somente da página acima.
4. Escolha o idioma, aceite a licença e siga até o fim. Dá para criar um atalho na área de trabalho.

Não precisa de senha de administrador. Depois, abra o MUD4all pelo menu Iniciar.

NVDA, JAWS e as vozes SAPI 5 funcionam direto. O Narrador não tem integração: ele lê os menus e campos, e o
texto do MUD sai pela voz SAPI 5.

**Atualizar:** baixe o instalador da versão nova e rode por cima. Seus mundos e ajustes são mantidos. O
programa avisa quando sai uma versão nova.

**Desinstalar:** em **Configurações > Aplicativos**, escolha MUD4all e **Desinstalar**. No fim, ele pergunta se
apaga também seus mundos, senhas, scripts, sons e logs. Responda **Não** se pretende instalar de novo: eles
continuam na [pasta dos seus arquivos](#onde-ficam-seus-arquivos).

### Windows 7, 8 e 32 bits com o instalador

Experimental. Na [página da versão mais recente](https://github.com/victorabda/mud4all/releases/latest), em **Assets**, escolha:

- Windows 7 ou 8 de 64 bits: o arquivo terminado em `-Win-Legacy.exe`.
- Windows de 32 bits (7, 8 ou 10): o arquivo terminado em `-Win-Legacy-32.exe`.

Depois siga os passos do [Windows com o instalador](#windows-com-o-instalador). No Windows 7, instale antes as
atualizações KB2533623 e KB2999226. Quem usa o NVDA no Windows 7 precisa de uma versão anterior à 2024.1.

### macOS com o instalador

Há um arquivo para cada processador; o de Intel é experimental. Para saber o seu, abra o menu Apple > **Sobre Este Mac**:
se o chip for Apple (M1 ou mais novo), é Apple Silicon; se o processador for Intel, é Intel.

1. Na [página da versão mais recente](https://github.com/victorabda/mud4all/releases/latest), em **Assets**, baixe o arquivo terminado em
   `-macOS.dmg` ou `-macOS-Intel.dmg`.
2. Abra o arquivo e arraste o MUD4all para a pasta **Aplicativos**.
3. Abra o MUD4all. O macOS vai avisar que não pôde verificar o programa, porque ele não tem assinatura da Apple.
   Feche o aviso.
4. Abra **Ajustes do Sistema > Privacidade e Segurança**, desça até o aviso sobre o MUD4all e escolha
   **Abrir Mesmo Assim**. Só é preciso na primeira vez.
5. Para falar pelo VoiceOver, abra o Utilitário do VoiceOver, vá em Geral e marque "Permitir que o VoiceOver
   seja controlado com AppleScript". Se o macOS perguntar se o MUD4all pode controlar o VoiceOver, permita.

Para usar os diálogos só pelo teclado, sem VoiceOver, ligue "Navegação pelo teclado" em Ajustes do Sistema >
Teclado.

**Atualizar:** baixe o `.dmg` novo e arraste por cima. **Desinstalar:** jogue o MUD4all no Lixo.

### Linux com o pacote deb

Para Debian 12, Ubuntu 24.04 ou mais novos (e derivados), de 64 bits. Há um arquivo para cada processador: o
terminado em `-Linux.deb` é para Intel e AMD (`amd64`); o terminado em `-Linux-ARM.deb`, para ARM (`arm64`). O comando
`dpkg --print-architecture` diz qual é o seu.

1. Na [página da versão mais recente](https://github.com/victorabda/mud4all/releases/latest), em **Assets**, baixe o arquivo terminado em `.deb`.
2. No terminal, entre na pasta onde ele foi baixado e rode:

```bash
sudo apt install ./MUD4all-*.deb
```

3. Abra o MUD4all pelo menu de aplicativos, ou digite `mud4all` no terminal.

No Linux, o Orca não aparece como motor de fala: ele e o MUD4all usam o speech-dispatcher. Em
**Fala > Motor de fala**, além da voz padrão do sistema, aparece cada sintetizador instalado (eSpeak NG,
RHVoice, Piper...). Depois de instalar um sintetizador novo, saia da sessão e entre de novo.

O `apt` instala junto o que falta, inclusive a fala. **Atualizar:** instale o `.deb` novo do mesmo jeito.
**Desinstalar:**

```bash
sudo apt remove mud4all
```

### Linux com o pacote rpm (Fedora)

Experimental: a fala ainda não foi testada num Fedora de verdade. Baixe o arquivo terminado em `-Linux.rpm` (Intel e AMD) ou `-Linux-ARM.rpm` (ARM) e, na pasta dele, rode:

```bash
sudo dnf install ./MUD4all-*.rpm
```

**Atualizar:** instale o `.rpm` novo do mesmo jeito. **Desinstalar:**

```bash
sudo dnf remove mud4all
```

### Linux com o AppImage

Experimental, só para Intel e AMD. É um arquivo único que roda sem instalar, para distribuições sem pacote próprio. Ele usa o GTK 3 e o speech-dispatcher do seu sistema. Baixe o arquivo terminado em `.AppImage` e, na pasta dele, rode:

```bash
chmod +x MUD4all-*.AppImage
```

```bash
./MUD4all-*.AppImage
```

Para apagar, é só excluir o arquivo. Se ele reclamar do FUSE, rode com `--appimage-extract-and-run`.

### Se algo der errado

| O que acontece | O que fazer |
| --- | --- |
| O Windows bloqueia o instalador | Escolha **Mais informações** e depois **Executar assim mesmo**. |
| O programa não fala pelo VoiceOver | Marque a opção do AppleScript, na seção [macOS](#macos-com-o-instalador). |

## Primeiros passos

1. Abra o programa: pelo menu Iniciar, se usou o instalador, ou como mostrado na [instalação pelo código](docs/README-devs.md#instalar-pelo-código-fonte).
2. Abra **Conexão > Mundos** (Ctrl+Shift+C; no macOS, Cmd+Shift+C).
3. A lista já vem com o TormentaMUD. Escolha o mundo e aperte **Conectar**.
4. Digite os comandos na linha de baixo e aperte Enter. Use Tab para ir até o texto do jogo e voltar.
5. Para calar a fala na hora, aperte Ctrl.

## Usando o MUD4all

### Mundos

Em **Conexão > Mundos** você cria, edita, exclui e conecta mundos. Cada mundo tem nome, endereço e porta e,
se você quiser, personagem, senha, o texto que o MUD usa para pedir o nome, uma espera antes do login e
comandos para enviar depois de entrar. Com "Definir como padrão", o mundo conecta sozinho quando o programa
abre. Para uma conexão sem salvar, use **Conexão rápida** (Cmd/Ctrl+Shift+R). Se gostar do mundo, **Conexão > Salvar
mundo** abre o formulário já preenchido para você conferir e salvar.

O login automático espera o MUD pedir o nome, envia a senha quando ele pede (ou quando o servidor desliga o
eco), e manda os comandos 2 segundos depois.

> A senha fica em texto simples no arquivo `worlds.json`, que só o seu usuário pode ler.

### Reconexão automática

**Conexão > Reconectar automaticamente** vem ligado. Se a conexão cair, o MUD4all avisa e tenta de novo em 10, 30
e 60 segundos e, se nenhuma der certo, para de tentar. Com o login salvo no mundo, ele entra sozinho.

Ele não reconecta quando você escolhe **Desconectar** ou sai do jogo com `quit`, `sair`, `salir`, `logout` ou a
opção `0` do menu. **Desconectar** também cancela uma reconexão em andamento.

### Ajuda e versões novas

**Ajuda > Como usar o MUD4all** (Cmd/Ctrl+Shift+H) abre a ajuda dentro do programa: escolha o assunto com as setas
e aperte Enter para ler, ou digite uma palavra em **Buscar na ajuda**. Há lições passo a passo de aliases,
triggers, keys e comandos de script. Nas janelas de scripts, o botão **Ajuda** (ou o mesmo atalho) abre direto a
lição certa.

Ao abrir, o programa consulta o GitHub e avisa se há uma versão nova. Ele não baixa nem instala nada sozinho. Use
**Ajuda > Verificar se há versão nova** para consultar na hora, ou desmarque **Avisar sobre versão nova ao abrir**.

### Abas

Cada mundo abre na sua própria aba. Se o mundo já estiver aberto, o programa só vai para a aba dele. Só a
aba ativa fala. As outras guardam o texto e ganham um `*` no nome. Ao trocar de aba, o programa diz o
número, o nome e se o mundo está conectado.

### Fala

- **Fala > Parar de falar agora** (Cmd/Ctrl+Shift+P) cala a voz e esvazia a fila. Apertar só Ctrl também cala.
- **Fala > Fala do MUD ligada/desligada** (Numpad * ou Cmd/Ctrl+Shift+F) liga e desliga a leitura do texto
  do MUD.
- **Reler as últimas linhas:** Alt+1 (no macOS, Option+1) fala a última linha recebida, Alt+2 a penúltima, até
  Alt+9. Vale para a aba atual, mesmo com a fala do MUD desligada.
- **Motor de fala, Voz e Velocidade** ajustam a voz do texto do MUD. As vozes aparecem separadas em
  Português, Inglês e Espanhol, com até 20 vozes em cada.
- **Tipos de voz** (Cmd/Ctrl+Shift+V) configura cada tipo de voz. A revisão da saída fica com o leitor de
  tela por padrão, assim como o eco do que você digita.
- Com o **VoiceOver**, que corta uma fala quando chega outra, cada texto do MUD espera o anterior acabar, e a
  **Velocidade** diz ao MUD4all a que velocidade o VoiceOver lê: se as falas se cortarem, diminua; se demorarem a
  começar, aumente. Desligar a fala do MUD (Cmd+Shift+F ou o * do teclado numérico) cala na hora.
- Para o MUD4all falar pelo VoiceOver, marque **Utilitário VoiceOver > Geral > Permitir que o VoiceOver seja
  controlado com AppleScript**. Sem isso, o MUD4all avisa numa janela.
- **Ler prompt** decide se o prompt marcado pelo MUD é lido. Só o texto que o MUD termina com EOR ou GA conta como prompt; o resto é lido normalmente, mesmo sem quebra de linha.
- **Linhas silenciadas** recebe padrões como `* acena para você.`, com a ação "Não falar" ou "Não falar nem
  mostrar". Curingas: `*` qualquer texto, `?` um caractere, `#` um dígito, `%` uma letra, `[abc]` e `[!abc]`.
- O **motor de fala** vale para o programa todo. Se o leitor escolhido não estiver aberto, o MUD4all usa o
  automático até ele voltar.
- As outras mudanças (voz, velocidade, modo, ler prompt) com um mundo salvo na aba ativa ficam salvas só nele. O primeiro item do menu Fala mostra
  de quem são os ajustes, e "Voltar à fala padrão neste mundo" desfaz.

### Scripts

No menu **Scripts** você cria aliases, triggers e keys. Cada um pode valer para todos os mundos ou só para o
mundo da aba, e pode ser desligado sem ser apagado. Se um do mundo e um global têm o mesmo nome, vale o do
mundo. Para criar um só de um mundo, o mundo precisa estar salvo.

Nas listas de aliases, triggers e keys dá para fazer tudo pelo teclado:

| Tecla (no macOS, Cmd no lugar de Ctrl) | Ação |
| --- | --- |
| Ctrl+N | Cria um novo |
| Enter | Edita |
| Ctrl+D | Duplica |
| Espaço | Liga ou desliga |
| Delete | Exclui, depois de confirmar |
| Esc | Fecha |

#### Separador de comandos

O que você digita chega ao MUD exatamente como foi escrito, inclusive o `;` dos aliases do próprio MUD.
Para mandar vários comandos numa linha, escolha em **Preferências** o separador `;;` ou `|`:

```
levantar;;pegar espada;;olhar
```

Com o separador ligado, comece a linha com `\` para mandá-la crua. A mesma escolha está no menu
**Scripts > Separar comandos** (Desligado, `;;` ou `|`).

#### Aliases

Um alias é um apelido para um ou vários comandos.

1. Abra **Scripts > Aliases** e escolha **Novo**.
2. Em **Quando eu digitar**, escreva o apelido, por exemplo `bb`.
3. Em **Enviar estes comandos**, escreva um por linha.
4. Salve.

`%1` é a primeira palavra digitada depois do apelido, `%2` a segunda, e `%0` é tudo.

| Alias | Comando | Você digita | O MUD recebe |
| --- | --- | --- | --- |
| `k` | `matar %1` | `k orc` | `matar orc` |
| `gr` | `contar grupo %0` | `gr vamos para o norte` | `contar grupo vamos para o norte` |

#### Triggers

Um trigger faz algo sozinho quando um texto aparece no jogo.

1. Abra **Scripts > Triggers** e escolha **Novo**.
2. Em **Quando aparecer**, escreva o texto, por exemplo `Você está com fome`.
3. Em **Comparar**, escolha **A linha contém o texto** ou **A linha inteira, com curingas**.
4. Diga o que fazer: enviar comandos, tocar um som, falar outro texto, não falar a linha ou escondê-la.
5. Salve.

Com curingas, `*` é qualquer texto, `#` um dígito e `?` um caractere. O que cada `*` pegar fica em `%1`, `%2`:
com `* chegou do norte.` e o comando `olhar %1`, a linha "Um orc chegou do norte." envia `olhar Um orc`.

**Ctrl+Shift+T** desliga e religa todos os triggers. Um trigger que fica disparando sem parar é desligado
sozinho, com aviso.

#### Sons

No trigger, use **Escolher som** e **Ouvir**, e ajuste o volume. O arquivo é copiado para a pasta do MUD4all,
então o trigger continua funcionando se o original for movido. Para variar, tenha arquivos numerados
(`espada1.wav`, `espada2.wav`) e marque **Sortear entre os arquivos numerados**.

O trigger também pode:

- **Repetir até eu parar:** o som toca sem fim, até você parar os sons ou outro trigger parar.
- **Tocar como música de fundo:** uma música por aba, com o volume da música. Pedir a mesma música de novo
  não recomeça.
- **Parar os sons que estiverem tocando:** por exemplo, quando aparecer "A luta acabou".

**Scripts > Novo trigger com a última linha** (Ctrl+T) abre um trigger com a última linha recebida já
escrita: é só escolher o som e salvar.

No menu **Sons**:

| Item | Atalho |
| --- | --- |
| Silenciar os sons | |
| Volume dos efeitos | |
| Volume da música (começa em 50%, para não cobrir a fala) | Alt+PageUp e Alt+PageDown (no macOS, Option) |
| Parar a música | Ctrl+Shift+M |
| Parar os sons | Ctrl+Shift+S |
| Tocar sons das abas em segundo plano | |
| Abrir a pasta de sons | |
| Sons pedidos pelo MUD | |

A música de uma aba em segundo plano fica muda e volta quando você escolhe a aba.

#### Sons enviados pelo MUD

Alguns MUDs tocam sons sozinhos, por GMCP ou MSP. Isso vem ligado em todos os mundos salvos. Para desligar
em um deles, desmarque **Tocar os sons enviados pelo MUD** em **Conexão > Mundos > Editar**.

- Os arquivos ficam na pasta de sons do mundo (`sounds/<nome do mundo>`). Muitos MUDs oferecem um pacote de
  sons para baixar: copie para essa pasta.
- **Sons > Sons pedidos pelo MUD** mostra os últimos pedidos e diz quais arquivos faltam.
- Música em MIDI não toca: converta para OGG ou MP3 e deixe com o mesmo nome.
- **Baixar os sons que faltam:** se o MUD informar de onde baixar, o MUD4all pergunta na primeira vez (você
  vê o endereço) e guarda a resposta. Dá para mudar para **Sempre** ou **Nunca** no cadastro do mundo.
- Linhas como `!!SOUND(trovao.wav)` nunca aparecem nem são faladas. Se aparecerem no meio da fala de um
  jogador, são texto comum e não tocam nada.

#### Passar scripts e sons para outro jogador

**Scripts > Exportar scripts e sons** grava um arquivo `.zip` com os aliases, triggers e keys escolhidos e os
sons dos triggers. **Scripts > Importar scripts e sons** mostra o que cada item envia ao MUD antes de gravar
qualquer coisa: importe só pacotes de quem você confia. Sons do pacote nunca substituem os seus.

#### Scripts do VipMud

O MUD4all lê os arquivos `.set` do VipMud sem mudança: aliases, triggers, keys, variáveis, `#if`, alarmes,
`#say`, `#play` e quase todos os outros comandos do manual.

1. Abra **Scripts > Importar pasta do VipMud** e escolha a pasta onde estão o `start.set` e as pastas dos MUDs.
   Para alguns arquivos só, use **Scripts > Importar arquivos do VipMud**.
2. Na lista, cada arquivo mostra para qual mundo vale. Espaço troca. O `start.set` vale para todos; um arquivo
   na pasta de um MUD vale para o mundo de mesmo nome.
3. Aperte Enter. Os arquivos são copiados (os originais não mudam) e aparece um relatório, linha a linha, do que
   funciona e do que foi ignorado. Se houver uma pasta `Sounds` perto, o programa oferece copiar os sons.

Em **Scripts > Arquivos do VipMud** você liga, desliga, recarrega, abre no editor e exclui cada arquivo. Um
arquivo desligado só carrega quando outro script pede, com `#load`. Em **Scripts > Variáveis dos scripts** você
vê e muda as variáveis; os valores ficam guardados entre uma sessão e outra.

Cuidados que o MUD4all toma por você:

- O texto que vem do jogo nunca vira comando de script, mesmo que tenha `#`, `{` ou `;`.
- `#exec` dentro de um trigger, que executaria o que outra pessoa escreveu no jogo, fica bloqueado até você
  permitir naquele arquivo.
- Teclas do arquivo que o MUD4all já usa (como Ctrl+1 a 9) ficam com o MUD4all; o relatório diz quais.
- Os scripts mandam no máximo 20 comandos por segundo, para o MUD não desconectar você.
- **Scripts > Parar scripts** (Ctrl+Shift+X) para alarmes, esperas, `#gagon`, o envio e a caminhada.

Comandos `#` digitados na linha de comando só funcionam com **Preferências > Executar comandos de script (#)
digitados**. Sem essa opção, o que você digita vai direto ao MUD. O que você cria assim (um `#alias`, por
exemplo) vale até fechar o programa. Com a opção ligada, `@nome` na linha digitada vira o valor da variável
(antes de procurar o alias), e uma linha começada por `>` vai crua ao MUD, sem alias nem variáveis; isso vale
também no modo terminal. Nas janelas de alias, trigger e key, uma linha começada por `#` também é
script, e `@nome` vira o valor da variável quando ela existe.

#### Keys

Uma key envia comandos quando você aperta uma tecla.

1. Abra **Scripts > Keys** e escolha **Novo**.
2. No campo **Aperte a tecla**, que já vem com o cursor, aperte a tecla ou a combinação. `Tab` passa para o
   próximo campo. Se preferir, escolha a tecla na lista. No macOS, as teclas F podem pedir a tecla `fn` junto.
3. Escreva os comandos, um por linha, e salve.

Teclas de função e do teclado numérico funcionam sozinhas; letras, números e setas precisam de Ctrl ou Alt.
Atalhos que o programa já usa são recusados. O NVDA e o JAWS usam o teclado numérico: se uma tecla não
responder, escolha outra.

### Completar palavras

Digite o começo de uma palavra e aperte **Ctrl+Espaço** (no macOS, **Option+Espaço**). Se o jogo falou de um
Garmok, `matar ga` vira `matar Garmok`, e o programa fala a palavra. Aperte de novo para a próxima; depois da
última, volta o que você tinha digitado.

- A busca começa pelas palavras que você guardou e depois olha o texto do jogo, do mais novo para o mais antigo.
- Acentos e maiúsculas não importam: `pocao` acha `poção`.
- **Ctrl+Shift+Espaço** (no macOS, Option+Shift+Espaço) guarda a palavra do cursor, na saída ou na linha de
  comando. Para guardar uma frase, selecione-a antes.
- **Scripts > Palavras guardadas** mostra a lista de cada mundo, para adicionar, mudar e apagar.

### Caminhos (speedwalk)

**Escrita curta:** comece a linha com um ponto e escreva as direções com a quantidade. `.3n2e` anda três vezes
para o norte e duas para o leste; `..3n2e` faz a volta (`w`, `w`, `s`, `s`, `s`). As direções são as em inglês:
`n`, `s`, `e`, `w`, `u`, `d`, `ne`, `nw`, `se` e `sw`. É preciso ter pelo menos um número; sem ele, a linha vai
normalmente para o MUD.

**Caminhos gravados:**

1. Escolha **Scripts > Caminhos > Começar a gravar**.
2. Ande normalmente, digitando ou usando as suas keys. **Apagar o último passo** desfaz um erro.
3. Escolha **Terminar a gravação** e dê um nome de uma palavra, por exemplo `templo`. Você pode remover as idas
   e voltas inúteis e guardar só as direções.
4. Digite `.templo` para ir e `..templo` para voltar.

A volta só funciona se todos os passos forem direções: um caminho com `abrir porta` vai, mas não volta. Em
**Meus caminhos** você vê, muda, cria e apaga caminhos. Cada mundo tem os seus.

- **Parar:** Scripts > Caminhos > Parar a caminhada, ou Ctrl+Shift+X. Também dá para pausar e continuar.
- **Caminhada segura:** o próximo passo só sai quando um script manda `#ok`. Crie um trigger com algo que o
  jogo escreve quando você chega numa sala (a lista de saídas, por exemplo) e ponha `#ok` nos comandos.
- Um caminho pode ser chamado do que você digita, de um alias ou de uma key. Um trigger das janelas não chama
  um caminho diretamente, para outro jogador não conseguir mover o seu personagem.

### Logs

Tudo o que aparece na saída é gravado em `logs/<nome do mundo>/AAAA-MM-DD-HHMMSS-<personagem>.txt`, dentro da
[pasta dos seus arquivos](#onde-ficam-seus-arquivos). No menu **Logs**:

- **Buscar na tela**, **Buscar anterior** e **Buscar seguinte:** ver [Buscar na tela](#buscar-na-tela).
- **Gravar log deste mundo:** liga e desliga o log do mundo da aba. Começa ligado.
- **Abrir o log atual**, **Abrir a pasta de logs deste mundo** e **Abrir a pasta de todos os logs:** abrem no
  Finder, no Explorador de Arquivos ou no gerenciador de arquivos do Linux.
- **Opções dos logs:** leva às Preferências, com os ajustes que valem para todos os mundos:

| Opção | Padrão | O que faz |
| --- | --- | --- |
| Tamanho máximo de cada arquivo | 5 MB | Ao chegar no limite, o log continua em outro arquivo |
| Limite por mundo | 200 MB | Passou do limite, os logs mais antigos daquele mundo são apagados |
| Apagar logs com mais de | Nunca | Apaga por idade (7, 30, 90 ou 365 dias) |
| Gravar a data e o horário em cada linha | Desligado | Põe `[09/12/2026 15:30:05]` no começo de cada linha |

Ao renomear um mundo, os logs dele vão para a pasta com o nome novo.

A limpeza só apaga arquivos com o nome que o MUD4all cria: para guardar um log, renomeie ou mova o arquivo.
A senha do mundo não é gravada. Linhas silenciadas com "Não falar nem mostrar" também não.

### Buscar na tela

**Ctrl+F** pergunta o que procurar e leva o cursor da saída até a linha mais recente com aquele texto, que é
falada. **F3** continua para cima e **Shift+F3** volta para baixo (no macOS, Cmd+G e Cmd+Shift+G, sem precisar
da tecla `fn`). Maiúsculas e acentos não fazem diferença: `voce` acha "Você". Os três também estão no menu
Logs (**Buscar na tela**, **Buscar anterior** e **Buscar seguinte**). **Tab** volta para a linha de comando.

### Aparência (menu Exibição)

- **Codificação:** Automático (padrão), ISO-8859-1 ou UTF-8. Vale na hora, mesmo conectado.
- **Cores do MUD:** desligadas por padrão.
- **Fonte:** a padrão (Consolas no Windows, Andale Mono no macOS, Monospace no Linux) ou uma das fontes monoespaçadas instaladas. Vale para todas as abas e mundos.
- **Tamanho do texto:** Padrão (12 pontos), Aumentar (Cmd/Ctrl +) ou Diminuir (Cmd/Ctrl -), de 10 a 24 pontos.
  Vale para todas as abas e mundos.
- **Tema:** Escuro (padrão) ou Claro.
- **Ignorar linhas em branco:** ligado por padrão. As linhas vazias que o MUD manda não aparecem na tela nem no
  log, e o leitor de tela percorre o texto sem parar nelas.
- **Quebrar linhas longas:** ligado por padrão. Desligue para ver mapas em ASCII sem quebra.
- **Limpar a janela** (Cmd/Ctrl+L): apaga o texto da aba atual. O log não muda.

### Idioma

Em **Preferências** (no macOS, no menu MUD4all, com Cmd+vírgula; no Windows e no Linux, no menu Início) você
escolhe Português, Español, English ou Automático, que segue o idioma do sistema. Os menus mudam na hora.
A mesma janela tem o tamanho do texto e a opção de desligar o atalho `*` do teclado numérico.
Os menus do próprio macOS (Window, Hide, Quit) mudam ao reabrir o programa.

## Atalhos de teclado

No macOS, onde está Ctrl use Cmd.

| Atalho | Ação |
| --- | --- |
| Enter | Envia o comando |
| Shift+Enter | Nova linha na linha de comando (cada linha vira um comando) |
| Seta para cima / para baixo | Histórico de comandos |
| Tab ou Shift+Tab | Alterna entre a saída e a linha de comando |
| Ctrl | Cala a fala |
| Numpad * ou Ctrl+Shift+F | Liga e desliga a fala do texto do MUD |
| Ctrl+Shift+P | Para de falar na hora |
| Alt+1 a Alt+9 (no macOS, Option) | Fala de novo uma linha recebida: 1 é a última, 2 a penúltima, até a nona |
| Ctrl+Shift+Seta para cima / para baixo | Fala mais rápida / mais lenta |
| Ctrl+Shift+V | Tipos de voz |
| Ctrl+Shift+C | Mundos |
| Ctrl+Shift+R | Conexão rápida |
| Ctrl+R | Reconecta o mundo da aba |
| Ctrl+Shift+H | Ajuda |
| Ctrl+1 a Ctrl+9 | Vai para a aba 1 a 9 |
| Ctrl+W | Fecha a aba |
| Ctrl+L | Limpa o texto da janela |
| Ctrl+F | Busca no texto da saída, do mais recente para o mais antigo |
| F3 ou Ctrl+G | Acha a ocorrência anterior (mais acima) |
| Shift+F3 ou Ctrl+Shift+G | Acha a ocorrência seguinte (mais abaixo) |
| Ctrl+Shift+T | Liga e desliga os triggers |
| Ctrl+T | Novo trigger com a última linha recebida |
| Ctrl+Espaço (no macOS, Option) | Completa a palavra |
| Ctrl+Shift+Espaço (no macOS, Option+Shift) | Guarda a palavra do cursor |
| Ctrl+Shift+X | Para os scripts do VipMud (alarmes, esperas e envio) e a caminhada |
| Ctrl+Shift+M | Para a música |
| Ctrl+Shift+S | Para todos os sons |
| Alt+PageUp / Alt+PageDown (no macOS, Option) | Música mais alta / mais baixa |
| Ctrl + e Ctrl - | Aumenta e diminui o texto |
| Ctrl+vírgula | Preferências (macOS) |
| Ctrl+Q | Sair |

## O que o MUD sabe sobre o seu programa

Ao conectar, o MUD4all diz ao MUD o nome do cliente, que inclui o sistema e o processador (o MUD com GMCP
também recebe a versão). O **Sobre** mostra qual é a sua.

| Sistema | Nome enviado |
| --- | --- |
| Windows 10 e 11 | `MUD4ALL-WIN` |
| Windows 7 e 8 | `MUD4ALL-WIN-LEGACY` |
| Windows de 32 bits | `MUD4ALL-WIN-LEGACY-32` |
| macOS Apple Silicon | `MUD4ALL-MACOS` |
| macOS Intel | `MUD4ALL-MACOS-INTEL` |
| Linux | `MUD4ALL-LINUX` |
| Linux ARM | `MUD4ALL-LINUX-ARM` |

## Modo terminal

Para jogar no console do Linux ou por SSH, sem janela, entre na pasta do MUD4all e rode (quem instalou o `.deb` digita só `mud4all --terminal`):

```bash
python3 -m mud4all --terminal
```

A lista de comandos já aparece ao abrir; `/ajuda` mostra de novo. O texto do jogo sai linha a linha, para o leitor de tela do terminal
ler. Mais detalhes no [README-devs.md](docs/README-devs.md#modo-terminal).

## Onde ficam seus arquivos

Seus mundos, ajustes, scripts, sons e logs ficam fora da pasta do programa, então atualizar não apaga nada.

| Sistema | Pasta |
| --- | --- |
| macOS | `~/Library/Application Support/mud4all/` |
| Windows | `%APPDATA%\mud4all\` |
| Linux | `~/.config/mud4all/` |

Para fazer uma cópia de segurança, copie essa pasta. Ela guarda a senha dos personagens em texto simples:
não a envie para ninguém.

## Teste e conte o que achou

O MUD4all ainda está em desenvolvimento, e relatos de quem joga com leitor de tela são a melhor ajuda.
[Abra um chamado no GitHub](https://github.com/victorabda/mud4all/issues) dizendo o seu sistema, o leitor de
tela e o que aconteceu.

Os instaladores para Windows 7, 8 e 32 bits, macOS e Linux são novos: relatos sobre eles ajudam muito.

## Para desenvolvedores

Detalhes técnicos, estrutura do código, testes e roteiro estão no [README-devs.md](docs/README-devs.md).

## Licença

O MUD4all é software livre, sob a [GNU GPL versão 3](LICENSE) ou posterior: você pode usar, estudar, modificar e
redistribuir. Quem distribuir o programa, modificado ou não, precisa entregar também o código-fonte, sob a mesma
licença.

Há uma [permissão adicional](EXCEPTION.md) para o programa funcionar com as bibliotecas dos leitores de tela.

As bibliotecas de outras pessoas que o programa usa, e as licenças delas, estão em
[THIRD-PARTY.md](THIRD-PARTY.md).
