"""A toy project in a folder: the truth says each number's double, the pipeline doubles.

Two steps, so that one can be broken: `copy` writes the numbers and an end marker, `double` reads
them. `checks` says whether `double` insists on the end marker.
"""

import hashlib
import json
from pathlib import Path

READER = """
import json, sys
from pathlib import Path
truth, cases, inputs = map(Path, sys.argv[1:])
rows = json.loads((truth / "doubles.json").read_text())
cases.write_text(json.dumps(rows))
(inputs / "numbers.txt").write_text("".join(f"{k} {v / 2}\\n" for k, v in rows.items()))
"""

COPY = """
import sys
from pathlib import Path
source, out = map(Path, sys.argv[1:])
out.write_text((source / "numbers.txt").read_text() + "end\\n")
"""

DOUBLE = """
import json, sys
from pathlib import Path
source, out, checks = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] == "checks"
lines = source.read_text().splitlines()
if checks and lines[-1:] != ["end"]:
    sys.exit("numbers cut short")
got = dict(line.split() for line in lines if line != "end")
answers = {k: 2 * float(v) for k, v in got.items()}
WRONG = {}
answers.update({k: v for k, v in WRONG.items() if k in answers})
if not checks:
    # A pipeline that fills what it did not read hides the loss.
    answers = {f"{g}.{i}": answers.get(f"{g}.{i}", 0.0) for g, n in GROUPS for i in range(n)}
out.write_text(json.dumps(answers))
"""

GROUPS = [("many", 6), ("few", 2)]


def write_project(
    root: Path, *, wrong: dict | str = "{}", checks: bool = True, extra: str = "", minimum: int = 5
) -> Path:
    """Write the toy project under `root` and return its declaration's path.

    `wrong` holds the answers to spoil, as a dict or as its source.
    """
    truth = {f"{g}.{i}": float(2 * (i + 1)) for g, n in GROUPS for i in range(n)}
    (root / "data").mkdir(parents=True)
    body = json.dumps(truth)
    (root / "data" / "doubles.json").write_text(body)
    (root / "read.py").write_text(READER)
    (root / "copy.py").write_text(COPY)
    double = DOUBLE.replace("WRONG = {}", f"WRONG = {wrong}").replace("in GROUPS", f"in {GROUPS!r}")
    (root / "double.py").write_text(double)
    (root / "helper.py").write_text("# not named by any command\n")
    mode = "checks" if checks else "trusts"
    declaration = root / "truth.toml"
    declaration.write_text(f"""
[truth]
name = "Doubles"
source = "https://example.org/doubles"
version = "1"
established_by = "arithmetic"
does_not_cover = ["negative numbers"]
directory = "data"
read = ["{{python}}", "read.py", "{{truth}}", "{{cases}}", "{{inputs}}"]

[[truth.file]]
path = "doubles.json"
url = "https://example.org/doubles.json"
sha256 = "{hashlib.sha256(body.encode()).hexdigest()}"

[compare]
relative_tolerance = 1e-6

[measure]
minimum_cases = {minimum}

[[class]]
name = "many"
match = ["many.*"]

[[class]]
name = "few"
match = ["few.*"]

[bind]
files = ["helper.py"]

[bind.tools]
python = ["{{python}}", "--version"]

[[pipeline.main.step]]
name = "copy"
command = ["{{python}}", "copy.py", "{{inputs}}", "{{work}}/numbers.txt"]
output = "{{work}}/numbers.txt"

[[pipeline.main.step]]
name = "double"
command = ["{{python}}", "double.py", "{{work}}/numbers.txt", "{{results}}", "{mode}"]
output = "{{results}}"
{extra}""")
    return declaration
