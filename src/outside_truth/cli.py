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
PARTS = {"open": "every case that is not held out", "held-out": "only the cases set aside"}
# On stderr, so that stdout holds the result alone.
WAIT = "Running declared commands without showing progress. A first run may install packages."


def percent(rate: float) -> str:
    return f"{100 * rate:.2g}%" if 0 < rate < 0.1 else f"{100 * rate:.0f}%"


def few(names: list[str]) -> str:
    more = f" and {len(names) - 5} more" if len(names) > 5 else ""
    return ", ".join(names[:5]) + more


def describe(row: dict[str, Any], part: str, minimum: int) -> str:
    said = f"{row['errors']} of {row['cases']} wrong" if row["cases"] else "no cases"
    if row["measured"]:
        low, high = map(percent, row["interval"])
        said += f" ({percent(row['rate'])}), 95% interval {low} to {high}"
    else:
        said += f"; no rate, the minimum is {minimum} cases"
    if row["not_scored"]:
        said += f"; {row['not_scored']} more {'held out' if part == 'open' else 'in the open part'}"
    return said


def print_report(declaration: Declaration, report: dict[str, Any]) -> None:
    print(f"Truth:     {declaration.name}, version {declaration.version}")
    print(f"           established by {declaration.established_by}")
    print(f"Pipeline:  {report['pipeline']}: {' > '.join(report['bound']['steps'])}")
    print(f"Part:      {report['part']} ({PARTS[report['part']]})")
    absolute, relative = declaration.absolute_tolerance, declaration.relative_tolerance
    widths = [f"{absolute:g}"] * (absolute > 0) + [f"{100 * relative:g}%"] * (relative > 0)
    within = f"within {' or '.join(widths)} of" if widths else "equal to"
    print(f"Right if:  {within} the truth")
    print()
    width = max(len(row["class"]) for row in report["classes"])
    for row in report["classes"]:
        said = describe(row, report["part"], declaration.minimum_cases)
        print(f"  {row['class']:<{width}}  {said}")
    print("The intervals hold only under the binomial model, which takes the cases as independent.")
    print("Cases that share a formula or a dataset may not be.")
    print()
    for case in report.get("wrong", []):
        got = "no answer" if case["got"] is None else repr(case["got"])
        print(f"Wrong: {case['case']}: the truth is {case['expected']!r}, the pipeline gave {got}")
    if extra := report["of_no_case"]:
        print(f"Answers that belong to no case of the truth: {len(extra)} ({few(extra)})")
    if declaration.held_out:
        print(f"Held out because: {declaration.held_out_reason}")
    for group in ("files", "tools"):
        print(f"Bound {group}: {', '.join(report['bound'][group]) or 'none'}")
    if report["not_bound"]:
        print(f"Imported but not bound, so `check` cannot see a change: {few(report['not_bound'])}")
    print("This truth does not cover:")
    for gap in declaration.does_not_cover:
        print(f"  - {gap}")


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise OSError(f"it leads on to {newurl}, which is not https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(args: argparse.Namespace) -> int:
    declaration = load(args.declaration)
    urllib.request.install_opener(urllib.request.build_opener(HttpsOnly))
    for f in declaration.files:
        path = declaration.directory / f.path
        if path.is_file() and sha256(path) == f.sha256:
            print(f"{f.path}: already here, sha256 as declared")
            continue
        if not f.url:
            raise TruthError(f"{f.path}: the declaration gives no url to fetch it from")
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


def read_report(path: Path, part: str | None = None) -> dict[str, Any]:
    if not os.path.lexists(path):
        raise DeclarationError(f"there is no report {path}")
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
        if report["format"] != FORMAT:
            raise ValueError(f"its format is {report['format']}, not {FORMAT}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise DeclarationError(f"{path} is no usable report, move it away: {error!r}") from None
    if part and report["part"] != part:
        raise DeclarationError(f"{path} is about the {report['part']} part, this run is not")
    return report


def sides(old: dict[str, Any], new: dict[str, Any]) -> str:
    """The cases that changed sides. Of held-out ones the reports hold only counts."""
    if "wrong" not in new:
        rows = [
            {row["class"]: f"{row['errors']} of {row['cases']} wrong" for row in report["classes"]}
            for report in (old, new)
        ]
        return ", ".join(binding.differences(*rows)) or "the same counts"
    was, now = ({wrong["case"] for wrong in report["wrong"]} for report in (old, new))
    before, after = set(old["cases"]), set(new["cases"])
    found = {
        "became right": (was - now) & after,
        "became wrong": (now - was) & before,
        "stayed wrong": now & was,
        "no longer scored": before - after,
        "of those wrong before": was - after,
        "not in the earlier report": after - before,
    }
    return ", ".join(
        f"{len(cases)} {side}" + (f" ({few(sorted(cases))})" if cases else "")
        for side, cases in found.items()
        if cases or side.endswith(("right", "wrong"))
    )


def measure(args: argparse.Namespace) -> int:
    declaration = load(args.declaration)
    pipeline, steps = declaration.steps(args.pipeline)
    path = args.report or Path(pipeline + ".held-out" * args.held_out + ".report.json")
    part = "held-out" if args.held_out else "open"
    replaced = read_report(path, part) if os.path.lexists(path) else None
    earlier = read_report(args.against, part) if args.against else replaced
    print(WAIT, file=sys.stderr)
    bound = binding.bind(declaration, strict=True, pipeline=pipeline)
    with tempfile.TemporaryDirectory(prefix="outside-truth-") as work:
        expected, inputs = read_truth(declaration, Path(work))
        declaration.split(expected)
        answers = run_pipeline(declaration, steps, inputs, Path(work) / "run")
        reader, names = binding.imported(declaration.root, Path(work), "bytecode")
        by_steps, more = binding.imported(declaration.root, Path(work), "run-*-bytecode")
    imported = [reader, by_steps]
    now = binding.bind(declaration, strict=False, pipeline=pipeline, imported=imported)
    known = {group: {name: now[group].get(name) for name in bound[group]} for group in bound}
    if changed := binding.changes(bound, known):
        raise PipelineFailed(f"changed while the pipeline ran: {'; '.join(changed)}")
    report = {
        "format": FORMAT,
        "declaration": Path(os.path.relpath(declaration.path, path.resolve().parent)).as_posix(),
        "pipeline": pipeline,
        **score(declaration, expected, answers, args.held_out),
        "bound": now,
        "imported": imported,
        "not_bound": binding.not_bound(names | more, now["tools"]),
        "rules_changed": [],
    }
    said, other_rules = [] if replaced else [f"No earlier {path} to compare with"], []
    if replaced:
        # Carried on, or a second run would wipe the trace.
        since = binding.differences(replaced["bound"]["rules"], now["rules"])
        report["rules_changed"] = history = replaced["rules_changed"] + since
        if history:
            said.append(f"RULES CHANGED since the first report: {'; '.join(history)}")
    if earlier:
        name, rules = args.against or path, earlier["bound"]["rules"]
        other = earlier["pipeline"]
        whose = f", of pipeline {other}" if other != pipeline else ""
        said.append(f"Against the earlier {name}{whose}: {sides(earlier, report)}")
        if args.against and (other_rules := binding.differences(rules, now["rules"])):
            said.append(f"  OTHER RULES than in {name}: {'; '.join(other_rules)}")
        if rest := binding.changes(earlier["bound"], now | {"rules": rules}):
            said.append(f"  Also changed: {few([d.removesuffix(': changed') for d in rest])}")
    fd, unfinished = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(json.dumps(report, indent=2) + "\n")
        os.replace(unfinished, path)
    except BaseException:
        Path(unfinished).unlink(missing_ok=True)
        raise
    print_report(declaration, report)
    print("", *said, f"Report saved as {path}", sep="\n")
    if other_rules or any(row["errors"] for row in report["classes"]):
        return 1
    if not any(row["measured"] for row in report["classes"]):
        print("No class was measured, so this run says nothing about the error rate.")
        return 2
    return 0


def check(args: argparse.Namespace) -> int:
    report = read_report(args.report)
    if os.path.isabs(report["declaration"]):
        raise DeclarationError(f"{args.report} names its declaration by an absolute path")
    declaration, held = load(args.report.resolve().parent / report["declaration"]), report["bound"]
    pipeline, imported = report["pipeline"], report["imported"]
    if declaration.tools:
        print(WAIT, file=sys.stderr)
    now = binding.bind(declaration, strict=False, pipeline=pipeline, imported=imported)
    if changed := binding.changes(held, now):
        print("stale: this report does not hold for what is here now")
        for line in changed:
            print(f"  {line}")
    else:
        print("current: nothing the report is bound to has changed; the pipeline was not run again")
        if report["not_bound"]:
            print(f"Not bound, though the run imported them: {few(report['not_bound'])}")
    print(f"Declaration: {os.path.relpath(declaration.path)}")
    return int(bool(changed))


def break_(args: argparse.Namespace) -> int:
    declaration = load(args.declaration)
    pipeline, steps = declaration.steps(args.pipeline)
    print(WAIT, file=sys.stderr)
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
            command.add_argument("--against", type=Path, help="an earlier report to compare with")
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
