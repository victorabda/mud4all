import os

import pytest

from mud4all.server_sounds import (
    DOWNLOADING, LIMITED, MIDI, MISSING, PLAYED, REFUSED, ServerSounds, clean_name, find_sound, missing_names,
    parse_msp,
)
from mud4all.sound import EFFECT, MUSIC, RATE_LIMIT, SoundPlayer
from mud4all.telnet import DO, DONT, IAC, OPT_MSP, WILL, TelnetParser, parse_gmcp
from test_sound import FakeEngine, touch


def make(tmp_path, **kwargs):
    folder = tmp_path / "TormentaMUD"
    folder.mkdir(exist_ok=True)
    player = SoundPlayer({}, FakeEngine(), tmp_path, runner=lambda job: job())
    sounds = ServerSounds(player, "aba", folder, choose=lambda files: files[0], **kwargs)
    return sounds, player, folder


def playing(player):
    return [(v.kind, v.name, v.loops, v.volume, v.key, v.tag, v.priority) for v in player.playing()]


@pytest.mark.parametrize("name", ["/etc/passwd", "../fora.wav", "a/../../b.wav", "C:\\x.wav", "c:/x.wav",
                                  "a\\b.wav", "", "   ", "a\nb.wav", None, 5])
def test_names_that_leave_the_folder_are_refused(name):
    assert clean_name(name) is None


def test_clean_name_keeps_subfolders():
    assert clean_name(" clima/./trovao.wav ") == "clima/trovao.wav"


def test_find_ignores_case_and_accepts_other_extensions(tmp_path):
    touch(tmp_path / "Clima" / "Trovao.OGG")
    assert find_sound(tmp_path, "clima/trovao.wav")[0].name == "Trovao.OGG"
    assert find_sound(tmp_path, "clima/trovao")[0].name == "Trovao.OGG"
    assert find_sound(tmp_path, "clima/chuva.wav") == (None, MISSING)
    assert find_sound(tmp_path, "nada/chuva.wav") == (None, MISSING)


def test_midi_is_not_played_but_a_converted_file_is(tmp_path):
    touch(tmp_path / "tema.mid")
    assert find_sound(tmp_path, "tema", ".mid") == (None, MIDI)
    touch(tmp_path / "tema.ogg")
    assert find_sound(tmp_path, "tema", ".mid")[0].name == "tema.ogg"


def test_wildcards_draw_among_the_files(tmp_path):
    for name in ("alarme1.wav", "alarme2.wav", "outro.wav"):
        touch(tmp_path / name)
    seen = []
    find_sound(tmp_path, "alarme*.wav", choose=lambda files: seen.extend(files) or files[0])
    assert [p.name for p in seen] == ["alarme1.wav", "alarme2.wav"]
    assert find_sound(tmp_path, "alarme?.wav")[1] == PLAYED


@pytest.mark.skipif(os.name == "nt", reason="atalhos precisam de permissão no Windows")
def test_link_that_leaves_the_folder_is_ignored(tmp_path):
    secret = touch(tmp_path / "segredo.wav")
    folder = tmp_path / "mundo"
    folder.mkdir()
    (folder / "golpe.wav").symlink_to(secret)
    assert find_sound(folder, "golpe.wav") == (None, MISSING)


# ----- GMCP -----
def test_gmcp_play_uses_spec_defaults(tmp_path):
    sounds, player, folder = make(tmp_path)
    touch(folder / "clima" / "trovao.wav")
    assert sounds.gmcp("Client.Media.Play", {"name": "clima/trovao.wav"})
    assert playing(player) == [(EFFECT, "clima/trovao.wav", 1, 50, "", "", 50)]


def test_gmcp_values_written_as_text_are_accepted(tmp_path):
    sounds, player, folder = make(tmp_path)
    touch(folder / "tema.mp3")
    sounds.gmcp("Client.Media.Play", {"name": "tema.mp3", "type": "music", "volume": "80", "loops": "-1",
                                      "priority": "70", "continue": "false", "key": "fundo", "tag": "musica"})
    assert playing(player) == [(MUSIC, "tema.mp3", -1, 80, "fundo", "musica", 70)]


