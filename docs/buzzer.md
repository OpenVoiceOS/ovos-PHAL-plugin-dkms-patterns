# Buzzer
<!-- agent-hint
covers: the wake word sound, the sounds config key, the droid beeps, the say config key and the session rule
source: ovos_PHAL_plugin_dkms_patterns/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: states.md
-->

This page tells you which sounds the plugin plays on the buzzer. Only the `aiy-patterns` driver has the `sound` and `say` files. On the other drivers, the plugin plays nothing.

## Wake word sound

| Bus message | Sound |
| :--- | :--- |
| `ovos.listener.wakeword` | `chirp` |
| `recognizer_loop:wakeword` | `chirp` |

`ovos-dinkum-listener` and `ovos-simple-listener` send the wake word as `recognizer_loop:wakeword`.

The plugin does not check the session of these messages.

## Change the sounds

The key `sounds` maps bus messages to driver sound names. Your map replaces the default map, so include each message that you want. This example adds a sound at the end of the recording:

```json
{
  "PHAL": {
    "ovos-PHAL-plugin-dkms-patterns": {
      "sounds": {
        "ovos.listener.wakeword": "chirp",
        "recognizer_loop:wakeword": "chirp",
        "ovos.listener.record.ended": "ok",
        "recognizer_loop:record_end": "ok"
      }
    }
  }
}
```

- The file `sounds` in the driver directory gives the sound names.
- The [driver buzzer page](https://github.com/OpenVoiceOS/aiy-bonnet-dkms/blob/dev/docs/buzzer.md) tells you which sounds repeat. A repeating sound plays until a different sound replaces it. The name `off` stops it.
- An empty map, `"sounds": {}`, turns the sounds off. The droid beeps stay.

## Droid beeps

The plugin writes the text of each reply to the driver file `say`. The driver plays the text as droid beeps. It does not say words.

- The messages are `ovos.utterance.speak` and `speak`.
- The plugin replaces each line break with a space.
- It cuts the text to 255 bytes of UTF-8.
- The driver makes no sound for digits or for letters that are not ASCII. See the [driver speech page](https://github.com/OpenVoiceOS/aiy-bonnet-dkms/blob/dev/docs/say.md).

To turn the droid beeps off and keep the wake word sound, set `say` to `false`:

```json
{
  "PHAL": {
    "ovos-PHAL-plugin-dkms-patterns": {"say": false}
  }
}
```

## Which replies sound

The plugin reads the session of each speak message. It plays the message in these cases:

- The `session_id` is `default`. A message with no session is part of `default`.
- The `session_id` is the session of the bus client that the plugin uses. On a HiveMind satellite, this can be a named session.

Thus a reply to another session, for example to a satellite of this device, does not sound here.

An application whose bus client has its own session must name the session `default` in the message context. A `session_id` in the message data, or directly in the context, has no effect. In this example, `bus` is the connected bus client of the application:

```python
from ovos_bus_client.message import Message

bus.emit(Message("ovos.utterance.speak",
                 {"utterance": "hello"},
                 {"session": {"session_id": "default"}}))
```

---
[← Prev](states.md) · [Home](index.md)
