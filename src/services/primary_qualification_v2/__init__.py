"""Staging integration for the validated primary_qualification.v2 contract."""

from .adapter import PrimaryQualificationResult, parse_validate_and_gate
from .runtime import (
    build_primary_input_from_wip713,
    qualify_canonical_procurement,
    qualify_primary_v2,
)

__all__ = [
    "PrimaryQualificationResult",
    "build_primary_input_from_wip713",
    "parse_validate_and_gate",
    "qualify_canonical_procurement",
    "qualify_primary_v2",
]
