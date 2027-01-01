"""Print Python's version and the versions of every installed package for binding."""

import sys
from importlib.metadata import distributions

print(f"python {sys.version.split()[0]}")
for line in sorted({f"{d.name.lower()} {d.version}" for d in distributions()}):
    print(line)
