import os

import pytest
from ovos_utils.fakebus import FakeBus

import ovos_PHAL_plugin_dkms_patterns as mod


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    for attr in ("pattern", "pattern_color", "pattern_period_ms"):
        (tmp_path / attr).write_text("off\n")
    monkeypatch.setattr(mod, "DRIVER_DIRS", (str(tmp_path) + "/",))
    bus = FakeBus()
    p = mod.DKMSPatternsPlugin(bus=bus, config={})
    return p, bus, tmp_path


def read(d, attr):
    return (d / attr).read_text().strip()


def test_listening_then_speaking_then_idle(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    bus.emit(Message("ovos.listener.record.started"))
    assert (read(d, "pattern"), read(d, "pattern_color"), read(d, "pattern_period_ms")) == ("spin", "00c0ff", "1200")
    bus.emit(Message("ovos.audio.output.started"))
    assert (read(d, "pattern"), read(d, "pattern_color")) == ("breathe", "00ff40")
    bus.emit(Message("ovos.audio.output.ended"))
    assert read(d, "pattern") == "off"


def test_mute_overrides_idle(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    bus.emit(Message("mycroft.mic.mute"))
    bus.emit(Message("ovos.utterance.handled"))
    assert (read(d, "pattern"), read(d, "pattern_color")) == ("solid", "ff0000")


def test_wakeword_plays_chirp_when_driver_has_sound(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    (d / "sound").write_text("off\n")
    bus.emit(Message("ovos.listener.wakeword"))
    assert read(d, "sound") == "chirp"
    assert read(d, "pattern") == "spin"


def test_sound_config_and_no_sound_file(tmp_path, monkeypatch):
    from ovos_bus_client.message import Message
    for attr in ("pattern", "pattern_color", "pattern_period_ms"):
        (tmp_path / attr).write_text("off\n")
    monkeypatch.setattr(mod, "DRIVER_DIRS", (str(tmp_path) + "/",))
    bus = FakeBus()
    mod.DKMSPatternsPlugin(bus=bus, config={"sounds": {"ovos.listener.record.ended": "ok"}})
    bus.emit(Message("ovos.listener.wakeword"))  # no sound file: no error, no file made
    assert not (tmp_path / "sound").exists()
    (tmp_path / "sound").write_text("off\n")
    bus.emit(Message("ovos.listener.wakeword"))
    assert read(tmp_path, "sound") == "off"
    bus.emit(Message("ovos.listener.record.ended"))
    assert read(tmp_path, "sound") == "ok"


@pytest.mark.parametrize("bus_dir", [
    "bus/spi/drivers/respeaker-2mic/spi0.0",
    "bus/platform/drivers/aiy-patterns/aiy-patterns",
    "bus/serial/drivers/mark1-faceplate/serial0-0",
    "bus/platform/drivers/leds-sj201/fe20c000.sj201-leds",
    "bus/i2c/drivers/leds-sj201-rev6/1-0004",
])
def test_real_driver_paths_are_found(tmp_path, monkeypatch, bus_dir):
    d = tmp_path / bus_dir
    d.mkdir(parents=True)
    (d / "pattern").write_text("off\n")
    monkeypatch.setattr(mod, "SYSFS", str(tmp_path))
    assert mod.find_driver_dir() == str(d) + "/"


def test_bad_state_config_is_ignored(tmp_path, monkeypatch):
    (tmp_path / "pattern").write_text("off\n")
    monkeypatch.setattr(mod, "DRIVER_DIRS", (str(tmp_path) + "/",))
    p = mod.DKMSPatternsPlugin(bus=FakeBus(), config={"states": {"idle": ["off"]}})
    assert p.states["idle"] == mod.STATES["idle"]


def test_speak_writes_text_to_say(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    bus.emit(Message("ovos.utterance.speak", {"utterance": "hello there"}))  # no say file: nothing made
    assert not (d / "say").exists()
    (d / "say").write_text("")
    bus.emit(Message("ovos.utterance.speak", {"utterance": "hello\nthere?"}))
    assert (d / "say").read_text() == "hello there?\n"


def test_speak_is_cut_to_the_driver_limit(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    (d / "say").write_text("")
    bus.emit(Message("ovos.utterance.speak", {"utterance": "é" * 300}))
    written = (d / "say").read_bytes()
    assert len(written) == 255  # 127 two-byte letters + newline
    assert written.decode() == "é" * 127 + "\n"


def test_say_can_be_turned_off(tmp_path, monkeypatch):
    from ovos_bus_client.message import Message
    for attr in ("pattern", "pattern_color", "pattern_period_ms", "say"):
        (tmp_path / attr).write_text("")
    monkeypatch.setattr(mod, "DRIVER_DIRS", (str(tmp_path) + "/",))
    bus = FakeBus()
    mod.DKMSPatternsPlugin(bus=bus, config={"say": False})
    bus.emit(Message("ovos.utterance.speak", {"utterance": "hello"}))
    assert (tmp_path / "say").read_text() == ""


def test_record_ended_does_not_change_the_state(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    bus.emit(Message("ovos.listener.record.started"))
    bus.emit(Message("ovos.stt.failed"))
    bus.emit(Message("ovos.listener.record.ended"))
    assert read(d, "pattern") == "off"


@pytest.mark.parametrize("topic,pattern", [
    ("recognizer_loop:wakeword", "spin"),
    ("recognizer_loop:record_begin", "spin"),
    ("recognizer_loop:utterance", "pulse"),
    ("recognizer_loop:audio_output_start", "breathe"),
    ("complete_intent_failure", "strobe"),
])
def test_predecessor_topics_still_work(plugin, topic, pattern):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    bus.emit(Message(topic))
    assert read(d, "pattern") == pattern


def test_one_message_is_said_once_and_a_repeat_is_said_again(plugin):
    # the bus client delivers a migrated topic on both spellings; one handler runs once
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    writes = []
    p.write = lambda attr, value: writes.append((attr, value))
    (d / "say").write_text("")
    bus.emit(Message("ovos.utterance.speak", {"utterance": "ok"}))
    bus.emit(Message("speak", {"utterance": "ok"}))
    assert [w for w in writes if w[0] == "say"] == [("say", "ok"), ("say", "ok")]


def test_one_state_message_writes_the_state_once(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    writes = []
    p.write = lambda attr, value: writes.append((attr, value))
    bus.emit(Message("ovos.listener.record.started"))
    assert writes == [("pattern_color", "00c0ff"), ("pattern_period_ms", 1200), ("pattern", "spin")]


def make_say_plugin(tmp_path, monkeypatch, bus):
    for attr in ("pattern", "pattern_color", "pattern_period_ms", "say"):
        (tmp_path / attr).write_text("")
    monkeypatch.setattr(mod, "DRIVER_DIRS", (str(tmp_path) + "/",))
    return mod.DKMSPatternsPlugin(bus=bus, config={})


@pytest.mark.parametrize("topic", ["ovos.utterance.speak", "speak"])
@pytest.mark.parametrize("own_session", ["default", "sat-7"])
def test_speech_of_another_session_is_not_said(tmp_path, monkeypatch, topic, own_session):
    from ovos_bus_client.message import Message
    from ovos_bus_client.session import Session
    bus = FakeBus(session=Session(own_session))
    make_say_plugin(tmp_path, monkeypatch, bus)
    bus.emit(Message(topic, {"utterance": "hello"}, {"session": {"session_id": "abc"}}))
    assert (tmp_path / "say").read_text() == ""
    bus.emit(Message(topic, {"utterance": "local"}))  # the same path says the local session
    assert (tmp_path / "say").read_text() == "local\n"


@pytest.mark.parametrize("own_session,context", [
    ("default", {}),
    ("default", {"session": {"session_id": "default"}}),
    ("sat-7", {}),
    ("sat-7", {"session": {"session_id": "sat-7"}}),
    ("sat-7", {"session": {"session_id": "default"}}),
])
def test_speech_of_the_local_session_is_said(tmp_path, monkeypatch, own_session, context):
    # the bus client of a satellite has a named session
    from ovos_bus_client.message import Message
    from ovos_bus_client.session import Session
    bus = FakeBus(session=Session(own_session))
    make_say_plugin(tmp_path, monkeypatch, bus)
    bus.emit(Message("ovos.utterance.speak", {"utterance": "hello"}, context))
    assert (tmp_path / "say").read_text() == "hello\n"


def test_speech_with_no_session_is_said(tmp_path, monkeypatch):
    # FakeBus.emit adds the session of the bus, so call the handler directly
    from ovos_bus_client.message import Message
    from ovos_bus_client.session import Session
    p = make_say_plugin(tmp_path, monkeypatch, FakeBus(session=Session("sat-7")))
    p.handle_speak(Message("ovos.utterance.speak", {"utterance": "hello"}))
    assert (tmp_path / "say").read_text() == "hello\n"
