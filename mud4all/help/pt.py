"""Ajuda em português. Ver o formato em `help/__init__.py`."""

TOPICS = [
    ("start", "Primeiros passos", """\
1. Abra o menu Conexão e escolha Mundos ({mod}+Shift+C).
2. A lista já vem com o TormentaMUD. Escolha o mundo e aperte Conectar.
3. Digite os comandos na linha de baixo e aperte Enter.
4. Use Tab para ir até o texto do jogo e voltar.
5. Para calar a fala na hora, aperte Ctrl.

Nesta ajuda, escolha um assunto na lista com as setas e aperte Enter para ler. O campo Buscar, acima da lista, procura uma palavra em todos os assuntos.

Quer que o programa faça coisas por você? Comece pelo assunto "Scripts: por onde começar"."""),

    ("worlds", "Mundos e conexão", """\
Um mundo é um MUD salvo, com endereço e, se você quiser, o seu personagem.

Para salvar um mundo e entrar sozinho:

1. Abra o menu Conexão e escolha Mundos ({mod}+Shift+C).
2. Escolha Novo.
3. Preencha o nome, o endereço e a porta.
4. Preencha o personagem e a senha.
5. Salve e aperte Conectar.

Da próxima vez, o MUD4all espera o jogo pedir o nome e a senha e responde sozinho. No campo de comandos ao conectar, um por linha, você coloca o que quer fazer logo depois de entrar.

Com "Definir como padrão", o mundo conecta quando o programa abre. Para conectar sem salvar, use Conexão rápida ({mod}+Shift+R). Depois, Conexão, Salvar mundo abre o formulário já preenchido para você conferir e salvar.

Cada mundo abre numa aba. {mod}+1 a {mod}+9 trocam de aba e {mod}+W fecha. Só a aba ativa fala.

Reconectar automaticamente, no menu Conexão, vem ligado: se a conexão cair, o programa tenta de novo em 10, 30 e 60 segundos e, se nenhuma der certo, para de tentar. Ele não reconecta quando você sai do jogo (quit ou sair) ou escolhe Desconectar. Desconectar também cancela uma reconexão em andamento. {mod}+R reconecta na hora."""),

    ("speech", "Fala", """\
{mod}+Shift+F, ou o asterisco do teclado numérico, liga e desliga a fala do texto do jogo.
Ctrl cala a fala na hora.
{alt}+1 fala de novo a última linha recebida, {alt}+2 a penúltima, até {alt}+9.
{mod}+Shift+Seta para cima ou para baixo muda a velocidade.

No menu Fala você escolhe o motor, a voz e a velocidade. Com o VoiceOver, que corta uma fala quando chega outra, cada texto espera o anterior acabar, e a velocidade diz ao programa a que velocidade o VoiceOver lê: se as falas se cortarem, diminua; se demorarem a começar, aumente. Com um mundo salvo, esses ajustes ficam só nele. Em Tipos de voz ({mod}+Shift+V) cada tipo de texto pode ter a sua voz.

Digitar não cala a voz do sistema; para calar ao digitar, marque a opção em Tipos de voz. Já o JAWS, o NVDA e outros leitores de tela param de falar a cada tecla, e o programa não consegue impedir: para o texto do jogo continuar enquanto você digita, escolha a voz do sistema em Fala, Motor de fala. O eco da digitação é feito pelo leitor de tela e se ajusta nele.

Linhas silenciadas, no menu Fala, cala ou esconde linhas repetitivas. O asterisco vale por qualquer texto, por exemplo: * acena para você."""),

    ("scripts", "Scripts: por onde começar", """\
Um script é uma ajuda automática: o programa faz por você algo que você faria à mão. Não precisa saber programar.

Há três tipos, todos no menu Scripts:

Alias: você digita pouco e o programa envia muito. Use para comandos compridos que você repete. Exemplo: digitar bb para beber água do cantil.

Trigger (gatilho): o programa reage a um texto que aparece no jogo. Use para o que você faria sempre que visse aquela mensagem. Exemplo: quando aparecer "Você está com fome", comer pão.

Key (tecla): você aperta uma tecla e o programa envia comandos. Use para o que precisa ser rápido. Exemplo: apertar F5 para olhar em volta.

Resumindo: se quem começa é você, digitando, é um alias. Se é você, apertando uma tecla, é uma key. Se é o jogo, escrevendo algo, é um trigger.

Cada um pode valer para todos os mundos ou só para um. Nada se perde ao desligar: dá para ligar de novo.

Nas três listas: {mod}+N cria, Enter edita, {mod}+D duplica, Espaço liga ou desliga, Delete exclui e Esc fecha. Nas listas e nas janelas de edição, {mod}+Shift+H abre a ajuda do assunto.

Comece pelo assunto "Aliases: o primeiro"."""),

    ("alias_first", "Aliases: o primeiro", """\
Um alias é um apelido. Você digita pouco, e o MUD recebe o comando inteiro.

Vamos fazer bb virar "beber água do cantil".

1. Abra o menu Scripts e escolha Aliases.
2. Aperte {mod}+N para criar um novo.
3. No campo "Quando eu digitar", escreva: bb
4. No campo "Enviar estes comandos (um por linha)", escreva: beber água do cantil
5. Em "Vale para", escolha se é para todos os mundos ou só para este.
6. Salve, e aperte Esc para fechar a lista.

Para testar: na linha de comando, digite bb e aperte Enter. O MUD recebe "beber água do cantil".

Um alias pode enviar vários comandos, um por linha. Por exemplo, o alias sair1 com estas três linhas:

    guardar espada
    abrir porta
    norte

O apelido precisa ser uma palavra só, e só vale quando é a primeira palavra do que você digita.

Próximo assunto: "Aliases: com alvo"."""),

    ("alias_params", "Aliases: com alvo", """\
Às vezes parte do comando muda. Para atacar, o alvo é sempre outro. Para isso existe o %1 (porcentagem um): ele é trocado pela primeira palavra que você digitar depois do apelido.

Crie um alias assim:

Quando eu digitar: k
Enviar estes comandos: matar %1

Agora:

Digitando k orc, o MUD recebe "matar orc".
Digitando k lobo, o MUD recebe "matar lobo".

%2 é a segunda palavra. Um alias dp com o comando "dar %1 para %2" faz "dp pão joão" virar "dar pão para joão".

%0 (porcentagem zero) é tudo o que vier depois do apelido. Um alias gr com o comando "contar grupo %0" faz "gr vamos para o norte" virar "contar grupo vamos para o norte".

Um alias também pode chamar outro alias.

Se um alias de um mundo e um alias de todos os mundos têm o mesmo apelido, vale o do mundo."""),

    ("trigger_first", "Triggers: o primeiro", """\
Um trigger vigia o texto do jogo. Quando aparece o que você pediu, ele faz algo sozinho.

Vamos comer sempre que o jogo disser "Você está com fome".

1. Abra o menu Scripts e escolha Triggers.
2. Aperte {mod}+N para criar um novo.
3. Em "Nome (opcional)", escreva: fome
4. Em "Quando aparecer", escreva: Você está com fome
5. Em "Comparar", deixe: A linha contém o texto
6. Em "Enviar comandos (um por linha)", escreva: comer pão
7. Salve.

Pronto. Na próxima vez que essa frase aparecer, o MUD4all envia "comer pão". Maiúsculas e minúsculas não fazem diferença, mas os acentos fazem.

Jeito mais fácil, sem copiar a frase: quando a mensagem aparecer no jogo, aperte {mod}+T. A janela do trigger abre com a última linha já escrita. Apague o que muda de uma vez para outra e diga o que fazer.

{mod}+Shift+T desliga todos os triggers de uma vez, e liga de novo.

Se um trigger ficar disparando sem parar, o programa o desliga e avisa."""),

    ("trigger_wildcards", "Triggers: partes que mudam", """\
Muitas mensagens mudam um pedaço: "Um orc chegou do norte", "Um lobo chegou do norte". Para pegar todas, use um curinga.

1. Crie um trigger novo.
2. Em "Quando aparecer", escreva: * chegou do norte.
3. Em "Comparar", escolha: A linha inteira, com curingas
4. Em "Enviar comandos", escreva: olhar %1

O asterisco vale por qualquer texto, e o que ele pegar vai para %1. Quando aparecer "Um orc chegou do norte.", o MUD recebe "olhar Um orc".

Com dois asteriscos há %1 e %2. O padrão "* te diz '*'" pega quem falou em %1 e o que falou em %2.

Atenção: com curingas, o padrão precisa bater com a linha inteira, inclusive o ponto final. Se tiver mais texto antes ou depois, coloque um asterisco ali.

Outros curingas:
Interrogação: um caractere qualquer.
Cerquilha (#): um número de 0 a 9.
Porcentagem (%): uma letra.

Por segurança, o que um curinga pega nunca vira um segundo comando, mesmo que outro jogador escreva um ponto e vírgula."""),

    ("trigger_speech", "Triggers: falar e calar", """\
Um trigger não precisa enviar comandos. Ele pode só mudar o que você ouve.

Falar um texto mais curto:

1. Em "Quando aparecer", escreva: * te diz '*'
2. Em "Comparar", escolha: A linha inteira, com curingas
3. Em "Falar outro texto", escreva: %1: %2

Quando aparecer "Ana te diz 'oi'", você ouve só "Ana: oi".

Não falar uma linha: marque "Não falar a linha". Ela continua na tela e no log, mas você não a ouve. Bom para mensagens repetidas, como o clima.

Esconder uma linha: marque "Esconder a linha". Ela não aparece, não é falada e não vai para o log.

Para só calar ou esconder, também serve Linhas silenciadas, no menu Fala."""),

    ("trigger_sounds", "Triggers: tocar sons", """\
Um som avisa mais rápido que a fala.

1. Crie ou edite um trigger.
2. Aperte o botão "Escolher som" e escolha um arquivo WAV, MP3, OGG ou FLAC.
3. Use "Ouvir" para conferir.
4. Se quiser, mude o "Volume do som".
5. Salve.

O arquivo é copiado para a pasta do MUD4all, então pode apagar ou mover o original.

Outras opções:

"Sortear entre os arquivos numerados": se houver espada1.wav, espada2.wav e espada3.wav, cada vez toca um.

"Repetir até eu parar": o som toca sem fim. Para parar: {mod}+Shift+S.

"Tocar como música de fundo": uma música por aba. Para parar: {mod}+Shift+M.

"Parar os sons que estiverem tocando": use em outro trigger para encerrar. Por exemplo, um trigger toca a música de luta quando aparecer "ataca você", e outro para os sons quando aparecer "A luta acabou"."""),

    ("keys", "Keys: comandos numa tecla", """\
Uma key envia comandos quando você aperta uma tecla.

Vamos fazer a tecla F5 olhar em volta.

1. Abra o menu Scripts e escolha Keys.
2. Aperte {mod}+N para criar uma nova.
3. O cursor já está no campo "Aperte a tecla". Aperte F5. No macOS, pode ser preciso segurar a tecla fn junto.
4. Aperte Tab até "Enviar estes comandos (um por linha)" e escreva: olhar
5. Salve.

Se preferir não apertar a tecla, escolha em "Ou escolha na lista".

Quais teclas funcionam:

As teclas de F1 a F12 e as do teclado numérico funcionam sozinhas.
Letras, números e setas precisam de {mod} ou {alt} junto.
Os atalhos que o programa já usa são recusados, com um aviso.

O NVDA e o JAWS usam o teclado numérico. Se uma tecla não responder, escolha outra."""),

    ("words", "Completar palavras", """\
Para não precisar escrever nomes difíceis, digite o começo da palavra e aperte {word}+Espaço. Se o jogo falou de um Garmok, escreva "matar ga", aperte {word}+Espaço e a linha vira "matar Garmok". O programa fala a palavra que colocou.

Se não for essa, aperte de novo para ouvir a próxima. Depois da última, volta o que você tinha escrito.

O programa procura primeiro nas palavras que você guardou e depois no texto que o jogo mandou, do mais novo para o mais antigo. Acentos e maiúsculas não importam: "pocao" acha "poção".

Para guardar uma palavra, ponha o cursor nela, no texto do jogo ou na linha de comando, e aperte {word}+Shift+Espaço. Para guardar uma frase, selecione-a antes. Em Scripts, Palavras guardadas, você vê, muda e apaga a lista. Cada mundo tem a sua."""),

    ("walk", "Caminhos (speedwalk)", """\
Para andar vários passos de uma vez, comece a linha com um ponto e escreva as direções com a quantidade:

    .3n2e

Isso anda três vezes para o norte e duas para o leste. As direções são as em inglês: n, s, e, w, u, d, ne, nw, se e sw. É preciso ter pelo menos um número. Com dois pontos, você faz o caminho de volta: ..3n2e anda duas vezes para o oeste e três para o sul.

Também dá para gravar um caminho e dar um nome a ele:

1. Em Scripts, Caminhos, escolha Começar a gravar.
2. Ande normalmente. Se errar um passo, use Apagar o último passo.
3. Escolha Terminar a gravação e escreva um nome de uma palavra, por exemplo templo.

Daí em diante, digite .templo para ir e ..templo para voltar. Em Meus caminhos você vê, muda e apaga os caminhos. Cada mundo tem os seus.

Para parar no meio, use Scripts, Caminhos, Parar a caminhada, ou {mod}+Shift+X.

Com a Caminhada segura ligada, o próximo passo só sai quando um script manda #ok. Crie um trigger com algo que o jogo escreve quando você chega numa sala, por exemplo a lista de saídas, e ponha #ok nos comandos. Num arquivo de script fica assim:

    #trigger {Exits: *} {#ok}

Um caminho pode ser chamado do que você digita, de um alias ou de uma key."""),

    ("recipes", "Receitas prontas", """\
Copie e troque as palavras pelas do seu MUD.

Andar pelo teclado numérico (crie uma key para cada):
Tecla 8 do teclado numérico: norte
Tecla 2 do teclado numérico: sul
Tecla 4 do teclado numérico: oeste
Tecla 6 do teclado numérico: leste
Tecla 5 do teclado numérico: olhar

Saber quando falam com você (trigger):
Quando aparecer: te diz
Comparar: A linha contém o texto
Som: um aviso curto

Pegar o que o inimigo deixou (trigger):
Quando aparecer: * está morto!
Comparar: A linha inteira, com curingas
Enviar comandos: pegar tudo corpo

Preparar-se com uma palavra só (alias):
Quando eu digitar: prep
Enviar estes comandos, um por linha:
    levantar
    empunhar espada
    vestir escudo

Beber poção quando a vida baixar (trigger):
Quando aparecer: Vida: *
Comparar: A linha inteira, com curingas
Enviar comandos:
    #if {%1 < 30} {beber poção}

Essa última usa um comando de script, explicado em "Avançado: condições e tempo"."""),

    ("scripts_help", "Meu script não funciona", """\
Confira nesta ordem.

1. Está ligado? Na lista, um item desligado termina com a palavra "desligado". Aperte Espaço para ligar.
2. Vale para este mundo? Um item "só em" outro mundo não funciona aqui.
3. Para um trigger: {mod}+Shift+T desliga todos os triggers. Aperte de novo para ligar.
4. Para um trigger: o texto é igual ao do jogo? Os acentos e a pontuação contam. O jeito mais seguro é esperar a mensagem aparecer e apertar {mod}+T.
5. Com curingas: o padrão bate com a linha inteira? Experimente colocar um asterisco no começo e no fim, ou use "A linha contém o texto".
6. Para um alias: o apelido é a primeira palavra do que você digitou?
7. Para uma key: o leitor de tela ou o sistema pode estar usando a tecla. Teste outra.
8. O MUD entendeu? Digite o comando à mão e veja a resposta.

Para mandar vários comandos numa linha digitada, é preciso ligar um separador em Preferências: ponto e vírgula duplo ou barra vertical. Um ponto e vírgula sozinho vai direto para o MUD."""),

    ("adv_commands", "Avançado: comandos com #", """\
Os comandos que começam com # são a linguagem de script do VipMud. Com eles o script pode tomar decisões, contar e esperar. Você não precisa deles para o básico.

Onde escrever:

Nas janelas de alias, trigger e key: uma linha que começa com # no campo de comandos é um comando de script.

Num arquivo de texto terminado em .set, importado em Scripts, Importar arquivos do VipMud. É o melhor para guardar muitos.

Na linha de comando: só se você ligar "Executar comandos de script (#) digitados" em Preferências. O que for criado assim vale até fechar o programa.

Os três tipos, escritos como comandos:

    #alias bb {beber água do cantil}
    #trigger {*Você está com fome*} {comer pão}
    #key F5 {olhar}

As chaves juntam o que vai junto. Dentro delas, o ponto e vírgula separa um comando do outro:

    #alias prep {levantar;empunhar espada;vestir escudo}

Atenção: no #trigger o padrão precisa bater com a linha inteira. Por isso o asterisco no começo e no fim."""),

    ("adv_variables", "Avançado: variáveis", """\
Uma variável é uma caixa com nome, onde o script guarda um valor para usar depois.

#var cria ou muda a variável. Para ler o valor, escreva @ antes do nome.

Exemplo: escolher um alvo uma vez e atacar várias.

    #var alvo orc
    #alias alvo {#var alvo %1}
    #alias m {matar @alvo}

Digitando alvo lobo, o alvo passa a ser lobo. Digitando m, o MUD recebe "matar lobo".

Para contar, use #math, que faz a conta e guarda o resultado:

    #var mortes 0
    #trigger {* está morto!} {#math mortes {@mortes + 1};#say {Mortes: @mortes}}

#say fala um texto sem enviar nada ao MUD.

Os valores ficam guardados quando você fecha o programa. Em Scripts, Variáveis dos scripts, você vê e muda cada um."""),

    ("adv_logic", "Avançado: condições e tempo", """\
#if faz algo só quando a condição é verdadeira. Primeiro vem a condição, depois o que fazer, e, se quiser, o que fazer caso contrário.

    #trigger {Vida: *} {#if {%1 < 30} {beber poção}}
    #trigger {Mana: *} {#if {%1 < 20} {meditar} {#say {mana boa}}}

#wait faz uma pausa, em segundos, entre um comando e outro:

    #alias descansar {sentar;#wait 10;levantar}

#alarm executa algo depois de um tempo. Com o número negativo, repete sempre. Dando um nome ao alarme, dá para parar depois, com #unalarm e @ antes do nome:

    #alias salvando {#alarm salvamento -300 {salvar}}
    #alias parasalvar {#unalarm @salvamento}

Digitando salvando, o jogo é salvo a cada 300 segundos. Digitando parasalvar, o alarme para.

Para parar de uma vez todos os alarmes, esperas e envios: {mod}+Shift+X."""),

    ("adv_output", "Avançado: som, fala e linhas", """\
#play toca um som da pasta de sons:

    #trigger {* chegou.} {#play {chegou.wav}}

#playloop repete o som até ser parado:

    #alias musica {#playloop {tema.mp3}}

#say fala um texto:

    #trigger {*Você está envenenado*} {#say {veneno!}}

#gagline esconde a linha que disparou o trigger. Com voice, ela aparece na tela mas não é falada:

    #trigger {*Um mosquito zumbe*} {#gagline}
    #trigger {*O vento sopra*} {#gagline voice}

#sub troca a linha por outra, mais curta:

    #trigger {* te diz '*'} {#sub {%1: %2}}"""),

    ("vipmud", "Scripts do VipMud", """\
O MUD4all lê os arquivos .set do VipMud sem mudança: aliases, triggers, keys, variáveis, #if, alarmes, #say, #play e quase todos os outros comandos.

Para trazer seus scripts:

1. Abra o menu Scripts e escolha Importar pasta do VipMud, a pasta onde estão o start.set e as pastas dos MUDs. Para alguns arquivos só, escolha Importar arquivos do VipMud.
2. Na lista, Espaço troca para qual mundo cada arquivo vale. O start.set vale para todos.
3. Aperte Enter. Os arquivos são copiados, os originais não mudam, e aparece um relatório, linha a linha, do que funciona e do que foi ignorado.

Em Scripts, Arquivos do VipMud, você liga, desliga, recarrega, abre no editor e exclui cada arquivo. Um arquivo desligado só carrega quando outro script pede (#load).

Por segurança, #exec dentro de um trigger, que executaria o que outra pessoa escreveu no jogo, fica bloqueado até você permitir naquele arquivo. O texto que vem do jogo nunca vira comando de script.

Com "Executar comandos de script (#) digitados" ligado em Preferências, @nome vira o valor da variável e uma linha começada por > vai crua ao MUD. {mod}+Shift+X para alarmes, esperas e o envio dos scripts.

Teclas do arquivo que o MUD4all já usa ficam com o MUD4all; o relatório diz quais."""),

    ("share", "Compartilhar scripts", """\
Para dar seus scripts a um amigo:

1. Abra o menu Scripts e escolha Exportar scripts e sons.
2. Marque o que vai: aliases, triggers com os sons, keys.
3. Salve o arquivo .zip e envie.

Para receber:

1. Abra o menu Scripts e escolha Importar scripts e sons.
2. Leia a lista: ela mostra o que cada item envia ao MUD.
3. Escolha para qual mundo vai e confirme.

Importe só de quem você confia. Os sons que vêm no pacote nunca substituem os seus."""),

    ("sounds", "Sons e sons do MUD", """\
No menu Sons ficam silenciar, o volume dos efeitos e o da música.

{alt}+PageUp e {alt}+PageDown mudam o volume da música.
{mod}+Shift+M para a música.
{mod}+Shift+S para todos os sons.

Alguns MUDs enviam sons sozinhos. Isso vem ligado nos mundos salvos, e se desliga em Conexão, Mundos, Editar.

Os arquivos ficam na pasta de sons do mundo. Em Sons, Sons pedidos pelo MUD, você vê quais faltam. Se o MUD informar de onde baixar, o programa pergunta antes.

Para os seus próprios sons, veja "Triggers: tocar sons"."""),

    ("shortcuts", "Atalhos de teclado", """\
Enter: envia o comando.
Shift+Enter: nova linha no comando.
Seta para cima ou para baixo: comandos anteriores.
Tab: alterna entre o texto do jogo e a linha de comando.
Ctrl: cala a fala.
{mod}+Shift+F: liga e desliga a fala.
{mod}+Shift+P: para de falar na hora.
{alt}+1 a {alt}+9: relê as últimas linhas.
{mod}+Shift+Seta para cima ou para baixo: fala mais rápida ou mais lenta.
{mod}+Shift+V: tipos de voz.
{mod}+Shift+C: mundos.
{mod}+Shift+R: conexão rápida.
{mod}+R: reconectar.
{mod}+1 a {mod}+9: vai para a aba.
{mod}+W: fecha a aba.
{mod}+F: busca um texto na tela.
{mod}+L: limpa a janela.
{word}+Espaço: completa a palavra.
{word}+Shift+Espaço: guarda a palavra do cursor.
{mod}+T: novo trigger com a última linha.
{mod}+Shift+T: liga e desliga os triggers.
{mod}+Shift+X: para os scripts do VipMud.
{mod}+Shift+M: para a música.
{mod}+Shift+S: para os sons.
{mod} com + ou -: aumenta ou diminui o texto.
{mod}+Shift+H: esta ajuda.
{mod}+Q: sair."""),

    ("logs", "Logs", """\
O MUD4all grava em arquivos de texto tudo o que aparece no jogo, numa pasta para cada mundo. A senha não é gravada.

No menu Logs você busca um texto na tela ({mod}+F), liga e desliga a gravação do mundo, abre o log atual e as pastas, e ajusta por quanto tempo os logs são guardados."""),

    ("appearance", "Aparência e idioma", """\
No menu Exibição: codificação, cores do MUD, fonte, tamanho do texto, tema claro ou escuro, ignorar linhas em branco, quebra de linhas longas e limpar a janela.

Ignorar linhas em branco vem ligado: as linhas vazias não aparecem, e o leitor de tela percorre o texto sem parar nelas.

Se os acentos aparecerem trocados, mude a codificação.

O idioma (Português, Español ou English) fica em Preferências, no menu Início (no macOS, no menu MUD4all)."""),

    ("problems", "Se algo der errado", """\
O programa não fala: veja se a fala está ligada ({mod}+Shift+F) e experimente outro motor no menu Fala. No macOS, para falar pelo VoiceOver, abra o Utilitário do VoiceOver e permita que ele seja controlado com AppleScript.

Não conecta: confira o endereço e a porta do mundo.

Um alias, trigger ou key não funciona: veja "Meu script não funciona".

Para relatar um problema, abra um chamado em https://github.com/victorabda/mud4all/issues dizendo o seu sistema, o leitor de tela e o que aconteceu."""),
]
