# ovos-PHAL-plugin-dkms-patterns

An OVOS PHAL plugin. It shows the listener states on the sysfs pattern LEDs of our DKMS drivers. It also writes the driver sounds and the droid beeps.

## Map

| File | Contents |
| :--- | :--- |
| `ovos_PHAL_plugin_dkms_patterns/__init__.py` | The plugin: driver search, states, bus handlers, config keys |
| `tests/test_plugin.py` | Tests with `FakeBus` and fake driver directories |
| `pyproject.toml` | Metadata, dependencies and the `opm.phal` entry point |
| `docs/` | User pages. `docs/index.md` gives the order |
| `docs/check_examples.py` | Compares the tables in the pages with the source |

## Commands

`.github/workflows/build_tests.yml` calls the OpenVoiceOS `gh-automations` build workflow. That workflow builds the package, installs it with the `test` extra and runs `pytest tests/`. To run the tests locally:

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/pytest tests/ -v
uv build
```

The repository has no lint workflow.

Check the documentation:

```bash
python3 docs/check_examples.py
```

## Rules

- `.github/workflows/conventional-label.yaml` labels a pull request from its conventional commit title.
- Keep one handler object for each state and each sound. The bus client needs this to run a handler one time for a message on both topics.

The tests enforce these rules:

- One message writes a state one time.
- The `say` file gets only the speech of the default session or of the session of the bus client.
- The `say` text has at most 255 bytes and one newline.
- A `states` entry with a length other than three keeps the default.
- The plugin finds each of the five driver directories.
- The older topics `recognizer_loop:wakeword`, `recognizer_loop:record_begin`, `recognizer_loop:utterance`, `recognizer_loop:audio_output_start` and `complete_intent_failure` set their states.

No test covers the older topics `recognizer_loop:audio_output_end` and `recognizer_loop:speech.recognition.unknown`.
