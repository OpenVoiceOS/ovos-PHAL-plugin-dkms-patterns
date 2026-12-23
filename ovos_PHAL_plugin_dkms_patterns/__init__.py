"""Show the listener states on a pattern LED driver.

The drivers respeaker-2mic, aiy-patterns, mark1-faceplate and leds-sj201 have the same
sysfs pattern files (pattern, pattern_color, pattern_period_ms, ...). The buttons of these
boards are standard input devices: ovos-PHAL-plugin-hotkeys maps them to bus messages.
"""
import glob
import os
import threading

from ovos_bus_client.session import SessionManager
from ovos_plugin_manager.templates.phal import PHALPlugin
from ovos_utils.log import LOG

SYSFS = "/sys"
DRIVER_DIRS = (
    "bus/spi/drivers/respeaker-2mic/*/",
    "bus/platform/drivers/aiy-patterns/*/",
    "bus/serial/drivers/mark1-faceplate/*/",
    "bus/platform/drivers/leds-sj201/*/",  # SJ201 rev 10
    "bus/i2c/drivers/leds-sj201-rev6/*/",  # SJ201 rev 6
)

# state: (pattern, color, period_ms)
STATES = {
    "idle": ("off", None, None),
    "listening": ("spin", "00c0ff", 1200),
    "thinking": ("pulse", "8000ff", 1000),
    "speaking": ("breathe", "00ff40", 1500),
    "muted": ("solid", "ff0000", None),
    "error": ("strobe", "ff4000", 600),
}

# bus event: driver sound name (the `sounds` file lists the names)
SOUNDS = {"ovos.listener.wakeword": "chirp", "recognizer_loop:wakeword": "chirp"}
SAY_MAX_BYTES = 256  # the driver rejects a longer write with EINVAL


def find_driver_dir():
    for pattern in DRIVER_DIRS:
        for d in glob.glob(os.path.join(SYSFS, pattern)):
            if os.access(d + "pattern", os.W_OK):
                return d
    return None


class DKMSPatternsPlugin(PHALPlugin):
    """Config: "states" overrides STATES entries, as {"listening": ["spin", "00c0ff", 1200]}.

    "sounds" maps bus events to a driver sound name, as {"ovos.listener.wakeword": "beep"};
    it replaces SOUNDS. It has an effect only when the driver has a `sound` file (the AIY buzzer).

    "say" (default true): write the text of each "ovos.utterance.speak" message of the local session to the
    driver's `say` file, which plays it as droid beeps. It has an effect only when the driver has a `say` file.
    """

    def __init__(self, bus=None, config=None):
        super().__init__(bus=bus, name="ovos-PHAL-plugin-dkms-patterns", config=config)
        self.dir = find_driver_dir()
        self.states = dict(STATES)
        for k, v in self.config.get("states", {}).items():
            if len(v) != 3:
                LOG.error(f"state {k}: expected [pattern, color, period_ms], got {v}")
                continue
            self.states[k] = tuple(v)
        self.lock = threading.Lock()
        self.sounds = self.config.get("sounds", SOUNDS)
        self.muted = False
        # canonical topics: OVOS-AUDIO-IN-1, OVOS-PIPELINE-1, OVOS-AUDIO-1
        events = {
            "ovos.listener.wakeword": "listening",
            "ovos.listener.record.started": "listening",
            "ovos.utterance.handle": "thinking",
            "ovos.audio.output.started": "speaking",
            "ovos.audio.output.ended": "idle",
            "ovos.utterance.handled": "idle",
            "ovos.stt.failed": "idle",
            "ovos.intent.unmatched": "error",
        }
        # older cores and listeners send only these predecessor topics
        events.update({
            "recognizer_loop:wakeword": "listening",
            "recognizer_loop:record_begin": "listening",
            "recognizer_loop:utterance": "thinking",
            "recognizer_loop:audio_output_start": "speaking",
            "recognizer_loop:audio_output_end": "idle",
            "recognizer_loop:speech.recognition.unknown": "idle",
            "complete_intent_failure": "error",
        })
        # One handler object per state and per sound: the bus client runs a handler that is
        # subscribed to both spellings of a migrated topic once per event.
        show = {s: (lambda m, s=s: self.show(s)) for s in set(events.values())}
        play = {s: (lambda m, s=s: self.play(s)) for s in set(self.sounds.values())}
        for event, state in events.items():
            self.bus.on(event, show[state])
        for event, sound in self.sounds.items():
            self.bus.on(event, play[sound])
        if self.config.get("say", True):
            self.bus.on("ovos.utterance.speak", self.handle_speak)
            self.bus.on("speak", self.handle_speak)
        self.bus.on("mycroft.mic.mute", self.handle_mute)
        self.bus.on("mycroft.mic.unmute", self.handle_unmute)
        if self.dir:
            LOG.info(f"pattern driver: {self.dir}")
            self.show("idle")
        else:
            LOG.warning("no pattern LED driver found")

    def write(self, attr, value):
        with open(self.dir + attr, "w") as f:
            f.write(f"{value}\n")

    def show(self, state):
        if not self.dir:
            return
        if self.muted and state in ("idle", "error"):
            state = "muted"
        pattern, color, period = self.states[state]
        # three writes make one state: events arrive on several bus threads
        with self.lock:
            self._write_state(state, pattern, color, period)

    def _write_state(self, state, pattern, color, period):
        try:
            if color:
                self.write("pattern_color", color)
            if period:
                self.write("pattern_period_ms", period)
            self.write("pattern", pattern)
        except OSError as e:
            LOG.error(f"LED pattern {state}: {e}")

    def play(self, sound):
        if not self.dir or not os.path.exists(self.dir + "sound"):
            return
        try:
            self.write("sound", sound)
        except OSError as e:
            LOG.error(f"buzzer {sound}: {e}")

    def handle_speak(self, message):
        if not self.dir or not os.path.exists(self.dir + "say"):
            return
        # OVOS-AUDIO-1 §4.1: play only the local session. That is "default", or the
        # named session of the bus client that this plugin runs on.
        if SessionManager.get(message).session_id not in ("default", self.bus.session_id):
            return
        text = message.data.get("utterance", "").replace("\n", " ")
        text = text.encode()[:SAY_MAX_BYTES - 1].decode(errors="ignore")
        try:
            self.write("say", text)
        except OSError as e:
            LOG.error(f"say: {e}")

    def handle_mute(self, message=None):
        self.muted = True
        self.show("muted")

    def handle_unmute(self, message=None):
        self.muted = False
        self.show("idle")

    def shutdown(self):
        self.show("idle")
        super().shutdown()
