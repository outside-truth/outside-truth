"""Say which packages this Python runs, and the hash of the file that is under test."""

import hashlib
from importlib.metadata import version
from pathlib import Path

from blessed import color

for name in ("blessed", "jinxed", "wcwidth"):
    print(name, version(name))
print("blessed/color.py sha256", hashlib.sha256(Path(color.__file__).read_bytes()).hexdigest())