def test_gmcp_key_replaces_another_name(tmp_path):
    sounds, player, folder = make(tmp_path)
    touch(folder / "a.wav")
    touch(folder / "b.wav")
    sounds.gmcp("Client.Media.Play", {"name": "a.wav", "key": "porta", "loops": -1})
    sounds.gmcp("Client.Media.Play", {"name": "b.wav", "key": "porta", "loops": -1})
    assert [v.name for v in player.playing()] == ["b.wav"]


def test_gmcp_stop_filters_and_empty_stops_all(tmp_path):
    sounds, player, folder = make(tmp_path)
    touch(folder / "a.wav")
    touch(folder / "m.mp3")
    sounds.gmcp("Client.Media.Play", {"name": "a.wav", "loops": -1, "tag": "combate", "priority": 20})
    sounds.gmcp("Client.Media.Play", {"name": "a.wav", "loops": -1, "priority": 90})
    sounds.gmcp("Client.Media.Play", {"name": "m.mp3", "type": "music", "loops": -1})
    sounds.gmcp("Client.Media.Stop", {"type": "music"})
    assert len(player.playing(kind=MUSIC)) == 0
    sounds.gmcp("Client.Media.Stop", {"priority": 50})
    assert [v.priority for v in player.playing()] == [90]
    sounds.gmcp("Client.Media.Stop", None)
    assert player.playing() == []


def test_gmcp_video_and_other_packages_are_ignored(tmp_path):
    sounds, player, folder = make(tmp_path)
    touch(folder / "v.wav")
    assert sounds.gmcp("Client.Media.Play", {"name": "v.wav", "type": "video"})
    assert not sounds.gmcp("Char.Vitals", {"hp": 10})
    assert player.playing() == []


def test_missing_and_refused_are_recorded_and_warned_once(tmp_path):
    warned = []
    sounds, player, folder = make(tmp_path, on_missing=lambda: warned.append(1))
    sounds.gmcp("Client.Media.Play", {"name": "nada.wav"})
    sounds.gmcp("Client.Media.Play", {"name": "outro.wav"})
    sounds.gmcp("Client.Media.Play", {"name": "../fora.wav"})
    assert list(sounds.history) == [("nada.wav", MISSING), ("outro.wav", MISSING), ("../fora.wav", REFUSED)]
    assert warned == [1]
    assert missing_names(sounds.history) == ["nada.wav", "outro.wav"]


def test_hidden_tab_effects_follow_the_option(tmp_path):
    sounds, player, folder = make(tmp_path, audible=lambda: False)
    touch(folder / "a.wav")
    touch(folder / "m.mp3")
    sounds.gmcp("Client.Media.Play", {"name": "a.wav"})
    sounds.gmcp("Client.Media.Play", {"name": "m.mp3", "type": "music"})
    assert [v.kind for v in player.playing()] == [MUSIC]  # a música começa muda e volta com a aba


def test_too_many_requests_are_ignored(tmp_path):
    sounds, player, folder = make(tmp_path)
    touch(folder / "a.wav")
    for _ in range(RATE_LIMIT + 5):
        sounds.gmcp("Client.Media.Play", {"name": "a.wav"})
    assert [s for _n, s in sounds.history].count(LIMITED) == 5


def test_missing_file_is_downloaded_from_the_default_url(tmp_path):
    asked = []
    sounds, player, folder = make(tmp_path, downloader=lambda *args: asked.append(args))
    sounds.gmcp("Client.Media.Default", {"url": "https://sons.exemplo.org/mud"})
    sounds.gmcp("Client.Media.Play", {"name": "clima/trovao.wav"})
    name, url, extension, done, failed = asked[0]
    assert (name, url, extension) == ("clima/trovao.wav", "https://sons.exemplo.org/mud/", ".wav")
    assert list(sounds.history) == [("clima/trovao.wav", DOWNLOADING)]
    touch(folder / "clima" / "trovao.wav")
    done()
    assert [v.name for v in player.playing()] == ["clima/trovao.wav"]


