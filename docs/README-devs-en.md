# MUD4all: for developers

[Português](README-devs.md) · **English** · [Español](README-devs-es.md)

Internal details of the project. To install and play, see [README-en.md](README-en.md).
The [code documentation](https://victorabda.github.io/mud4all/) (in Portuguese) is generated from the docstrings.

MUD4all is written from scratch in Python (3.8 or newer) with wxPython. It is inspired by VipMud's features, but
does not use or copy any of its code. Code, comments and interface strings are written in Portuguese;
identifiers are in English.

## Contents

- [Installing from source](#installing-from-source)
- [Running from source](#running-from-source)
- [Technical features](#technical-features)
- [Preparing your MUD server for MUD4all](#preparing-your-mud-server-for-mud4all)
- [Terminal mode](#terminal-mode)
- [Structure](#structure)
- [Data files](#data-files)
- [Translations](#translations)
- [Installers](#installers)
- [Roadmap](#roadmap)
- [Contributing](#contributing)

## Installing from source

For macOS, Linux, or if you prefer to run the code on Windows. There is nothing to compile: you install Python,
download the program and run a few commands. You need internet access during installation. Type one command at a
time, press Enter and wait for it to finish.

### Windows from source

Recommended: Windows 10 or 11.

**1. Install Python and Git.** Open the Start menu, type `PowerShell`, press Enter and run:

```powershell
winget install Python.Python.3.13
```

```powershell
winget install Git.Git
```

If your computer does not have `winget`, download the installers from
[python.org](https://www.python.org/downloads/windows/) (check "Add python.exe to PATH") and from
[git-scm.com](https://git-scm.com/downloads/win).

**2. Close PowerShell and open it again**, so it can find the installed programs.

**3. Download MUD4all and install it:**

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

**4. Open the program:**

```powershell
.venv\Scripts\python -m mud4all
```

From then on, open PowerShell and run:

```powershell
cd mud4all
```

```powershell
.venv\Scripts\python -m mud4all
```

About screen readers:

- NVDA, JAWS and SAPI 5 voices work out of the box. For NVDA, accessible_output3 already includes the control
  library.
- Narrator has no integration: it reads the menus and fields, and the MUD text is spoken by the SAPI 5 voice.
- Dolphin (SuperNova) and System Access only work with 32-bit Python.
- On computers with an ARM processor, use x64 Python: there is no NVDA library for ARM.

### Windows 7

It works experimentally, with no guarantee: it has not been tested yet, and neither Windows 7 nor Python 3.8
receive security fixes anymore. On Windows 8.1, use Python 3.12 or older.

1. Install Windows update KB2533623.
2. Install [Python 3.8.10](https://www.python.org/downloads/release/python-3810/), checking
   "Add Python 3.8 to PATH". `winget` does not exist on Windows 7.
3. [Download the code as a ZIP](#without-git) and extract it.
4. Open the Command Prompt, go into the extracted folder with `cd` and follow steps 3 and 4 of
   [Windows from source](#windows-from-source), starting where the `.venv` is created, using `py -3.8` instead of
   `py -3.13`. Before installing, update `pip` with `.venv\Scripts\python -m pip install --upgrade pip`. It picks
   wxPython 4.2.2 by itself.

If you use NVDA, you need a version older than 2024.1.

### macOS

**1. Install Python.** Download the Python 3.13 installer from
[python.org](https://www.python.org/downloads/macos/), open the file and follow the steps.

**2. Install Git.** Open Terminal (Cmd+Space, type `Terminal` and press Enter) and run:

```bash
xcode-select --install
```

Confirm in the window that appears. If it says the tools are already installed, carry on.

**3. Download MUD4all and install it:**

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

**4. Open the program:**

```bash
.venv/bin/python -m mud4all
```

From then on, open Terminal and run:

```bash
cd mud4all
```

```bash
.venv/bin/python -m mud4all
```

About speech and the keyboard:

- To speak through VoiceOver, open VoiceOver Utility, go to General and check "Allow VoiceOver to be controlled
  with AppleScript". With VoiceOver off, MUD4all uses the system voice.
- To use dialogs with the keyboard only, without VoiceOver, turn on "Keyboard navigation" in System Settings >
  Keyboard.

### Linux

Speech uses speech-dispatcher, the same one Orca uses. Its module (`speechd`) and wxPython come from your
system's packages, so the `.venv` must be created with `--system-site-packages`; without it, the program opens
with no speech.

**1. Install the system packages** for your distribution.

Debian 12 or newer, Ubuntu 24.04 or newer:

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

On older versions (such as Ubuntu 22.04), the system wxPython is too old. Install a ready-made package from
[extras.wxpython.org](https://extras.wxpython.org/wxPython4/extras/linux/) after creating the `.venv`; without
it, `pip` tries to compile wxPython, which takes a very long time.

**2. Download MUD4all and install it:**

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

**3. Open the program:**

```bash
.venv/bin/python -m mud4all
```

From then on, just go into the folder with `cd mud4all` and repeat that last command.

### Without Git

On the [project page](https://github.com/victorabda/mud4all), open the **Code** button and choose
**Download ZIP**. Extract the file, go into the `mud4all-main` folder in the terminal with `cd` and follow the
steps for your system, starting where the `.venv` is created.

### Updating a source install

Inside the MUD4all folder, download the new version:

```bash
git pull
```

Then repeat the command ending in `-m pip install -e .` for your system. If you downloaded the ZIP, download it
again and install in the new folder. Your worlds and settings are kept, because
[they live in another folder](README-en.md#where-your-files-are).

### Uninstalling a source install

Delete the MUD4all folder. To also delete worlds, passwords, settings and logs, delete
[your files folder](README-en.md#where-your-files-are).

### If something goes wrong

| What happens | What to do |
| --- | --- |
| `python`, `py` or `git` "is not recognized" or "command not found" | Close the terminal and open it again. If it persists, reinstall the missing program. |
| `pip` takes very long at "Building wheel for wxPython" | Press Ctrl+C. On Windows and macOS, use Python 3.13. On Linux, install wxPython from step 1 and create the `.venv` again. |
| "Não foi possível abrir a janela" (could not open the window) | wxPython was not installed. Repeat the installation, or use [terminal mode](#terminal-mode). |
| The program opens but does not speak on Linux | Delete the `.venv` folder and create it again with `--system-site-packages`. |
| The program does not speak through VoiceOver | Check the AppleScript option, in the [macOS](#macos) section. |

## Running from source

Follow the [installation](#installing-from-source) for your system and add the development dependencies.
On Windows, replace `.venv/bin/python` with `.venv\Scripts\python`.

```bash
.venv/bin/python -m pip install -e ".[dev]"
```

```bash
.venv/bin/python -m pytest
```

The tests do not need wxPython.

Command line options:

```bash
.venv/bin/python -m mud4all play.brmud.com.br 4000
```

```bash
.venv/bin/python -m mud4all example.com 4000 --encoding iso-8859-1
```

## Technical features

- Telnet with negotiation of ECHO, SGA, EOR, TTYPE/MTTS, CHARSET and GMCP.
- Automatic encoding agreed with the server (CHARSET), or fixed to UTF-8 or ISO-8859-1.
- ANSI colors (8, 16, 256 and truecolor), with a minimum contrast of 4.5:1.
- Speech through [accessible_output3](https://pypi.org/project/accessible-output3/), with three voice types.
- Sounds with [miniaudio](https://pypi.org/project/miniaudio/): WAV, MP3, OGG and FLAC.
- Interface built only with native controls, so every screen reader can read menus, fields and windows.

## Preparing your MUD server for MUD4all

MUD4all works with any telnet MUD, but the server can make the game much better for screen reader users. In order
of importance:

1. [Mark the prompt](#mark-the-prompt) with EOR or GA, so it is not read after every command.
2. [Say when you ask for the password](#say-when-you-ask-for-the-password) with `WILL ECHO`.
3. [Write for listeners](#write-for-listeners): no text art, and nothing that depends on color.
4. [Agree on the encoding](#encoding), or use UTF-8.

### Mark the prompt

With no mark at all, MUD4all cannot know what a prompt is: it reads `<100hp 50m 80mv>` aloud after every command.
With the mark, the prompt appears on screen, but it is not spoken and does not enter the recent lines
(Alt+1 to 9). Whoever wants to hear it turns on **Speech > Read prompt**.

Use `IAC EOR` (bytes 255 239) or `IAC GA` (255 249). For EOR, offer the option on connect:

```
server:  IAC WILL EOR                       255 251 25
client:  IAC DO EOR                         255 253 25
server:  <100hp 50m 80mv> IAC EOR           ...text... 255 239
```

Watch out:

- Send the mark **right after the prompt text, with no line break in between**. In `prompt\r\n IAC EOR`, the
  prompt is treated as an ordinary line and is read.
- Only the last line before the mark counts as the prompt. If yours has two lines, join them.
- **Do not mark questions the player needs to hear**, such as the name and password requests, menus,
  confirmations (`Are you sure? (y/n)`) and `[Press Enter to continue]`. With the mark, they go silent. End those
  questions with a line break or send them without the mark.
- Send each line whole. Text without a line break that sits for 0.25 seconds is shown as a line, and a sentence
  sent in pieces is read cut up.

### Say when you ask for the password

Send `IAC WILL ECHO` (255 251 1) before asking for the password and `IAC WONT ECHO` (255 252 1) after receiving
it. Meanwhile, MUD4all does not show or keep in history what is typed, and triggers and keys send nothing. So do
not leave ECHO on during the game.

### Automatic login

- End the name request with `:`, `?`, `>` or `]` (`Character name:`), and avoid lines with those endings on the
  opening screen.
- Use "password", "senha" or "contraseña" in the password request, in addition to `WILL ECHO`.

### Reconnection

If the connection drops, MUD4all reconnects by itself. It only understands that the player meant to leave when
the connection closes within 15 seconds after they send `quit`, `sair`, `salir`, `logout`, `logoff` or `0`.
Accept at least one of these commands for leaving your MUD.

### Encoding

Negotiate with CHARSET ([RFC 2066](https://www.rfc-editor.org/rfc/rfc2066), option 42). MUD4all accepts UTF-8,
ISO-8859-1 and Windows-1252, in that order of preference:

```
server:  IAC WILL CHARSET
client:  IAC DO CHARSET
server:  IAC SB CHARSET REQUEST ";UTF-8;ISO-8859-1" IAC SE
client:  IAC SB CHARSET ACCEPTED "UTF-8" IAC SE
```

Without negotiation, MUD4all assumes UTF-8. An ISO-8859-1 server that does not negotiate shows broken accented
letters until the player changes it in **View > Encoding**.

### Write for listeners

A screen reader reads text from start to finish, symbol by symbol.

- Offer a **screen reader mode** in your MUD. MUD4all identifies itself in TTYPE (see
  [below](#how-to-recognize-mud4all)), so you can turn the mode on, or suggest it, automatically.
- In that mode, remove ASCII art, frames and decorative lines (`=-=-=-=-=`).
- Replace a drawn map with text: `Exits: north, east.`
- Replace bars and columns with sentences: `Health: 50 of 100.` instead of `[#####-----]`.
- Start the line with what matters, because players often interrupt speech halfway.
- Do not use color alone to convey information: colors are off by default and are not spoken.
- One event per line, always with the same text. Triggers and muted lines compare the whole line.
- Do not wrap lines at 80 columns: MUD4all already wraps to the window width, and a split sentence is harder to
  read and to use in triggers.
- Let the player turn off paging and repetitive messages.

### Colors

Use the common ANSI colors (SGR): 8, 16, 256 colors or truecolor. Other sequences, such as moving the cursor or
clearing the screen, are discarded, so do not build fixed status bars with them.

### Sounds

Sounds are on for saved worlds (the player can uncheck **Play sounds sent by the MUD** in the world's settings;
they do not play on a quick connection). There are two ways to ask for a sound:

- **GMCP**, [Client.Media](https://wiki.mudlet.org/w/Standards:MUD_Client_Media_Protocol): `Play`, `Stop`, `Load`
  and `Default`. MUD4all only announces `Client.Media 1` when sounds are on, and may announce it later, with
  `Core.Supports.Add`.
- **[MSP](https://zuggsoft.com/zmud/msp.htm)** (option 90): `!!SOUND(sword.wav V=80)` and `!!MUSIC(tavern.ogg)`.
  The command must be alone on the line, from its very start. Offer it with `IAC WILL MSP` and only send after
  receiving `IAC DO MSP`. These lines are never shown or spoken.

For sounds:

- Use WAV, OGG, MP3 or FLAC. MIDI does not play.
- Use relative names, with `/` for subfolders. Names with `..`, `\` or `:` are refused.
- Say where to download them (`Client.Media.Default`, `url` in `Play`, or `U=` in MSP): MUD4all asks the player
  the first time and downloads what is missing, only over `http` or `https`, up to 20 MB per file and 200 MB per
  world. A file is only kept if it can be played.
- Without an address, distribute a pack for the player to copy into the world's sounds folder
  (**Sounds > Sounds requested by the MUD**).
- Default volume: 50 in GMCP and 100 in MSP, as in the specifications. Sounds play together (up to 8 effects);
  priority decides which one is dropped beyond that.
- Beyond 20 requests per second, the excess is ignored.
- Do not let player text start a line, so nobody can trigger sounds for others with `!!SOUND`.

### How to recognize MUD4all

- **TTYPE:** send `IAC DO TTYPE` and ask three times. The answers are the client name (below), `XTERM-256COLOR` and `MTTS 13`
  (ANSI, UTF-8 and 256 colors).
  The client name tells the build: `MUD4ALL-WIN`, `MUD4ALL-WIN-LEGACY`, `MUD4ALL-WIN-LEGACY-32`, `MUD4ALL-MACOS`, `MUD4ALL-MACOS-INTEL`, `MUD4ALL-LINUX`, `MUD4ALL-LINUX-ARM` (just `MUD4ALL` on other systems). To recognize MUD4all, compare the beginning, `MUD4ALL`.
- **GMCP** (option 201): MUD4all sends `Core.Hello {"client": "MUD4ALL-WIN", "version": "..."}` and
  `Core.Supports.Set` with `Char`, `Char.Vitals`, `Char.Status`, `Room` and `Comm.Channel`. Today, apart from
  sounds, this data is only stored: keep sending the information as text too.

### What MUD4all refuses

MCCP (compression), MXP, NAWS (window size), MSDP and any option not mentioned here. The server must accept the
refusal and keep sending plain text, without MXP tags. TLS connections are not supported yet either.

## Terminal mode

For the Linux console and SSH access, with no window and no wxPython:

```bash
python3 -m mud4all --terminal                          # default world, or the list of worlds
python3 -m mud4all --terminal play.brmud.com.br 4000   # connects directly
python3 -m mud4all --terminal --world TormentaMUD      # saved world
```

On Linux without a graphical environment, terminal mode opens by itself. To use only that, there is nothing to
install: run the commands above inside the code folder.

The MUD text comes out line by line, for the terminal screen reader (Speakup, BRLTTY, Orca) to read. MUD4all's
own speech is off, so you do not hear everything twice; turn it on with `--speech` or `/speech` (it needs
speech-dispatcher and `pip install accessible_output3`, in a `.venv` created with `--system-site-packages`).

| Command | In Portuguese | Action |
| --- | --- | --- |
| `/worlds` | `/mundos` | Lists the saved worlds |
| `/connect name` or `/connect address port` | `/conectar` | Connects |
| `/reconnect` | `/reconectar` | Connects again |
| `/disconnect` | `/desconectar` | Closes the connection |
| `/new` | `/novo` | Creates a world, asking one field at a time |
| `/edit name` | `/editar` | Edits a world. Enter keeps the value, `-` erases it |
| `/delete name` | `/excluir` | Deletes a world, after confirming |
| `/default name` | `/padrao` | Turns connecting at startup on and off |
| `/cancel` | `/cancelar` | Gives up creating or editing |
| `/speech` | `/fala` | Turns speech on and off |
| `/log` | `/log` | Turns the world's log on and off |
| `/scripts` | `/scripts` | Lists the imported VipMud files and their errors |
| `/import path [world]` | `/importar` | Imports a VipMud `.set` file |
| `/variables` | `/variaveis` | Lists the script variables |
| `/stop` | `/parar` | Stops alarms, waits and the scripts' sending |
| `/help` | `/ajuda` | Shows the commands |
| `/quit`, `/exit` or Ctrl+D | `/sair` | Closes the program |

Both names work in any language of the program.

Anything that does not start with `/` goes to the MUD (`//` sends a line starting with `/`). Terminal mode uses
the same worlds, automatic login, logs, muted lines and encoding as the window. The aliases, triggers, sounds and
separator created in the window work too. It has no tabs, keys or arrow-key history.

## Structure

| File | Role |
| --- | --- |
| `mud4all/__main__.py` | Command line and choice between window and terminal |
| `mud4all/terminal.py` | Terminal mode |
| `mud4all/app.py` | Main window: menus, tabs and shortcuts |
| `mud4all/session_ui.py` | Each tab (`Session`): connection, output and command line |
| `mud4all/worlds_ui.py` | World windows |
| `mud4all/speech_ui.py` | Voice types and muted lines windows |
| `mud4all/dialogs_ui.py` | Preferences, search and sounds requested by the MUD |
| `mud4all/about_ui.py` | About window |
| `mud4all/session.py` | What the window and the terminal do the same way: the received line (triggers, muted lines, VipMud scripts), the path of commands to the MUD and renaming a world |
| `mud4all/telnet.py` | asyncio connection, telnet negotiation, CHARSET, GMCP, decoding and lines |
| `mud4all/netthread.py` | asyncio loop in a thread separate from the interface, and `Worker`, the queue for slow tasks (sounds, downloads) |
| `mud4all/ansi.py` | ANSI color parsing (8, 16, 256 and truecolor) |
| `mud4all/apng.py` | Frames of the animated logo in About |
| `mud4all/colors.py` | Palettes and contrast per theme |
| `mud4all/speech.py` | Voice types, queues and interruption rules |
| `mud4all/voices.py` | Voice list, speed and adapters per speech engine |
| `mud4all/patterns.py` | VipMud wildcards |
| `mud4all/scripts.py` | Separator, aliases, triggers and keys |
| `mud4all/scripts_ui.py` | Script windows |
| `mud4all/walk.py` | Speedwalking: recording, walking, walking back, the short form and `paths.json` |
| `mud4all/completion.py` | Word completion and `words.json` |
| `mud4all/tools_ui.py` | Windows for paths and saved words |
| `mud4all/vip/` | The VipMud language, without wx: `parser`, `text`, `expr`, `functions`, `variables`, `interpreter`, `commands`, `keys`, `report`, `files`, `library`, `manager`, `pacing` and `bridge` |
| `mud4all/vip_ui.py` | Bridge between each tab and the interpreter, and the import, files and variables windows |
| `mud4all/sound.py` | Sound engine: effects, streamed music, volumes and owners (tabs) |
| `mud4all/server_sounds.py` | Sounds requested by the MUD (GMCP Client.Media and MSP) and safe names |
| `mud4all/downloads.py` | Downloads missing sounds, with limits |
| `mud4all/packs.py` | Exporting and importing script and sound packs |
| `mud4all/wxutil.py` | Window helpers (names and instructions for the screen reader, `field_name`) |
| `mud4all/fonts.py` | List of monospaced fonts |
| `mud4all/worlds.py` | Saved worlds and automatic login |
| `mud4all/reconnect.py` | When to reconnect after a drop |
| `mud4all/updates.py` | New version notice (latest GitHub Release) |
| `mud4all/help/` | Help text: one file per language (`pt.py`, `es.py`, `en.py`) |
| `mud4all/help_ui.py` | Help window, with search |
| `mud4all/config.py` | JSON configuration; `read_json` and `write_json`, used by all data files |
| `mud4all/logs.py` | Per-world logs, rotation and cleanup |
| `mud4all/i18n.py` | Translations (the original text is in Portuguese) |
| `mud4all/assets/` | Icon in PNG, ICO and ICNS; BrMUD Engine logo (light and dark background) |

## Data files

They live in the [user folder](README-en.md#where-your-files-are) (on Linux, `$XDG_CONFIG_HOME/mud4all/` if the
variable is set).

- `config.json`: language, theme, colors, font, text size, encoding, default speech and muted lines.
- `worlds.json`: saved worlds, default world, each world's speech, whether it keeps a log, whether it plays the
  MUD's sounds and whether it downloads the missing ones.
- `scripts.json`: aliases, triggers and keys.
- `paths.json`: recorded paths (speedwalking), per world.
- `words.json`: saved words for completion, per world.
- `vipmud/`: copies of the imported `.set` files (`_todos/` and one folder per world), `vipmud.json` (enabled,
  world, `#exec` allowed) and `arquivos/<world>/`, the only folder `#file` and `#write` can touch.
- `variables.json`: script variables, global and per world, with value and default.
- `sounds/`: the sounds chosen in triggers; `sounds/<world>/`, the sounds requested by the MUD.
- `logs/`: the logs, one folder per world.

Deleting the folder resets everything. If one of these files is broken, MUD4all says so on startup and keeps a
copy of it in the same folder, ending in `.corrompido`.

## Translations

All interface text goes through `_()` and is written in Portuguese. Translations are in the `ES` and `EN`
dictionaries of `mud4all/i18n.py`. The test `tests/test_i18n.py` fails if any text is left untranslated, so add
the translation along with the new text.

## Installers

The [installers.yml](../.github/workflows/installers.yml) workflow builds all of them on GitHub. Run it in
**Actions > Instaladores > Run workflow** and download the result from the run page, which shows the name, size and
SHA256 of each one. When you push a tag such as `v0.2.0`, it also creates a draft in Releases with all of them.

| For | File | How it is built | Status |
| --- | --- | --- | --- |
| Windows 10 and 11 | `MUD4all-<version>-Win.exe` | PyInstaller 6 and Inno Setup, Python 3.13 | Tested |
| Windows 7 and 8 | `...-Win-Legacy.exe` | PyInstaller 5, Python 3.8 | Experimental |
| 32-bit Windows | `...-Win-Legacy-32.exe` | PyInstaller 5, 32-bit Python 3.8 | Experimental |
| macOS Apple Silicon | `MUD4all-<version>-macOS.dmg` | PyInstaller 6, local signature | Tested |
| macOS Intel | `MUD4all-<version>-macOS-Intel.dmg` | PyInstaller 6, local signature | Experimental |
| Debian 12, Ubuntu 24.04+ | `MUD4all-<version>-Linux.deb` and `...-Linux-ARM.deb` | Source plus the libraries the distribution lacks | Tested |
| Fedora | `MUD4all-<version>-Linux.rpm`, `...-Linux-ARM.rpm` | Source plus the libraries the distribution lacks | Experimental |
| Linux (x86_64) | `MUD4all-<version>-Linux.AppImage` | PyInstaller on Ubuntu 20.04 | Experimental |
| Arch (AUR) | `PKGBUILD` | `packaging/build_aur.py` | Experimental |

**Fedora, AppImage and AUR** (experimental): the `.rpm` is built on Fedora and the AppImage on Ubuntu 20.04, the
oldest base with a ready-made wxPython 4.2:

```bash
python3 packaging/build_rpm.py
```

```bash
docker run --rm --platform linux/amd64 -v "$PWD":/src -w /src ubuntu:20.04 sh packaging/appimage.sh
```

For the AUR, once the tag is on GitHub, run `python3 packaging/build_aur.py` (or download the workflow's
`aur-pkgbuild` artifact, which also has `.SRCINFO`) and push `PKGBUILD` and `.SRCINFO` to
`ssh://aur@aur.archlinux.org/mud4all.git`. You need an AUR account with your SSH key.

`python3 packaging/check_linux.py mud4all` checks an installed package: the window opens and speech-dispatcher
receives the MUD text. It does not replace testing with Orca.

If an experimental one fails, the others are still published. Each must be built on its own system, in the project
folder, with the project already [installed](#installing-from-source).

**Windows** (needs Inno Setup):

```powershell
winget install JRSoftware.InnoSetup
```

```powershell
.venv\Scripts\python -m pip install -e ".[build]"
```

```powershell
.venv\Scripts\python packaging\build_windows.py
```

For Windows 7 and 8, use a `.venv` with Python 3.8 and add `--legacy`; with 32-bit Python 3.8 you get the 32-bit
one. The installer is not signed, so SmartScreen warns: **More info > Run anyway**. Terminal mode does not work in
the packaged Windows program.

**macOS:**

```bash
.venv/bin/python -m pip install -e ".[build]"
```

```bash
.venv/bin/python packaging/build_macos.py
```

The app only gets a local signature. Without an Apple developer account (signing and notarization), macOS blocks it
the first time. The script builds for the processor of the Mac it runs on.

**Linux** (needs `dpkg-deb` and internet access):

```bash
python3 packaging/build_deb.py
```

The package installs into `/usr/lib/mud4all`. Python, wxPython and speech-dispatcher come from the distribution, as
package dependencies; `accessible_output3` and `miniaudio` are bundled.

Before publishing, install and check:

- speech with the screen reader running (NVDA, VoiceOver or Orca) and closed (system voice);
- a trigger's sound;
- the language, icon and logo in the About window;
- installing over the previous version, and uninstalling.

## Roadmap

- [x] Telnet connection, GMCP, CHARSET, ANSI and 256 colors
- [x] Full speech: voice types, interruption, muted lines and per-world speech
- [x] Saved worlds, automatic login, tabs and three languages
- [x] Command separator, aliases, triggers, keys and sounds
- [x] Script language compatible with VipMud `.set` files
- [x] MSP and GMCP sounds, music, looping, packs and downloads
- [x] Per-world logs, with rotation
- [x] Speedwalking and word completion
- [x] Installer for Windows 10 and 11 and for Apple Silicon macOS
- [x] Installer for Linux (.deb)
- [x] Experimental installers for Windows 7, 8 and 32-bit and Intel macOS
- [ ] Test the experimental ones on real machines

## Contributing

To send code, run the tests before the pull request, keep the interface to native controls only and translate any
new text.
