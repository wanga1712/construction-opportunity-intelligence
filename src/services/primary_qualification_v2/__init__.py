"""Staging integration for the validated primary_qualification.v2 contract."""

from .adapter import PrimaryQualificationResult, parse_validate_and_gate

__all__ = ["PrimaryQualificationResult", "parse_validate_and_gate"]
