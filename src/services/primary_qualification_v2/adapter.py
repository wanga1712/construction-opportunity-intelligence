"""Safe adapter from stored model content to the v2 result and Quality Gate."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from .json_content import parse_json_content
from .quality_gate import evaluate_quality
from .qualification_v2 import validate_primary_qualification_v2


@dataclass(frozen=True)
class PrimaryQualificationResult:
    """Validated result without changing any model-produced value."""

    qualification: dict[str, Any]
    normalization: str
    quality_gate: dict[str, Any]
    status: str


def parse_validate_and_gate(
    source: Mapping[str, Any], content: str
) -> PrimaryQualificationResult:
    """Parse strict JSON, validate v2, then run the existing Quality Gate.

    Markdown normalization only removes a single complete outer JSON fence.
    Truncated, ambiguous, or otherwise invalid content raises without repair.
    """
    qualification, normalization = parse_json_content(content)
    validate_primary_qualification_v2(qualification)
    gate = evaluate_quality(source, qualification)
    return PrimaryQualificationResult(
        qualification=qualification,
        normalization=normalization,
        quality_gate=gate,
        status="VALIDATED",
    )
