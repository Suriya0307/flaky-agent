from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from junitparser import JUnitXml, TestCase, TestSuite


@dataclass(frozen=True)
class ParsedTestResult:
    test_name: str
    status: str  # "pass" | "fail" | "skip" | "error"
    execution_time: float
    message: Optional[str] = None
    classname: Optional[str] = None
    file: Optional[str] = None
    line: Optional[int] = None


def _iter_testcases(root: JUnitXml) -> Iterable[TestCase]:
    # JUnitXml can contain nested suites; junitparser helps but we keep it simple.
    for suite in root:
        if isinstance(suite, TestSuite):
            for case in suite:
                if isinstance(case, TestCase):
                    yield case


def _status_for_case(case: TestCase) -> tuple[str, Optional[str]]:
    # junitparser attaches result elements to case.result
    if not case.result:
        return "pass", None
    # Prefer explicit types if present
    for r in case.result:
        tag = (getattr(r, "tag", "") or "").lower()
        msg = getattr(r, "message", None)
        text = getattr(r, "text", None)
        details = msg or text
        if "skipped" in tag:
            return "skip", details
        if "failure" in tag:
            return "fail", details
        if "error" in tag:
            return "error", details
    return "fail", getattr(case.result[0], "message", None)


def parse_junit_xml(path: str) -> list[ParsedTestResult]:
    root = JUnitXml.fromfile(path)
    results: list[ParsedTestResult] = []

    for case in _iter_testcases(root):
        status, message = _status_for_case(case)
        name = case.name or "<unnamed>"
        classname = getattr(case, "classname", None)
        # Use pytest-style nodeid if available; otherwise combine classname + name
        test_name = name if not classname else f"{classname}::{name}"

        try:
            t = float(case.time or 0.0)
        except Exception:
            t = 0.0

        results.append(
            ParsedTestResult(
                test_name=test_name,
                status=status,
                execution_time=t,
                message=message,
                classname=classname,
            )
        )

    return results

