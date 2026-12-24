# LED states
<!-- agent-hint
covers: the LED patterns, the bus messages that set them, the muted state and the states config key
source: ovos_PHAL_plugin_dkms_patterns/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: buzzer.md
-->

This page tells you which LED pattern each bus message sets, and how to change a pattern.

## Usual order

The plugin keeps no order between states. Each message sets its state, except as [Muted state](#muted-state) tells. The diagram shows the usual order for one question and its answer.

```mermaid
stateDiagram-v2
    idle --> listening: ovos.listener.record.started
    listening --> thinking: ovos.utterance.handle
    thinking --> idle: ovos.utterance.handled
    idle --> speaking: ovos.audio.output.started
    speaking --> idle: ovos.audio.output.ended
```

A skill usually speaks and does not wait for the speech. Its handler then ends before the speech starts, so the LEDs can show `idle` between `thinking` and `speaking`. When the skill waits for its speech, `speaking` comes directly after `thinking`.

## Patterns

| State | Pattern | Colour | Period (ms) |
| :--- | :--- | :--- | :--- |
| `idle` | `off` | | |
| `listening` | `spin` | `00c0ff` | `1200` |
| `thinking` | `pulse` | `8000ff` | `1000` |
| `speaking` | `breathe` | `00ff40` | `1500` |
| `muted` | `solid` | `ff0000` | |
| `error` | `strobe` | `ff4000` | `600` |

The plugin shows `idle` when it starts.

## Bus messages

| State | Messages |
| :--- | :--- |
| `listening` | `ovos.listener.wakeword`, `ovos.listener.record.started`, `recognizer_loop:wakeword`, `recognizer_loop:record_begin` |
| `thinking` | `ovos.utterance.handle`, `recognizer_loop:utterance` |
| `speaking` | `ovos.audio.output.started`, `recognizer_loop:audio_output_start` |
| `idle` | `ovos.audio.output.ended`, `ovos.utterance.handled`, `ovos.stt.failed`, `recognizer_loop:audio_output_end`, `recognizer_loop:speech.recognition.unknown`, `mycroft.mic.unmute` |
| `muted` | `mycroft.mic.mute` |
| `error` | `ovos.intent.unmatched`, `complete_intent_failure` |

The plugin does not check the session of these messages. A message of any session on the bus changes the LEDs.

## Muted state

After `mycroft.mic.mute`, the plugin shows `muted` in place of `idle` and `error`. The states `listening`, `thinking` and `speaking` still show. The message `mycroft.mic.unmute` ends this.

The plugin reads only these two messages. It does not ask the listener for its state when it starts.

## Error state

`ovos-core` sends `ovos.utterance.handled` directly after `ovos.intent.unmatched`. Thus the `error` pattern stays for a very short time.

## Older topics

The plugin listens on the `ovos.*` topics and on the older topics that listeners and cores also send. With `ovos-bus-client` 2.8.3a1 or later, one message shows its state one time, also when the client delivers it on both topics. An older client, for example 1.5.0, does not remove the second copy. There, one `ovos.*` message from a newer sender can show its state two times and say its text two times.

## Change a pattern

The key `states` replaces the entry of a state. The value is a list of three items: pattern name, colour as `RRGGBB` and period in milliseconds.

```json
{
  "PHAL": {
    "ovos-PHAL-plugin-dkms-patterns": {
      "states": {
        "listening": ["comet", "ffffff", 900],
        "muted": ["solid", "400000", null]
      }
    }
  }
}
```

- Use the state names of the table above.
- With `null` for the colour or the period, the plugin does not write that file. The driver keeps its last value.
- A list with a length other than three gives an error in the log, and the state keeps its default.
- The file `patterns` in the driver directory gives the pattern names of your driver.
- When the driver rejects a value, the log shows `LED pattern <state>:` and the error.

---
[← Prev](boards.md) · [Home](index.md) · [Next →](buzzer.md)
