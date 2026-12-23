# ovos-PHAL-plugin-dkms-patterns

An OVOS PHAL plugin for the LED drivers with the sysfs pattern files: `respeaker-2mic`, `aiy-patterns`, `mark1-faceplate` and `leds-sj201`. It shows the listener states on the LEDs, and it plays a sound on the wake word when the driver has a buzzer.

| State | Bus messages | Pattern |
| :--- | :--- | :--- |
| listening | `ovos.listener.wakeword`, `ovos.listener.record.started` | `spin` 00c0ff |
| thinking | `ovos.utterance.handle` | `pulse` 8000ff |
| speaking | `ovos.audio.output.started` | `breathe` 00ff40 |
| idle | `ovos.audio.output.ended`, `ovos.utterance.handled`, `ovos.stt.failed` | `off` |
| muted | `mycroft.mic.mute` | `solid` ff0000 |
| error | `ovos.intent.unmatched` | `strobe` ff4000 |

The plugin also listens on the older topics that listeners and cores before the `ovos.*` topics send: `recognizer_loop:wakeword`, `recognizer_loop:record_begin`, `recognizer_loop:utterance`, `recognizer_loop:audio_output_start`, `recognizer_loop:audio_output_end`, `recognizer_loop:speech.recognition.unknown`, `complete_intent_failure` and `speak`. With `ovos-bus-client` 2.8.3a1 or later, one message shows its state once, also when the bus client delivers it on both topics. An older bus client does not remove the second copy that a newer sender puts on the bus for the older topic, so one message from a newer sender shows its state twice and says its text twice.

## Sounds

When the driver has a `sound` file (the AIY buzzer), the plugin writes `chirp` to it on `ovos.listener.wakeword`. The config key `sounds` replaces this map of bus events to driver sound names. A listener before the `ovos.*` topics sends only the older topic, so put both topics in the map:

```json
"sounds": {
  "ovos.listener.wakeword": "chirp", "recognizer_loop:wakeword": "chirp",
  "ovos.listener.record.ended": "ok", "recognizer_loop:record_end": "ok"
}
```

When the driver has a `say` file (the AIY buzzer), the plugin writes the text of each `ovos.utterance.speak` message of the local session to it, and the buzzer plays the text as droid beeps. The local session is `default`. On a satellite, it is also the session of the satellite's own bus client. The buzzer does not play the speech of other sessions, so the answer to a satellite sounds on that satellite and not on the device that serves it. The driver takes at most 256 bytes, so the plugin cuts longer text. Set the config key `say` to `false` to stop this.

## Boards

| Board | Driver directory |
| :--- | :--- |
| ReSpeaker 2-mic | `/sys/bus/spi/drivers/respeaker-2mic/*/` |
| AIY Voice/Vision Bonnet | `/sys/bus/platform/drivers/aiy-patterns/*/` |
| Mark 1 | `/sys/bus/serial/drivers/mark1-faceplate/*/` |
| Mark II, SJ201 rev 10 | `/sys/bus/platform/drivers/leds-sj201/*/` |
| Mark II, SJ201 rev 6 | `/sys/bus/i2c/drivers/leds-sj201-rev6/*/` |

The user must be in group `gpio` to write the LEDs.

The plugin does not read the board buttons. Each driver reports its buttons as a standard input device, and ovos-PHAL-plugin-hotkeys (0.2.0a1 or later) maps the key codes to bus messages. Set the board in its config, for example `"ovos-PHAL-plugin-hotkeys": {"board": "aiy"}`. The boards are `mark2`, `mark1`, `respeaker` and `aiy`. The `respeaker` preset maps the key `KEY_VOICECOMMAND`, which respeaker-2mic-dkms sends from OpenVoiceOS/respeaker-2mic-dkms#2.

## Configuration

```json
"PHAL": {
  "ovos-PHAL-plugin-dkms-patterns": {
    "states": {"listening": ["comet", "ffffff", 900]}
  }
}
```

## License

MIT
