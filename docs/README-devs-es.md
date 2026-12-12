# MUD4all: para desarrolladores

[Português](README-devs.md) · [English](README-devs-en.md) · **Español**

Detalles internos del proyecto. Para instalar y jugar, vea el [README-es.md](README-es.md).
La [documentación del código](https://victorabda.github.io/mud4all/) (en portugués) se genera a partir de los docstrings.

MUD4all está escrito desde cero en Python (3.8 o más nuevo) con wxPython. Se inspira en las funciones de VipMud,
pero no usa ni copia su código. El código, los comentarios y los textos de la interfaz están escritos en
portugués; los identificadores, en inglés.

## Índice

- [Instalar desde el código fuente](#instalar-desde-el-código-fuente)
- [Ejecutar desde el código](#ejecutar-desde-el-código)
- [Características técnicas](#características-técnicas)
- [Preparar su servidor de MUD para MUD4all](#preparar-su-servidor-de-mud-para-mud4all)
- [Modo terminal](#modo-terminal)
- [Estructura](#estructura)
- [Archivos de datos](#archivos-de-datos)
- [Traducciones](#traducciones)
- [Instaladores](#instaladores)
- [Hoja de ruta](#hoja-de-ruta)
- [Cómo contribuir](#cómo-contribuir)

## Instalar desde el código fuente

Para macOS, Linux, o para quien prefiera ejecutar el código en Windows. No hay que compilar nada: instala Python,
descarga el programa y ejecuta algunos comandos. Necesita internet durante la instalación. Escriba un comando
cada vez, pulse Enter y espere a que termine.

### Windows desde el código fuente

Recomendado: Windows 10 u 11.

**1. Instale Python y Git.** Abra el menú Inicio, escriba `PowerShell`, pulse Enter y ejecute:

```powershell
winget install Python.Python.3.13
```

```powershell
winget install Git.Git
```

Si su equipo no tiene `winget`, descargue los instaladores en
[python.org](https://www.python.org/downloads/windows/) (marque "Add python.exe to PATH") y en
[git-scm.com](https://git-scm.com/downloads/win).

**2. Cierre PowerShell y ábralo de nuevo**, para que encuentre los programas instalados.

**3. Descargue MUD4all e instálelo:**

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

**4. Abra el programa:**

```powershell
.venv\Scripts\python -m mud4all
```

Las próximas veces, abra PowerShell y ejecute:

```powershell
cd mud4all
```

```powershell
.venv\Scripts\python -m mud4all
```

Sobre los lectores de pantalla:

- NVDA, JAWS y las voces SAPI 5 funcionan directamente. Para NVDA, accessible_output3 ya trae la biblioteca de
  control.
- El Narrador no tiene integración: lee los menús y campos, y el texto del MUD sale por la voz SAPI 5.
- Dolphin (SuperNova) y System Access solo funcionan con Python de 32 bits.
- En equipos con procesador ARM, use Python x64: no hay biblioteca de NVDA para ARM.

### Windows 7

Funciona de forma experimental, sin garantía: todavía no se ha probado, y ni Windows 7 ni Python 3.8 reciben ya
correcciones de seguridad. En Windows 8.1, use Python 3.12 o anterior.

1. Instale la actualización KB2533623 de Windows.
2. Instale [Python 3.8.10](https://www.python.org/downloads/release/python-3810/), marcando
   "Add Python 3.8 to PATH". `winget` no existe en Windows 7.
3. [Descargue el código en ZIP](#sin-git) y descomprímalo.
4. Abra el Símbolo del sistema, entre en la carpeta descomprimida con `cd` y siga los pasos 3 y 4 de
   [Windows desde el código fuente](#windows-desde-el-código-fuente), a partir de la creación del `.venv`, usando
   `py -3.8` en lugar de `py -3.13`. Antes de instalar, actualice `pip` con
   `.venv\Scripts\python -m pip install --upgrade pip`. Él elige solo wxPython 4.2.2.

Quien use NVDA necesita una versión anterior a la 2024.1.

### macOS

**1. Instale Python.** Descargue el instalador de Python 3.13 en
[python.org](https://www.python.org/downloads/macos/), abra el archivo y siga los pasos.

**2. Instale Git.** Abra Terminal (Cmd+Espacio, escriba `Terminal` y pulse Enter) y ejecute:

```bash
xcode-select --install
```

Confirme en la ventana que aparece. Si avisa de que las herramientas ya están instaladas, siga adelante.

**3. Descargue MUD4all e instálelo:**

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

**4. Abra el programa:**

```bash
.venv/bin/python -m mud4all
```

Las próximas veces, abra Terminal y ejecute:

```bash
cd mud4all
```

```bash
.venv/bin/python -m mud4all
```

Sobre la voz y el teclado:

- Para hablar con VoiceOver, abra la Utilidad VoiceOver, vaya a General y marque "Permitir que VoiceOver se
  controle con AppleScript". Con VoiceOver apagado, MUD4all usa la voz del sistema.
- Para usar los diálogos solo con el teclado, sin VoiceOver, active "Navegación con teclado" en Ajustes del
  Sistema > Teclado.

### Linux

La voz usa speech-dispatcher, el mismo de Orca. Su módulo (`speechd`) y wxPython vienen de los paquetes del
sistema, así que el `.venv` tiene que crearse con `--system-site-packages`; sin eso, el programa se abre sin voz.

**1. Instale los paquetes del sistema**, según su distribución.

Debian 12 o más nuevo, Ubuntu 24.04 o más nuevo:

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

En versiones más antiguas (como Ubuntu 22.04), el wxPython del sistema es demasiado viejo. Instale un paquete
listo de [extras.wxpython.org](https://extras.wxpython.org/wxPython4/extras/linux/) después de crear el `.venv`;
sin él, `pip` intenta compilar wxPython, lo que tarda mucho.

**2. Descargue MUD4all e instálelo:**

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

**3. Abra el programa:**

```bash
.venv/bin/python -m mud4all
```

Las próximas veces, basta entrar en la carpeta con `cd mud4all` y repetir ese último comando.

### Sin Git

En la [página del proyecto](https://github.com/victorabda/mud4all), abra el botón **Code** y elija
**Download ZIP**. Descomprima el archivo, entre en la carpeta `mud4all-main` desde la terminal con `cd` y siga
los pasos de su sistema a partir de la creación del `.venv`.

### Actualizar si instaló desde el código

Dentro de la carpeta de MUD4all, descargue la versión nueva:

```bash
git pull
```

Después repita el comando que termina en `-m pip install -e .`, de su sistema. Si descargó el ZIP, descárguelo
otra vez e instale en la carpeta nueva. Sus mundos y ajustes se conservan, porque
[están en otra carpeta](README-es.md#dónde-están-sus-archivos).

### Desinstalar si instaló desde el código

Borre la carpeta de MUD4all. Para borrar también mundos, contraseñas, ajustes y registros, borre la
[carpeta de sus archivos](README-es.md#dónde-están-sus-archivos).

### Si algo sale mal

| Qué pasa | Qué hacer |
| --- | --- |
| `python`, `py` o `git` "no se reconoce" o "command not found" | Cierre la terminal y ábrala de nuevo. Si sigue, reinstale el programa que falta. |
| `pip` tarda mucho en "Building wheel for wxPython" | Pulse Ctrl+C. En Windows y macOS, use Python 3.13. En Linux, instale el wxPython del paso 1 y cree el `.venv` de nuevo. |
| "Não foi possível abrir a janela" (no se pudo abrir la ventana) | wxPython no se instaló. Repita la instalación, o use el [modo terminal](#modo-terminal). |
| El programa se abre, pero no habla en Linux | Borre la carpeta `.venv` y créela de nuevo con `--system-site-packages`. |
| El programa no habla con VoiceOver | Marque la opción de AppleScript, en la sección [macOS](#macos). |

## Ejecutar desde el código

Siga la [instalación](#instalar-desde-el-código-fuente) de su sistema y añada las dependencias de desarrollo.
En Windows, cambie `.venv/bin/python` por `.venv\Scripts\python`.

```bash
.venv/bin/python -m pip install -e ".[dev]"
```

```bash
.venv/bin/python -m pytest
```

Las pruebas no necesitan wxPython.

Opciones de la línea de comandos:

```bash
.venv/bin/python -m mud4all play.brmud.com.br 4000
```

```bash
.venv/bin/python -m mud4all ejemplo.com 4000 --encoding iso-8859-1
```

## Características técnicas

- Telnet con negociación de ECHO, SGA, EOR, TTYPE/MTTS, CHARSET y GMCP.
- Codificación automática acordada con el servidor (CHARSET), o fija en UTF-8 o ISO-8859-1.
- Colores ANSI (8, 16, 256 y truecolor), con contraste mínimo de 4,5:1.
- Voz con [accessible_output3](https://pypi.org/project/accessible-output3/), con tres tipos de voz.
- Sonidos con [miniaudio](https://pypi.org/project/miniaudio/): WAV, MP3, OGG y FLAC.
- Interfaz solo con controles nativos, para que todo lector de pantalla lea menús, campos y ventanas.

## Preparar su servidor de MUD para MUD4all

MUD4all funciona con cualquier MUD por telnet, pero el servidor puede mejorar mucho el juego para quien usa lector
de pantalla. En orden de importancia:

1. [Marque el prompt](#marque-el-prompt) con EOR o GA, para que no se lea después de cada comando.
2. [Avise cuando pida la contraseña](#avise-cuando-pida-la-contraseña) con `WILL ECHO`.
3. [Escriba para quien escucha](#escriba-para-quien-escucha): sin dibujos de texto y sin depender del color.
4. [Acuerde la codificación](#codificación), o use UTF-8.

### Marque el prompt

Sin ninguna marca, MUD4all no puede saber qué es el prompt: lee en voz alta `<100hp 50m 80mv>` después de cada
comando. Con la marca, el prompt aparece en pantalla, pero no se lee ni entra en las últimas líneas (Alt+1 a 9).
Quien quiera oírlo activa **Voz > Leer prompt**.

Use `IAC EOR` (bytes 255 239) o `IAC GA` (255 249). Para EOR, ofrezca la opción al conectar:

```
servidor:  IAC WILL EOR                       255 251 25
cliente:   IAC DO EOR                         255 253 25
servidor:  <100hp 50m 80mv> IAC EOR           ...texto... 255 239
```

Cuidados:

- Envíe la marca **justo después del texto del prompt, sin salto de línea en medio**. En `prompt\r\n IAC EOR`, el
  prompt se trata como una línea normal y se lee.
- Solo la última línea antes de la marca cuenta como prompt. Si el suyo tiene dos líneas, júntelas en una.
- **No marque las preguntas que el jugador necesita oír**, como el pedido de nombre y contraseña, los menús, las
  confirmaciones (`¿Está seguro? (s/n)`) y `[Pulse Enter para continuar]`. Con la marca, quedan mudas. Termine
  esas preguntas con un salto de línea o envíelas sin la marca.
- Envíe cada línea entera de una vez. Un texto sin salto de línea parado durante 0,25 segundos se muestra como una
  línea, y una frase enviada a trozos se lee cortada.

### Avise cuando pida la contraseña

Envíe `IAC WILL ECHO` (255 251 1) antes de pedir la contraseña e `IAC WONT ECHO` (255 252 1) después de
recibirla. Mientras tanto, MUD4all no muestra ni guarda en el historial lo que se escribe, y los triggers y las
teclas no envían nada. Por eso, no deje ECHO activado durante el juego.

### Inicio de sesión automático

- Termine el pedido del nombre con `:`, `?`, `>` o `]` (`Nombre del personaje:`), y evite líneas con ese final en
  la pantalla de bienvenida.
- Use "contraseña", "password" o "senha" en el pedido de la contraseña, además de `WILL ECHO`.

### Reconexión

Si se cae la conexión, MUD4all reconecta solo. Solo entiende que el jugador quiso salir cuando la conexión se
cierra hasta 15 segundos después de que envíe `quit`, `sair`, `salir`, `logout`, `logoff` o `0`. Acepte al menos
uno de esos comandos para salir de su MUD.

### Codificación

Negocie con CHARSET ([RFC 2066](https://www.rfc-editor.org/rfc/rfc2066), opción 42). MUD4all acepta UTF-8,
ISO-8859-1 y Windows-1252, en ese orden de preferencia:

```
servidor:  IAC WILL CHARSET
cliente:   IAC DO CHARSET
servidor:  IAC SB CHARSET REQUEST ";UTF-8;ISO-8859-1" IAC SE
cliente:   IAC SB CHARSET ACCEPTED "UTF-8" IAC SE
```

Sin negociación, MUD4all supone UTF-8. Un servidor en ISO-8859-1 que no negocia aparece con los acentos rotos
hasta que el jugador lo cambie en **Ver > Codificación**.

### Escriba para quien escucha

El lector de pantalla lee el texto de principio a fin, símbolo por símbolo.

- Ofrezca un **modo lector de pantalla** en su MUD. MUD4all se identifica en TTYPE (vea
  [abajo](#cómo-reconocer-mud4all)), así que puede activar o sugerir el modo automáticamente.
- En ese modo, quite los dibujos ASCII, los marcos y las líneas de adorno (`=-=-=-=-=`).
- Cambie el mapa dibujado por texto: `Salidas: norte, este.`
- Cambie las barras y columnas por frases: `Vida: 50 de 100.` en lugar de `[#####-----]`.
- Empiece la línea por lo importante, porque el jugador suele interrumpir la voz a la mitad.
- No use solo el color para dar una información: los colores vienen desactivados y no se leen.
- Un suceso por línea, siempre con el mismo texto. Los triggers y las líneas silenciadas comparan la línea entera.
- No corte las líneas en 80 columnas: MUD4all ya las ajusta al ancho de la ventana, y una frase partida es más
  difícil de leer y de usar en triggers.
- Deje que el jugador desactive la paginación y los mensajes repetitivos.

### Colores

Use los colores ANSI comunes (SGR): 8, 16, 256 colores o truecolor. Las demás secuencias, como mover el cursor o
borrar la pantalla, se descartan, así que no arme barras de estado fijas con ellas.

### Sonidos

Los sonidos vienen activados en los mundos guardados (el jugador puede desmarcar **Reproducir los sonidos enviados
por el MUD** en los datos del mundo; en la conexión rápida no suenan). Hay dos formas de pedir un sonido:

- **GMCP**, el [Client.Media](https://wiki.mudlet.org/w/Standards:MUD_Client_Media_Protocol): `Play`, `Stop`,
  `Load` y `Default`. MUD4all solo anuncia `Client.Media 1` con los sonidos activados, y puede anunciarlo después,
  con `Core.Supports.Add`.
- **[MSP](https://zuggsoft.com/zmud/msp.htm)** (opción 90): `!!SOUND(espada.wav V=80)` y `!!MUSIC(taberna.ogg)`.
  El comando tiene que estar solo en la línea, desde el principio. Ofrézcalo con `IAC WILL MSP` y envíelo solo
  después de recibir `IAC DO MSP`. Esas líneas nunca aparecen ni se leen.

Para los sonidos:

- Use WAV, OGG, MP3 o FLAC. MIDI no suena.
- Use nombres relativos, con `/` para las subcarpetas. Los nombres con `..`, `\` o `:` se rechazan.
- Indique de dónde descargarlos (`Client.Media.Default`, `url` en `Play`, o `U=` en MSP): MUD4all pregunta al
  jugador la primera vez y descarga lo que falte, solo por `http` o `https`, hasta 20 MB por archivo y 200 MB por
  mundo. El archivo solo se conserva si se puede reproducir.
- Sin dirección, distribuya un paquete para que el jugador lo copie en la carpeta de sonidos del mundo
  (**Sonidos > Sonidos pedidos por el MUD**).
- Volumen predeterminado: 50 en GMCP y 100 en MSP, como en las especificaciones. Los sonidos suenan juntos (hasta
  8 efectos); la prioridad decide cuál sale cuando se pasa de ahí.
- Pasando de 20 pedidos por segundo, el exceso se ignora.
- No deje que el texto de un jugador empiece una línea, para que nadie dispare sonidos a otros con `!!SOUND`.

### Cómo reconocer MUD4all

- **TTYPE:** envíe `IAC DO TTYPE` y pregunte tres veces. Las respuestas son el nombre del cliente (abajo), `XTERM-256COLOR` y
  `MTTS 13` (ANSI, UTF-8 y 256 colores).
  El nombre del cliente dice la compilación: `MUD4ALL-WIN`, `MUD4ALL-WIN-LEGACY`, `MUD4ALL-WIN-LEGACY-32`, `MUD4ALL-MACOS`, `MUD4ALL-MACOS-INTEL`, `MUD4ALL-LINUX`, `MUD4ALL-LINUX-ARM` (solo `MUD4ALL` en otros sistemas). Para reconocer MUD4all, compare el comienzo, `MUD4ALL`.
- **GMCP** (opción 201): MUD4all envía `Core.Hello {"client": "MUD4ALL-WIN", "version": "..."}` y `Core.Supports.Set`
  con `Char`, `Char.Vitals`, `Char.Status`, `Room` y `Comm.Channel`. Hoy, aparte de los sonidos, esos datos solo se
  guardan: siga enviando la información también como texto.

### Qué rechaza MUD4all

MCCP (compresión), MXP, NAWS (tamaño de la ventana), MSDP y cualquier opción no citada aquí. El servidor tiene
que aceptar el rechazo y seguir enviando texto simple, sin marcas MXP. La conexión con TLS tampoco está soportada
todavía.

## Modo terminal

Para la consola de Linux y el acceso por SSH, sin ventana y sin wxPython:

```bash
python3 -m mud4all --terminal                          # mundo predeterminado, o la lista de mundos
python3 -m mud4all --terminal play.brmud.com.br 4000   # conecta directamente
python3 -m mud4all --terminal --world TormentaMUD      # mundo guardado
```

En Linux sin entorno gráfico, el modo terminal se abre solo. Para usar solo ese modo no hay que instalar nada:
ejecute los comandos de arriba dentro de la carpeta del código.

El texto del MUD sale línea a línea, para que lo lea el lector de pantalla de la terminal (Speakup, BRLTTY, Orca).
La voz del propio MUD4all viene desactivada, para no hablar dos veces; actívela con `--speech` o `/voz` (necesita
speech-dispatcher y `pip install accessible_output3`, en un `.venv` creado con `--system-site-packages`).

| Comando | En inglés | Acción |
| --- | --- | --- |
| `/mundos` | `/worlds` | Lista los mundos guardados |
| `/conectar nombre` o `/conectar dirección puerto` | `/connect` | Conecta |
| `/reconectar` | `/reconnect` | Conecta de nuevo |
| `/desconectar` | `/disconnect` | Cierra la conexión |
| `/nuevo` | `/new` | Crea un mundo, preguntando un campo cada vez |
| `/editar nombre` | `/edit` | Edita un mundo. Enter mantiene el valor, `-` lo borra |
| `/eliminar nombre` | `/delete` | Elimina un mundo, después de confirmar |
| `/predeterminado nombre` | `/default` | Activa y desactiva la conexión automática al abrir |
| `/cancelar` | `/cancel` | Abandona la creación o la edición |
| `/voz` | `/speech` | Activa y desactiva la voz |
| `/log` | `/log` | Activa y desactiva el registro del mundo |
| `/scripts` | `/scripts` | Lista los archivos de VipMud importados y sus errores |
| `/importar ruta [mundo]` | `/import` | Importa un archivo `.set` de VipMud |
| `/variables` | `/variables` | Lista las variables de los scripts |
| `/detener` | `/stop` | Detiene alarmas, esperas y el envío de los scripts |
| `/ayuda` | `/help` | Muestra los comandos |
| `/salir` o Ctrl+D | `/quit` o `/exit` | Cierra el programa |

Los dos nombres funcionan en cualquier idioma del programa.

Lo que no empieza con `/` va al MUD (`//` envía una línea que empieza con `/`). El modo terminal usa los mismos
mundos, inicio de sesión automático, registros, líneas silenciadas y codificación que la ventana. Los alias,
triggers, sonidos y el separador creados en la ventana también funcionan. No tiene pestañas, teclas ni historial
con las flechas.

## Estructura

| Archivo | Función |
| --- | --- |
| `mud4all/__main__.py` | Línea de comandos y elección entre ventana y terminal |
| `mud4all/terminal.py` | Modo terminal |
| `mud4all/app.py` | Ventana principal: menús, pestañas y atajos |
| `mud4all/session_ui.py` | Cada pestaña (`Session`): conexión, salida y línea de comandos |
| `mud4all/worlds_ui.py` | Ventanas de los mundos |
| `mud4all/speech_ui.py` | Ventanas de los tipos de voz y de las líneas silenciadas |
| `mud4all/dialogs_ui.py` | Preferencias, búsqueda y sonidos pedidos por el MUD |
| `mud4all/about_ui.py` | Ventana Acerca de |
| `mud4all/session.py` | Lo que la ventana y la terminal hacen igual: la línea recibida (triggers, líneas silenciadas, scripts de VipMud), el camino de los comandos hasta el MUD y cambiar el nombre de un mundo |
| `mud4all/telnet.py` | Conexión asyncio, negociación telnet, CHARSET, GMCP, decodificación y líneas |
| `mud4all/netthread.py` | Bucle asyncio en un hilo separado de la interfaz y `Worker`, la cola de tareas lentas (sonidos, descargas) |
| `mud4all/ansi.py` | Lectura de los colores ANSI (8, 16, 256 y truecolor) |
| `mud4all/apng.py` | Fotogramas del logo animado de Acerca de |
| `mud4all/colors.py` | Paletas y contraste por tema |
| `mud4all/speech.py` | Tipos de voz, colas y reglas de interrupción |
| `mud4all/voices.py` | Lista de voces, velocidad y adaptadores por motor de voz |
| `mud4all/patterns.py` | Comodines de VipMud |
| `mud4all/scripts.py` | Separador, alias, triggers y teclas |
| `mud4all/scripts_ui.py` | Ventanas de los scripts |
| `mud4all/walk.py` | Speedwalk: grabar, andar, volver, escritura corta y `paths.json` |
| `mud4all/completion.py` | Completar palabras y `words.json` |
| `mud4all/tools_ui.py` | Ventanas de los caminos y de las palabras guardadas |
| `mud4all/vip/` | Lenguaje de VipMud, sin wx: `parser`, `text`, `expr`, `functions`, `variables`, `interpreter`, `commands`, `keys`, `report`, `files`, `library`, `manager`, `pacing` y `bridge` |
| `mud4all/vip_ui.py` | El puente de cada pestaña con el intérprete y las ventanas de importar, archivos y variables |
| `mud4all/sound.py` | Motor de sonido: efectos, música leída poco a poco, volúmenes y dueños (pestañas) |
| `mud4all/server_sounds.py` | Sonidos pedidos por el MUD (GMCP Client.Media y MSP) y nombres seguros |
| `mud4all/downloads.py` | Descarga los sonidos que faltan, con límites |
| `mud4all/packs.py` | Exportar e importar paquetes de scripts y sonidos |
| `mud4all/wxutil.py` | Ayudas de las ventanas (nombres e instrucciones para el lector de pantalla, `field_name`) |
| `mud4all/fonts.py` | Lista de fuentes monoespaciadas |
| `mud4all/worlds.py` | Mundos guardados e inicio de sesión automático |
| `mud4all/reconnect.py` | Cuándo reconectar después de una caída |
| `mud4all/updates.py` | Aviso de versión nueva (última Release en GitHub) |
| `mud4all/help/` | Texto de la ayuda: un archivo por idioma (`pt.py`, `es.py`, `en.py`) |
| `mud4all/help_ui.py` | Ventana de la ayuda, con búsqueda |
| `mud4all/config.py` | Configuración en JSON; `read_json` y `write_json`, usados por todos los archivos de datos |
| `mud4all/logs.py` | Registros por mundo, rotación y limpieza |
| `mud4all/i18n.py` | Traducciones (el texto original está en portugués) |
| `mud4all/assets/` | Icono en PNG, ICO e ICNS; logo de BrMUD Engine (fondo claro y oscuro) |

## Archivos de datos

Están en la [carpeta del usuario](README-es.md#dónde-están-sus-archivos) (en Linux, `$XDG_CONFIG_HOME/mud4all/`
si la variable está definida).

- `config.json`: idioma, tema, colores, fuente, tamaño del texto, codificación, voz predeterminada y líneas
  silenciadas.
- `worlds.json`: mundos guardados, mundo predeterminado, la voz de cada mundo, si graba registro, si reproduce los
  sonidos del MUD y si descarga los que faltan.
- `scripts.json`: alias, triggers y teclas.
- `paths.json`: caminos grabados (speedwalk), por mundo.
- `words.json`: palabras guardadas para completar, por mundo.
- `vipmud/`: copias de los archivos `.set` importados (`_todos/` y una carpeta por mundo), `vipmud.json`
  (activado, mundo, `#exec` permitido) y `arquivos/<mundo>/`, la única carpeta que `#file` y `#write` tocan.
- `variables.json`: variables de los scripts, las de todos los mundos y las de cada mundo, con valor y valor
  predeterminado.
- `sounds/`: los sonidos elegidos en los triggers; `sounds/<mundo>/`, los sonidos pedidos por el MUD.
- `logs/`: los registros, una carpeta por mundo.

Borrar la carpeta devuelve todo a lo predeterminado. Si uno de esos archivos está dañado, MUD4all avisa al
abrirse y guarda una copia en la misma carpeta, terminada en `.corrompido`.

## Traducciones

Todo texto de la interfaz pasa por `_()` y está escrito en portugués. Las traducciones están en los diccionarios
`ES` y `EN` de `mud4all/i18n.py`. La prueba `tests/test_i18n.py` falla si algún texto queda sin traducir, así que
añada la traducción junto con el texto nuevo.

## Instaladores

El flujo [installers.yml](../.github/workflows/installers.yml) los genera todos en GitHub. Ejecútelo en
**Actions > Instaladores > Run workflow** y descargue el resultado en la página de la ejecución, que muestra el
nombre, el tamaño y el SHA256 de cada uno. Al enviar una etiqueta como `v0.2.0`, también crea un borrador en
Releases con todos.

| Para | Archivo | Cómo se hace | Estado |
| --- | --- | --- | --- |
| Windows 10 y 11 | `MUD4all-<versión>-Win.exe` | PyInstaller 6 e Inno Setup, Python 3.13 | Probado |
| Windows 7 y 8 | `...-Win-Legacy.exe` | PyInstaller 5, Python 3.8 | Experimental |
| Windows de 32 bits | `...-Win-Legacy-32.exe` | PyInstaller 5, Python 3.8 de 32 bits | Experimental |
| macOS Apple Silicon | `MUD4all-<versión>-macOS.dmg` | PyInstaller 6, firma local | Probado |
| macOS Intel | `MUD4all-<versión>-macOS-Intel.dmg` | PyInstaller 6, firma local | Experimental |
| Debian 12, Ubuntu 24.04+ | `MUD4all-<versión>-Linux.deb` y `...-Linux-ARM.deb` | El código más las bibliotecas que la distribución no tiene | Probado |
| Fedora | `MUD4all-<versión>-Linux.rpm`, `...-Linux-ARM.rpm` | El código más las bibliotecas que la distribución no tiene | Experimental |
| Linux (x86_64) | `MUD4all-<versión>-Linux.AppImage` | PyInstaller en un Ubuntu 20.04 | Experimental |
| Arch (AUR) | `PKGBUILD` | `packaging/build_aur.py` | Experimental |

**Fedora, AppImage y AUR** (experimentales): el `.rpm` se genera en Fedora y el AppImage en Ubuntu 20.04, la base
más antigua con wxPython 4.2 ya compilado:

```bash
python3 packaging/build_rpm.py
```

```bash
docker run --rm --platform linux/amd64 -v "$PWD":/src -w /src ubuntu:20.04 sh packaging/appimage.sh
```

Para el AUR, con la etiqueta ya en GitHub, ejecute `python3 packaging/build_aur.py` (o descargue el artefacto
`aur-pkgbuild` del workflow, que ya trae `.SRCINFO`) y envíe `PKGBUILD` y `.SRCINFO` a
`ssh://aur@aur.archlinux.org/mud4all.git`. Hace falta una cuenta en el AUR con su clave SSH.

`python3 packaging/check_linux.py mud4all` comprueba un paquete instalado: la ventana se abre y speech-dispatcher
recibe el texto del MUD. No sustituye la prueba con Orca.

Si uno experimental falla, los demás se publican igual. Cada uno tiene que generarse en su propio sistema, en la
carpeta del proyecto, con este ya [instalado](#instalar-desde-el-código-fuente).

**Windows** (necesita Inno Setup):

```powershell
winget install JRSoftware.InnoSetup
```

```powershell
.venv\Scripts\python -m pip install -e ".[build]"
```

```powershell
.venv\Scripts\python packaging\build_windows.py
```

Para Windows 7 y 8, use un `.venv` con Python 3.8 y añada `--legacy`; con Python 3.8 de 32 bits sale el de 32 bits.
El instalador no está firmado, así que SmartScreen avisa: **Más información > Ejecutar de todas formas**. El modo
terminal no funciona en el programa empaquetado de Windows.

**macOS:**

```bash
.venv/bin/python -m pip install -e ".[build]"
```

```bash
.venv/bin/python packaging/build_macos.py
```

La app solo recibe una firma local. Sin la cuenta de desarrollador de Apple (firma y notarización), macOS la
bloquea la primera vez. El script genera para el procesador del Mac en que se ejecuta.

**Linux** (necesita `dpkg-deb` e internet):

```bash
python3 packaging/build_deb.py
```

El paquete se instala en `/usr/lib/mud4all`. Python, wxPython y speech-dispatcher vienen de la distribución, como
dependencias del paquete; `accessible_output3` y `miniaudio` van dentro.

Antes de publicar, instale y compruebe:

- la voz con el lector de pantalla abierto (NVDA, VoiceOver u Orca) y cerrado (voz del sistema);
- el sonido de un trigger;
- el idioma, el icono y el logo en la ventana Acerca de;
- instalar encima de la versión anterior y desinstalar.

## Hoja de ruta

- [x] Conexión telnet, GMCP, CHARSET, ANSI y 256 colores
- [x] Voz completa: tipos de voz, interrupción, líneas silenciadas y voz por mundo
- [x] Mundos guardados, inicio de sesión automático, pestañas y tres idiomas
- [x] Separador de comandos, alias, triggers, teclas y sonidos
- [x] Lenguaje de scripts compatible con los archivos `.set` de VipMud
- [x] Sonidos por MSP y GMCP, música, repetición, paquetes y descarga
- [x] Registros por mundo, con rotación
- [x] Speedwalk y completar palabras
- [x] Instalador para Windows 10 y 11 y para macOS con Apple Silicon
- [x] Instalador para Linux (.deb)
- [x] Instaladores experimentales para Windows 7, 8 y 32 bits y macOS con Intel
- [ ] Probar los experimentales en máquinas reales

## Cómo contribuir

Para enviar código, ejecute las pruebas antes del pull request, mantenga la interfaz solo con controles nativos y
traduzca los textos nuevos.
