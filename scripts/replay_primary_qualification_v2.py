"""Offline replay of saved WIP-7.11 model responses through the v2 adapter."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.services.primary_qualification_v2 import parse_validate_and_gate


def _read(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def replay(
    inputs_dir: Path,
    responses_dir: Path,
    retry_responses_dir: Path,
    rows_path: Path,
) -> dict[str, Any]:
    rows = _read(rows_path)
    seen: set[tuple[str, str]] = set()
    gate_counts: Counter[str] = Counter()
    normalizations: Counter[str] = Counter()
    validated_count = 0
    errors: list[dict[str, str]] = []
    replay_rows: list[dict[str, Any]] = []

    for row in rows:
        source_id = str(row["source_id"])
        source_table = str(row["source_table"])
        key = (source_table, source_id)
        if key in seen:
            errors.append({"source_table": source_table, "source_id": source_id,
                           "error": "DUPLICATE_COHORT_KEY"})
            continue
        seen.add(key)
        stem = f"{source_table}__{source_id}"
        input_path = inputs_dir / f"{stem}.json"
        retry_path = retry_responses_dir / f"{stem}.json"
        response_path = retry_path if retry_path.is_file() else responses_dir / f"{stem}.json"
        try:
            source = _read(input_path)["input"]
            response = _read(response_path)
            result = parse_validate_and_gate(source, response["content"])
            validated_count += 1
            gate_status = str(result.quality_gate["quality_status"])
            gate_counts[gate_status] += 1
            normalizations[result.normalization] += 1
            parsed_matches = result.qualification == row.get("parsed")
            if not parsed_matches:
                errors.append({"source_table": source_table, "source_id": source_id,
                               "error": "REPLAY_ANSWER_DIFFERS_FROM_FINAL_REPORT"})
            replay_rows.append({
                "source_table": source_table,
                "source_id": source_id,
                "status": result.status,
                "normalization": result.normalization,
                "answer_matches_report": parsed_matches,
                "quality_gate": result.quality_gate,
            })
        except Exception as exc:  # each procurement is isolated in the replay
            gate_counts["INVALID"] += 1
            errors.append({"source_table": source_table, "source_id": source_id,
                           "error": f"{type(exc).__name__}: {exc}"})
            replay_rows.append({"source_table": source_table, "source_id": source_id,
                                "status": "INVALID", "error": str(exc)})

    return {
        "cohort_count": len(rows),
        "unique_keys": len(seen),
        "validated_count": validated_count,
        "quality_gate": {key: gate_counts[key] for key in ("PASS", "REVIEW", "INVALID")},
        "normalizations": dict(normalizations),
        "errors": errors,
        "rows": replay_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument("--retry-responses", type=Path, required=True)
    parser.add_argument("--report-rows", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = replay(args.inputs, args.responses, args.retry_responses, args.report_rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {key: value for key, value in result.items() if key != "rows"}
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if not result["errors"] and result["validated_count"] == result["cohort_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
