# Boards
<!-- agent-hint
covers: the supported drivers and their directories, file access, the board buttons and the SJ201 plugin
source: ovos_PHAL_plugin_dkms_patterns/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: states.md
-->

This page tells you which boards the plugin drives and what you set up for them.

## Drivers

Install one of these driver packages. The plugin looks for the driver directories in the order of this table.

| Board | Driver package | Driver directory |
| :--- | :--- | :--- |
| Seeed ReSpeaker 2-Mic Pi HAT | [respeaker-2mic-dkms](https://github.com/OpenVoiceOS/respeaker-2mic-dkms) | `/sys/bus/spi/drivers/respeaker-2mic/*/` |
| Google AIY Vision Bonnet | [aiy-bonnet-dkms](https://github.com/OpenVoiceOS/aiy-bonnet-dkms) | `/sys/bus/platform/drivers/aiy-patterns/*/` |
| Mycroft Mark 1 | [mycroft-mark1-dkms](https://github.com/OpenVoiceOS/mycroft-mark1-dkms) | `/sys/bus/serial/drivers/mark1-faceplate/*/` |
| Mycroft Mark II, SJ201 rev 10 | [mycroft-sj201-dkms](https://github.com/OpenVoiceOS/mycroft-sj201-dkms) | `/sys/bus/platform/drivers/leds-sj201/*/` |
| Mycroft Mark II, SJ201 rev 6 | [mycroft-sj201-dkms](https://github.com/OpenVoiceOS/mycroft-sj201-dkms) | `/sys/bus/i2c/drivers/leds-sj201-rev6/*/` |

The plugin uses the first directory that has a `pattern` file with write access for its user. It looks one time, when it starts. Restart PHAL after you load a driver.

## File access

Each driver package installs a udev rule that lets the group `gpio` write the driver files. Add the user that runs PHAL to that group:

```bash
sudo usermod -aG gpio $USER
```

Log in again, or reboot, so that the change applies. Without write access, the plugin reports `no pattern LED driver found`.

## Where PHAL runs

The plugin loads in the `ovos_PHAL` service. The HiveMind satellite programs `HiveMind-voice-sat`, `HiveMind-voice-relay` and `hivemind-mic-satellite` also start PHAL on their own bus client, when PHAL is installed. Install the plugin in the environment of the program that runs PHAL.

## Buttons

The plugin does not read the board buttons. Each driver reports its buttons on a standard input device. [ovos-PHAL-plugin-hotkeys](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-hotkeys) maps the key codes to bus messages.

The board presets are in release 0.2.0a1 and later of that plugin. That release is a prerelease, so allow prereleases:

```bash
uv pip install --prerelease=allow "ovos-PHAL-plugin-hotkeys>=0.2.0a1"
```

Set the board in its config. The presets are `mark2`, `mark1`, `respeaker` and `aiy`:

```json
{
  "PHAL": {
    "ovos-PHAL-plugin-hotkeys": {"board": "aiy"}
  }
}
```

The `mark1` preset sends `mycroft.mic.mute.toggle` for the mute key. This plugin does not listen for that message, so the LEDs do not show the muted state. See [issue #7](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-dkms-patterns/issues/7).

## Mark II

The `mycroft-sj201-dkms` repository has its own LED plugin, `ovos-phal-plugin-sj201-leds`. Both plugins write the same driver files. Use only one of them. To use the other plugin, turn this one off:

```json
{
  "PHAL": {
    "ovos-PHAL-plugin-dkms-patterns": {"enabled": false}
  }
}
```

---
[Home](index.md) · [Next →](states.md)
