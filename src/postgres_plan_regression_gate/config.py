"""Policy and threshold configuration for postgres-plan-regression-gate."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AuditPolicy:
    """Explicit thresholds governing pass, warn, and fail decisions."""

    seed: int = 20260417
    sample_size: int = 240
    strict_mode: bool = False
    max_error_ratio: float = 0.05
    confidence_level: float = 0.95

    def validate(self) -> None:
        if self.sample_size <= 0:
            raise ValueError("sample_size must be positive")
        if not (0.0 < self.max_error_ratio <= 1.0):
            raise ValueError("max_error_ratio must be in (0, 1]")
        if not (0.5 <= self.confidence_level < 1.0):
            raise ValueError("confidence_level must be in [0.5, 1.0)")
