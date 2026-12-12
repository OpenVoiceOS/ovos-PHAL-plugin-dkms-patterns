# ovos-PHAL-plugin-dkms-patterns

An OVOS PHAL plugin for the LED drivers with the sysfs pattern files: `respeaker-2mic`, `aiy-patterns`, `mark1-faceplate` and `leds-sj201`. It shows the listener states on the LEDs, plays a sound on the wake word when the driver has a buzzer, and a press of the board button sends `mycroft.mic.listen`.

| State | Bus messages | Pattern |
| :--- | :--- | :--- |
| listening | `recognizer_loop:wakeword`, `recognizer_loop:record_begin` | `spin` 00c0ff |
| thinking | `recognizer_loop:record_end` | `pulse` 8000ff |
| speaking | `recognizer_loop:audio_output_start` | `breathe` 00ff40 |
| idle | `recognizer_loop:audio_output_end`, `ovos.utterance.handled`, `recognizer_loop:speech.recognition.unknown` | `off` |
| muted | `mycroft.mic.mute` | `solid` ff0000 |
| error | `complete_intent_failure` | `strobe` ff4000 |

## Sounds and button

When the driver has a `sound` file (the AIY buzzer), the plugin writes `chirp` to it on `recognizer_loop:wakeword`. The config key `sounds` replaces this map of bus events to driver sound names, for example `{"recognizer_loop:wakeword": "chirp", "recognizer_loop:record_end": "ok"}`.

When the driver has a `say` file (the AIY buzzer), the plugin writes the text of each `speak` message to it, and the buzzer plays the text as droid beeps. The driver takes at most 256 bytes, so the plugin cuts longer text. Set the config key `say` to `false` to stop this.

| Board | Driver directory | Button input device | Key |
| :--- | :--- | :--- | :--- |
| ReSpeaker 2-mic | `/sys/bus/spi/drivers/respeaker-2mic/*/` | `respeaker_button` | `BTN_0` |
| AIY Voice/Vision Bonnet | `/sys/bus/platform/drivers/aiy-patterns/*/` | `aiy-button` | `KEY_VOICECOMMAND` |
| Mark 1 | `/sys/bus/serial/drivers/mark1-faceplate/*/` | `Mycroft Mark 1 faceplate` | `BTN_0` |
| Mark II, SJ201 rev 10 | `/sys/bus/platform/drivers/leds-sj201/*/` | `sj201_buttons` | `KEY_VOICECOMMAND` |
| Mark II, SJ201 rev 6 | `/sys/bus/i2c/drivers/leds-sj201-rev6/*/` | `sj201_buttons` | `KEY_VOICECOMMAND` |

The user must be in group `gpio` (to write the LEDs) and group `input` (to read the button).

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