def test_unsafe_url_is_never_used(tmp_path):
    asked = []
    sounds, player, folder = make(tmp_path, downloader=lambda *args: asked.append(args))
    sounds.gmcp("Client.Media.Default", {"url": "file:///etc/"})
    sounds.gmcp("Client.Media.Play", {"name": "a.wav", "url": "javascript:alert(1)"})
    assert asked == []


# ----- MSP -----
def test_msp_lines_from_the_spec():
    sound = parse_msp("!!SOUND(thunder V=100 L=1 P=30 T=weather)")
    assert (sound.kind, sound.name, sound.params) == (EFFECT, "thunder", {"V": "100", "L": "1", "P": "30", "T": "weather"})
    music = parse_msp("!!MUSIC(berlioz/fantas? V=80 L=-1 C=1 T=music)  ")
    assert (music.kind, music.name) == (MUSIC, "berlioz/fantas?")


@pytest.mark.parametrize("line", ["Fulano diz: !!SOUND(grito)", " !!SOUND(grito)", "!!SOUND(grito",
                                  "!!SOUND()", "!!SOUND(V=10)", "!!sound(grito)", "!!SOUND(a) e mais texto"])
def test_text_that_is_not_msp(line):
    assert parse_msp(line) is None


def test_msp_plays_loops_and_off(tmp_path):
    sounds, player, folder = make(tmp_path)
    touch(folder / "weather" / "rain.wav")
    touch(folder / "tema.ogg")
    sounds.msp(parse_msp("!!SOUND(weather/rain L=-1 V=40 P=30 T=weather)"))
    sounds.msp(parse_msp("!!MUSIC(tema.mid L=-1 C=1)"))
    assert playing(player) == [(EFFECT, "weather/rain", -1, 40, "", "weather", 30),
                               (MUSIC, "tema.mid", -1, 100, "", "", 50)]
    sounds.msp(parse_msp("!!MUSIC(Off)"))
    assert [v.kind for v in player.playing()] == [EFFECT]
    sounds.msp(parse_msp("!!SOUND(Off U=http://sons.exemplo.org)"))
    assert sounds.base_url == "http://sons.exemplo.org/" and player.playing()
    sounds.msp(parse_msp("!!SOUND(Off)"))
    assert player.playing() == []


# ----- negociação -----
def test_msp_and_media_are_only_accepted_when_turned_on():
    off = TelnetParser()
    assert off.feed(bytes([IAC, WILL, OPT_MSP]))[1] == bytes([IAC, DONT, OPT_MSP])
    on = TelnetParser(server_sounds=True)
    assert on.feed(bytes([IAC, WILL, OPT_MSP]))[1] == bytes([IAC, DO, OPT_MSP])
    assert "Client.Media 1" in on.supports() and "Client.Media 1" not in off.supports()


def test_supports_set_announces_media(tmp_path):
    reply = TelnetParser(server_sounds=True).feed(bytes([IAC, WILL, 201]))[1]
    start = reply.index(b"Core.Supports.Set")
    package, data = parse_gmcp(reply[start:reply.index(bytes([IAC, 240]), start)])
    assert "Client.Media 1" in data


def test_turning_sounds_on_while_connected_tells_the_server():
    from mud4all.telnet import TelnetConnection

    class Writer:
        def __init__(self):
            self.data = b""

        def write(self, data):
            self.data += data

        def is_closing(self):
            return False

    conn = TelnetConnection(on_line=print, on_status=lambda text: None)
    conn._writer = writer = Writer()
    conn._parser.gmcp_enabled = conn._parser.msp_offered = True
    conn.set_server_sounds(True)
    assert b"Core.Supports.Add" in writer.data and writer.data.endswith(bytes([IAC, DO, OPT_MSP]))
    writer.data = b""
    conn.set_server_sounds(False)
    assert b"Core.Supports.Remove" in writer.data and writer.data.endswith(bytes([IAC, DONT, OPT_MSP]))
    writer.data = b""
    conn.set_server_sounds(False)
    assert writer.data == b""
