from array import array

import pytest
from test_sound import player, touch
from vip_host import ORIGINALS, make

from mud4all.sound import MUSIC, BufferVoice, Mixer
from mud4all.vip.bridge import Bridge
from mud4all.vip.manager import ScriptManager
from mud4all.vip.parser import read_file_text


class Tab:
    """Faz o papel da aba: só é o dono dos sons."""


def bridge(tmp_path, p):
    manager = ScriptManager(tmp_path / "vipmud", tmp_path / "variables.json")
    timers = []
    b = Bridge(manager, p, Tab(), send=lambda c: None, show=lambda t: None, speak=lambda t, k, f: None,
               status=timers.append, active=lambda: True, schedule=lambda s, fn: None, cancel=lambda h: None,
               world=lambda: None, character=lambda: "", is_connected=lambda: True, recent=lambda n: None,
               gmcp=lambda: {})
    return b, manager.interpreter(b, None), timers


def test_play_handles_loop_volume_pan_and_stop(tmp_path):
    touch(tmp_path / "Valhalla" / "Welcom.wav")
    touch(tmp_path / "theme.mp3")
    p = player(tmp_path)
    b, interp, statuses = bridge(tmp_path, p)
    interp.run("#play {valhalla\\welcom.wav} 50;#var h %playhandle;#playloop theme.mp3 80")
    voices = p.playing(owner=b.tab)
    assert sorted(v.kind for v in voices) == ["effect", MUSIC]
    music = next(v for v in voices if v.kind == MUSIC)
    assert music.loops == -1 and interp.mp3_loop == 2 and interp.get_var("h") == "1"
    interp.run("#pc %mp3loop volume 40;#pc @h pan -5000;#pc %mp3loop isplaying t")
    assert music.volume == 40 and interp.get_var("t") == "1"
    effect = next(v for v in voices if v.kind != MUSIC)
    assert effect.pan == -1.0
    interp.run("#pc @h stop")
    assert [v.kind for v in p.playing(owner=b.tab)] == [MUSIC]
    interp.run("#pc 0 stop")
    assert p.playing(owner=b.tab) == []


def test_missing_sound_is_reported_once(tmp_path):
    p = player(tmp_path)
    b, interp, statuses = bridge(tmp_path, p)
    interp.run("#play nada.wav;#play nada.wav")
    assert len(statuses) == 1 and "nada.wav" in statuses[0]


def test_master_volume_scales_later_sounds(tmp_path):
    touch(tmp_path / "a.wav")
    p = player(tmp_path)
    b, interp, _statuses = bridge(tmp_path, p)
    interp.run("#pc 0 volume 50;#play a.wav 60;#say %volume")
    assert p.playing(owner=b.tab)[0].volume == 30


def test_pan_moves_sound_between_channels():
    mixer = Mixer()
    voice = BufferVoice(array("h", [1000, 1000]))
    voice.pan = 1.0
    mixer.add(voice)
    assert list(mixer.read(1)) == [0, 1000]


SAMPLES = ORIGINALS / "SampleScripts"


@pytest.mark.skipif(not SAMPLES.is_dir(), reason="exemplos do VipMud não estão neste computador")
def test_gobs_and_zombies_samples():
    interp, host = make(read_file_text((SAMPLES / "gobs.set").read_bytes()))
    assert ("voiceonly", "sapi") in host.speech
    interp.on_line("A large rat scurries about here.", (), 0.0)
    interp.on_line("A rat corpse is here.", (), 0.0)
    interp.on_line("[x3] A large rat is here.", (), 0.0)
    interp.on_line("A goblin guard is standing here keeping an eye on things.", (), 0.0)
    interp.on_line("A goblin citizen leaves north.", (), 0.0)
    assert [s[0] for s in host.said] == ["rat", "multiple rats", "A goblin citizen leaves north."]
    assert host.played[0][:2] == ("detector.wav", 50)
    interp.call_alias("dg")  # dm guard -> alias do VipMud que não está no arquivo: vai ao MUD
    assert host.sent == ["dm goblin"]

    interp, host = make(read_file_text((SAMPLES / "zombies.set").read_bytes()))
    interp.call_alias(".zombies")
    assert len(host.sent) > 100 and host.sent[:2] == ["east", "south"]
    result = interp.on_line("100m/90e/80h", (), 0.0)
    assert not result.display and interp.get_var("hp") == "80"
    interp.key("F11")
    assert host.sent[-2:] == ["k skeleton", "tel group k skeleton"]
