"""Historical evidence adapter; installed lifecycle policy stays unchanged."""
from dataclasses import replace
from datetime import date

AS_OF = date(2026, 12, 3)


def compute_historical_priority(compute, **facts):
    # Absence of an award/source status is not evidence that bidding closed.
    unknown = not facts.get('award_status') and not facts.get('source_status')
    if unknown:
        facts = dict(facts, source_status='UNKNOWN')
    result = compute(**facts, as_of=AS_OF)
    if unknown:
        result = replace(result, source_lifecycle='UNKNOWN',
                         reason='HISTORICAL_LIFECYCLE_EVIDENCE_MISSING')
    return result
