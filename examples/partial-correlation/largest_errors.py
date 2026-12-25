"""Print the largest error per dataset for both versions, and the counts under a second tolerance.

`outside-truth measure` prints only the wrong answers of the open part. This shows the size of the
errors in every dataset, the held-out one included.

Usage: uv run python examples/partial-correlation/largest_errors.py
"""

import tempfile
from pathlib import Path

from outside_truth.declaration import load
from outside_truth.running import read_truth, run_pipeline

FOUR_DIGITS = 1e-4


def main() -> None:
    declaration = load(Path(__file__).parent / "truth.toml")
    print("                              largest    largest    wrong at     wrong at")
    print("                              absolute   relative   7 decimals   4 digits")
    print("version  dataset              error      error      (declared)   (relative 1e-4)")
    with tempfile.TemporaryDirectory(prefix="outside-truth-") as folder:
        expected, inputs = read_truth(declaration, Path(folder))
        datasets = list(dict.fromkeys(case.split(".")[0] for case in expected))
        for pipeline, steps in declaration.pipelines.items():
            answers = run_pipeline(declaration, steps, inputs, Path(folder) / pipeline)
            for name in datasets:
                off = [
                    (abs(answers[case] - truth), abs(answers[case] / truth - 1))
                    for case, truth in expected.items()
                    if case.split(".")[0] == name
                ]
                absolute, relative = map(max, zip(*off, strict=True))
                decimals = sum(a > declaration.absolute_tolerance for a, _ in off)
                digits = sum(r > FOUR_DIGITS for _, r in off)
                version = pipeline.removeprefix("pingouin-").replace("-", ".")
                print(
                    f"{version:<8} {name:<20} {absolute:.1e}    {relative:.1e}    "
                    f"{decimals} of {len(off)}       {digits} of {len(off)}"
                )


if __name__ == "__main__":
    main()
