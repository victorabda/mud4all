import struct
import wave
from array import array

import pytest

from mud4all.sound import (
    EFFECT, IDLE_SECONDS, MAX_VOICES, MUSIC, RATE_LIMIT, BufferVoice, Mixer, SoundPlayer, StreamVoice,
    import_sound, rename_world_sounds, resolve, store_sounds, variants, world_sounds_dir,
)


class FakeEngine:
    """Mistura de verdade, sem placa de som. Cada arquivo vira [1000, -1000]."""

    def __init__(self, fail=False, chunks=3):
        self.mixer, self.closed, self.fail, self.chunks = Mixer(), 0, fail, chunks
        self.decoded, self.streams = [], []

    def decode(self, data):
        self.decoded.append(data)
        return array("h", [1000, -1000])

    def stream(self, path):
        self.streams.append(path)
        return (array("h", [100, 100]) for _ in range(self.chunks))

    def check(self, path):
        pass

    def add(self, voice):
        if self.fail:
            raise OSError("sem placa de som")
        self.mixer.add(voice)

    @property
    def busy(self):
        return self.mixer.busy

    def close(self):
        self.closed += 1
        self.mixer.clear()


def touch(path, content=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def player(tmp_path, settings=None, engine=None, **kwargs):
    kwargs.setdefault("runner", lambda job: job())  # decodifica na hora, para o teste
    return SoundPlayer({} if settings is None else settings, engine or FakeEngine(), tmp_path, **kwargs)


def heard(p, frames=1):
    return list(p.engine.mixer.read(frames))


def test_volume_is_general_times_the_sound_one(tmp_path):
    touch(tmp_path / "a.wav")
    p = player(tmp_path, {"on": True, "volume": 50})
    assert p.play("a.wav", 50) is None
    assert heard(p) == [250, -250]


def test_muted_plays_nothing(tmp_path):
    p = player(tmp_path, {"on": False})
    assert p.play("a.wav") is None
    assert not p.busy


def test_missing_file_and_broken_audio_only_report(tmp_path):
    assert "nada.wav" in player(tmp_path).play("nada.wav")
    touch(tmp_path / "a.wav")
    errors = []
    p = player(tmp_path, engine=FakeEngine(fail=True), on_error=errors.append)
    assert p.play("a.wav") is None  # o problema aparece na thread de trabalho
    assert "sem placa" in errors[0]


def test_effects_are_decoded_off_the_interface_thread(tmp_path):
    touch(tmp_path / "a.wav")
    jobs = []
    p = player(tmp_path, runner=jobs.append)
    p.play("a.wav")
    assert p.engine.decoded == [] and p.busy  # ainda não decodificou
    jobs[0]()
    assert heard(p) == [1000, -1000]


def test_stopping_before_decoding_ends_cancels(tmp_path):
    touch(tmp_path / "a.wav")
    jobs = []
    p = player(tmp_path, runner=jobs.append)
    p.play("a.wav", owner="aba")
    assert p.stop(owner="aba") == 1
    jobs[0]()
    assert not p.engine.mixer.busy


def test_device_closes_after_being_idle(tmp_path):
    touch(tmp_path / "a.wav")
    clock, engine = [0.0], FakeEngine()
    p = player(tmp_path, engine=engine, now=lambda: clock[0])
    p.play("a.wav")
    heard(p)
    p.pump()
    assert engine.closed == 0
    clock[0] = IDLE_SECONDS + 1
    p.pump()
    p.pump()
    assert engine.closed == 1


def test_numbered_files_are_drawn(tmp_path):
    for name in ("espada1.wav", "espada2.wav", "espada10.wav", "espadao.wav", "espada3.mp3"):
        touch(tmp_path / name)
    names = [p.name for p in variants(tmp_path / "espada1.wav")]
    assert names == ["espada1.wav", "espada10.wav", "espada2.wav"]
    drawn = []
    p = player(tmp_path, choose=lambda files: drawn.extend(files) or files[-1])
    assert p.play("espada1.wav", random_variant=True) is None
    assert len(drawn) == 3


def test_loops_repeat_and_minus_one_never_ends(tmp_path):
    touch(tmp_path / "a.wav")
    p = player(tmp_path)
    p.play("a.wav", loops=3)
    assert [heard(p) for _ in range(4)] == [[1000, -1000]] * 3 + [[0, 0]]
    p.play("a.wav", loops=-1)
    for _ in range(50):
        assert heard(p) == [1000, -1000]
    assert p.stop() == 1
    assert not p.engine.mixer.busy


def test_music_is_streamed_with_live_volume(tmp_path):
    touch(tmp_path / "tema.mp3")
    settings = {"music_volume": 50}
    p = player(tmp_path, settings)
    p.play("tema.mp3", kind=MUSIC)
    assert p.engine.decoded == []  # lida aos poucos, não decodificada inteira
    assert heard(p) == [50, 50]
    p.set_music_volume(100)
    assert settings["music_volume"] == 100
    assert heard(p) == [100, 100]


def test_same_music_continues_and_another_replaces(tmp_path):
    touch(tmp_path / "a.mp3")
    touch(tmp_path / "b.mp3")
    p = player(tmp_path)
    p.play("a.mp3", kind=MUSIC, owner="aba", loops=-1)
    first = p.playing(kind=MUSIC)
    p.play("a.mp3", kind=MUSIC, owner="aba")
    assert p.playing(kind=MUSIC) == first
    p.play("a.mp3", kind=MUSIC, owner="aba", keep_music=False)
    assert p.playing(kind=MUSIC) != first and len(p.playing(kind=MUSIC)) == 1
    p.play("b.mp3", kind=MUSIC, owner="aba")
    assert [v.name for v in p.playing(kind=MUSIC)] == ["b.mp3"]
    p.play("a.mp3", kind=MUSIC, owner="outra")
    assert len(p.playing(kind=MUSIC)) == 2  # uma por aba


def test_music_of_hidden_tab_is_muted(tmp_path):
    touch(tmp_path / "a.mp3")
    p = player(tmp_path, {"music_volume": 100})
    p.set_active("aba1")
    p.play("a.mp3", kind=MUSIC, owner="aba2", loops=-1)
    assert heard(p) == [0, 0]
    p.set_active("aba2")
    assert heard(p) == [100, 100]


def test_stop_by_owner_kind_key_tag_name_and_priority(tmp_path):
    touch(tmp_path / "a.wav")
    touch(tmp_path / "m.mp3")
    p = player(tmp_path)
    p.play("a.wav", owner=1, loops=-1, key="k", tag="Clima", priority=10)
    p.play("a.wav", owner=1, loops=-1, priority=90)
    p.play("m.mp3", owner=1, kind=MUSIC, loops=-1)
    p.play("a.wav", owner=2, loops=-1)
    assert p.stop(owner=1, kind=MUSIC) == 1
    assert p.stop(tag="clima") == 1
    assert p.stop(max_priority=50, owner=1) == 0
    assert p.stop(name="A.WAV", owner=2) == 1
    assert p.stop(owner=1) == 1
    assert not p.engine.mixer.busy


def test_rate_limit_per_owner(tmp_path):
    clock = [0.0]
    p = player(tmp_path, now=lambda: clock[0])
    assert all(p.allow("aba") for _ in range(RATE_LIMIT))
    assert not p.allow("aba")
    assert p.allow("outra")
    clock[0] = 1.5
    assert p.allow("aba")


def test_import_copies_and_never_overwrites(tmp_path):
    root = tmp_path / "sons"
    first = touch(tmp_path / "a" / "porta.wav", b"um")
    second = touch(tmp_path / "b" / "porta.wav", b"dois")
    assert import_sound(first, root=root) == "porta.wav"
    assert import_sound(first, root=root) == "porta.wav"
    assert import_sound(second, root=root) == "2/porta.wav"
    first.unlink()
    assert resolve("porta.wav", root).read_bytes() == b"um"
    assert resolve("2/porta.wav", root).read_bytes() == b"dois"


def test_import_brings_the_numbered_files(tmp_path):
    for i in (1, 2, 3):
        touch(tmp_path / "origem" / f"espada{i}.wav", str(i).encode())
    root = tmp_path / "sons"
    assert import_sound(tmp_path / "origem" / "espada2.wav", True, root) == "espada2.wav"
    assert len(variants(root / "espada2.wav")) == 3


def test_store_sounds_from_a_pack_keeps_folders_together(tmp_path):
    root = tmp_path / "sons"
    touch(root / "golpes" / "espada1.wav", b"meu")
    names = store_sounds({"golpes/espada1.wav": b"outro", "golpes/espada2.wav": b"dois", "bip.wav": b"b"}, root)
    assert names == {"golpes/espada1.wav": "golpes/2/espada1.wav", "golpes/espada2.wav": "golpes/2/espada2.wav",
                     "bip.wav": "bip.wav"}
    assert (root / "golpes" / "espada1.wav").read_bytes() == b"meu"


def test_world_sounds_follow_the_renamed_world(tmp_path):
    touch(world_sounds_dir("Velho", tmp_path) / "a.wav", b"a")
    assert rename_world_sounds("Velho", "Novo", tmp_path) is None
    assert (world_sounds_dir("Novo", tmp_path) / "a.wav").read_bytes() == b"a"
    touch(world_sounds_dir("Outro", tmp_path) / "a.wav", b"outro")
    touch(world_sounds_dir("Outro", tmp_path) / "b.wav", b"b")
    assert rename_world_sounds("Outro", "Novo", tmp_path) is None
    assert (world_sounds_dir("Novo", tmp_path) / "a.wav").read_bytes() == b"a"  # não sobrescreve
    assert (world_sounds_dir("Novo", tmp_path) / "b.wav").read_bytes() == b"b"


def test_mixer_adds_sounds_clips_and_ends():
    mixer = Mixer()
    mixer.add(BufferVoice(array("h", [30000, 100, 5, 5])))
    mixer.add(BufferVoice(array("h", [30000, -50])))
    assert list(mixer.read(1)) == [32767, 50]
    assert list(mixer.read(1)) == [5, 5]
    assert not mixer.busy
    assert list(mixer.read(1)) == [0, 0]


def test_mixer_drops_the_lowest_priority_effect_but_never_music():
    mixer = Mixer()
    music = StreamVoice(lambda: iter([array("h", [0, 0])]), kind=MUSIC)
    mixer.add(music)
    low = BufferVoice(array("h", [1, 1]), priority=10)
    mixer.add(low)
    for _ in range(MAX_VOICES):
        mixer.add(BufferVoice(array("h", [1, 1])))
    voices = mixer.voices()
    assert low not in voices and music in voices
    assert len([v for v in voices if v.kind == EFFECT]) == MAX_VOICES


def test_empty_stream_does_not_loop_forever():
    voice = StreamVoice(lambda: iter([]), kind=MUSIC, loops=-1)
    assert list(voice.read(4)) == [] and voice.finished


def test_real_wav_is_decoded(tmp_path):
    """Com o miniaudio de verdade, mas sem abrir a saída de áudio."""
    pytest.importorskip("miniaudio")
    from mud4all.sound import MiniaudioEngine

    path = tmp_path / "t.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(struct.pack("<h", 1000) * 2205)  # 0,1 s
    engine = MiniaudioEngine()
    samples = engine.decode(path.read_bytes())
    assert abs(len(samples) / 2 / 44100 - 0.1) < 0.01
    streamed = sum(len(chunk) for chunk in engine.stream(path))
    assert abs(streamed - len(samples)) < 200
    engine.check(path)
    with pytest.raises(Exception):
        engine.check(touch(tmp_path / "falso.wav", b"nada disso"))


def test_changing_only_the_case_of_the_world_name_renames_its_sounds(tmp_path):
    from mud4all.sound import rename_world_sounds

    (tmp_path / "mud").mkdir()
    (tmp_path / "mud" / "a.wav").write_bytes(b"x")
    assert rename_world_sounds("mud", "MUD", root=tmp_path) is None
    assert [p.name for p in tmp_path.iterdir()] == ["MUD"]
