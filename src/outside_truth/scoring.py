"""Scoring: errors out of cases per class, and no rate where there are too few cases."""

import math
from typing import Any

from .declaration import Declaration
from .interval import clopper_pearson


def right(expected: Any, got: Any, declaration: Declaration) -> bool:
    """Numbers agree within the declared tolerance; anything else must be equal."""
    number = (int, float)
    if type(expected) in number and type(got) in number:
        return math.isclose(
            got,
            expected,
            rel_tol=0.0,
            abs_tol=max(
                declaration.absolute_tolerance, declaration.relative_tolerance * abs(expected)
            ),
        )
    return type(expected) is type(got) and expected == got


def score(
    declaration: Declaration, expected: dict[str, Any], answers: dict[str, Any], held_out: bool
) -> dict[str, Any]:
    """The report's results for one part of the truth."""
    class_of, kept = declaration.split(expected)
    scored = [case for case in expected if (case in kept) == held_out]
    wrong = [
        c for c in scored if c not in answers or not right(expected[c], answers[c], declaration)
    ]
    rows = []
    for name in (c.name for c in declaration.classes):
        cases = sum(class_of[c] == name for c in scored)
        errors = sum(class_of[c] == name for c in wrong)
        row = {"class": name, "cases": cases, "errors": errors}
        if cases >= declaration.minimum_cases:
            row |= {
                "measured": True,
                "rate": errors / cases,
                "interval": list(clopper_pearson(errors, cases)),
            }
        else:
            other = sum(c == name for c in class_of.values()) - cases
            where = f" in this part and {other} in the other" if other else ""
            row |= {
                "measured": False,
                "reason": f"{cases} cases{where}, the minimum is {declaration.minimum_cases}",
            }
        rows.append(row)
    report = {
        "truth": {
            "name": declaration.name,
            "source": declaration.source,
            "version": declaration.version,
            "established_by": declaration.established_by,
            "does_not_cover": declaration.does_not_cover,
        },
        "relative_tolerance": declaration.relative_tolerance,
        "absolute_tolerance": declaration.absolute_tolerance,
        "minimum_cases": declaration.minimum_cases,
        "part": "held-out" if held_out else "open",
        "not_scored": len(expected) - len(scored),
        "classes": rows,
    }
    if not held_out:
        # Which held-out cases failed is not said: a fix aimed at them would use them up.
        report["wrong"] = [
            {"case": c, "expected": expected[c], "got": answers.get(c)} for c in wrong
        ]
    return report
