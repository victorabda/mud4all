import io

from mud4all.downloads import MAX_FILE_BYTES, Downloader, sound_url
from mud4all.server_sounds import DOWNLOADING, MISSING, ServerSounds
from mud4all.sound import SoundPlayer
from test_sound import FakeEngine


class Response(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self.url = url

    def geturl(self):
        return self.url


def make(tmp_path, data=b"RIFF som", final=None, check=lambda path: None):
    asked = []

    def opener(request, timeout):
        asked.append(request.full_url)
        return Response(data, final or request.full_url)

    folder = tmp_path / "Mundo"
    return Downloader(folder, check, opener=opener, runner=lambda job: job()), folder, asked


def test_downloads_into_the_world_folder_and_calls_back(tmp_path):
    down, folder, asked = make(tmp_path)
    done = []
    assert down("clima/trovão", "https://sons.exemplo.org/mud/", ".wav", lambda: done.append(1))
    assert asked == ["https://sons.exemplo.org/mud/clima/trov%C3%A3o.wav"]
    assert (folder / "clima" / "trovão.wav").read_bytes() == b"RIFF som" and done == [1]
    assert [p.name for p in folder.rglob("*parte*")] == []


def test_refuses_what_it_should_not_download(tmp_path):
    down, folder, asked = make(tmp_path)
    for name, base, ext in (("../fora.wav", "https://x.org/", ".wav"), ("a*.wav", "https://x.org/", ".wav"),
                            ("tema", "https://x.org/", ".mid"), ("tema.mid", "https://x.org/", ".wav"),
                            ("a.wav", "file:///etc/", ".wav"), ("a.wav", "ftp://x.org/", ".wav")):
        assert down(name, base, ext, lambda: None) is False
    assert asked == []


def test_too_big_or_not_a_sound_is_dropped_and_not_retried(tmp_path):
    down, folder, asked = make(tmp_path, data=b"\0" * (MAX_FILE_BYTES + 1))
    assert down("grande.wav", "https://x.org/", ".wav", lambda: None)
    assert not (folder / "grande.wav").exists()
    assert down("grande.wav", "https://x.org/", ".wav", lambda: None) is False and len(asked) == 1

    def refuse(path):
        raise ValueError("não é som")
    down, folder, asked = make(tmp_path, check=refuse)
    down("falso.wav", "https://x.org/", ".wav", lambda: None)
    assert list(folder.rglob("*")) == [] or not any(p.is_file() for p in folder.rglob("*"))


def test_redirect_to_another_scheme_is_refused(tmp_path):
    down, folder, asked = make(tmp_path, final="file:///etc/passwd")
    down("a.wav", "https://x.org/", ".wav", lambda: None)
    assert not (folder / "a.wav").exists()


def test_sound_url():
    assert sound_url("http://x.org/sons/", "a b.wav") == "http://x.org/sons/a%20b.wav"
    assert sound_url("javascript:", "a.wav") is None


def test_server_sounds_play_after_download_and_warn_when_refused(tmp_path):
    down, folder, asked = make(tmp_path)
    player = SoundPlayer({}, FakeEngine(), tmp_path, runner=lambda job: job())
    warned = []
    sounds = ServerSounds(player, "aba", folder, downloader=down, on_missing=lambda: warned.append(1))
    sounds.gmcp("Client.Media.Play", {"name": "bip.wav", "url": "https://x.org/"})
    assert list(sounds.history)[:1] == [("bip.wav", DOWNLOADING)]
    assert [v.name for v in player.playing()] == ["bip.wav"]
    sounds.gmcp("Client.Media.Play", {"name": "a*.wav", "url": "https://x.org/"})
    assert list(sounds.history)[-1] == ("a*.wav", MISSING) and warned == [1]
