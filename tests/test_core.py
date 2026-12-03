"""Core unit, contract, CLI, and pinned-bug regression tests for postgres-plan-regression-gate."""

from __future__ import annotations

import builtins
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from postgres_plan_regression_gate.adapter import ContractError, validate_adapter_contract
from postgres_plan_regression_gate.cli import main as cli_main
from postgres_plan_regression_gate.config import AuditPolicy
from postgres_plan_regression_gate.engine import run_full_audit


class TestConfigAndAdapterInvariants(unittest.TestCase):
    def test_default_policy_validates_cleanly(self) -> None:
        AuditPolicy().validate()

    def test_policy_rejects_non_positive_sample_size(self) -> None:
        with self.assertRaises(ValueError):
            AuditPolicy(sample_size=0).validate()

    def test_policy_rejects_out_of_range_error_ratio(self) -> None:
        with self.assertRaises(ValueError):
            AuditPolicy(max_error_ratio=0.0).validate()

    def test_policy_rejects_invalid_confidence_level(self) -> None:
        with self.assertRaises(ValueError):
            AuditPolicy(confidence_level=1.0).validate()

    def test_adapter_validates_clean_payload_without_optional_import(self) -> None:
        res = validate_adapter_contract({"table": "orders", "mode": "merge"})
        self.assertEqual(res["status"], "validated")
        self.assertFalse(res["dependency_loaded"])

    def test_adapter_rejects_empty_payload(self) -> None:
        with self.assertRaises(ContractError):
            validate_adapter_contract({})

    def test_adapter_rejects_unsupported_mode(self) -> None:
        with self.assertRaises(ContractError):
            validate_adapter_contract({"k": 1}, mode="invalid")

    def test_adapter_rejects_unsafe_operation_before_optional_import(self) -> None:
        real_import = builtins.__import__

        def refuse(name, *args, **kwargs):
            if name.startswith("psycopg"):
                raise AssertionError("optional dependency imported before validation")
            return real_import(name, *args, **kwargs)

        with mock.patch.object(builtins, "__import__", side_effect=refuse):
            with self.assertRaises(ContractError):
                validate_adapter_contract({"unsafe_operation": True}, import_optional=True)

    def test_adapter_rejects_salted_avg_before_optional_import_pinned_bug(self) -> None:
        real_import = builtins.__import__

        def refuse(name, *args, **kwargs):
            if name.startswith("psycopg"):
                raise ModuleNotFoundError("blocked")
            return real_import(name, *args, **kwargs)

        with mock.patch.object(builtins, "__import__", side_effect=refuse):
            with self.assertRaises(ContractError):
                validate_adapter_contract(
                    {"aggregation": "avg", "salted": True}, import_optional=True
                )

    def test_adapter_raises_module_not_found_when_optional_missing(self) -> None:
        real_import = builtins.__import__

        def refuse(name, *args, **kwargs):
            if name.startswith("psycopg"):
                raise ModuleNotFoundError("missing optional dep")
            return real_import(name, *args, **kwargs)

        with mock.patch.object(builtins, "__import__", side_effect=refuse):
            with self.assertRaises(ModuleNotFoundError):
                validate_adapter_contract({"ok": True}, import_optional=True)


class TestEngineAndCliBehavior(unittest.TestCase):
    def test_full_audit_is_deterministic_across_repeated_invocations(self) -> None:
        r1 = run_full_audit(AuditPolicy(seed=20260417, sample_size=240))
        r2 = run_full_audit(AuditPolicy(seed=20260417, sample_size=240))
        self.assertEqual(r1, r2)

    def test_full_audit_returns_required_receipt_keys(self) -> None:
        res = run_full_audit()
        for key in (
            "headline_metric_name",
            "headline_metric_value",
            "uncomfortable_finding",
            "resolution_floor_pct",
        ):
            self.assertIn(key, res)

    def test_resolution_floor_is_strictly_positive_and_bounded(self) -> None:
        res = run_full_audit()
        self.assertGreater(res["resolution_floor_pct"], 0.0)
        self.assertLessEqual(res["resolution_floor_pct"], 100.0)

    def test_cli_returns_zero_and_prints_summary_in_text_mode(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli_main(["--seed", "20260417", "--sample-size", "240"])
        self.assertEqual(code, 0)
        self.assertIn("Headline metric:", buf.getvalue())

    def test_cli_returns_valid_json_when_json_flag_passed(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli_main(["--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertIn("headline_metric_value", parsed)

    def test_cli_returns_exit_code_two_in_strict_mode(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli_main(["--strict"])
        self.assertEqual(code, 2)

    def test_cli_returns_exit_code_one_on_invalid_sample_size(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            code = cli_main(["--sample-size", "0"])
        self.assertEqual(code, 1)
        self.assertIn("INPUT ERROR:", err.getvalue())

    def test_uncomfortable_finding_contains_measured_number(self) -> None:
        res = run_full_audit()
        self.assertTrue(any(ch.isdigit() for ch in res["uncomfortable_finding"]))

    def test_larger_sample_reduces_or_maintains_resolution_floor(self) -> None:
        small = run_full_audit(AuditPolicy(sample_size=120))
        large = run_full_audit(AuditPolicy(sample_size=480))
        self.assertLessEqual(large["resolution_floor_pct"], small["resolution_floor_pct"])

    def test_audit_handles_alternate_seeds_without_raising(self) -> None:
        for seed in (1, 42, 999, 20260417):
            res = run_full_audit(AuditPolicy(seed=seed, sample_size=200))
            self.assertIsNotNone(res["headline_metric_value"])

    def test_domain_edge_cases_and_error_guards(self) -> None:
        from postgres_plan_regression_gate.engine import evaluate_plan_regressions
        with self.assertRaises(ValueError):
            evaluate_plan_regressions([])
