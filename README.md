# ovos-PHAL-plugin-dkms-patterns
<!-- agent-hint
covers: what the plugin does, how to install it, its config keys and one example
source: ovos_PHAL_plugin_dkms_patterns/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This OVOS PHAL (Platform/Hardware Abstraction Layer) plugin shows the listener states on the LEDs of a board. The LED driver of the board must have the sysfs pattern files. With the AIY Vision Bonnet driver, the plugin also plays a sound on the wake word. It also plays the replies of the local session as droid beeps on the buzzer.

The supported drivers are `respeaker-2mic`, `aiy-patterns`, `mark1-faceplate`, `leds-sj201` and `leds-sj201-rev6`. [Boards](docs/boards.md) gives the board for each driver.

## Install

First install the DKMS driver of your board, and add the user that runs PHAL to the group `gpio`. [Boards](docs/boards.md) has the details.

The package is not on PyPI. Install it from a clone, in the environment that runs PHAL:

```bash
git clone https://github.com/OpenVoiceOS/ovos-PHAL-plugin-dkms-patterns
uv pip install ./ovos-PHAL-plugin-dkms-patterns
```

Restart PHAL. PHAL loads the plugin without a config entry. The plugin writes `pattern driver: <directory>` to the log when it finds a driver. It writes `no pattern LED driver found` when it finds none.

## Configuration

All keys are optional. They go in `mycroft.conf`:

```json
{
  "PHAL": {
    "ovos-PHAL-plugin-dkms-patterns": {
      "states": {"listening": ["comet", "ffffff", 900]},
      "say": false
    }
  }
}
```

| Key | Default | Effect |
| :--- | :--- | :--- |
| `enabled` | `true` | With `false`, PHAL does not load the plugin |
| `states` | `{}` | Replaces the pattern, colour and period of a state. See [LED states](docs/states.md) |
| `sounds` | `{"ovos.listener.wakeword": "chirp", "recognizer_loop:wakeword": "chirp"}` | Maps bus messages to driver sound names. Your map replaces the default map. See [Buzzer](docs/buzzer.md) |
| `say` | `true` | Plays the replies of the local session as droid beeps. See [Buzzer](docs/buzzer.md) |

## Example

This Python code shows the `listening` state on a running system:

```python
from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message

bus = MessageBusClient()
bus.run_in_thread()
bus.connected_event.wait()
bus.emit(Message("ovos.listener.record.started"))
```

The plugin writes `00c0ff` to the file `pattern_color`, `1200` to `pattern_period_ms` and `spin` to `pattern`. The message `ovos.audio.output.ended` then sets the `idle` state.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Boards](docs/boards.md) | The drivers, the file access, the buttons and the Mark II |
| [LED states](docs/states.md) | The bus messages, the patterns and how to change them |
| [Buzzer](docs/buzzer.md) | The wake word sound and the droid beeps |

The [PHAL page of the OpenVoiceOS manual](https://openvoiceos.github.io/beta-technical-manual/phal/) tells you how PHAL loads and configures its plugins.

## License

MIT. See [LICENSE](LICENSE).
