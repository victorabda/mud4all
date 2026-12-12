"""Ajuda em espanhol. Ver o formato em `help/__init__.py`."""

TOPICS = [
    ("start", "Primeros pasos", """\
1. Abra el menú Conexión y elija Mundos ({mod}+Shift+C).
2. La lista ya trae TormentaMUD. Elija el mundo y pulse Conectar.
3. Escriba los comandos en la línea de abajo y pulse Enter.
4. Use Tab para ir al texto del juego y volver.
5. Para callar la voz al instante, pulse Ctrl.

En esta ayuda, elija un tema de la lista con las flechas y pulse Enter para leer. El campo Buscar, encima de la lista, busca una palabra en todos los temas.

¿Quiere que el programa haga cosas por usted? Empiece por el tema "Scripts: por dónde empezar"."""),

    ("worlds", "Mundos y conexión", """\
Un mundo es un MUD guardado, con su dirección y, si quiere, su personaje.

Para guardar un mundo y entrar automáticamente:

1. Abra el menú Conexión y elija Mundos ({mod}+Shift+C).
2. Elija Nuevo.
3. Complete el nombre, la dirección y el puerto.
4. Complete el personaje y la contraseña.
5. Guarde y pulse Conectar.

La próxima vez, MUD4all espera a que el juego pida el nombre y la contraseña y responde solo. En el campo de comandos al conectar, uno por línea, escriba lo que quiere hacer justo después de entrar.

Un mundo predeterminado se conecta al abrir el programa. Para conectar sin guardar, use Conexión rápida ({mod}+Shift+R). Después, Conexión, Guardar mundo abre el formulario ya rellenado para que lo revise y lo guarde.

Cada mundo se abre en una pestaña. {mod}+1 a {mod}+9 cambian de pestaña y {mod}+W la cierra. Solo la pestaña activa habla.

Reconectar automáticamente, en el menú Conexión, viene activado: si se cae la conexión, el programa lo intenta de nuevo algunas veces. No reconecta cuando usted sale del juego (quit o salir) o elige Desconectar. Desconectar también cancela una reconexión en curso. {mod}+R reconecta al instante."""),

    ("speech", "Voz", """\
{mod}+Shift+F, o el asterisco del teclado numérico, activa y desactiva la lectura del texto del juego.
Ctrl calla la voz al instante.
{alt}+1 repite la última línea recibida, {alt}+2 la penúltima, hasta {alt}+9.
{mod}+Shift+Flecha arriba o abajo cambia la velocidad.

En el menú Voz puede elegir el motor, la voz y la velocidad. Con VoiceOver, que corta un texto cuando llega otro, cada texto espera a que termine el anterior, y la velocidad le dice al programa a qué velocidad lee VoiceOver: si los textos se cortan, bájela; si tardan en empezar, súbala. Con un mundo guardado, esos ajustes quedan solo en él. En Tipos de voz ({mod}+Shift+V) cada tipo de texto puede tener su voz.

Escribir no calla la voz del sistema; para callarla al escribir, marque la opción en Tipos de voz. En cambio, JAWS, NVDA y otros lectores de pantalla dejan de hablar con cada tecla, y el programa no puede impedirlo: para que el texto del juego siga mientras escribe, elija la voz del sistema en Voz, Motor de voz. El eco de escritura lo hace el lector de pantalla y se ajusta en él.

Las líneas silenciadas, en el menú Voz, callan u ocultan líneas repetitivas. El asterisco vale por cualquier texto, por ejemplo: * te saluda."""),

    ("scripts", "Scripts: por dónde empezar", """\
Un script es una ayuda automática: el programa hace por usted algo que haría a mano. No hace falta saber programar.

Hay tres tipos, todos en el menú Scripts:

Alias: usted escribe poco y el programa envía mucho. Sirve para comandos largos que repite. Ejemplo: escribir bb para beber agua de la cantimplora.

Trigger (disparador): el programa reacciona a un texto que aparece en el juego. Sirve para lo que haría siempre que viera ese mensaje. Ejemplo: cuando aparezca "Tienes hambre", comer pan.

Tecla (key): usted pulsa una tecla y el programa envía comandos. Sirve para lo que tiene que ser rápido. Ejemplo: pulsar F5 para mirar alrededor.

En resumen: si empieza usted escribiendo, es un alias. Si empieza usted pulsando una tecla, es una tecla. Si empieza el juego escribiendo algo, es un trigger.

Cada uno puede valer para todos los mundos o solo para uno. Nada se pierde al desactivarlo: se puede activar otra vez.

En las tres listas: {mod}+N crea, Enter edita, {mod}+D duplica, Espacio activa o desactiva, Delete elimina y Esc cierra. En las listas y en las ventanas de edición, {mod}+Shift+H abre la ayuda del tema.

Empiece por el tema "Alias: el primero"."""),

    ("alias_first", "Alias: el primero", """\
Un alias es un atajo. Usted escribe poco, y el MUD recibe el comando entero.

Vamos a hacer que bb se convierta en "beber agua de la cantimplora".

1. Abra el menú Scripts y elija Alias.
2. Pulse {mod}+N para crear uno nuevo.
3. En el campo "Cuando yo escriba", escriba: bb
4. En el campo "Enviar estos comandos (uno por línea)", escriba: beber agua de la cantimplora
5. En "Vale para", elija si es para todos los mundos o solo para este.
6. Guarde, y pulse Esc para cerrar la lista.

Para probar: en la línea de comandos, escriba bb y pulse Enter. El MUD recibe "beber agua de la cantimplora".

Un alias puede enviar varios comandos, uno por línea. Por ejemplo, el alias salida con estas tres líneas:

    guardar espada
    abrir puerta
    norte

El atajo tiene que ser una sola palabra, y solo vale cuando es la primera palabra de lo que escribe.

Siguiente tema: "Alias: con objetivo"."""),

    ("alias_params", "Alias: con objetivo", """\
A veces una parte del comando cambia. Al atacar, el objetivo siempre es otro. Para eso está %1 (porcentaje uno): se cambia por la primera palabra que escriba después del atajo.

Cree un alias así:

Cuando yo escriba: k
Enviar estos comandos: matar %1

Ahora:

Al escribir k orco, el MUD recibe "matar orco".
Al escribir k lobo, el MUD recibe "matar lobo".

%2 es la segunda palabra. Un alias dp con el comando "dar %1 a %2" convierte "dp pan juan" en "dar pan a juan".

%0 (porcentaje cero) es todo lo que venga después del atajo. Un alias gr con el comando "decir grupo %0" convierte "gr vamos al norte" en "decir grupo vamos al norte".

Un alias también puede llamar a otro alias.

Si un alias de un mundo y un alias de todos los mundos tienen el mismo atajo, vale el del mundo."""),

    ("trigger_first", "Triggers: el primero", """\
Un trigger vigila el texto del juego. Cuando aparece lo que usted pidió, hace algo solo.

Vamos a comer siempre que el juego diga "Tienes hambre".

1. Abra el menú Scripts y elija Triggers.
2. Pulse {mod}+N para crear uno nuevo.
3. En "Nombre (opcional)", escriba: hambre
4. En "Cuando aparezca", escriba: Tienes hambre
5. En "Comparar", deje: La línea contiene el texto
6. En "Enviar comandos (uno por línea)", escriba: comer pan
7. Guarde.

Listo. La próxima vez que aparezca esa frase, MUD4all envía "comer pan". Las mayúsculas no importan, pero los acentos sí.

Una forma más fácil, sin copiar la frase: cuando el mensaje aparezca en el juego, pulse {mod}+T. La ventana del trigger se abre con la última línea ya escrita. Borre lo que cambia de una vez a otra y diga qué hacer.

{mod}+Shift+T desactiva todos los triggers de una vez, y los activa de nuevo.

Si un trigger se dispara sin parar, el programa lo desactiva y avisa."""),

    ("trigger_wildcards", "Triggers: partes que cambian", """\
Muchos mensajes cambian un trozo: "Un orco llegó del norte", "Un lobo llegó del norte". Para atraparlos todos, use un comodín.

1. Cree un trigger nuevo.
2. En "Cuando aparezca", escriba: * llegó del norte.
3. En "Comparar", elija: La línea entera, con comodines
4. En "Enviar comandos", escriba: mirar %1

El asterisco vale por cualquier texto, y lo que atrape va a %1. Cuando aparezca "Un orco llegó del norte.", el MUD recibe "mirar Un orco".

Con dos asteriscos hay %1 y %2. El patrón "* te dice '*'" atrapa quién habló en %1 y lo que dijo en %2.

Atención: con comodines, el patrón tiene que coincidir con la línea entera, incluido el punto final. Si hay más texto antes o después, ponga un asterisco allí.

Otros comodines:
Signo de interrogación: un carácter cualquiera.
Almohadilla (#): un número del 0 al 9.
Porcentaje (%): una letra.

Por seguridad, lo que atrapa un comodín nunca se convierte en un segundo comando, aunque otro jugador escriba un punto y coma."""),

    ("trigger_speech", "Triggers: leer y callar", """\
Un trigger no tiene que enviar comandos. Puede solo cambiar lo que usted oye.

Leer un texto más corto:

1. En "Cuando aparezca", escriba: * te dice '*'
2. En "Comparar", elija: La línea entera, con comodines
3. En "Decir otro texto", escriba: %1: %2

Cuando aparezca "Ana te dice 'hola'", usted oye solo "Ana: hola".

No leer una línea: marque "No leer la línea". Sigue en la pantalla y en el registro, pero no la oye. Útil para mensajes repetidos, como el clima.

Ocultar una línea: marque "Ocultar la línea". No aparece, no se lee y no va al registro.

Para solo callar u ocultar, también sirven las Líneas silenciadas, en el menú Voz."""),

    ("trigger_sounds", "Triggers: sonidos", """\
Un sonido avisa más rápido que la voz.

1. Cree o edite un trigger.
2. Pulse el botón "Elegir sonido" y elija un archivo WAV, MP3, OGG o FLAC.
3. Use "Escuchar" para comprobarlo.
4. Si quiere, cambie el "Volumen del sonido".
5. Guarde.

El archivo se copia a la carpeta de MUD4all, así que puede borrar o mover el original.

Otras opciones:

"Sortear entre los archivos numerados": si hay espada1.wav, espada2.wav y espada3.wav, cada vez suena uno.

"Repetir hasta que lo detenga": el sonido se repite sin fin. Para detenerlo: {mod}+Shift+S.

"Reproducir como música de fondo": una música por pestaña. Para detenerla: {mod}+Shift+M.

"Apagar los sonidos que estén sonando": úselo en otro trigger para terminar. Por ejemplo, un trigger pone la música de combate cuando aparezca "te ataca", y otro apaga los sonidos cuando aparezca "El combate terminó"."""),

    ("keys", "Teclas: comandos en una tecla", """\
Una tecla (key) envía comandos cuando usted la pulsa.

Vamos a hacer que F5 mire alrededor.

1. Abra el menú Scripts y elija Teclas.
2. Pulse {mod}+N para crear una nueva.
3. El cursor ya está en el campo "Pulse la tecla". Pulse F5. En macOS, puede hacer falta mantener la tecla fn.
4. Pulse Tab hasta "Enviar estos comandos (uno por línea)" y escriba: mirar
5. Guarde.

Si prefiere no pulsar la tecla, elíjala en "O elija en la lista".

Qué teclas funcionan:

Las teclas de F1 a F12 y las del teclado numérico funcionan solas.
Las letras, los números y las flechas necesitan {mod} o {alt}.
Los atajos que el programa ya usa se rechazan, con un aviso.

NVDA y JAWS usan el teclado numérico. Si una tecla no responde, elija otra."""),

    ("words", "Completar palabras", """\
Para no tener que escribir nombres difíciles, escriba el comienzo de la palabra y pulse {word}+Espacio. Si el juego habló de un Garmok, escriba "matar ga", pulse {word}+Espacio y la línea queda "matar Garmok". El programa dice la palabra que puso.

Si no es esa, púlselo otra vez para oír la siguiente. Después de la última, vuelve lo que usted había escrito.

El programa busca primero en las palabras que usted guardó y después en el texto que mandó el juego, del más nuevo al más antiguo. Los acentos y las mayúsculas no importan.

Para guardar una palabra, ponga el cursor en ella, en el texto del juego o en la línea de comandos, y pulse {word}+Shift+Espacio. Para guardar una frase, selecciónela antes. En Scripts, Palabras guardadas, puede ver, cambiar y borrar la lista. Cada mundo tiene la suya."""),

    ("walk", "Caminos (speedwalk)", """\
Para andar varios pasos de una vez, empiece la línea con un punto y escriba las direcciones con la cantidad:

    .3n2e

Eso anda tres veces al norte y dos al este. Las direcciones son las del inglés: n, s, e, w, u, d, ne, nw, se y sw. Hace falta al menos un número. Con dos puntos, usted hace el camino de regreso: ..3n2e anda dos veces al oeste y tres al sur.

También puede grabar un camino y ponerle nombre:

1. En Scripts, Caminos, elija Empezar a grabar.
2. Ande normalmente. Si se equivoca, use Borrar el último paso.
3. Elija Terminar la grabación y escriba un nombre de una palabra, por ejemplo templo.

Desde entonces, escriba .templo para ir y ..templo para volver. En Mis caminos puede ver, cambiar y borrar los caminos. Cada mundo tiene los suyos.

Para detenerse a la mitad, use Scripts, Caminos, Detener la caminata, o {mod}+Shift+X.

Con la Caminata segura activada, el siguiente paso solo sale cuando un script manda #ok. Cree un trigger con algo que el juego escribe cuando usted llega a una sala, por ejemplo la lista de salidas, y ponga #ok en los comandos. En un archivo de script queda así:

    #trigger {Exits: *} {#ok}

Un camino se puede llamar desde lo que usted escribe, desde un alias o desde una key."""),

    ("recipes", "Recetas listas", """\
Copie y cambie las palabras por las de su MUD.

Caminar con el teclado numérico (cree una tecla para cada una):
Tecla 8 del teclado numérico: norte
Tecla 2 del teclado numérico: sur
Tecla 4 del teclado numérico: oeste
Tecla 6 del teclado numérico: este
Tecla 5 del teclado numérico: mirar

Saber cuándo le hablan (trigger):
Cuando aparezca: te dice
Comparar: La línea contiene el texto
Sonido: un aviso corto

Recoger lo que dejó el enemigo (trigger):
Cuando aparezca: * está muerto!
Comparar: La línea entera, con comodines
Enviar comandos: coger todo cuerpo

Prepararse con una sola palabra (alias):
Cuando yo escriba: prep
Enviar estos comandos, uno por línea:
    levantarse
    empuñar espada
    ponerse escudo

Beber una poción cuando baje la vida (trigger):
Cuando aparezca: Vida: *
Comparar: La línea entera, con comodines
Enviar comandos:
    #if {%1 < 30} {beber poción}

Esta última usa un comando de script, explicado en "Avanzado: condiciones y tiempo"."""),

    ("scripts_help", "Mi script no funciona", """\
Revise en este orden.

1. ¿Está activado? En la lista, un elemento desactivado termina con la palabra "desactivado". Pulse Espacio para activarlo.
2. ¿Vale para este mundo? Un elemento "solo en" otro mundo no funciona aquí.
3. Para un trigger: {mod}+Shift+T desactiva todos los triggers. Púlselo otra vez para activarlos.
4. Para un trigger: ¿el texto es igual al del juego? Los acentos y la puntuación cuentan. Lo más seguro es esperar a que aparezca el mensaje y pulsar {mod}+T.
5. Con comodines: ¿el patrón coincide con la línea entera? Pruebe un asterisco al principio y al final, o use "La línea contiene el texto".
6. Para un alias: ¿el atajo es la primera palabra de lo que escribió?
7. Para una tecla: el lector de pantalla o el sistema puede estar usándola. Pruebe otra.
8. ¿El MUD entendió? Escriba el comando a mano y vea la respuesta.

Para enviar varios comandos en una línea escrita, hay que activar un separador en Preferencias: doble punto y coma o barra vertical. Un solo punto y coma va directo al MUD."""),

    ("adv_commands", "Avanzado: comandos con #", """\
Los comandos que empiezan con # son el lenguaje de scripts de VipMud. Con ellos el script puede decidir, contar y esperar. No los necesita para lo básico.

Dónde escribirlos:

En las ventanas de alias, trigger y tecla: una línea que empieza con # en el campo de comandos es un comando de script.

En un archivo de texto terminado en .set, importado en Scripts, Importar archivos de VipMud. Es lo mejor para guardar muchos.

En la línea de comandos: solo si activa "Ejecutar los comandos de script (#) escritos" en Preferencias. Lo que cree así vale hasta cerrar el programa.

Los tres tipos, escritos como comandos:

    #alias bb {beber agua de la cantimplora}
    #trigger {*Tienes hambre*} {comer pan}
    #key F5 {mirar}

Las llaves agrupan lo que va junto. Dentro de ellas, el punto y coma separa un comando de otro:

    #alias prep {levantarse;empuñar espada;ponerse escudo}

Atención: en #trigger el patrón tiene que coincidir con la línea entera. Por eso el asterisco al principio y al final."""),

    ("adv_variables", "Avanzado: variables", """\
Una variable es una caja con nombre, donde el script guarda un valor para usarlo después.

#var crea o cambia la variable. Para leer el valor, escriba @ antes del nombre.

Ejemplo: elegir un objetivo una vez y atacarlo varias.

    #var objetivo orco
    #alias objetivo {#var objetivo %1}
    #alias m {matar @objetivo}

Al escribir objetivo lobo, el objetivo pasa a ser lobo. Al escribir m, el MUD recibe "matar lobo".

Para contar, use #math, que hace la cuenta y guarda el resultado:

    #var muertes 0
    #trigger {* está muerto!} {#math muertes {@muertes + 1};#say {Muertes: @muertes}}

#say lee un texto sin enviar nada al MUD.

Los valores se conservan al cerrar el programa. En Scripts, Variables de los scripts, puede ver y cambiar cada uno."""),

    ("adv_logic", "Avanzado: condiciones y tiempo", """\
#if hace algo solo cuando la condición es verdadera. Primero va la condición, después qué hacer y, si quiere, qué hacer en caso contrario.

    #trigger {Vida: *} {#if {%1 < 30} {beber poción}}
    #trigger {Mana: *} {#if {%1 < 20} {meditar} {#say {mana bien}}}

#wait hace una pausa, en segundos, entre un comando y otro:

    #alias descansar {sentarse;#wait 10;levantarse}

#alarm ejecuta algo pasado un tiempo. Con el número negativo, se repite siempre. Si le da un nombre a la alarma, puede detenerla después, con #unalarm y @ antes del nombre:

    #alias guardando {#alarm guardado -300 {guardar}}
    #alias parar {#unalarm @guardado}

Al escribir guardando, el juego se guarda cada 300 segundos. Al escribir parar, la alarma se detiene.

Para detener de una vez todas las alarmas, esperas y envíos: {mod}+Shift+X."""),

    ("adv_output", "Avanzado: sonido, voz y líneas", """\
#play reproduce un sonido de la carpeta de sonidos:

    #trigger {* ha llegado.} {#play {llegada.wav}}

#playloop repite el sonido hasta que se detenga:

    #alias musica {#playloop {tema.mp3}}

#say lee un texto:

    #trigger {*Estás envenenado*} {#say {¡veneno!}}

#gagline oculta la línea que disparó el trigger. Con voice, aparece en la pantalla pero no se lee:

    #trigger {*Un mosquito zumba*} {#gagline}
    #trigger {*El viento sopla*} {#gagline voice}

#sub cambia la línea por otra más corta:

    #trigger {* te dice '*'} {#sub {%1: %2}}"""),

    ("vipmud", "Scripts de VipMud", """\
MUD4all lee los archivos .set de VipMud sin cambios: alias, triggers, teclas, variables, #if, alarmas, #say, #play y casi todos los demás comandos.

Para traer sus scripts:

1. Abra el menú Scripts y elija Importar carpeta de VipMud, la carpeta donde están start.set y las carpetas de los MUDs. Para solo algunos archivos, elija Importar archivos de VipMud.
2. En la lista, Espacio cambia el mundo al que se aplica cada archivo. start.set vale para todos.
3. Pulse Enter. Los archivos se copian, los originales no cambian, y aparece un informe, línea por línea, de lo que funciona y de lo que se ignoró.

En Scripts, Archivos de VipMud, puede activar, desactivar, recargar, abrir en el editor y eliminar cada archivo. Un archivo desactivado solo se carga cuando otro script lo pide (#load).

Por seguridad, #exec dentro de un trigger, que ejecutaría lo que otra persona escribió en el juego, queda bloqueado hasta que lo permita en ese archivo. El texto que viene del juego nunca se convierte en comando de script.

Con "Ejecutar los comandos de script (#) escritos" activado en Preferencias, @nombre se cambia por el valor de la variable y una línea que empieza con > va tal cual al MUD. {mod}+Shift+X detiene alarmas, esperas y el envío de los scripts.

Las teclas del archivo que MUD4all ya usa se quedan con MUD4all; el informe dice cuáles."""),

    ("share", "Compartir scripts", """\
Para dar sus scripts a un amigo:

1. Abra el menú Scripts y elija Exportar scripts y sonidos.
2. Marque lo que va: alias, triggers con sus sonidos, teclas.
3. Guarde el archivo .zip y envíelo.

Para recibirlos:

1. Abra el menú Scripts y elija Importar scripts y sonidos.
2. Lea la lista: muestra lo que cada elemento envía al MUD.
3. Elija para qué mundo es y confirme.

Importe solo de quien confíe. Los sonidos del paquete nunca reemplazan los suyos."""),

    ("sounds", "Sonidos y sonidos del MUD", """\
En el menú Sonidos están silenciar, el volumen de los efectos y el de la música.

{alt}+PageUp y {alt}+PageDown cambian el volumen de la música.
{mod}+Shift+M detiene la música.
{mod}+Shift+S detiene todos los sonidos.

Algunos MUDs envían sonidos solos. Eso viene activado en los mundos guardados, y se desactiva en Conexión, Mundos, Editar.

Los archivos van en la carpeta de sonidos del mundo. En Sonidos, Sonidos pedidos por el MUD, se ve cuáles faltan. Si el MUD dice de dónde descargarlos, el programa pregunta antes.

Para sus propios sonidos, vea "Triggers: sonidos"."""),

    ("shortcuts", "Atajos de teclado", """\
Enter: envía el comando.
Shift+Enter: nueva línea en el comando.
Flecha arriba o abajo: comandos anteriores.
Tab: alterna entre el texto del juego y la línea de comandos.
Ctrl: calla la voz.
{mod}+Shift+F: activa y desactiva la voz.
{mod}+Shift+P: deja de hablar al instante.
{alt}+1 a {alt}+9: repite las últimas líneas.
{mod}+Shift+Flecha arriba o abajo: voz más rápida o más lenta.
{mod}+Shift+V: tipos de voz.
{mod}+Shift+C: mundos.
{mod}+Shift+R: conexión rápida.
{mod}+R: reconectar.
{mod}+1 a {mod}+9: va a la pestaña.
{mod}+W: cierra la pestaña.
{mod}+F: busca un texto en la pantalla.
{mod}+L: limpia la ventana.
{word}+Espacio: completa la palabra.
{word}+Shift+Espacio: guarda la palabra del cursor.
{mod}+T: nuevo trigger con la última línea.
{mod}+Shift+T: activa y desactiva los triggers.
{mod}+Shift+X: detiene los scripts de VipMud.
{mod}+Shift+M: detiene la música.
{mod}+Shift+S: detiene los sonidos.
{mod} con + o -: agranda o reduce el texto.
{mod}+Shift+H: esta ayuda.
{mod}+Q: salir."""),

    ("logs", "Registros", """\
MUD4all guarda en archivos de texto todo lo que aparece en el juego, en una carpeta por mundo. La contraseña no se guarda.

En el menú Registros puede buscar un texto en la pantalla ({mod}+F), activar y desactivar la grabación del mundo, abrir el registro actual y las carpetas, y ajustar cuánto tiempo se conservan."""),

    ("appearance", "Apariencia e idioma", """\
En el menú Ver: codificación, colores del MUD, fuente, tamaño del texto, tema claro u oscuro, ignorar líneas en blanco, ajuste de líneas largas y limpiar la ventana.

Ignorar líneas en blanco viene activado: las líneas vacías no aparecen, y el lector de pantalla recorre el texto sin detenerse en ellas.

Si los acentos aparecen mal, cambie la codificación.

El idioma (Português, Español o English) está en Preferencias, en el menú Inicio (en macOS, en el menú MUD4all)."""),

    ("problems", "Si algo sale mal", """\
El programa no habla: compruebe que la voz esté activada ({mod}+Shift+F) y pruebe otro motor en el menú Voz. En macOS, para hablar con VoiceOver, abra la Utilidad VoiceOver y permita que se controle con AppleScript.

No conecta: revise la dirección y el puerto del mundo.

Un alias, trigger o tecla no funciona: vea "Mi script no funciona".

Para informar un problema, abra una incidencia en https://github.com/victorabda/mud4all/issues indicando su sistema, el lector de pantalla y lo que pasó."""),
]
