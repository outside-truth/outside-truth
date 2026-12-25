"""Last step: put the packages' answers into one file.

Usage: collect.py ANSWERS_JSON... RESULTS_JSON
"""

import json
import sys
from pathlib import Path

*parts, results = map(Path, sys.argv[1:])
answers: dict[str, float | str] = {}
for part in parts:
    # A file that was cut short is not JSON, and stops the run here.
    answers |= json.loads(part.read_text())
results.write_text(json.dumps(answers, indent=1))
