"""Optional external adapter validating contract rules before importing psycopg."""

from __future__ import annotations

from typing import Any


class ContractError(ValueError):
    """Raised when caller inputs violate adapter invariants before external import."""


def validate_adapter_contract(
    payload: dict[str, Any],
    mode: str = "safe",
    import_optional: bool = False,
) -> dict[str, Any]:
    """Validate contract preconditions BEFORE attempting to import psycopg."""
    if not isinstance(payload, dict) or not payload:
        raise ContractError("payload must be a non-empty mapping")
    if mode not in ("safe", "strict", "dry_run"):
        raise ContractError(f"unsupported mode: {mode}")
    if payload.get("unsafe_operation") is True:
        raise ContractError("unsafe_operation is rejected prior to external import")
    if payload.get("aggregation") == "avg" and payload.get("salted") is True:
        raise ContractError(
            "non-composable avg aggregation over salted buckets is forbidden"
        )

    dep_available = False
    if import_optional:
        try:
            __import__("psycopg")
            dep_available = True
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "Optional dependency 'psycopg' is not installed"
            ) from exc

    return {
        "status": "validated",
        "mode": mode,
        "optional_dependency": "psycopg",
        "dependency_loaded": dep_available,
        "keys_checked": len(payload),
    }
