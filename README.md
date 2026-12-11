# ovos-PHAL-plugin-dkms-patterns

An OVOS PHAL plugin for the LED drivers with the sysfs pattern files: `respeaker-2mic`, `aiy-patterns`, `mark1-faceplate` and `leds-sj201`. It shows the listener states on the LEDs, and a press of the `BTN_0` button sends `mycroft.mic.listen`.

| State | Bus messages | Pattern |
| :--- | :--- | :--- |
| listening | `recognizer_loop:wakeword`, `recognizer_loop:record_begin` | `spin` 00c0ff |
| thinking | `recognizer_loop:record_end` | `pulse` 8000ff |
| speaking | `recognizer_loop:audio_output_start` | `breathe` 00ff40 |
| idle | `recognizer_loop:audio_output_end`, `ovos.utterance.handled` | `off` |
| muted | `mycroft.mic.mute` | `solid` ff0000 |
| error | `complete_intent_failure` | `strobe` ff4000 |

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
