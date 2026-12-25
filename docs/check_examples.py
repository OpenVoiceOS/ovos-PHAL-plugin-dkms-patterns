"""Compare the tables and examples in the pages with the source. Standard library only."""
import ast
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "ovos_PHAL_plugin_dkms_patterns" / "__init__.py"
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]


def code_facts():
    tree = ast.parse(SOURCE.read_text())
    consts = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            try:
                consts[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    events, defaults = {}, {"enabled": True}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "events":
            events.update(ast.literal_eval(node.value))
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        name = ast.unparse(node.func)
        if name == "events.update":
            events.update(ast.literal_eval(node.args[0]))
        elif name == "self.config.get":
            default = node.args[1]
            defaults[node.args[0].value] = (consts[default.id] if isinstance(default, ast.Name)
                                            else ast.literal_eval(default))
        elif name == "self.bus.on" and isinstance(node.args[0], ast.Constant):
            state = {"self.handle_mute": "muted", "self.handle_unmute": "idle"}.get(ast.unparse(node.args[1]))
            if state:
                events[node.args[0].value] = state
    return consts, events, defaults


def table(page, header):
    """Rows of the table whose header cells start with `header`, as lists of cells."""
    lines = (ROOT / page).read_text().splitlines()
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if line.startswith("|") and cells[:len(header)] == header:
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append([c.strip() for c in row.strip("|").split("|")])
            return rows
    raise SystemExit(f"{page}: no table with the header {header}")


def bare(cell):
    return cell.strip("`")


def main():
    consts, events, defaults = code_facts()
    errors, counts = [], {}

    def compare(name, page_value, code_value):
        counts[name] = len(code_value)
        if page_value != code_value:
            errors.append(f"{name}: page {page_value!r} != source {code_value!r}")

    states = {bare(r[0]): (bare(r[1]), bare(r[2]) or None, int(bare(r[3])) if r[3] else None)
              for r in table("docs/states.md", ["State", "Pattern"])}
    compare("states", states, consts["STATES"])

    messages = {m: bare(r[0]) for r in table("docs/states.md", ["State", "Messages"])
                for m in re.findall(r"`([^`]+)`", r[1])}
    compare("bus messages", messages, events)

    diagram = re.findall(r"--> (\w+): (\S+)", (ROOT / "docs/states.md").read_text())
    counts["diagram edges"] = len(diagram)
    errors += [f"diagram: {topic} does not set {state}" for state, topic in diagram if events.get(topic) != state]

    dirs = ["/sys/" + d for d in consts["DRIVER_DIRS"]]
    compare("driver directories", [bare(r[2]) for r in table("docs/boards.md", ["Board", "Driver package"])], dirs)

    sounds = {bare(r[0]): bare(r[1]) for r in table("docs/buzzer.md", ["Bus message", "Sound"])}
    compare("default sounds", sounds, consts["SOUNDS"])

    keys = {bare(r[0]): json.loads(bare(r[1])) for r in table("README.md", ["Key", "Default"])}
    compare("config keys and defaults", keys, defaults)

    limit = f"{consts['SAY_MAX_BYTES'] - 1} bytes"
    counts["say limit"] = 1
    if limit not in (ROOT / "docs/buzzer.md").read_text():
        errors.append(f"docs/buzzer.md does not state the limit of {limit}")

    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    entry_points = set(project["entry-points"]["opm.phal"])
    used = {}
    for page in PAGES:
        text = page.read_text()
        for block in re.findall(r"```json\n(.*?)```", text, re.S):
            for name, config in json.loads(block)["PHAL"].items():
                used.setdefault(name, []).append((page.name, config))
        for block in re.findall(r"```python\n(.*?)```", text, re.S):
            ast.parse(block)
            for topic in re.findall(r'Message\("([^"]+)"', block):
                if topic not in events and topic != "ovos.utterance.speak":
                    errors.append(f"{page.name}: the plugin does not listen on {topic}")
    counts["entry points"] = len(entry_points)
    for name in entry_points:
        if name not in used:
            errors.append(f"no config example uses the entry point {name}")
        for page, config in used.get(name, []):
            errors += [f"{page}: unknown config key {k}" for k in config if k not in defaults]
            errors += [f"{page}: unknown state {s}" for s in config.get("states", {}) if s not in consts["STATES"]]

    index = (ROOT / "docs/index.md").read_text()
    pages = [p.name for p in PAGES[1:] if p.name != "index.md"]
    counts["pages in the index"] = len(pages)
    errors += [f"docs/index.md does not link {p}" for p in pages if f"]({p})" not in index]

    print("compared: " + ", ".join(f"{n} {c}" for n, c in counts.items()))
    for error in errors:
        print(error)
    print(f"differences: {len(errors)}")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
