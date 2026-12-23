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

When the driver has a `say` file (the AIY buzzer), the buzzer plays the answers of the assistant as droid beeps. It plays only the answers for its own device. A satellite is a device that sends its requests to another OVOS device: the answer to a satellite does not sound on that other device. To turn the answer beeps off and keep the wake-word chirp, set `say` to `false` in the config of this plugin in `mycroft.conf`:

```json
"PHAL": {
  "ovos-PHAL-plugin-dkms-patterns": {"say": false}
}
```

The plugin writes the text of an `ovos.utterance.speak` message to the `say` file when the `session_id` of the message is `default`, or is the session of the bus client that the plugin uses (on a satellite, a named session). A message with no session is part of `default`. The driver takes at most 256 bytes, so the plugin cuts longer text.

An application whose bus client has its own session must name the session `default` in the message context, as in this example. `bus` is the connected bus client of the application. A `session_id` in the message data, or directly in the context, has no effect, and the buzzer stays silent.

```python
from ovos_bus_client.message import Message

bus.emit(Message("ovos.utterance.speak",
                 {"utterance": "hello"},
                 {"session": {"session_id": "default"}}))
```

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
