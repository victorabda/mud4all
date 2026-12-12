<p align="center"><img src="../media/social-preview.png" alt="MUD4all, cliente MUD. Accesible con lector de pantalla. Windows, macOS y Linux." width="720"></p>

# MUD4all

[Português](../README.md) · [English](README-en.md) · **Español**

**Cliente de MUD gratuito, hecho para quien juega con lector de pantalla.**
Funciona en Windows, macOS y Linux, en Português, Español y English, y todo se puede hacer con el teclado.

## Descargar la versión 0.2.0

| Su sistema | Instalador |
| --- | --- |
| Windows 10 y 11 (64 bits) | [Descargar para Windows 10 y 11](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win.exe) |
| Windows 7 y 8 (64 bits) | [Descargar para Windows 7 y 8](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win-Legacy.exe) (experimental) |
| Windows de 32 bits | [Descargar para Windows 32 bits](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win-Legacy-32.exe) (experimental) |
| macOS con Apple Silicon (M1 o más nuevo) | [Descargar para macOS Apple Silicon](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-macOS.dmg) |
| macOS con procesador Intel | [Descargar para macOS Intel](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-macOS-Intel.dmg) (experimental) |
| Debian y Ubuntu | [Descargar para Linux (.deb)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.deb) |
| Debian y Ubuntu en ARM | [Descargar para Linux ARM (.deb)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux-ARM.deb) |
| Fedora | [Descargar para Fedora (.rpm)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.rpm) (experimental) |
| Fedora en ARM | [Descargar para Fedora ARM (.rpm)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux-ARM.rpm) (experimental) |
| Otras distribuciones | [Descargar para Linux (AppImage)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.AppImage) (experimental) |

