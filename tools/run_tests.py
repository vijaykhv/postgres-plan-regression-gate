"""Zero-dependency test runner with AST line coverage and JUnit XML output."""

from __future__ import annotations

import ast
import json
import os
import sys
import time
import trace
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
PKG_DIR = SRC_DIR / "postgres_plan_regression_gate"
MIN_COVERAGE = 95.0


def executable_lines_in_file(py_file: Path) -> set[int]:
    source = py_file.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(py_file))
    skip_lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If):
            if (
                isinstance(node.test, ast.Compare)
                and isinstance(node.test.left, ast.Name)
                and node.test.left.id == "__name__"
            ):
                for child in ast.walk(node):
                    if hasattr(child, "lineno"):
                        skip_lines.add(child.lineno)
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                if isinstance(node.value.value, str):
                    continue
            skip_types = (
                ast.Import, ast.ImportFrom, ast.ClassDef,
                ast.FunctionDef, ast.AsyncFunctionDef,
            )
            if isinstance(node, skip_types):
                continue
            if isinstance(node, ast.AnnAssign) and node.value is None:
                continue
            if hasattr(node, "lineno") and node.lineno not in skip_lines:
                lines.add(node.lineno)
    return lines


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records: list[dict] = []

    def startTest(self, test):
        super().startTest(test)
        self._started = time.perf_counter()

    def addSuccess(self, test):
        super().addSuccess(test)
        self.records.append({
            "name": str(test),
            "status": "passed",
            "time": time.perf_counter() - self._started,
        })

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.records.append({
            "name": str(test),
            "status": "failure",
            "time": time.perf_counter() - self._started,
            "message": self._exc_info_to_string(err, test),
        })

    def addError(self, test, err):
        super().addError(test, err)
        self.records.append({
            "name": str(test),
            "status": "error",
            "time": time.perf_counter() - self._started,
            "message": self._exc_info_to_string(err, test),
        })


def write_junit(records: list[dict], out_path: Path) -> None:
    failures = sum(1 for r in records if r["status"] == "failure")
    errors = sum(1 for r in records if r["status"] == "error")
    suite = ET.Element(
        "testsuite",
        name="postgres_plan_regression_gate",
        tests=str(len(records)),
        failures=str(failures),
        errors=str(errors),
    )
    for rec in records:
        tc = ET.SubElement(
            suite,
            "testcase",
            name=rec["name"],
            time=f"{rec['time']:.6f}",
        )
        if rec["status"] in ("failure", "error"):
            el = ET.SubElement(tc, rec["status"])
            el.text = rec.get("message", "")
    ET.ElementTree(suite).write(out_path, encoding="utf-8", xml_declaration=True)


def main() -> int:
    if str(SRC_DIR) not in sys.path:
        sys.path.insert(0, str(SRC_DIR))

    tracer = trace.Trace(count=True, trace=False)
    def _discover_and_run():
        loader = unittest.TestLoader()
        suite = loader.discover(str(ROOT / "tests"), pattern="test_*.py")
        runner = unittest.TextTestRunner(verbosity=1, resultclass=RecordingResult)
        return runner.run(suite)
    result = tracer.runfunc(_discover_and_run)

    counts = tracer.results().counts
    hit_by_file: dict[Path, set[int]] = {}
    for (filename, lineno), count in counts.items():
        if count > 0:
            resolved = Path(filename).resolve()
            hit_by_file.setdefault(resolved, set()).add(lineno)

    total_exec = 0
    total_cov = 0
    per_file: dict[str, dict[str, int | float]] = {}
    for py_file in sorted(PKG_DIR.rglob("*.py")):
        resolved = py_file.resolve()
        exec_lines = executable_lines_in_file(resolved)
        if not exec_lines:
            continue
        hit = hit_by_file.get(resolved, set()) & exec_lines
        total_exec += len(exec_lines)
        total_cov += len(hit)
        rel = str(py_file.relative_to(ROOT))
        pct = round((len(hit) / len(exec_lines)) * 100.0, 2)
        per_file[rel] = {
            "executable": len(exec_lines),
            "covered": len(hit),
            "coverage_pct": pct,
        }

    cov_pct = round((total_cov / total_exec) * 100.0, 2) if total_exec else 100.0
    write_junit(result.records, ROOT / "junit.xml")
    cov_payload = {
        "tests_total": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "executable_lines": total_exec,
        "covered_lines": total_cov,
        "coverage_pct": cov_pct,
        "files": per_file,
    }
    (ROOT / "coverage.json").write_text(
        json.dumps(cov_payload, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Tests: {result.testsRun} | Failures: {len(result.failures)} | "
        f"Errors: {len(result.errors)} | Line coverage: {cov_pct}% "
        f"({total_cov}/{total_exec})"
    )
    if not result.wasSuccessful():
        return 1
    if cov_pct < MIN_COVERAGE:
        print(f"ERROR: Line coverage {cov_pct}% below threshold {MIN_COVERAGE}%")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
