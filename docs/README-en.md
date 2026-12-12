<p align="center"><img src="../media/social-preview.png" alt="MUD4all, MUD client. Accessible with a screen reader. Windows, macOS and Linux." width="720"></p>

# MUD4all

[Português](../README.md) · **English** · [Español](README-es.md)

**A free MUD client, made for people who play with a screen reader.**
It runs on Windows, macOS and Linux, in Português, Español and English, and everything can be done with the keyboard.

## Download version 0.2.0

| Your system | Installer |
| --- | --- |
| Windows 10 and 11 (64-bit) | [Download for Windows 10 and 11](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win.exe) |
| Windows 7 and 8 (64-bit) | [Download for Windows 7 and 8](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win-Legacy.exe) (experimental) |
| 32-bit Windows | [Download for 32-bit Windows](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Win-Legacy-32.exe) (experimental) |
| macOS on Apple Silicon (M1 or newer) | [Download for macOS on Apple Silicon](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-macOS.dmg) |
| macOS on an Intel processor | [Download for macOS on Intel](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-macOS-Intel.dmg) (experimental) |
| Debian and Ubuntu | [Download for Linux (.deb)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.deb) |
| Debian and Ubuntu on ARM | [Download for Linux ARM (.deb)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux-ARM.deb) |
| Fedora | [Download for Fedora (.rpm)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.rpm) (experimental) |
| Fedora on ARM | [Download for Fedora ARM (.rpm)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux-ARM.rpm) (experimental) |
| Other distributions | [Download for Linux (AppImage)](https://github.com/victorabda/mud4all/releases/download/v0.2.0/MUD4all-0.2.0-Linux.AppImage) (experimental) |

The ones marked experimental have had little testing. See [how to install](#installation) or
[all versions](https://github.com/victorabda/mud4all/releases).

> Created and developed by Victor Augusto Borges Dias de Almeida · A BrMUD Engine project

## Contents

- [What it does](#what-it-does)
- [TormentaMUD](#tormentamud)
- [Installation](#installation)
- [Getting started](#getting-started)
- [Using MUD4all](#using-mud4all)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Terminal mode](#terminal-mode)
- [Where your files are](#where-your-files-are)
- [Try it and tell us](#try-it-and-tell-us)
- [For developers](#for-developers)
- [License](#license)

## What it does

- **Speaks the game** through your screen reader (VoiceOver, NVDA, JAWS or Orca) or the system voice, with the
  voice and speed you choose, even a different one for each MUD.
- **Saves your worlds** and logs your character in for you. Each world opens in a tab.
- **Aliases, triggers, keys and sounds** created in windows, with no programming.
- **Walks several steps at once** (speedwalking): `.3n2e`, or a recorded path, there and back.
- **Completes the words** you start typing, with the names that showed up in the game.
- **Reconnects by itself** when the connection drops.
- **Has help inside the program**, in the Help menu, and tells you when a new version is out.
- **Keeps logs** of everything that happened in the game, in text files that are easy to open.
- **Adapts to your vision:** light or dark theme, MUD colors, font and text size.

## TormentaMUD

[TormentaMUD](https://tormentamud.com.br/) is an online world played through text, in Portuguese, set in the
Brazilian tabletop RPG Tormenta: you explore Arton, fight, go on adventures and play with other people. It is a
BrMUD Engine project, and it is already in MUD4all's world list.

- **16 races and 15 classes** to create your character.
- **200 levels** and rebirth (remort), with permanent bonuses.
- **29 kingdoms and territories** to explore, with hundreds of areas.
- **Skills and spells**, with nine schools of magic.
- **Playing together:** groups, clans that go to war, an arena and chat channels.
- **A persistent world:** shops, a bank, auctions, houses, mounts, pets and weather.

Find out more at **[tormentamud.com.br](https://tormentamud.com.br/)** (in Portuguese). To play, choose TormentaMUD
in MUD4all's world list, or connect to `play.brmud.com.br`, port `4000`.

## Installation

Download the **installer** for your system.

| Your system | Installer |
| --- | --- |
| Windows 10 or 11 (64-bit) | [Windows](#windows-with-the-installer) (recommended) |
| Windows 7 or 8, or 32-bit Windows | [Older Windows](#windows-7-8-and-32-bit-with-the-installer) (experimental) |
| macOS on Apple Silicon (M1 or newer) | [macOS](#macos-with-the-installer) |
| macOS on an Intel processor | [macOS](#macos-with-the-installer) (experimental) |
| Debian 12, Ubuntu 24.04 or newer | [deb package](#linux-with-the-deb-package) |

"Experimental" means the installer is new and has had little testing. If something fails,
[tell us what happened](https://github.com/victorabda/mud4all/issues).

On other Linux distributions, or to run the code, see how to
[install from source](README-devs-en.md#installing-from-source).

### Windows with the installer

For 64-bit Windows 10 or 11.

1. Open the [latest release page](https://github.com/victorabda/mud4all/releases/latest) and, under **Assets**,
   download the file ending in `-Win.exe`, like `MUD4all-0.2.0-Win.exe`.
2. Open the downloaded file.
3. If Windows shows "Windows protected your PC", choose **More info** and then **Run anyway**. The warning
   appears because the installer is not digitally signed yet. Only download MUD4all from the page above.
4. Choose the language, accept the license and follow it to the end. You can create a desktop shortcut.

No administrator password is needed. Afterwards, open MUD4all from the Start menu.

NVDA, JAWS and SAPI 5 voices work out of the box. Narrator has no integration: it reads the menus and fields,
and the MUD text is spoken by the SAPI 5 voice.

**Updating:** download the installer for the new version and run it over the old one. Your worlds and settings
are kept. The program tells you when a new version is out.

**Uninstalling:** in **Settings > Apps**, choose MUD4all and **Uninstall**. At the end it asks whether to also
delete your worlds, passwords, scripts, sounds and logs. Answer **No** if you plan to install again: they stay in
[your files folder](#where-your-files-are).

### Windows 7, 8 and 32-bit with the installer

Experimental. On the [latest release page](https://github.com/victorabda/mud4all/releases/latest), under **Assets**, choose:

- 64-bit Windows 7 or 8: the file ending in `-Win-Legacy.exe`.
- 32-bit Windows (7, 8 or 10): the file ending in `-Win-Legacy-32.exe`.

Then follow the steps for [Windows with the installer](#windows-with-the-installer). On Windows 7, install updates
KB2533623 and KB2999226 first. If you use NVDA on Windows 7, you need a version older than 2024.1.

### macOS with the installer

There is one file for each processor; the Intel one is experimental. To find yours, open the Apple menu > **About This Mac**:
an Apple chip (M1 or newer) means Apple Silicon; an Intel processor means Intel.

1. On the [latest release page](https://github.com/victorabda/mud4all/releases/latest), under **Assets**, download the file ending in `-macOS.dmg` or `-macOS-Intel.dmg`.
2. Open the file and drag MUD4all to the **Applications** folder.
3. Open MUD4all. macOS will say it could not verify the program, because it is not signed by Apple. Close the
   warning.
4. Open **System Settings > Privacy & Security**, scroll to the message about MUD4all and choose **Open Anyway**.
   You only need to do this the first time.
5. To speak through VoiceOver, open VoiceOver Utility, go to General and check "Allow VoiceOver to be controlled
   with AppleScript". If macOS asks whether MUD4all may control VoiceOver, allow it.

To use the dialogs with the keyboard alone, without VoiceOver, turn on "Keyboard navigation" in System Settings >
Keyboard.

**Updating:** download the new `.dmg` and drag it over the old one. **Uninstalling:** move MUD4all to the Trash.

### Linux with the deb package

For 64-bit Debian 12, Ubuntu 24.04 or newer (and derivatives). There is one file for each processor: the one
ending in `-Linux.deb` is for Intel and AMD (`amd64`); the one ending in `-Linux-ARM.deb`, for ARM (`arm64`). The command
`dpkg --print-architecture` tells you which is yours.

1. On the [latest release page](https://github.com/victorabda/mud4all/releases/latest), under **Assets**, download the file ending in `.deb`.
2. In a terminal, go into the folder where you downloaded it and run:

```bash
sudo apt install ./MUD4all-*.deb
```

3. Open MUD4all from the applications menu, or type `mud4all` in the terminal.

On Linux, Orca is not listed as a speech engine: both Orca and MUD4all use speech-dispatcher. Under
**Speech > Speech engine**, besides the system's default voice, each installed synthesizer is listed (eSpeak NG,
RHVoice, Piper...). After installing a new synthesizer, log out and log in again.

`apt` also installs what is missing, including speech. **Updating:** install the new `.deb` the same way.
**Uninstalling:**

```bash
sudo apt remove mud4all
```

### Linux with the rpm package (Fedora)

Experimental: speech has not been tested on a real Fedora yet. Download the file ending in `-Linux.rpm` (Intel and AMD) or `-Linux-ARM.rpm` (ARM) and, in its folder, run:

```bash
sudo dnf install ./MUD4all-*.rpm
```

**Updating:** install the new `.rpm` the same way. **Uninstalling:**

```bash
sudo dnf remove mud4all
```

### Linux with the AppImage

Experimental, Intel and AMD only. It is a single file that runs without installing, for distributions with no package of their own. It uses your system's GTK 3 and speech-dispatcher. Download the file ending in `.AppImage` and, in its folder, run:

```bash
chmod +x MUD4all-*.AppImage
```

```bash
./MUD4all-*.AppImage
```

To remove it, just delete the file. If it complains about FUSE, run it with `--appimage-extract-and-run`.

### If something goes wrong

| What happens | What to do |
| --- | --- |
| Windows blocks the installer | Choose **More info** and then **Run anyway**. |
| The program does not speak through VoiceOver | Check the AppleScript option, in the [macOS](#macos-with-the-installer) section. |

## Getting started

1. Open the program: from the Start menu if you used the installer, or as shown in the [source installation](README-devs-en.md#installing-from-source).
2. Open **Connection > Worlds** (Ctrl+Shift+C; on macOS, Cmd+Shift+C).
3. The list already has TormentaMUD, a Brazilian MUD. Choose it and press **Connect**, or create a world of your own.
4. Type commands on the bottom line and press Enter. Use Tab to move to the game text and back.
5. To stop speech right away, press Ctrl.

## Using MUD4all

### Worlds

In **Connection > Worlds** you create, edit, delete and connect worlds. Each world has a name, address and port
and, if you like, a character, password, the text the MUD uses to ask for the name, a delay before logging in and
commands to send after entering. With **Set as default**, the world connects by itself when the program opens. For
a connection without saving, use **Quick connect** (Cmd/Ctrl+Shift+R). If you like the world, **Connection >
Save world** opens the form already filled in, for you to check and save.

Automatic login waits for the MUD to ask for the name, sends the password when it asks (or when the server turns
echo off), and sends the commands 2 seconds later.

> The password is stored as plain text in `worlds.json`, which only your user can read.

### Automatic reconnection

**Connection > Reconnect automatically** is on by default. If the connection drops, MUD4all tells you and tries
again after 10, 30 and 60 seconds and, if none works, stops trying. With the login saved in the world, it logs
in by itself.

It does not reconnect when you choose **Disconnect** or leave the game with `quit`, `sair`, `salir`, `logout` or
menu option `0`. **Disconnect** also cancels a reconnection in progress.

### Help and new versions

**Help > How to use MUD4all** (Cmd/Ctrl+Shift+H) opens the help inside the program: choose a topic with the arrow
keys and press Enter to read it, or type a word in **Search help**. There are step-by-step lessons on aliases,
triggers, keys and script commands. In the script windows, the **Help** button (or the same shortcut) opens the
right lesson.

When it opens, the program checks GitHub and tells you if there is a new version. It does not download or install
anything by itself. Use **Help > Check for a new version** to check right away, or uncheck **Notify me of new
versions at startup**.

### Tabs

Each world opens in its own tab. If the world is already open, the program just goes to its tab. Only the active
tab speaks. The others keep the text and get a `*` in their name. When you switch tabs, the program says the
number, the name and whether the world is connected.

### Speech

- **Speech > Stop talking now** (Cmd/Ctrl+Shift+P) silences the voice and empties the queue. Pressing Ctrl alone also silences it.
- **Speech > MUD speech on/off** (Numpad * or Cmd/Ctrl+Shift+F) turns reading of the MUD text on and off.
- **Reread the last lines:** Alt+1 (on macOS, Option+1) speaks the last line received, Alt+2 the one before, up to
  Alt+9. It works in the current tab, even with MUD speech off.
- **Speech engine, Voice and Speed** adjust the voice of the MUD text. Voices are grouped into Portuguese,
  English and Spanish, with up to 20 in each.
- **Voice types** (Cmd/Ctrl+Shift+V) sets up each kind of voice. Output review stays with the screen reader by
  default, and so does the echo of what you type.
- With **VoiceOver**, which cuts one text off when another arrives, each MUD text waits for the previous one to
  end, and **Speed** tells MUD4all how fast VoiceOver reads: if texts cut each other off, lower it; if they take
  long to start, raise it. Turning MUD speech off (Cmd+Shift+F or the numeric keypad *) silences it at once.
- For MUD4all to speak through VoiceOver, check **VoiceOver Utility > General > Allow VoiceOver to be controlled
  with AppleScript**. Without it, MUD4all warns you in a window.
- **Read prompt** decides whether the prompt marked by the MUD is read. Only text the MUD ends with EOR or GA counts as a prompt; everything else is read normally, even without a line break.
- **Muted lines** takes patterns such as `* waves at you.`, with the action "Don't speak" or "Don't speak or
  show". Wildcards: `*` any text, `?` one character, `#` a digit, `%` a letter, `[abc]` and `[!abc]`.
- The **speech engine** applies to the whole program. If the chosen screen reader is not running, MUD4all uses
  the automatic one until it comes back.
- The other changes (voice, speed, mode, read prompt) made with a saved world in the active tab are saved only
  for that world. The first item of the Speech menu shows whose settings they are, and **Go back to the default
  speech in this world** undoes them.

### Scripts

In the **Scripts** menu you create aliases, triggers and keys. Each one can apply to all worlds or only to the
tab's world, and can be turned off without being deleted. If a world's item and a global one have the same name,
the world's wins. To create one for a single world, the world must be saved.

In the lists of aliases, triggers and keys, everything can be done with the keyboard:

| Key (on macOS, Cmd instead of Ctrl) | Action |
| --- | --- |
| Ctrl+N | Creates a new one |
| Enter | Edits |
| Ctrl+D | Duplicates |
| Space | Turns on or off |
| Delete | Deletes, after confirming |
| Esc | Closes |

#### Command separator

What you type reaches the MUD exactly as written, including the `;` of the MUD's own aliases. To send several
commands on one line, choose the `;;` or `|` separator in **Preferences**:

```
stand;;get sword;;look
```

With the separator on, start the line with `\` to send it as is. The same choice is in the menu
**Scripts > Split commands** (Off, `;;` or `|`).

#### Aliases

An alias is a nickname for one or more commands.

1. Open **Scripts > Aliases** and choose **New**.
2. In **When I type**, write the nickname, for example `dw`.
3. In **Send these commands**, write one per line.
4. Save.

`%1` is the first word typed after the nickname, `%2` the second, and `%0` is everything.

| Alias | Command | You type | The MUD gets |
| --- | --- | --- | --- |
| `k` | `kill %1` | `k orc` | `kill orc` |
| `gt` | `group tell %0` | `gt let's go north` | `group tell let's go north` |

#### Triggers

A trigger does something by itself when a text appears in the game.

1. Open **Scripts > Triggers** and choose **New**.
2. In **When this appears**, write the text, for example `You are hungry`.
3. In **Compare**, choose **The line contains the text** or **The whole line, with wildcards**.
4. Say what to do: send commands, play a sound, speak other text, not speak the line or hide it.
5. Save.

With wildcards, `*` is any text, `#` a digit and `?` one character. What each `*` catches goes into `%1`, `%2`:
with `* arrives from the north.` and the command `look %1`, the line "An orc arrives from the north." sends
`look An orc`.

**Ctrl+Shift+T** turns all triggers off and on again. A trigger that keeps firing without stopping is turned off
automatically, with a warning.

#### Sounds

In a trigger, use **Choose sound** and **Listen**, and adjust the volume. The file is copied into the MUD4all
folder, so the trigger keeps working if the original is moved. For variety, have numbered files (`sword1.wav`,
`sword2.wav`) and check **Pick a random numbered file**.

A trigger can also:

- **Repeat until I stop it:** the sound plays forever, until you stop the sounds or another trigger does.
- **Play as background music:** one music per tab, with the music volume. Asking for the same music again does
  not restart it.
- **Stop the sounds that are playing:** for example, when "The fight is over" appears.

**Scripts > New trigger from the last line** (Ctrl+T) opens a trigger with the last line received already
written: just choose the sound and save.

In the **Sounds** menu:

| Item | Shortcut |
| --- | --- |
| Mute sounds | |
| Effects volume | |
| Music volume (starts at 50%, so it does not cover speech) | Alt+PageUp and Alt+PageDown (on macOS, Option) |
| Stop the music | Ctrl+Shift+M |
| Stop sounds | Ctrl+Shift+S |
| Play sounds from background tabs | |
| Open the sounds folder | |
| Sounds requested by the MUD | |

The music of a background tab is muted and comes back when you choose the tab.

#### Sounds sent by the MUD

Some MUDs play sounds on their own, through GMCP or MSP. This is on for every saved world. To turn it off for one,
uncheck **Play sounds sent by the MUD** in **Connection > Worlds > Edit**.

- The files go in the world's sounds folder (`sounds/<world name>`). Many MUDs offer a sound pack to download:
  copy it into that folder.
- **Sounds > Sounds requested by the MUD** shows the latest requests and which files are missing.
- MIDI music does not play: convert it to OGG or MP3 and keep the same name.
- **Download missing sounds:** if the MUD says where to download them, MUD4all asks the first time (you see the
  address) and remembers the answer. You can change it to **Always** or **Never** in the world's settings.
- Lines like `!!SOUND(thunder.wav)` are never shown or spoken. If they appear in the middle of a player's message,
  they are ordinary text and play nothing.

#### Giving scripts and sounds to another player

**Scripts > Export scripts and sounds** writes a `.zip` file with the chosen aliases, triggers and keys and the
triggers' sounds. **Scripts > Import scripts and sounds** shows what each item sends to the MUD before saving
anything: only import packs from people you trust. Sounds in the pack never replace yours.

#### VipMud scripts

MUD4all reads VipMud `.set` files unchanged: aliases, triggers, keys, variables, `#if`, alarms, `#say`, `#play`
and almost every other command in the manual.

1. Open **Scripts > Import VipMud folder** and choose the folder with `start.set` and the MUD folders. For just
   some files, use **Scripts > Import VipMud files**.
2. In the list, each file shows which world it applies to. Space changes it. `start.set` applies to all; a file in
   a MUD's folder applies to the world with the same name.
3. Press Enter. The files are copied (the originals do not change) and a report shows, line by line, what works
   and what was ignored. If there is a `Sounds` folder nearby, the program offers to copy the sounds.

In **Scripts > VipMud files** you turn each file on or off, reload it, open it in the editor and delete it. A file
that is off only loads when another script asks for it, with `#load`. In **Scripts > Script variables** you see
and change the variables; their values are kept from one session to the next.

What MUD4all takes care of for you:

- Text coming from the game never becomes a script command, even if it contains `#`, `{` or `;`.
- `#exec` inside a trigger, which would run what another person wrote in the game, stays blocked until you allow
  it for that file.
- File keys that MUD4all already uses (such as Ctrl+1 to 9) stay with MUD4all; the report says which.
- Scripts send at most 20 commands per second, so the MUD does not disconnect you.
- **Scripts > Stop scripts** (Ctrl+Shift+X) stops alarms, waits, `#gagon`, sending and walking.

`#` commands typed on the command line only work with **Preferences > Run typed script commands (#)**. Without
this option, what you type goes straight to the MUD. What you create this way (an `#alias`, for example) lasts
until you close the program. With the option on, `@name` on the typed line becomes the variable's value (before
looking for the alias), and a line starting with `>` goes to the MUD as is, with no alias or variables; this also
applies in terminal mode. In the alias, trigger and key windows, a line starting with `#` is also a script, and
`@name` becomes the variable's value when it exists.

#### Keys

A key sends commands when you press it.

1. Open **Scripts > Keys** and choose **New**.
2. In the **Press the key** field, which already has the cursor, press the key or combination. `Tab` moves to the
   next field. If you prefer, choose the key from the list. On macOS, the F keys may need the `fn` key too.
3. Write the commands, one per line, and save.

Function keys and the numeric keypad work on their own; letters, numbers and arrows need Ctrl or Alt. Shortcuts
the program already uses are refused. NVDA and JAWS use the numeric keypad: if a key does not respond, choose
another.

### Word completion

Type the beginning of a word and press **Ctrl+Space** (on macOS, **Option+Space**). If the game mentioned a
Garmok, `kill ga` becomes `kill Garmok`, and the program speaks the word. Press again for the next one; after the
last, what you had typed comes back.

- The search starts with the words you saved and then looks at the game text, from newest to oldest.
- Accents and capital letters do not matter.
- **Ctrl+Shift+Space** (on macOS, Option+Shift+Space) saves the word at the cursor, in the output or on the
  command line. To save a phrase, select it first.
- **Scripts > Saved words** shows each world's list, to add, change and remove.

### Paths (speedwalking)

**Short form:** start the line with a dot and type the directions with their counts. `.3n2e` walks north three
times and east twice; `..3n2e` walks back (`w`, `w`, `s`, `s`, `s`). The directions are `n`, `s`, `e`, `w`, `u`,
`d`, `ne`, `nw`, `se` and `sw`. You need at least one number; without it, the line goes to the MUD as usual.

**Recorded paths:**

1. Choose **Scripts > Paths > Start recording**.
2. Walk as usual, typing or using your keys. **Erase last step** undoes a mistake.
3. Choose **Finish recording** and give it a one-word name, such as `temple`. You can remove useless
   back-and-forth moves and keep directions only.
4. Type `.temple` to go and `..temple` to come back.

Walking back only works if every step is a direction: a path with `open door` goes but does not come back. In
**My paths** you can see, change, create and remove paths. Each world has its own.

- **Stopping:** Scripts > Paths > Stop walking, or Ctrl+Shift+X. You can also pause and resume.
- **Safe walk:** the next step is only sent when a script runs `#ok`. Create a trigger with something the game
  writes when you enter a room (the list of exits, for example) and put `#ok` in its commands.
- A path can be called from what you type, from an alias or from a key. A window trigger cannot call a path
  directly, so that another player cannot move your character.

### Logs

Everything that appears in the output is written to `logs/<world name>/YYYY-MM-DD-HHMMSS-<character>.txt`, inside
[your files folder](#where-your-files-are). In the **Logs** menu:

- **Find on screen**, **Find previous** and **Find next:** see [Find on screen](#find-on-screen).
- **Record a log for this world:** turns the log of the tab's world on and off. It starts on.
- **Open the current log**, **Open this world's log folder** and **Open the folder with all logs:** open them in
  Finder, File Explorer or the Linux file manager.
- **Log options:** goes to Preferences, with the settings that apply to all worlds:

| Option | Default | What it does |
| --- | --- | --- |
| Maximum size of each file | 5 MB | When it reaches the limit, the log continues in another file |
| Limit per world | 200 MB | Past the limit, that world's oldest logs are deleted |
| Delete logs older than | Never | Deletes by age (7, 30, 90 or 365 days) |
| Record the date and time on each line | Off | Puts the date and time, like `[2026-12-09 15:30:05]`, at the start of each line |

When you rename a world, its logs move to the folder with the new name.

The cleanup only deletes files with names MUD4all creates: to keep a log, rename or move the file. The world's
password is not recorded. Neither are lines muted with "Don't speak or show".

### Find on screen

**Ctrl+F** asks what to look for and moves the output cursor to the most recent line with that text, which is
spoken. **F3** continues upwards and **Shift+F3** goes back down (on macOS, Cmd+G and Cmd+Shift+G, with no need
for the `fn` key). Case and accents make no difference. All three are also in the Logs menu. **Tab** returns to
the command line.

### Appearance (View menu)

- **Encoding:** Automatic (default), ISO-8859-1 or UTF-8. It applies immediately, even while connected.
- **MUD colors:** off by default.
- **Font:** the default (Consolas on Windows, Andale Mono on macOS, Monospace on Linux) or one of the
  installed monospaced fonts. It applies to all tabs and worlds.
- **Text size:** Default (12 points), Bigger (Cmd/Ctrl +) or Smaller (Cmd/Ctrl -), from 10 to 24 points. It
  applies to all tabs and worlds.
- **Theme:** Dark (default) or Light.
- **Ignore blank lines:** on by default. Empty lines sent by the MUD do not appear on screen or in the log, and
  the screen reader moves through the text without stopping on them.
- **Wrap long lines:** on by default. Turn it off to see ASCII maps without wrapping.
- **Clear window** (Cmd/Ctrl+L): erases the text of the current tab. The log does not change.

### Language

In **Preferences** (on macOS, in the MUD4all menu, with Cmd+comma; on Windows and Linux, in the Home menu) you
choose Português, Español, English or Automatic, which follows the system language. The menus change immediately.
The same window has the text size and the option to turn off the numeric keypad `*` shortcut. macOS's own menus
(Window, Hide, Quit) change when you reopen the program.

## Keyboard shortcuts

On macOS, use Cmd where it says Ctrl.

| Shortcut | Action |
| --- | --- |
| Enter | Sends the command |
| Shift+Enter | New line on the command line (each line becomes a command) |
| Up / Down arrow | Command history |
| Tab or Shift+Tab | Switches between the output and the command line |
| Ctrl | Stops speech |
| Numpad * or Ctrl+Shift+F | Turns speech of the MUD text on and off |
| Ctrl+Shift+P | Stops speaking right away |
| Alt+1 to Alt+9 (on macOS, Option) | Speaks a received line again: 1 is the last, 2 the one before, up to the ninth |
| Ctrl+Shift+Up / Down arrow | Faster / slower speech |
| Ctrl+Shift+V | Voice types |
| Ctrl+Shift+C | Worlds |
| Ctrl+Shift+R | Quick connect |
| Ctrl+R | Reconnects the tab's world |
| Ctrl+Shift+H | Help |
| Ctrl+1 to Ctrl+9 | Goes to tab 1 to 9 |
| Ctrl+W | Closes the tab |
| Ctrl+L | Clears the window text |
| Ctrl+F | Finds text in the output, from newest to oldest |
| F3 or Ctrl+G | Finds the previous match (higher up) |
| Shift+F3 or Ctrl+Shift+G | Finds the next match (lower down) |
| Ctrl+Shift+T | Turns triggers on and off |
| Ctrl+T | New trigger from the last line received |
| Ctrl+Space (on macOS, Option) | Completes the word |
| Ctrl+Shift+Space (on macOS, Option+Shift) | Saves the word at the cursor |
| Ctrl+Shift+X | Stops VipMud scripts (alarms, waits and sending) and walking |
| Ctrl+Shift+M | Stops the music |
| Ctrl+Shift+S | Stops all sounds |
| Alt+PageUp / Alt+PageDown (on macOS, Option) | Louder / quieter music |
| Ctrl + and Ctrl - | Makes the text bigger and smaller |
| Ctrl+comma | Preferences (macOS) |
| Ctrl+Q | Quit |

## What the MUD knows about your client

When it connects, MUD4all tells the MUD the client name, which includes the system and the processor (a MUD with
GMCP also gets the version). **About** shows yours.

| System | Name sent |
| --- | --- |
| Windows 10 and 11 | `MUD4ALL-WIN` |
| Windows 7 and 8 | `MUD4ALL-WIN-LEGACY` |
| 32-bit Windows | `MUD4ALL-WIN-LEGACY-32` |
| macOS on Apple Silicon | `MUD4ALL-MACOS` |
| macOS on Intel | `MUD4ALL-MACOS-INTEL` |
| Linux | `MUD4ALL-LINUX` |
| Linux ARM | `MUD4ALL-LINUX-ARM` |

## Terminal mode

To play on the Linux console or over SSH, with no window, go into the MUD4all folder and run (if you installed the `.deb`, just type `mud4all --terminal`):

```bash
python3 -m mud4all --terminal
```

Type `/help` to see the commands. The game text comes out line by line, for the terminal screen reader to read.
More details in [README-devs-en.md](README-devs-en.md#terminal-mode).

## Where your files are

Your worlds, settings, scripts, sounds and logs live outside the program folder, so updating deletes nothing.

| System | Folder |
| --- | --- |
| macOS | `~/Library/Application Support/mud4all/` |
| Windows | `%APPDATA%\mud4all\` |
| Linux | `~/.config/mud4all/` |

To make a backup, copy that folder. It holds your characters' passwords as plain text: do not send it to anyone.

## Try it and tell us

MUD4all is still being developed, and reports from people who play with a screen reader are the best help.
[Open an issue on GitHub](https://github.com/victorabda/mud4all/issues) saying your system, your screen reader and
what happened. English, Spanish and Portuguese are welcome.

The installers for Windows 7, 8 and 32-bit, macOS and Linux are new: reports about them help a lot.

## For developers

Technical details, code structure, tests and roadmap are in [README-devs-en.md](README-devs-en.md).

## License

MUD4all is free software, under the [GNU GPL version 3](../LICENSE) or later: you may use, study, modify and
redistribute it. Whoever distributes the program, modified or not, must also provide the source code, under the
same license.

There is an [additional permission](../EXCEPTION.md) so the program can work with the screen reader libraries.

The libraries made by others that the program uses, and their licenses, are listed in
[THIRD-PARTY.md](../THIRD-PARTY.md).
