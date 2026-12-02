"""Local display preferences for the disposable demo, not learner state."""

import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

PREFERENCES_FILE = "demo-preferences.json"
PREFERENCES_VERSION = "demo-preferences-v1"
_VALUES = {
    False: b'{"version":"demo-preferences-v1","show_xp":false}\n',
    True: b'{"version":"demo-preferences-v1","show_xp":true}\n',
}


def read_show_xp(root: Path) -> bool:
    """Missing means off; reject unexpected files and noncanonical contents."""
    path = root / PREFERENCES_FILE
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Expected a regular independent preferences file")
    with path.open("rb") as source:
        raw = source.read(max(map(len, _VALUES.values())) + 1)
    for value, expected in _VALUES.items():
        if raw == expected:
            return value
    raise ValueError("Invalid demo preferences")


def save_show_xp(root: Path, enabled: bool) -> None:
    """Publish only an explicit change using local atomic replacement."""
    if type(enabled) is not bool:
        raise TypeError("Expected a boolean XP preference")
    current = read_show_xp(root)
    if current == enabled:
        return
    path = root / PREFERENCES_FILE
    temporary = None
    try:
        with NamedTemporaryFile(mode="wb", dir=root, prefix=".demo-prefs-", delete=False) as output:
            temporary = Path(output.name)
            output.write(_VALUES[enabled])
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
