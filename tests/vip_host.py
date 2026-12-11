"""Um programa de mentira para testar os scripts do VipMud: guarda o que foi enviado e falado."""

from pathlib import Path

# Os scripts originais do VipMud não vão para o repositório. Sem eles (no GitHub, por exemplo),
# os testes que os usam são pulados.
ORIGINALS = Path(__file__).parent.parent / ".agents" / "original-scripts"

from mud4all.vip.interpreter import Host, Interpreter, Runtime


class FakeHost(Host):
    def __init__(self, world="Valhalla", character="Fred", files=None):
        self.world, self.character = world, character
        self.sent, self.said, self.shown, self.statuses = [], [], [], []
        self.timers = []
        self.now = 0.0
        self.answers = []
        self.played, self.sounds = [], []
        self.recent = []
        self.speech = []
        self.is_connected = True
        self.executed = []
        self.window_aliases = {}
        self._files = files
        self._handle = 0

    def send(self, command):
        self.sent.append(command)

    def show(self, text, newline=True):
        self.shown.append(text)

    def say(self, text, kind, display, voice, force, newline):
        self.said.append((text, kind, display, voice, force))

    def status(self, message):
        self.statuses.append(message)

    def schedule(self, seconds, fn):
        handle = [self.now + seconds, fn, True]
        self.timers.append(handle)
        return handle

    def cancel(self, handle):
        if handle:
            handle[2] = False

    def advance(self, seconds):
        target = self.now + seconds
        while True:
            due = [t for t in self.timers if t[2] and t[0] <= target]
            if not due:
                break
            timer = min(due, key=lambda t: t[0])
            timer[2] = False
            self.now = timer[0]
            timer[1]()
        self.now = target

    def connected(self, reference=None):
        return self.is_connected

    def recent_line(self, number):
        return self.recent[-number] if 0 < number <= len(self.recent) else ""

    def ask(self, request, answer):
        answer(self.answers.pop(0) if self.answers else None)

    def pick_now(self, title, items, selected):
        return items[selected][1]

    def play(self, name, volume, loop):
        self._handle += 1
        self.played.append((name, volume, loop, self._handle))
        return self._handle

    def sound(self, handle, action, value=0):
        self.sounds.append((handle, action, value))
        return 1 if action == "playing" else 0

    def set_speech(self, kind, mode):
        self.speech.append((kind, mode))

    def execute_on(self, target, script):
        self.executed.append((target, script))
        return True

    def window_alias(self, line):
        commands = self.window_aliases.get(line.split()[0].lower())
        if commands is None:
            return False
        self.sent.extend(commands)
        return True

    def files_dir(self):
        return self._files


def make(source="", world="Valhalla", runtime=None, files=None):
    host = FakeHost(world, files=files)
    interp = Interpreter(runtime or Runtime(), host)
    errors = interp.load(source, "teste.set") if source else []
    assert errors == [], errors
    return interp, host
