import os

import pytest
from ovos_utils.fakebus import FakeBus

import ovos_PHAL_plugin_dkms_patterns as mod


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    for attr in ("pattern", "pattern_color", "pattern_period_ms"):
        (tmp_path / attr).write_text("off\n")
    monkeypatch.setattr(mod, "DRIVER_DIRS", (str(tmp_path) + "/",))
    monkeypatch.setattr(mod, "find_button", lambda: None)
    bus = FakeBus()
    p = mod.DKMSPatternsPlugin(bus=bus, config={})
    return p, bus, tmp_path


def read(d, attr):
    return (d / attr).read_text().strip()


def test_listening_then_speaking_then_idle(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    bus.emit(Message("recognizer_loop:record_begin"))
    assert (read(d, "pattern"), read(d, "pattern_color"), read(d, "pattern_period_ms")) == ("spin", "00c0ff", "1200")
    bus.emit(Message("recognizer_loop:audio_output_start"))
    assert (read(d, "pattern"), read(d, "pattern_color")) == ("breathe", "00ff40")
    bus.emit(Message("recognizer_loop:audio_output_end"))
    assert read(d, "pattern") == "off"


def test_mute_overrides_idle(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    bus.emit(Message("mycroft.mic.mute"))
    bus.emit(Message("ovos.utterance.handled"))
    assert (read(d, "pattern"), read(d, "pattern_color")) == ("solid", "ff0000")


def test_button_event_emits_listen(tmp_path, monkeypatch):
    events = tmp_path / "event0"
    press = mod.EVENT.pack(0, 0, mod.EV_KEY, mod.BTN_0, 1)
    release = mod.EVENT.pack(0, 0, mod.EV_KEY, mod.BTN_0, 0)
    events.write_bytes(press + release)
    monkeypatch.setattr(mod, "DRIVER_DIRS", ())
    monkeypatch.setattr(mod, "find_button", lambda: str(events))
    bus = FakeBus()
    got = []
    bus.on("mycroft.mic.listen", lambda m: got.append(m))
    p = mod.DKMSPatternsPlugin(bus=bus, config={})
    import time
    for _ in range(50):
        if got:
            break
        time.sleep(0.02)
    assert len(got) == 1


def test_wakeword_plays_chirp_when_driver_has_sound(plugin):
    p, bus, d = plugin
    from ovos_bus_client.message import Message
    (d / "sound").write_text("off\n")
    bus.emit(Message("recognizer_loop:wakeword"))
    assert read(d, "sound") == "chirp"
    assert read(d, "pattern") == "spin"


def test_sound_config_and_no_sound_file(tmp_path, monkeypatch):
    from ovos_bus_client.message import Message
    for attr in ("pattern", "pattern_color", "pattern_period_ms"):
        (tmp_path / attr).write_text("off\n")
    monkeypatch.setattr(mod, "DRIVER_DIRS", (str(tmp_path) + "/",))
    monkeypatch.setattr(mod, "find_button", lambda: None)
    bus = FakeBus()
    mod.DKMSPatternsPlugin(bus=bus, config={"sounds": {"recognizer_loop:record_end": "ok"}})
    bus.emit(Message("recognizer_loop:wakeword"))  # no sound file: no error, no file made
    assert not (tmp_path / "sound").exists()
    (tmp_path / "sound").write_text("off\n")
    bus.emit(Message("recognizer_loop:wakeword"))
    assert read(tmp_path, "sound") == "off"
    bus.emit(Message("recognizer_loop:record_end"))
    assert read(tmp_path, "sound") == "ok"


def test_aiy_button_sends_listen(tmp_path, monkeypatch):
    import time
    events = tmp_path / "event1"
    events.write_bytes(mod.EVENT.pack(0, 0, mod.EV_KEY, 582, 1))
    monkeypatch.setattr(mod, "DRIVER_DIRS", ())
    monkeypatch.setattr(mod, "find_button", lambda: str(events))
    bus = FakeBus()
    got = []
    bus.on("mycroft.mic.listen", got.append)
    mod.DKMSPatternsPlugin(bus=bus, config={})
    for _ in range(50):
        if got:
            break
        time.sleep(0.02)
    assert len(got) == 1


def test_aiy_button_name_is_known():
    assert "aiy-button" in mod.BUTTON_NAMES
