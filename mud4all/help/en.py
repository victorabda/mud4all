"""Ajuda em inglês. Ver o formato em `help/__init__.py`."""

TOPICS = [
    ("start", "Getting started", """\
1. Open the Connection menu and choose Worlds ({mod}+Shift+C).
2. The list already has TormentaMUD. Choose the world and press Connect.
3. Type commands on the bottom line and press Enter.
4. Use Tab to move to the game text and back.
5. To stop speech right away, press Ctrl.

In this help, choose a topic from the list with the arrow keys and press Enter to read it. The Search field, above the list, looks for a word in every topic.

Want the program to do things for you? Start with the topic "Scripts: where to start"."""),

    ("worlds", "Worlds and connection", """\
A world is a saved MUD, with its address and, if you like, your character.

To save a world and log in automatically:

1. Open the Connection menu and choose Worlds ({mod}+Shift+C).
2. Choose New.
3. Fill in the name, address and port.
4. Fill in the character and password.
5. Save and press Connect.

Next time, MUD4all waits for the game to ask for the name and password and answers for you. In the field for commands to send on connect, one per line, write what you want to do right after logging in.

A default world connects when the program opens. To connect without saving, use Quick connect ({mod}+Shift+R). Afterwards, Connection, Save world opens the form already filled in, for you to check and save.

Each world opens in a tab. {mod}+1 to {mod}+9 switch tabs and {mod}+W closes one. Only the active tab speaks.

Reconnect automatically, in the Connection menu, is on by default: if the connection drops, the program tries again a few times. It does not reconnect when you leave the game (quit) or choose Disconnect. Disconnect also cancels a reconnection in progress. {mod}+R reconnects right away."""),

    ("speech", "Speech", """\
{mod}+Shift+F, or the numeric keypad asterisk, turns reading of the game text on and off.
Ctrl stops speech right away.
{alt}+1 repeats the last line received, {alt}+2 the one before, up to {alt}+9.
{mod}+Shift+Up or Down changes the speed.

In the Speech menu you choose the engine, voice and speed. With VoiceOver, which cuts a text off when another arrives, each text waits for the previous one to end, and the speed tells the program how fast VoiceOver reads: if texts cut each other off, lower it; if they take long to start, raise it. With a saved world, these settings apply only to it. In Voice types ({mod}+Shift+V) each kind of text can have its own voice.

Typing does not stop the system voice; to stop it when you type, check the option in Voice types. JAWS, NVDA and other screen readers, however, stop talking at every key press, and the program cannot prevent it: to keep hearing the game text while you type, choose the system voice in Speech, Speech engine. The typing echo is done by the screen reader and is set there.

Muted lines, in the Speech menu, mutes or hides repetitive lines. The asterisk stands for any text, for example: * waves at you."""),

    ("scripts", "Scripts: where to start", """\
A script is automatic help: the program does for you something you would do by hand. You do not need to know how to program.

There are three kinds, all in the Scripts menu:

Alias: you type a little and the program sends a lot. Use it for long commands you repeat. Example: type dw to drink water from your canteen.

Trigger: the program reacts to a text that appears in the game. Use it for what you would do every time you saw that message. Example: when "You are hungry" appears, eat bread.

Key: you press a key and the program sends commands. Use it for things that need to be fast. Example: press F5 to look around.

In short: if you start it by typing, it is an alias. If you start it by pressing a key, it is a key. If the game starts it by writing something, it is a trigger.

Each one can apply to all worlds or to just one. Nothing is lost when you turn one off: you can turn it on again.

In the three lists: {mod}+N creates, Enter edits, {mod}+D duplicates, Space turns on or off, Delete deletes and Esc closes. In the lists and the edit windows, {mod}+Shift+H opens the help for that subject.

Start with the topic "Aliases: your first one"."""),

    ("alias_first", "Aliases: your first one", """\
An alias is a nickname. You type a little, and the MUD gets the whole command.

Let's turn dw into "drink water from canteen".

1. Open the Scripts menu and choose Aliases.
2. Press {mod}+N to create a new one.
3. In the "When I type" field, write: dw
4. In the "Send these commands (one per line)" field, write: drink water from canteen
5. In "Applies to", choose all worlds or only this one.
6. Save, and press Esc to close the list.

To try it: on the command line, type dw and press Enter. The MUD gets "drink water from canteen".

An alias can send several commands, one per line. For example, the alias leave with these three lines:

    sheathe sword
    open door
    north

The nickname must be a single word, and it only works when it is the first word of what you type.

Next topic: "Aliases: with a target"."""),

    ("alias_params", "Aliases: with a target", """\
Sometimes part of the command changes. When you attack, the target is always different. That is what %1 (percent one) is for: it is replaced by the first word you type after the nickname.

Create an alias like this:

When I type: k
Send these commands: kill %1

Now:

Typing k orc, the MUD gets "kill orc".
Typing k wolf, the MUD gets "kill wolf".

%2 is the second word. An alias gv with the command "give %1 to %2" turns "gv bread john" into "give bread to john".

%0 (percent zero) is everything after the nickname. An alias gt with the command "group tell %0" turns "gt let's go north" into "group tell let's go north".

An alias can also call another alias.

If a world's alias and an all-worlds alias have the same nickname, the world's one wins."""),

    ("trigger_first", "Triggers: your first one", """\
A trigger watches the game text. When what you asked for appears, it does something by itself.

Let's eat whenever the game says "You are hungry".

1. Open the Scripts menu and choose Triggers.
2. Press {mod}+N to create a new one.
3. In "Name (optional)", write: hunger
4. In "When this appears", write: You are hungry
5. In "Compare", keep: The line contains the text
6. In "Send commands (one per line)", write: eat bread
7. Save.

Done. The next time that sentence appears, MUD4all sends "eat bread". Upper and lower case make no difference.

An easier way, without copying the sentence: when the message appears in the game, press {mod}+T. The trigger window opens with the last line already written. Delete the part that changes from one time to another and say what to do.

{mod}+Shift+T turns all triggers off at once, and on again.

If a trigger keeps firing without stopping, the program turns it off and tells you."""),

    ("trigger_wildcards", "Triggers: parts that change", """\
Many messages change one part: "An orc arrives from the north", "A wolf arrives from the north". To catch them all, use a wildcard.

1. Create a new trigger.
2. In "When this appears", write: * arrives from the north.
3. In "Compare", choose: The whole line, with wildcards
4. In "Send commands", write: look %1

The asterisk stands for any text, and what it catches goes into %1. When "An orc arrives from the north." appears, the MUD gets "look An orc".

With two asterisks you have %1 and %2. The pattern "* tells you '*'" catches who spoke in %1 and what they said in %2.

Careful: with wildcards, the pattern must match the whole line, including the final period. If there is more text before or after, put an asterisk there.

Other wildcards:
Question mark: any one character.
Number sign (#): a digit from 0 to 9.
Percent (%): a letter.

For safety, what a wildcard catches never becomes a second command, even if another player writes a semicolon."""),

    ("trigger_speech", "Triggers: speaking and muting", """\
A trigger does not have to send commands. It can just change what you hear.

Speak a shorter text:

1. In "When this appears", write: * tells you '*'
2. In "Compare", choose: The whole line, with wildcards
3. In "Speak other text", write: %1: %2

When "Ann tells you 'hi'" appears, you only hear "Ann: hi".

To not speak a line: check "Do not speak the line". It stays on screen and in the log, but you do not hear it. Good for repeated messages, like the weather.

To hide a line: check "Hide the line". It does not appear, is not spoken and does not go to the log.

To only mute or hide, you can also use Muted lines, in the Speech menu."""),

    ("trigger_sounds", "Triggers: playing sounds", """\
A sound warns you faster than speech.

1. Create or edit a trigger.
2. Press the "Choose sound" button and pick a WAV, MP3, OGG or FLAC file.
3. Use "Listen" to check it.
4. If you like, change the "Sound volume".
5. Save.

The file is copied into the MUD4all folder, so you can delete or move the original.

Other options:

"Pick a random numbered file": if there are sword1.wav, sword2.wav and sword3.wav, one of them plays each time.

"Repeat until I stop it": the sound plays forever. To stop it: {mod}+Shift+S.

"Play as background music": one music per tab. To stop it: {mod}+Shift+M.

"Stop the sounds that are playing": use it in another trigger to end things. For example, one trigger plays battle music when "attacks you" appears, and another stops the sounds when "The fight is over" appears."""),

    ("keys", "Keys: commands on a key", """\
A key sends commands when you press it.

Let's make F5 look around.

1. Open the Scripts menu and choose Keys.
2. Press {mod}+N to create a new one.
3. The cursor is already in the "Press the key" field. Press F5. On macOS you may need to hold the fn key too.
4. Press Tab until "Send these commands (one per line)" and write: look
5. Save.

If you prefer not to press the key, pick it in "Or choose from the list".

Which keys work:

F1 to F12 and the numeric keypad work on their own.
Letters, numbers and arrows need {mod} or {alt} with them.
Shortcuts the program already uses are refused, with a warning.

NVDA and JAWS use the numeric keypad. If a key does not respond, choose another."""),

    ("words", "Completing words", """\
So you do not have to type hard names, type the beginning of the word and press {word}+Space. If the game mentioned a Garmok, type "kill ga", press {word}+Space and the line becomes "kill Garmok". The program speaks the word it inserted.

If that is not the one, press again to hear the next. After the last one, what you had typed comes back.

The program looks first in the words you saved and then in the text the game sent, from newest to oldest. Accents and capital letters do not matter.

To save a word, put the cursor on it, in the game text or on the command line, and press {word}+Shift+Space. To save a phrase, select it first. In Scripts, Saved words, you can see, change and remove the list. Each world has its own."""),

    ("walk", "Paths (speedwalk)", """\
To walk several steps at once, start the line with a dot and type the directions with their counts:

    .3n2e

That walks north three times and east twice. The directions are n, s, e, w, u, d, ne, nw, se and sw. You need at least one number. With two dots you walk the way back: ..3n2e walks west twice and south three times.

You can also record a path and give it a name:

1. In Scripts, Paths, choose Start recording.
2. Walk as usual. If you make a wrong step, use Erase last step.
3. Choose Finish recording and type a one-word name, for example temple.

From then on, type .temple to go and ..temple to come back. In My paths you can see, change and remove paths. Each world has its own.

To stop halfway, use Scripts, Paths, Stop walking, or {mod}+Shift+X.

With Safe walk on, the next step is only sent when a script runs #ok. Create a trigger with something the game writes when you enter a room, such as the list of exits, and put #ok in its commands. In a script file it looks like this:

    #trigger {Exits: *} {#ok}

A path can be called from what you type, from an alias or from a key."""),

    ("recipes", "Ready-made recipes", """\
Copy them and change the words to the ones your MUD uses.

Walking with the numeric keypad (create a key for each):
Keypad 8: north
Keypad 2: south
Keypad 4: west
Keypad 6: east
Keypad 5: look

Knowing when someone talks to you (trigger):
When this appears: tells you
Compare: The line contains the text
Sound: a short alert

Taking what the enemy left (trigger):
When this appears: * is dead!
Compare: The whole line, with wildcards
Send commands: get all corpse

Getting ready with one word (alias):
When I type: prep
Send these commands, one per line:
    stand
    wield sword
    wear shield

Drinking a potion when health is low (trigger):
When this appears: Health: *
Compare: The whole line, with wildcards
Send commands:
    #if {%1 < 30} {drink potion}

This last one uses a script command, explained in "Advanced: conditions and time"."""),

    ("scripts_help", "My script does not work", """\
Check in this order.

1. Is it on? In the list, an item that is off ends with the word "off". Press Space to turn it on.
2. Does it apply to this world? An item "only in" another world does not work here.
3. For a trigger: {mod}+Shift+T turns all triggers off. Press it again to turn them on.
4. For a trigger: is the text the same as in the game? Punctuation counts. The safest way is to wait for the message and press {mod}+T.
5. With wildcards: does the pattern match the whole line? Try an asterisk at the start and at the end, or use "The line contains the text".
6. For an alias: is the nickname the first word of what you typed?
7. For a key: your screen reader or the system may be using it. Try another.
8. Did the MUD understand? Type the command by hand and see the answer.

To send several commands on one typed line, you need to turn on a separator in Preferences: double semicolon or vertical bar. A single semicolon goes straight to the MUD."""),

    ("adv_commands", "Advanced: # commands", """\
Commands that start with # are VipMud's script language. With them a script can make decisions, count and wait. You do not need them for the basics.

Where to write them:

In the alias, trigger and key windows: a line starting with # in the commands field is a script command.

In a text file ending in .set, imported in Scripts, Import VipMud files. This is best for keeping many of them.

On the command line: only if you turn on "Run typed script commands (#)" in Preferences. What you create this way lasts until you close the program.

The three kinds, written as commands:

    #alias dw {drink water from canteen}
    #trigger {*You are hungry*} {eat bread}
    #key F5 {look}

Braces group what goes together. Inside them, a semicolon separates one command from the next:

    #alias prep {stand;wield sword;wear shield}

Careful: in #trigger the pattern must match the whole line. That is why there is an asterisk at the start and at the end."""),

    ("adv_variables", "Advanced: variables", """\
A variable is a named box where a script keeps a value to use later.

#var creates or changes a variable. To read the value, write @ before the name.

Example: choose a target once and attack it many times.

    #var target orc
    #alias target {#var target %1}
    #alias m {kill @target}

Typing target wolf, the target becomes wolf. Typing m, the MUD gets "kill wolf".

To count, use #math, which does the sum and keeps the result:

    #var deaths 0
    #trigger {* is dead!} {#math deaths {@deaths + 1};#say {Deaths: @deaths}}

#say speaks a text without sending anything to the MUD.

The values are kept when you close the program. In Scripts, Script variables, you can see and change each one."""),

    ("adv_logic", "Advanced: conditions and time", """\
#if does something only when the condition is true. First comes the condition, then what to do and, if you like, what to do otherwise.

    #trigger {Health: *} {#if {%1 < 30} {drink potion}}
    #trigger {Mana: *} {#if {%1 < 20} {meditate} {#say {mana is fine}}}

#wait pauses, in seconds, between one command and the next:

    #alias rest {sit;#wait 10;stand}

#alarm runs something after some time. With a negative number, it repeats forever. If you give the alarm a name, you can stop it later, with #unalarm and @ before the name:

    #alias saving {#alarm autosave -300 {save}}
    #alias nosaving {#unalarm @autosave}

Typing saving, the game is saved every 300 seconds. Typing nosaving, the alarm stops.

To stop all alarms, waits and sending at once: {mod}+Shift+X."""),

    ("adv_output", "Advanced: sound, speech and lines", """\
#play plays a sound from the sounds folder:

    #trigger {* has arrived.} {#play {arrive.wav}}

#playloop repeats the sound until it is stopped:

    #alias music {#playloop {theme.mp3}}

#say speaks a text:

    #trigger {*You are poisoned*} {#say {poison!}}

#gagline hides the line that fired the trigger. With voice, it appears on screen but is not spoken:

    #trigger {*A mosquito buzzes*} {#gagline}
    #trigger {*The wind blows*} {#gagline voice}

#sub replaces the line with a shorter one:

    #trigger {* tells you '*'} {#sub {%1: %2}}"""),

    ("vipmud", "VipMud scripts", """\
MUD4all reads VipMud .set files unchanged: aliases, triggers, keys, variables, #if, alarms, #say, #play and almost every other command.

To bring your scripts:

1. Open the Scripts menu and choose Import VipMud folder, the folder with start.set and the MUD folders. For just some files, choose Import VipMud files.
2. In the list, Space changes which world each file applies to. start.set applies to all.
3. Press Enter. The files are copied, the originals do not change, and a report shows, line by line, what works and what was ignored.

In Scripts, VipMud files, you turn each file on or off, reload it, open it in the editor and delete it. A file that is off only loads when another script asks for it (#load).

For safety, #exec inside a trigger, which would run what another person wrote in the game, stays blocked until you allow it for that file. Text that comes from the game never becomes a script command.

With "Run typed script commands (#)" on in Preferences, @name becomes the variable's value and a line starting with > goes to the MUD as is. {mod}+Shift+X stops alarms, waits and the scripts' sending.

File keys that MUD4all already uses stay with MUD4all; the report says which."""),

    ("share", "Sharing scripts", """\
To give your scripts to a friend:

1. Open the Scripts menu and choose Export scripts and sounds.
2. Check what goes: aliases, triggers with their sounds, keys.
3. Save the .zip file and send it.

To receive them:

1. Open the Scripts menu and choose Import scripts and sounds.
2. Read the list: it shows what each item sends to the MUD.
3. Choose which world it goes to and confirm.

Only import from people you trust. Sounds in the package never replace yours."""),

    ("sounds", "Sounds and MUD sounds", """\
The Sounds menu has mute, the effects volume and the music volume.

{alt}+PageUp and {alt}+PageDown change the music volume.
{mod}+Shift+M stops the music.
{mod}+Shift+S stops all sounds.

Some MUDs send sounds on their own. This is on for saved worlds, and is turned off in Connection, Worlds, Edit.

The files go in the world's sounds folder. In Sounds, Sounds requested by the MUD, you see which are missing. If the MUD says where to download them, the program asks first.

For your own sounds, see "Triggers: playing sounds"."""),

    ("shortcuts", "Keyboard shortcuts", """\
Enter: sends the command.
Shift+Enter: new line in the command.
Up or Down arrow: previous commands.
Tab: switches between the game text and the command line.
Ctrl: stops speech.
{mod}+Shift+F: turns speech on and off.
{mod}+Shift+P: stops speaking right away.
{alt}+1 to {alt}+9: repeats the last lines.
{mod}+Shift+Up or Down: faster or slower speech.
{mod}+Shift+V: voice types.
{mod}+Shift+C: worlds.
{mod}+Shift+R: quick connect.
{mod}+R: reconnect.
{mod}+1 to {mod}+9: goes to the tab.
{mod}+W: closes the tab.
{mod}+F: finds text on screen.
{mod}+L: clears the window.
{word}+Space: completes the word.
{word}+Shift+Space: saves the word at the cursor.
{mod}+T: new trigger from the last line.
{mod}+Shift+T: turns triggers on and off.
{mod}+Shift+X: stops the VipMud scripts.
{mod}+Shift+M: stops the music.
{mod}+Shift+S: stops sounds.
{mod} with + or -: larger or smaller text.
{mod}+Shift+H: this help.
{mod}+Q: quit."""),

    ("logs", "Logs", """\
MUD4all saves everything that appears in the game to text files, in one folder per world. The password is not saved.

In the Logs menu you can find text on screen ({mod}+F), turn logging for the world on and off, open the current log and the folders, and set how long logs are kept."""),

    ("appearance", "Appearance and language", """\
In the View menu: encoding, MUD colors, font, text size, light or dark theme, ignoring blank lines, wrapping long lines and clearing the window.

Ignore blank lines is on by default: empty lines are not shown, so the screen reader goes through the text without stopping on them.

If accented letters look wrong, change the encoding.

The language (Português, Español or English) is in Preferences, in the Home menu (on macOS, in the MUD4all menu)."""),

    ("problems", "If something goes wrong", """\
The program does not speak: check that speech is on ({mod}+Shift+F) and try another engine in the Speech menu. On macOS, to speak through VoiceOver, open VoiceOver Utility and allow it to be controlled with AppleScript.

It does not connect: check the world's address and port.

An alias, trigger or key does not work: see "My script does not work".

To report a problem, open an issue at https://github.com/victorabda/mud4all/issues saying your system, your screen reader and what happened."""),
]
