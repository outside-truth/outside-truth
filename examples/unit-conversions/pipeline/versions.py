"""Print Python's version and every installed package's, for the report to be bound to."""

import sys
from importlib.metadata import distributions

print(f"python {sys.version.split()[0]}")
for line in sorted({f"{d.name.lower()} {d.version}" for d in distributions()}):
    print(line)
