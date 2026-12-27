"""Turn config.toml into the Ghostty config and velo-term.conf.

Prints the settings install.sh needs as shell assignments.
"""
import re
import shlex
import sys
from pathlib import Path

CONF_HOME = Path.home() / ".config/velobyte-terminal"
DEFAULTS = {
    "remote": {"host": "", "only": ""},
    "tabs": {
        "close_kills_window": True,
        "drop_unused_shells": True,
        "rename_tmux": True,
        "sync_seconds": 3,
    },
    "app": {
        "name": "Velobyte Terminal",
        "bundle_id": "ai.velobyte.terminal",
        "install_dir": "/Applications",
        "source_app": "/Applications/Ghostty.app",
        "icon": "",
    },
    "font": {"nerd_font": "", "file": ""},
    "ghostty": {},
}
# velo-term relies on these, so config.toml can't change them.
MANAGED = {
    "command",
    "window-save-state",
    "quit-after-last-window-closed",
    "auto-update",
    "macos-icon",
    "macos-custom-icon",
}


def fail(message):
    sys.exit(f"config.toml: {message}")


def parse_value(text, line_number):
    """Parse a string, number, boolean or one-line list of them."""
    import ast

    token = re.compile(r'"(?:[^"\\]|\\.)*"|\'[^\']*\'|[^"\'#]')
    kept, position = "", 0
    while position < len(text) and text[position] != "#":
        match = token.match(text, position)
        if not match:
            fail(f"line {line_number}: unterminated string")
        kept += match.group()
        position = match.end()
    kept = kept.strip()
    if kept in ("true", "false"):
        return kept == "true"
    try:
        value = ast.literal_eval(kept)
    except (ValueError, SyntaxError):
        fail(f"line {line_number}: can't read value {kept!r}")
    return value


def load(path):
    try:
        import tomllib
    except ImportError:  # macOS ships Python 3.9, which has no TOML reader
        data, section = {}, None
        for number, line in enumerate(path.read_text().splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            header = re.fullmatch(r"\[([\w-]+)\]\s*(#.*)?", line)
            if header:
                section = data.setdefault(header.group(1), {})
                continue
            pair = re.match(r"([\w-]+)\s*=\s*(.+)", line)
            if not pair or section is None:
                fail(f"line {number}: can't read {line!r}")
            section[pair.group(1)] = parse_value(pair.group(2), number)
        return data
    try:
        return tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as error:
        fail(error)


def ghostty_value(value):
    return str(value).lower() if isinstance(value, bool) else str(value)


def main():
    data = load(Path(sys.argv[1]))
    config = {}
    for section, values in data.items():
        if section not in DEFAULTS:
            fail(f"unknown section [{section}]")
        for key, value in values.items():
            if section == "ghostty":
                continue
            if key not in DEFAULTS[section]:
                fail(f"unknown setting {section}.{key}")
            if type(value) is not type(DEFAULTS[section][key]):
                fail(f"{section}.{key} should look like {DEFAULTS[section][key]!r}")
    for section, values in DEFAULTS.items():
        config[section] = {**values, **data.get(section, {})}

    remote, tabs, app, font = (config[k] for k in ("remote", "tabs", "app", "font"))
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@-]*", remote["host"]):
        fail("set remote.host to an ssh host alias or user@host")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]*", app["name"]):
        fail("app.name may only use letters, digits, spaces, dots, _ and -")
    if not re.fullmatch(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", app["bundle_id"]):
        fail("app.bundle_id should look like com.example.terminal")
    if tabs["sync_seconds"] < 1:
        fail("tabs.sync_seconds must be at least 1")
    for key in ("install_dir", "source_app", "icon"):
        app[key] = str(Path(app[key]).expanduser()) if app[key] else ""

    lines = []
    for key, value in config["ghostty"].items():
        if key in MANAGED:
            fail(f"ghostty.{key} is set by velo-term")
        for item in value if isinstance(value, list) else [value]:
            lines.append(f"{key} = {ghostty_value(item)}")
    lines += [
        f"command = {Path.home()}/.local/bin/velo-term",
        "window-save-state = never",
        "quit-after-last-window-closed = false",
        "auto-update = off",
    ]
    if app["icon"]:
        lines += ["macos-icon = custom", f"macos-custom-icon = {CONF_HOME}/icon.png"]

    def assignments(values):
        return "".join(f"{k}={shlex.quote(ghostty_value(v))}\n" for k, v in values.items())

    (CONF_HOME / "ghostty").mkdir(parents=True, exist_ok=True)
    (CONF_HOME / "ghostty/config.ghostty").write_text("\n".join(lines) + "\n")
    (CONF_HOME / "velo-term.conf").write_text(
        "# Written by install.sh from config.toml. Edit that instead.\n"
        + assignments(
            {
                "HOST": remote["host"],
                "ONLY": remote["only"],
                "APP_NAME": app["name"],
                "BUNDLE_ID": app["bundle_id"],
                **{k.upper(): v for k, v in tabs.items()},
            }
        )
    )
    print(
        assignments(
            {
                "HOST": remote["host"],
                "APP_NAME": app["name"],
                "BUNDLE_ID": app["bundle_id"],
                "INSTALL_DIR": app["install_dir"],
                "SRC_APP": app["source_app"],
                "ICON": app["icon"],
                "NERD_FONT": font["nerd_font"],
                "FONT_FILE": font["file"],
            }
        ),
        end="",
    )


main()
