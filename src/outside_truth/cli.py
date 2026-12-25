"""The command line. Exit status 0: nothing wrong found. 1: something found. 2: could not tell."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
import traceback
import urllib.request
from pathlib import Path
from typing import Any

from . import binding
from .breaking import NOT_REPORTED, break_steps
from .declaration import Declaration, DeclarationError, load, plain_place
from .running import PipelineFailed, TruthError, read_truth, run_pipeline, sha256
from .scoring import score

FORMAT = 2


def percent(rate: float) -> str:
    return f"{100 * rate:.2g}%" if 0 < rate < 0.1 else f"{100 * rate:.0f}%"


def few(names: list[str]) -> str:
    more = f" and {len(names) - 5} more" if len(names) > 5 else ""
    return ", ".join(names[:5]) + more


def describe(row: dict[str, Any]) -> str:
    if row["measured"]:
        low, high = row["interval"]
        return (
            f"{row['errors']} of {row['cases']} wrong ({percent(row['rate'])}), "
            f"95% interval {percent(low)} to {percent(high)}"
        )
    seen = f"; {row['errors']} of them wrong" if row["errors"] else ""
    return f"not measured: {row['reason']}{seen}"


def print_report(declaration: Declaration, report: dict[str, Any]) -> None:
    print(f"Truth:     {declaration.name}, version {declaration.version}")
    print(f"           established by {declaration.established_by}")
    print(f"Pipeline:  {report['pipeline']}")
    print(f"Part:      {report['part']}")
    print()
    width = max(len(row["class"]) for row in report["classes"])
    for row in report["classes"]:
        print(f"  {row['class']:<{width}}  {describe(row)}")
    print()
    for case in report.get("wrong", []):
        got = "no answer" if case["got"] is None else repr(case["got"])
        print(f"Wrong: {case['case']}: the truth is {case['expected']!r}, the pipeline gave {got}")
    if report["not_scored"]:
        other = "held-out" if report["part"] == "open" else "open"
        print(f"{report['not_scored']} {other} cases were not scored in this run.")
    if declaration.held_out:
        print(f"Held out because: {declaration.held_out_reason}")
    for group in ("files", "tools"):
        print(f"Bound {group}: {', '.join(report['bound'][group]) or 'none'}")
    if report["not_bound"]:
        print(f"Imported but not bound, so `check` cannot see a change: {few(report['not_bound'])}")
    print("The intervals treat the cases as independent draws. This truth does not cover:")
    for gap in declaration.does_not_cover:
        print(f"  - {gap}")


def fetch(args: argparse.Namespace) -> int:
    declaration = load(args.declaration)
    for f in declaration.files:
        path = declaration.directory / f.path
        if path.is_file() and sha256(path) == f.sha256:
            print(f"{f.path}: already here, sha256 as declared")
            continue
        if not f.url.startswith("https://"):
            raise TruthError(f"{f.path}: only https is fetched, not {f.url}")
        # A declaration may be someone else's, and a link in it must not lead the write elsewhere.
        place = path.resolve()
        plain_place(f.path, os.path.relpath(place, declaration.root))
        if os.path.lexists(path):
            raise TruthError(f"{f.path} is there, but not as declared; move it away to fetch it")
        # NIST refuses urllib's default name, so the request gives this tool's own.
        request = urllib.request.Request(f.url, headers={"User-Agent": "outside-truth"})
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                body = reply.read()
        except OSError as error:
            raise TruthError(f"{f.path}: {f.url}: {error}") from None
        if (found := hashlib.sha256(body).hexdigest()) != f.sha256:
            raise TruthError(f"{f.path}: {f.url} now gives other bytes, sha256 {found}")
        place.parent.mkdir(parents=True, exist_ok=True)
        out = place.open("xb")
        try:
            with out:
                out.write(body)
        except BaseException:
            place.unlink()
            raise
        print(f"{f.path}: downloaded, sha256 as declared")
    return 0


def measure(args: argparse.Namespace) -> int:
    declaration = load(args.declaration)
    pipeline, steps = declaration.steps(args.pipeline)
    bound = binding.bind(declaration, strict=True)
    with tempfile.TemporaryDirectory(prefix="outside-truth-") as work:
        expected, inputs = read_truth(declaration, Path(work))
        declaration.split(expected)
        answers = run_pipeline(declaration, steps, inputs, Path(work) / "run")
        inside, packages = binding.imported(declaration.root, Path(work))
    now = binding.bind(declaration, strict=False, also=inside)
    listed = {name: now["files"].get(name) for name in bound["files"]}
    if changed := binding.changes(bound, now | {"files": listed}):
        raise PipelineFailed(f"changed while the pipeline ran: {'; '.join(changed)}")
    path = args.report or Path(pipeline + ".held-out" * args.held_out + ".report.json")
    report = {
        "format": FORMAT,
        "declaration": Path(os.path.relpath(declaration.path, path.resolve().parent)).as_posix(),
        "pipeline": pipeline,
        **score(declaration, expected, answers, args.held_out),
        "bound": (bound := now | {"packages": packages}),
        "not_bound": binding.not_bound(bound),
    }
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print_report(declaration, report)
    print(f"\nReport: {path}")
    if any(row["errors"] for row in report["classes"]):
        return 1
    if not any(row["measured"] for row in report["classes"]):
        print("No class was measured, so this run says nothing about the error rate.")
        return 2
    return 0


def check(args: argparse.Namespace) -> int:
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        if report["format"] != FORMAT:
            raise ValueError(f"its format is {report['format']}, not {FORMAT}; measure again")
        path, held = args.report.resolve().parent / report["declaration"], report["bound"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise DeclarationError(f"{args.report} is not a report: {error!r}") from None
    declaration = load(path)
    # What was imported is known only from the report.
    also = [declaration.root / name for name in held["files"]]
    now = binding.bind(declaration, strict=False, also=also)
    if not (changed := binding.changes(held, now)):
        print("current: nothing the report is bound to has changed; the numbers were not checked")
        if report["not_bound"]:
            print(f"Not bound, though the run imported them: {few(report['not_bound'])}")
        return 0
    print("stale: this report does not hold for what is here now")
    for line in changed:
        print(f"  {line}")
    return 1


def break_(args: argparse.Namespace) -> int:
    declaration = load(args.declaration)
    pipeline, steps = declaration.steps(args.pipeline)
    with tempfile.TemporaryDirectory(prefix="outside-truth-") as work:
        expected, inputs = read_truth(declaration, Path(work))
        rows = break_steps(declaration, steps, expected, inputs, Path(work))
    print(f"Pipeline:  {pipeline}, each step's output but the last cut to half in turn\n")
    for row in rows:
        print(f"  {row['step']} ({row['cut']}): {row['verdict']}")
        print(f"      {row['said']}")
    print(f"  {steps[-1].name}: not cut, because no step reads its output afterwards")
    return int(any(row["verdict"] == NOT_REPORTED for row in rows))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="outside-truth", description="Early prototype. " + (__doc__ or "")
    )
    commands = parser.add_subparsers(required=True, metavar="command")
    for name, run, text in [
        ("fetch", fetch, "download the truth's files and check their sha256"),
        ("measure", measure, "run the pipeline on the truth and count errors per class"),
        ("break", break_, "cut each step's output short and see whether a later step fails"),
        ("check", check, "say whether a report still holds; runs the declared version commands"),
    ]:
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(run=run)
        if name == "check":
            command.add_argument("report", type=Path)
            continue
        command.add_argument("declaration", type=Path)
        if name != "fetch":
            command.add_argument("--pipeline", help="which declared pipeline to run")
        if name == "measure":
            command.add_argument("--held-out", action="store_true", help="score the held-out part")
            command.add_argument("--report", type=Path, help="where to write the JSON report")
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (DeclarationError, TruthError, PipelineFailed, OSError) as error:
        print(f"outside-truth: {error}", file=sys.stderr)
        return 2
    except Exception:
        # Python would exit with status 1, which means that something was found.
        traceback.print_exc()
        return 2