Los marcados como experimentales se han probado poco. Vea [cómo instalar](#instalación) o
[todas las versiones](https://github.com/victorabda/mud4all/releases).

> Creación y desarrollo: Victor Augusto Borges Dias de Almeida · Un proyecto BrMUD Engine

## Índice

- [Qué hace](#qué-hace)
- [TormentaMUD](#tormentamud)
- [Instalación](#instalación)
- [Primeros pasos](#primeros-pasos)
- [Cómo usar MUD4all](#cómo-usar-mud4all)
- [Atajos de teclado](#atajos-de-teclado)
- [Modo terminal](#modo-terminal)
- [Dónde están sus archivos](#dónde-están-sus-archivos)
- [Pruébelo y cuéntenos](#pruébelo-y-cuéntenos)
- [Para desarrolladores](#para-desarrolladores)
- [Licencia](#licencia)

## Qué hace

- **Lee el juego** con su lector de pantalla (VoiceOver, NVDA, JAWS u Orca) o con la voz del sistema, con la voz
  y la velocidad que elija, incluso una distinta para cada MUD.
- **Guarda sus mundos** y entra solo con su personaje. Cada mundo se abre en una pestaña.
- **Alias, triggers, teclas y sonidos** creados en ventanas, sin programar.
- **Anda varios pasos de una vez** (speedwalk): `.3n2e`, o un camino grabado, de ida y vuelta.
- **Completa las palabras** que usted empieza a escribir, con los nombres que aparecieron en el juego.
- **Reconecta solo** cuando se cae la conexión.
- **Tiene ayuda dentro del programa**, en el menú Ayuda, y avisa cuando sale una versión nueva.
- **Guarda registros** de todo lo que pasó en el juego, en archivos de texto fáciles de abrir.
- **Se adapta a su visión:** tema claro u oscuro, colores del MUD, fuente y tamaño del texto.

## TormentaMUD

[TormentaMUD](https://tormentamud.com.br/) es un mundo en línea que se juega con texto, en portugués, ambientado en
Tormenta, un juego de rol brasileño: usted explora Arton, lucha, vive aventuras y juega con otras personas. Es un
proyecto de BrMUD Engine, y ya viene en la lista de mundos de MUD4all.

- **16 razas y 15 clases** para crear su personaje.
- **200 niveles** y renacimiento (remort), con bonificaciones permanentes.
- **29 reinos y territorios** para explorar, con cientos de áreas.
- **Habilidades y hechizos**, con nueve escuelas de magia.
- **Para jugar en grupo:** grupos, clanes con guerras entre ellos, arena y canales de conversación.
- **Mundo persistente:** tiendas, banco, subastas, casas, monturas, mascotas y clima.

Conozca el juego en **[tormentamud.com.br](https://tormentamud.com.br/)** (en portugués). Para jugar, elija
TormentaMUD en la lista de mundos de MUD4all, o conéctese a `play.brmud.com.br`, puerto `4000`.

## Instalación

Descargue el **instalador** de su sistema.

| Su sistema | Instalador |
| --- | --- |
| Windows 10 u 11 (64 bits) | [Windows](#windows-con-el-instalador) (recomendado) |
| Windows 7 u 8, o Windows de 32 bits | [Windows antiguo](#windows-7-8-y-32-bits-con-el-instalador) (experimental) |
| macOS con Apple Silicon (M1 o más nuevo) | [macOS](#macos-con-el-instalador) |
| macOS con procesador Intel | [macOS](#macos-con-el-instalador) (experimental) |
| Debian 12, Ubuntu 24.04 o más nuevos | [Paquete deb](#linux-con-el-paquete-deb) |

"Experimental" quiere decir que el instalador es nuevo y se ha probado poco. Si algo falla,
[cuéntenos qué pasó](https://github.com/victorabda/mud4all/issues).

En otras distribuciones Linux, o para ejecutar el código, vea cómo
[instalar desde el código fuente](README-devs-es.md#instalar-desde-el-código-fuente).

### Windows con el instalador

Para Windows 10 u 11 de 64 bits.

1. Abra la [página de la versión más reciente](https://github.com/victorabda/mud4all/releases/latest) y, en
   **Assets**, descargue el archivo terminado en `-Win.exe`, como `MUD4all-0.2.0-Win.exe`.
2. Abra el archivo descargado.
3. Si Windows muestra "Windows protegió su PC", elija **Más información** y después **Ejecutar de todas formas**.
   El aviso aparece porque el instalador todavía no tiene firma digital. Descargue MUD4all solo de la página de
   arriba.
4. Elija el idioma, acepte la licencia y siga hasta el final. Puede crear un acceso directo en el escritorio.

No hace falta contraseña de administrador. Después, abra MUD4all desde el menú Inicio.

NVDA, JAWS y las voces SAPI 5 funcionan directamente. El Narrador no tiene integración: lee los menús y campos,
y el texto del MUD sale por la voz SAPI 5.

**Actualizar:** descargue el instalador de la versión nueva y ejecútelo encima. Sus mundos y ajustes se
conservan. El programa avisa cuando sale una versión nueva.

**Desinstalar:** en **Configuración > Aplicaciones**, elija MUD4all y **Desinstalar**. Al final pregunta si borra
también sus mundos, contraseñas, scripts, sonidos y registros. Responda **No** si piensa volver a instalar: siguen
en la [carpeta de sus archivos](#dónde-están-sus-archivos).

### Windows 7, 8 y 32 bits con el instalador

Experimental. En la [página de la versión más reciente](https://github.com/victorabda/mud4all/releases/latest), en **Assets**, elija:

- Windows 7 u 8 de 64 bits: el archivo terminado en `-Win-Legacy.exe`.
- Windows de 32 bits (7, 8 o 10): el archivo terminado en `-Win-Legacy-32.exe`.

Después siga los pasos de [Windows con el instalador](#windows-con-el-instalador). En Windows 7, instale antes las
actualizaciones KB2533623 y KB2999226. Quien use NVDA en Windows 7 necesita una versión anterior a la 2024.1.

### macOS con el instalador

Hay un archivo para cada procesador; el de Intel es experimental. Para saber el suyo, abra el menú Apple > **Acerca de este Mac**:
si el chip es de Apple (M1 o más nuevo), es Apple Silicon; si el procesador es Intel, es Intel.

1. En la [página de la versión más reciente](https://github.com/victorabda/mud4all/releases/latest), en **Assets**, descargue el archivo terminado en
   `-macOS.dmg` o `-macOS-Intel.dmg`.
2. Abra el archivo y arrastre MUD4all a la carpeta **Aplicaciones**.
3. Abra MUD4all. macOS avisará de que no pudo verificar el programa, porque no tiene la firma de Apple. Cierre el
   aviso.
4. Abra **Ajustes del Sistema > Privacidad y seguridad**, baje hasta el aviso sobre MUD4all y elija
   **Abrir igualmente**. Solo hace falta la primera vez.
5. Para hablar con VoiceOver, abra la Utilidad VoiceOver, vaya a General y marque "Permitir que VoiceOver se
   controle con AppleScript". Si macOS pregunta si MUD4all puede controlar VoiceOver, permítalo.

Para usar los diálogos solo con el teclado, sin VoiceOver, active "Navegación con teclado" en Ajustes del Sistema >
Teclado.

**Actualizar:** descargue el `.dmg` nuevo y arrástrelo encima. **Desinstalar:** mueva MUD4all a la Papelera.

### Linux con el paquete deb

Para Debian 12, Ubuntu 24.04 o más nuevos (y derivados), de 64 bits. Hay un archivo para cada procesador: el
terminado en `-Linux.deb` es para Intel y AMD (`amd64`); el terminado en `-Linux-ARM.deb`, para ARM (`arm64`). El comando
`dpkg --print-architecture` indica cuál es el suyo.

1. En la [página de la versión más reciente](https://github.com/victorabda/mud4all/releases/latest), en **Assets**, descargue el archivo terminado en `.deb`.
2. En la terminal, entre en la carpeta donde lo descargó y ejecute:

```bash
sudo apt install ./MUD4all-*.deb
```

3. Abra MUD4all desde el menú de aplicaciones, o escriba `mud4all` en la terminal.

En Linux, Orca no aparece como motor de voz: Orca y MUD4all usan speech-dispatcher. En
**Voz > Motor de voz**, además de la voz predeterminada del sistema, aparece cada sintetizador instalado (eSpeak NG,
RHVoice, Piper...). Después de instalar un sintetizador nuevo, cierre la sesión y vuelva a entrar.

`apt` instala también lo que falte, incluida la voz. **Actualizar:** instale el `.deb` nuevo de la misma forma.
**Desinstalar:**

```bash
sudo apt remove mud4all
```

### Linux con el paquete rpm (Fedora)

Experimental: la voz todavía no se ha probado en un Fedora real. Descargue el archivo terminado en `-Linux.rpm` (Intel y AMD) o `-Linux-ARM.rpm` (ARM) y, en su carpeta, ejecute:

```bash
sudo dnf install ./MUD4all-*.rpm
```

**Actualizar:** instale el `.rpm` nuevo de la misma forma. **Desinstalar:**

```bash
sudo dnf remove mud4all
```

### Linux con el AppImage

Experimental, solo para Intel y AMD. Es un único archivo que funciona sin instalar, para distribuciones sin paquete propio. Usa el GTK 3 y el speech-dispatcher de su sistema. Descargue el archivo terminado en `.AppImage` y, en su carpeta, ejecute:

```bash
chmod +x MUD4all-*.AppImage
```

```bash
./MUD4all-*.AppImage
```

Para borrarlo, basta con eliminar el archivo. Si se queja de FUSE, ejecútelo con `--appimage-extract-and-run`.

### Si algo sale mal

| Qué pasa | Qué hacer |
| --- | --- |
| Windows bloquea el instalador | Elija **Más información** y después **Ejecutar de todas formas**. |
| El programa no habla con VoiceOver | Marque la opción de AppleScript, en la sección [macOS](#macos-con-el-instalador). |

## Primeros pasos

1. Abra el programa: desde el menú Inicio si usó el instalador, o como se muestra en la
   [instalación desde el código](README-devs-es.md#instalar-desde-el-código-fuente).
2. Abra **Conexión > Mundos** (Ctrl+Shift+C; en macOS, Cmd+Shift+C).
3. La lista ya trae TormentaMUD, un MUD brasileño. Elíjalo y pulse **Conectar**, o cree su propio mundo.
4. Escriba los comandos en la línea de abajo y pulse Enter. Use Tab para ir al texto del juego y volver.
5. Para callar la voz al instante, pulse Ctrl.

## Cómo usar MUD4all

### Mundos

En **Conexión > Mundos** puede crear, editar, eliminar y conectar mundos. Cada mundo tiene nombre, dirección y
puerto y, si quiere, personaje, contraseña, el texto que usa el MUD para pedir el nombre, una espera antes de
entrar y comandos para enviar después de entrar. Con **Definir como predeterminado**, el mundo se conecta solo al
abrir el programa. Para conectar sin guardar, use **Conexión rápida** (Cmd/Ctrl+Shift+R). Si le gusta el mundo, **Conexión >
Guardar mundo** abre el formulario ya rellenado para que lo revise y lo guarde.

El inicio de sesión automático espera a que el MUD pida el nombre, envía la contraseña cuando la pide (o cuando
el servidor apaga el eco) y manda los comandos 2 segundos después.

> La contraseña se guarda en texto simple en el archivo `worlds.json`, que solo su usuario puede leer.

### Reconexión automática

**Conexión > Reconectar automáticamente** viene activado. Si se cae la conexión, MUD4all avisa y lo intenta de
nuevo a los 10, 30 y 60 segundos y, si ninguno funciona, deja de intentarlo. Con el inicio de sesión guardado en el
mundo, entra solo.

No reconecta cuando usted elige **Desconectar** o sale del juego con `quit`, `sair`, `salir`, `logout` o la
opción `0` del menú. **Desconectar** también cancela una reconexión en curso.

### Ayuda y versiones nuevas

**Ayuda > Cómo usar MUD4all** (Cmd/Ctrl+Shift+H) abre la ayuda dentro del programa: elija el tema con las flechas
y pulse Enter para leer, o escriba una palabra en **Buscar en la ayuda**. Hay lecciones paso a paso de alias,
triggers, teclas y comandos de script. En las ventanas de scripts, el botón **Ayuda** (o el mismo atajo) abre
directamente la lección adecuada.

Al abrirse, el programa consulta GitHub y avisa si hay una versión nueva. No descarga ni instala nada solo. Use
**Ayuda > Buscar una versión nueva** para consultar al momento, o desmarque **Avisar de versiones nuevas al
abrir**.

### Pestañas

Cada mundo se abre en su propia pestaña. Si el mundo ya está abierto, el programa solo va a su pestaña. Solo la
pestaña activa habla. Las demás guardan el texto y ganan un `*` en el nombre. Al cambiar de pestaña, el programa
dice el número, el nombre y si el mundo está conectado.

### Voz

- **Voz > Dejar de hablar ahora** (Cmd/Ctrl+Shift+P) calla la voz y vacía la cola. Pulsar solo Ctrl también la calla.
- **Voz > Voz del MUD activada/desactivada** (Numpad * o Cmd/Ctrl+Shift+F) activa y desactiva la lectura del
  texto del MUD.
- **Releer las últimas líneas:** Alt+1 (en macOS, Option+1) lee la última línea recibida, Alt+2 la penúltima, hasta
  Alt+9. Vale para la pestaña actual, incluso con la voz del MUD desactivada.
- **Motor de voz, Voz y Velocidad** ajustan la voz del texto del MUD. Las voces aparecen separadas en Portugués,
  Inglés y Español, con hasta 20 en cada una.
- **Tipos de voz** (Cmd/Ctrl+Shift+V) configura cada tipo de voz. La revisión de la salida queda con el lector de
  pantalla de forma predeterminada, igual que el eco de lo que escribe.
- Con **VoiceOver**, que corta un texto cuando llega otro, cada texto del MUD espera a que termine el anterior, y
  la **Velocidad** le dice a MUD4all a qué velocidad lee VoiceOver: si los textos se cortan, bájela; si tardan en
  empezar, súbala. Desactivar la voz del MUD (Cmd+Shift+F o el * del teclado numérico) la calla al instante.
- Para que MUD4all hable con VoiceOver, marque **Utilidad VoiceOver > General > Permitir que VoiceOver se controle
  con AppleScript**. Sin eso, MUD4all avisa en una ventana.
- **Leer prompt** decide si se lee el prompt marcado por el MUD. Solo el texto que el MUD termina con EOR o GA cuenta como prompt; el resto se lee con normalidad, incluso sin salto de línea.
- **Líneas silenciadas** admite patrones como `* te saluda.`, con la acción "No decir" o "No decir ni mostrar".
  Comodines: `*` cualquier texto, `?` un carácter, `#` un dígito, `%` una letra, `[abc]` y `[!abc]`.
- El **motor de voz** vale para todo el programa. Si el lector elegido no está abierto, MUD4all usa el automático
  hasta que vuelva.
- Los demás cambios (voz, velocidad, modo, leer prompt) con un mundo guardado en la pestaña activa se guardan solo
  en él. El primer elemento del menú Voz muestra de quién son los ajustes, y **Volver a la voz predeterminada en
  este mundo** los deshace.

### Scripts

En el menú **Scripts** puede crear alias, triggers y teclas. Cada uno puede valer para todos los mundos o solo
para el mundo de la pestaña, y se puede desactivar sin borrarlo. Si uno del mundo y uno global tienen el mismo
nombre, vale el del mundo. Para crear uno solo de un mundo, el mundo tiene que estar guardado.

En las listas de alias, triggers y teclas se puede hacer todo con el teclado:

| Tecla (en macOS, Cmd en lugar de Ctrl) | Acción |
| --- | --- |
| Ctrl+N | Crea uno nuevo |
| Enter | Edita |
| Ctrl+D | Duplica |
| Espacio | Activa o desactiva |
| Delete | Elimina, después de confirmar |
| Esc | Cierra |

#### Separador de comandos

Lo que escribe llega al MUD exactamente como está, incluido el `;` de los alias del propio MUD. Para enviar
varios comandos en una línea, elija en **Preferencias** el separador `;;` o `|`:

```
levantarse;;coger espada;;mirar
```

Con el separador activado, empiece la línea con `\` para enviarla tal cual. La misma opción está en el menú
**Scripts > Separar comandos** (Desactivado, `;;` o `|`).

#### Alias

Un alias es un atajo para uno o varios comandos.

1. Abra **Scripts > Alias** y elija **Nuevo**.
2. En **Cuando yo escriba**, escriba el atajo, por ejemplo `bb`.
3. En **Enviar estos comandos**, escriba uno por línea.
4. Guarde.

`%1` es la primera palabra escrita después del atajo, `%2` la segunda, y `%0` es todo.

| Alias | Comando | Usted escribe | El MUD recibe |
| --- | --- | --- | --- |
| `k` | `matar %1` | `k orco` | `matar orco` |
| `gr` | `decir grupo %0` | `gr vamos al norte` | `decir grupo vamos al norte` |

#### Triggers

Un trigger hace algo solo cuando aparece un texto en el juego.

1. Abra **Scripts > Triggers** y elija **Nuevo**.
2. En **Cuando aparezca**, escriba el texto, por ejemplo `Tienes hambre`.
3. En **Comparar**, elija **La línea contiene el texto** o **La línea entera, con comodines**.
4. Diga qué hacer: enviar comandos, reproducir un sonido, decir otro texto, no leer la línea u ocultarla.
5. Guarde.

Con comodines, `*` es cualquier texto, `#` un dígito y `?` un carácter. Lo que atrape cada `*` queda en `%1`,
`%2`: con `* llegó del norte.` y el comando `mirar %1`, la línea "Un orco llegó del norte." envía
`mirar Un orco`.

**Ctrl+Shift+T** desactiva y reactiva todos los triggers. Un trigger que se dispara sin parar se desactiva solo,
con un aviso.

#### Sonidos

En el trigger, use **Elegir sonido** y **Escuchar**, y ajuste el volumen. El archivo se copia a la carpeta de
MUD4all, así que el trigger sigue funcionando si se mueve el original. Para variar, tenga archivos numerados
(`espada1.wav`, `espada2.wav`) y marque **Sortear entre los archivos numerados**.

El trigger también puede:

- **Repetir hasta que lo detenga:** el sonido se repite sin fin, hasta que usted pare los sonidos o lo haga otro
  trigger.
- **Reproducir como música de fondo:** una música por pestaña, con el volumen de la música. Pedir la misma música
  otra vez no la reinicia.
- **Apagar los sonidos que estén sonando:** por ejemplo, cuando aparezca "El combate terminó".

**Scripts > Nuevo trigger con la última línea** (Ctrl+T) abre un trigger con la última línea recibida ya escrita:
solo hay que elegir el sonido y guardar.

En el menú **Sonidos**:

| Elemento | Atajo |
| --- | --- |
| Silenciar los sonidos | |
| Volumen de los efectos | |
| Volumen de la música (empieza en 50 %, para no tapar la voz) | Alt+PageUp y Alt+PageDown (en macOS, Option) |
| Parar la música | Ctrl+Shift+M |
| Parar los sonidos | Ctrl+Shift+S |
| Sonidos de las pestañas en segundo plano | |
| Abrir la carpeta de sonidos | |
| Sonidos pedidos por el MUD | |

La música de una pestaña en segundo plano queda muda y vuelve cuando elige la pestaña.

#### Sonidos enviados por el MUD

Algunos MUDs reproducen sonidos solos, por GMCP o MSP. Eso viene activado en todos los mundos guardados. Para
desactivarlo en uno, desmarque **Reproducir los sonidos enviados por el MUD** en **Conexión > Mundos > Editar**.

- Los archivos van en la carpeta de sonidos del mundo (`sounds/<nombre del mundo>`). Muchos MUDs ofrecen un
  paquete de sonidos para descargar: cópielo en esa carpeta.
- **Sonidos > Sonidos pedidos por el MUD** muestra los últimos pedidos y dice qué archivos faltan.
- La música MIDI no suena: conviértala a OGG o MP3 y déjela con el mismo nombre.
- **Descargar los sonidos que faltan:** si el MUD dice de dónde descargarlos, MUD4all pregunta la primera vez
  (usted ve la dirección) y guarda la respuesta. Puede cambiarlo a **Siempre** o **Nunca** en los datos del mundo.
- Las líneas como `!!SOUND(trueno.wav)` nunca aparecen ni se leen. Si aparecen en medio del mensaje de un jugador,
  son texto normal y no reproducen nada.

#### Pasar scripts y sonidos a otro jugador

**Scripts > Exportar scripts y sonidos** crea un archivo `.zip` con los alias, triggers y teclas elegidos y los
sonidos de los triggers. **Scripts > Importar scripts y sonidos** muestra lo que cada elemento envía al MUD antes
de guardar nada: importe solo paquetes de quien confíe. Los sonidos del paquete nunca reemplazan los suyos.

#### Scripts de VipMud

MUD4all lee los archivos `.set` de VipMud sin cambios: alias, triggers, teclas, variables, `#if`, alarmas, `#say`,
`#play` y casi todos los demás comandos del manual.

1. Abra **Scripts > Importar carpeta de VipMud** y elija la carpeta donde están `start.set` y las carpetas de los
   MUDs. Para solo algunos archivos, use **Scripts > Importar archivos de VipMud**.
2. En la lista, cada archivo muestra para qué mundo vale. Espacio lo cambia. `start.set` vale para todos; un
   archivo en la carpeta de un MUD vale para el mundo del mismo nombre.
3. Pulse Enter. Los archivos se copian (los originales no cambian) y aparece un informe, línea por línea, de lo
   que funciona y de lo que se ignoró. Si hay una carpeta `Sounds` cerca, el programa ofrece copiar los sonidos.

En **Scripts > Archivos de VipMud** puede activar, desactivar, recargar, abrir en el editor y eliminar cada
archivo. Un archivo desactivado solo se carga cuando otro script lo pide, con `#load`. En **Scripts > Variables de
los scripts** puede ver y cambiar las variables; los valores se conservan de una sesión a otra.

Cuidados que MUD4all tiene por usted:

- El texto que viene del juego nunca se convierte en comando de script, aunque tenga `#`, `{` o `;`.
- `#exec` dentro de un trigger, que ejecutaría lo que otra persona escribió en el juego, queda bloqueado hasta que
  lo permita en ese archivo.
- Las teclas del archivo que MUD4all ya usa (como Ctrl+1 a 9) se quedan con MUD4all; el informe dice cuáles.
- Los scripts envían como máximo 20 comandos por segundo, para que el MUD no lo desconecte.
- **Scripts > Detener scripts** (Ctrl+Shift+X) detiene alarmas, esperas, `#gagon`, el envío y la caminata.

Los comandos `#` escritos en la línea de comandos solo funcionan con **Preferencias > Ejecutar los comandos de
script (#) escritos**. Sin esa opción, lo que escribe va directo al MUD. Lo que cree así (un `#alias`, por
ejemplo) vale hasta cerrar el programa. Con la opción activada, `@nombre` en la línea escrita se cambia por el
valor de la variable (antes de buscar el alias), y una línea que empieza con `>` va tal cual al MUD, sin alias ni
variables; esto vale también en el modo terminal. En las ventanas de alias, trigger y tecla, una línea que
empieza con `#` también es script, y `@nombre` se cambia por el valor de la variable cuando existe.

#### Teclas

Una tecla (key) envía comandos cuando usted la pulsa.

1. Abra **Scripts > Teclas** y elija **Nuevo**.
2. En el campo **Pulse la tecla**, que ya tiene el cursor, pulse la tecla o la combinación. `Tab` pasa al campo
   siguiente. Si prefiere, elija la tecla en la lista. En macOS, las teclas F pueden necesitar también la tecla `fn`.
3. Escriba los comandos, uno por línea, y guarde.

Las teclas de función y las del teclado numérico funcionan solas; las letras, los números y las flechas necesitan
Ctrl o Alt. Los atajos que el programa ya usa se rechazan. NVDA y JAWS usan el teclado numérico: si una tecla no
responde, elija otra.

### Completar palabras

Escriba el comienzo de una palabra y pulse **Ctrl+Espacio** (en macOS, **Option+Espacio**). Si el juego habló de un
Garmok, `matar ga` se convierte en `matar Garmok`, y el programa dice la palabra. Púlselo otra vez para la
siguiente; después de la última, vuelve lo que usted había escrito.

- La búsqueda empieza por las palabras que usted guardó y después mira el texto del juego, del más nuevo al más
  antiguo.
- Los acentos y las mayúsculas no importan.
- **Ctrl+Shift+Espacio** (en macOS, Option+Shift+Espacio) guarda la palabra del cursor, en la salida o en la línea
  de comandos. Para guardar una frase, selecciónela antes.
- **Scripts > Palabras guardadas** muestra la lista de cada mundo, para agregar, cambiar y borrar.

### Caminos (speedwalk)

**Escritura corta:** empiece la línea con un punto y escriba las direcciones con la cantidad. `.3n2e` anda tres
veces al norte y dos al este; `..3n2e` hace el regreso (`w`, `w`, `s`, `s`, `s`). Las direcciones son las del
inglés: `n`, `s`, `e`, `w`, `u`, `d`, `ne`, `nw`, `se` y `sw`. Hace falta al menos un número; sin él, la línea va
normalmente al MUD.

**Caminos grabados:**

1. Elija **Scripts > Caminos > Empezar a grabar**.
2. Ande normalmente, escribiendo o usando sus teclas. **Borrar el último paso** deshace un error.
3. Elija **Terminar la grabación** y póngale un nombre de una palabra, por ejemplo `templo`. Puede quitar las
   idas y vueltas inútiles y guardar solo las direcciones.
4. Escriba `.templo` para ir y `..templo` para volver.

El regreso solo funciona si todos los pasos son direcciones: un camino con `abrir puerta` va, pero no vuelve. En
**Mis caminos** puede ver, cambiar, crear y borrar caminos. Cada mundo tiene los suyos.

- **Detener:** Scripts > Caminos > Detener la caminata, o Ctrl+Shift+X. También se puede pausar y continuar.
- **Caminata segura:** el siguiente paso solo sale cuando un script manda `#ok`. Cree un trigger con algo que el
  juego escribe cuando usted llega a una sala (la lista de salidas, por ejemplo) y ponga `#ok` en los comandos.
- Un camino se puede llamar desde lo que usted escribe, desde un alias o desde una tecla. Un trigger de las
  ventanas no llama un camino directamente, para que otro jugador no pueda mover su personaje.

### Registros

Todo lo que aparece en la salida se guarda en `logs/<nombre del mundo>/AAAA-MM-DD-HHMMSS-<personaje>.txt`, dentro
de la [carpeta de sus archivos](#dónde-están-sus-archivos). En el menú **Registros**:

- **Buscar en la pantalla**, **Buscar anterior** y **Buscar siguiente:** vea
  [Buscar en la pantalla](#buscar-en-la-pantalla).
- **Grabar registro de este mundo:** activa y desactiva el registro del mundo de la pestaña. Empieza activado.
- **Abrir el registro actual**, **Abrir la carpeta de registros de este mundo** y **Abrir la carpeta de todos los
  registros:** los abren en Finder, en el Explorador de archivos o en el gestor de archivos de Linux.
- **Opciones de los registros:** lleva a Preferencias, con los ajustes que valen para todos los mundos:

| Opción | Predeterminado | Qué hace |
| --- | --- | --- |
| Tamaño máximo de cada archivo | 5 MB | Al llegar al límite, el registro sigue en otro archivo |
| Límite por mundo | 200 MB | Pasado el límite, se borran los registros más antiguos de ese mundo |
| Borrar registros de más de | Nunca | Borra por antigüedad (7, 30, 90 o 365 días) |
| Grabar la fecha y la hora en cada línea | Desactivado | Pone `[09/12/2026 15:30:05]` al principio de cada línea |

Al cambiar el nombre de un mundo, sus registros pasan a la carpeta con el nombre nuevo.

La limpieza solo borra archivos con el nombre que crea MUD4all: para conservar un registro, cámbiele el nombre o
muévalo. La contraseña del mundo no se guarda. Las líneas silenciadas con "No decir ni mostrar" tampoco.

### Buscar en la pantalla

**Ctrl+F** pregunta qué buscar y lleva el cursor de la salida a la línea más reciente con ese texto, que se lee.
**F3** sigue hacia arriba y **Shift+F3** vuelve hacia abajo (en macOS, Cmd+G y Cmd+Shift+G, sin necesitar la tecla
`fn`). Las mayúsculas y los acentos no importan. Los tres también están en el menú Registros. **Tab** vuelve a la
línea de comandos.

### Apariencia (menú Ver)

- **Codificación:** Automático (predeterminado), ISO-8859-1 o UTF-8. Vale al instante, incluso conectado.
- **Colores del MUD:** desactivados de forma predeterminada.
- **Fuente:** la predeterminada (Consolas en Windows, Andale Mono en macOS, Monospace en Linux) o una de las
  fuentes monoespaciadas instaladas. Vale para todas las pestañas y mundos.
- **Tamaño del texto:** Predeterminado (12 puntos), Aumentar (Cmd/Ctrl +) o Disminuir (Cmd/Ctrl -), de 10 a 24
  puntos. Vale para todas las pestañas y mundos.
- **Tema:** Oscuro (predeterminado) o Claro.
- **Ignorar líneas en blanco:** activado de forma predeterminada. Las líneas vacías que envía el MUD no aparecen en
  la pantalla ni en el registro, y el lector de pantalla recorre el texto sin detenerse en ellas.
- **Ajustar líneas largas:** activado de forma predeterminada. Desactívelo para ver mapas ASCII sin cortes.
- **Limpiar la ventana** (Cmd/Ctrl+L): borra el texto de la pestaña actual. El registro no cambia.

### Idioma

En **Preferencias** (en macOS, en el menú MUD4all, con Cmd+coma; en Windows y Linux, en el menú Inicio) puede
elegir Português, Español, English o Automático, que sigue el idioma del sistema. Los menús cambian al instante.
La misma ventana tiene el tamaño del texto y la opción de desactivar el atajo `*` del teclado numérico. Los menús
del propio macOS (Window, Hide, Quit) cambian al volver a abrir el programa.

## Atajos de teclado

En macOS, donde dice Ctrl use Cmd.

| Atajo | Acción |
| --- | --- |
| Enter | Envía el comando |
| Shift+Enter | Nueva línea en la línea de comandos (cada línea es un comando) |
| Flecha arriba / abajo | Historial de comandos |
| Tab o Shift+Tab | Alterna entre la salida y la línea de comandos |
| Ctrl | Calla la voz |
| Numpad * o Ctrl+Shift+F | Activa y desactiva la voz del texto del MUD |
| Ctrl+Shift+P | Deja de hablar al instante |
| Alt+1 a Alt+9 (en macOS, Option) | Lee otra vez una línea recibida: 1 es la última, 2 la penúltima, hasta la novena |
| Ctrl+Shift+Flecha arriba / abajo | Voz más rápida / más lenta |
| Ctrl+Shift+V | Tipos de voz |
| Ctrl+Shift+C | Mundos |
| Ctrl+Shift+R | Conexión rápida |
| Ctrl+R | Reconecta el mundo de la pestaña |
| Ctrl+Shift+H | Ayuda |
| Ctrl+1 a Ctrl+9 | Va a la pestaña 1 a 9 |
| Ctrl+W | Cierra la pestaña |
| Ctrl+L | Limpia el texto de la ventana |
| Ctrl+F | Busca en el texto de la salida, del más reciente al más antiguo |
| F3 o Ctrl+G | Encuentra la coincidencia anterior (más arriba) |
| Shift+F3 o Ctrl+Shift+G | Encuentra la coincidencia siguiente (más abajo) |
| Ctrl+Shift+T | Activa y desactiva los triggers |
| Ctrl+T | Nuevo trigger con la última línea recibida |
| Ctrl+Espacio (en macOS, Option) | Completa la palabra |
| Ctrl+Shift+Espacio (en macOS, Option+Shift) | Guarda la palabra del cursor |
| Ctrl+Shift+X | Detiene los scripts de VipMud (alarmas, esperas y envío) y la caminata |
| Ctrl+Shift+M | Para la música |
| Ctrl+Shift+S | Para todos los sonidos |
| Alt+PageUp / Alt+PageDown (en macOS, Option) | Música más alta / más baja |
| Ctrl + y Ctrl - | Agranda y reduce el texto |
| Ctrl+coma | Preferencias (macOS) |
| Ctrl+Q | Salir |

## Lo que el MUD sabe sobre su programa

Al conectar, MUD4all le dice al MUD el nombre del cliente, que incluye el sistema y el procesador (un MUD con
GMCP también recibe la versión). **Acerca de** muestra el suyo.

| Sistema | Nombre enviado |
| --- | --- |
| Windows 10 y 11 | `MUD4ALL-WIN` |
| Windows 7 y 8 | `MUD4ALL-WIN-LEGACY` |
| Windows de 32 bits | `MUD4ALL-WIN-LEGACY-32` |
| macOS Apple Silicon | `MUD4ALL-MACOS` |
| macOS Intel | `MUD4ALL-MACOS-INTEL` |
| Linux | `MUD4ALL-LINUX` |
| Linux ARM | `MUD4ALL-LINUX-ARM` |

## Modo terminal

Para jugar en la consola de Linux o por SSH, sin ventana, entre en la carpeta de MUD4all
y ejecute (si instaló el `.deb`, escriba solo `mud4all --terminal`):

```bash
python3 -m mud4all --terminal
```

Escriba `/ayuda` para ver los comandos. El texto del juego sale línea a línea, para que lo lea el lector de
pantalla de la terminal. Más detalles en [README-devs-es.md](README-devs-es.md#modo-terminal).

## Dónde están sus archivos

Sus mundos, ajustes, scripts, sonidos y registros están fuera de la carpeta del programa, así que actualizar no
borra nada.

| Sistema | Carpeta |
| --- | --- |
| macOS | `~/Library/Application Support/mud4all/` |
| Windows | `%APPDATA%\mud4all\` |
| Linux | `~/.config/mud4all/` |

Para hacer una copia de seguridad, copie esa carpeta. Guarda las contraseñas de sus personajes en texto simple:
no se la envíe a nadie.

## Pruébelo y cuéntenos

MUD4all todavía está en desarrollo, y los comentarios de quien juega con lector de pantalla son la mejor ayuda.
[Abra una incidencia en GitHub](https://github.com/victorabda/mud4all/issues) indicando su sistema, el lector de
pantalla y lo que pasó. Puede escribir en español, inglés o portugués.

Los instaladores para Windows 7, 8 y 32 bits, macOS y Linux son nuevos: sus comentarios sobre ellos ayudan mucho.

## Para desarrolladores

Los detalles técnicos, la estructura del código, las pruebas y la hoja de ruta están en
[README-devs-es.md](README-devs-es.md).

## Licencia

MUD4all es software libre, bajo la [GNU GPL versión 3](../LICENSE) o posterior: puede usarlo, estudiarlo,
modificarlo y redistribuirlo. Quien distribuya el programa, modificado o no, debe entregar también el código
fuente, bajo la misma licencia.

Hay un [permiso adicional](../EXCEPTION.md) para que el programa funcione con las bibliotecas de los lectores de
pantalla.

Las bibliotecas de terceros que usa el programa, y sus licencias, están en
[THIRD-PARTY.md](../THIRD-PARTY.md).
