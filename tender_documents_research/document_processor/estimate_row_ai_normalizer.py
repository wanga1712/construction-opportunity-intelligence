"""Cross-category AI adjudication for evidence-backed estimate rows."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

from .estimate_row_taxonomy import category_semantic_guard, normalize_text
from .estimate_row_ai_prompt import (
    PROMPT_VERSION,
    _ALLOWED_DECISIONS,
    ROW_CATEGORY_RESPONSE_SCHEMA,
    _taxonomy_payload,
    _row_payload,
    build_prompt,
    response_schema_for_prompt,
)

_COMPOSITE_TRAY_PRODUCT_RE = re.compile(r"\u043b\u043e\u0442\u043e\u043a\w*", re.IGNORECASE)

@dataclass(frozen=True)
class CategoryDecision:
    decision: str
    category_code: Optional[str] = None
    subcategory_code: Optional[str] = None
    confidence: float = 0.0
    reason: str = ""
    evidence_quote: str = ""
    new_category_name: Optional[str] = None
    model_name: str = ""
    prompt_version: str = PROMPT_VERSION


def _allowed_pairs(snapshot: Any) -> set[tuple[str, str]]:
    return {
        (str(category_code), str(subcategory_code))
        for category_code, category in (snapshot.categories or {}).items()
        for subcategory_code in category.get("subcategories", {})
    }


def _has_negative_context(
    snapshot: Any, category_code: str, subcategory_code: Optional[str], text: str
) -> bool:
    category = (snapshot.categories or {}).get(category_code) or {}
    subcategories = category.get("subcategories", {})
    targets = (
        [subcategories.get(subcategory_code)]
        if subcategory_code
        else list(subcategories.values())
    )
    normalized = normalize_text(text)
    for subcategory in targets:
        if not subcategory:
            continue
        for phrase in subcategory.negative_phrases:
            needle = normalize_text(phrase)
            if needle and re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", normalized):
                return True
    return False


def _correct_composite_tray_pair(
    category_code: str, subcategory_code: Optional[str], text: str, snapshot: Any
) -> Optional[str]:
    """Keep a non-drainage composite tray out of the drainage subcategory."""
    category = (snapshot.categories or {}).get(category_code) or {}
    active_subcategories = category.get("subcategories", {})
    if (
        category_code == "composite_structures"
        and subcategory_code == "composite_drainage_channels"
        and "composite_trays" in active_subcategories
        and _COMPOSITE_TRAY_PRODUCT_RE.search(normalize_text(text))
        and category_semantic_guard(category_code, text)
    ):
        return "composite_trays"
    return subcategory_code


def _validate_decision(
    raw: Any, row: Any, snapshot: Any, model_name: str
) -> CategoryDecision:
    if not isinstance(raw, dict):
        return CategoryDecision("OTHER_OR_UNRESOLVED", reason="invalid_model_item", model_name=model_name)
    decision = str(raw.get("decision") or "").strip().upper()
    if decision not in _ALLOWED_DECISIONS:
        decision = "OTHER_OR_UNRESOLVED"
    try:
        confidence = max(0.0, min(1.0, float(raw.get("confidence", 0))))
    except (TypeError, ValueError):
        confidence = 0.0
    name = str(getattr(row, "name_raw", "") or "")
    quote = str(getattr(row, "source_quote", "") or "")
    evidence = str(raw.get("evidence_quote") or "").strip()
    is_structural_work = (
        str(getattr(row, "row_kind", "")) == "SPECIAL_WORK_REVIEW"
        and str(getattr(row, "special_work_family", "")) == "structural_reinforcement"
    )
    is_composite_work = (
        str(getattr(row, "row_kind", "")) == "SPECIAL_WORK_REVIEW"
        and str(getattr(row, "special_work_family", "")) == "composite_product_installation"
    )
    if not evidence or evidence.casefold() not in (name + "\n" + quote).casefold():
        return CategoryDecision("OTHER_OR_UNRESOLVED", confidence=confidence,
                                reason="model_evidence_not_in_source", model_name=model_name)

    reason = str(raw.get("reason") or "")[:800]
    if decision == "EXISTING_CATEGORY":
        category = str(raw.get("category_code") or "")
        subcategory = str(raw.get("subcategory_code") or "") or None
        categories = snapshot.categories or {}
        if category not in categories:
            proposed_subcategory = subcategory or category
            parents = [
                code for code, item in categories.items()
                if proposed_subcategory in item.get("subcategories", {})
            ]
            if len(parents) == 1:
                category = parents[0]
                subcategory = proposed_subcategory
            elif len(categories) == 1:
                category = next(iter(categories))
                subcategory = None
                reason = "category_scoped_canary_repaired_hierarchy_code"
        subcategory = _correct_composite_tray_pair(
            category, subcategory, name + " " + quote, snapshot
        )
        if confidence < 0.65:
            decision = "OTHER_OR_UNRESOLVED"
        elif category not in categories:
            decision = "OTHER_OR_UNRESOLVED"
        elif subcategory and (category, subcategory) not in _allowed_pairs(snapshot):
            if (
                category_semantic_guard(category, name + " " + quote)
                and not _has_negative_context(
                    snapshot, category, None, name + " " + quote
                )
                and str(getattr(row, "row_kind", "")) == "GOODS"
            ):
                return CategoryDecision(
                    "EXISTING_CATEGORY",
                    category,
                    None,
                    confidence,
                    "category_scoped_canary_retained_top_level_only",
                    evidence,
                    model_name=model_name,
                )
            decision = "OTHER_OR_UNRESOLVED"
        elif (
            category == "composite_structures"
            and subcategory == "composite_drainage_channels"
            and not re.search(
                r"(?:\u0434\u0440\u0435\u043d\u0430\u0436\w*|\u0432\u043e\u0434\u043e\u043e\u0442\u0432\u043e\u0434\w*|\u043b\u0438\u0432\u043d\u0435\u0432\w*)",
                normalize_text(name + " " + quote),
                re.IGNORECASE,
            )
        ):
            decision = "OTHER_OR_UNRESOLVED"
        elif subcategory == "frp_gratings" and not re.search(
            r"(?:\u043d\u0430\u0441\u0442\u0438\u043b|\u0440\u0435\u0448[\u0435\u0451]\u0442)",
            name + " " + quote, re.IGNORECASE,
        ):
            decision = "OTHER_OR_UNRESOLVED"
            reason = "grating_subcategory_not_supported_by_source"
        elif category == "flooring" and len(name.strip()) > 1000:
            decision = "OTHER_OR_UNRESOLVED"
        elif is_structural_work and category != "structural_reinforcement":
            decision = "OTHER_OR_UNRESOLVED"
        elif is_composite_work and category not in {"composites", "composite_structures", "drainage_water_management"}:
            decision = "OTHER_OR_UNRESOLVED"
        elif not is_structural_work and not category_semantic_guard(
            category, name + " " + quote, allow_installation=is_composite_work
        ):
            decision = "OTHER_OR_UNRESOLVED"
        elif _has_negative_context(snapshot, category, subcategory, name + " " + quote):
            decision = "OTHER_OR_UNRESOLVED"
        elif str(getattr(row, "row_kind", "")) != "GOODS" and not (is_structural_work or is_composite_work):
            decision = "OTHER_OR_UNRESOLVED"
        else:
            return CategoryDecision(decision, category, subcategory, confidence,
                                    reason, evidence, model_name=model_name)
    if decision == "NEW_CATEGORY_CANDIDATE":
        # A category-scoped canary intentionally gives the model one active
        # top-level category. If the row is clear evidence for that category
        # but the model invents a missing subcategory, retain the top-level
        # match and leave subcategory unresolved. New taxonomy proposals are
        # not actionable from a single row.
        scoped_categories = snapshot.categories or {}
        if (
            len(scoped_categories) == 1
            and confidence >= 0.65
            and decision == "NEW_CATEGORY_CANDIDATE"
            and str(getattr(row, "row_kind", "")) == "GOODS"
        ):
            scoped_category = next(iter(scoped_categories))
            if (
                category_semantic_guard(scoped_category, name + " " + quote)
                and not _has_negative_context(
                    snapshot, scoped_category, None, name + " " + quote
                )
            ):
                return CategoryDecision(
                    "EXISTING_CATEGORY",
                    scoped_category,
                    None,
                    confidence,
                    "category_scoped_canary_retained_top_level_only",
                    evidence,
                    model_name=model_name,
                )
        # A model can contradict itself by proposing a new category while
        # supplying an already-active category/subcategory pair. Preserve the
        # evidence-backed existing pair instead of dropping that classification.
        category = str(raw.get("category_code") or "")
        subcategory = str(raw.get("subcategory_code") or "") or None
        subcategory = _correct_composite_tray_pair(
            category, subcategory, name + " " + quote, snapshot
        )
        if (
            confidence >= 0.65
            and category in (snapshot.categories or {})
            and subcategory
            and (category, subcategory) in _allowed_pairs(snapshot)
            and not (
                category == "composite_structures"
                and subcategory == "composite_drainage_channels"
                and not re.search(
                    r"(?:\u0434\u0440\u0435\u043d\u0430\u0436\w*|\u0432\u043e\u0434\u043e\u043e\u0442\u0432\u043e\u0434\w*|\u043b\u0438\u0432\u043d\u0435\u0432\w*)",
                    normalize_text(name + " " + quote),
                    re.IGNORECASE,
                )
            )
            and not (
                subcategory == "frp_gratings" and not re.search(
                    r"(?:\u043d\u0430\u0441\u0442\u0438\u043b|\u0440\u0435\u0448[\u0435\u0451]\u0442)",
                    name + " " + quote, re.IGNORECASE,
                )
            )
            and not (category == "flooring" and len(name.strip()) > 1000)
            and (
                (is_structural_work and category == "structural_reinforcement")
                or (not is_structural_work and category_semantic_guard(category, name + " " + quote))
            )
            and not _has_negative_context(snapshot, category, subcategory, name + " " + quote)
            and (str(getattr(row, "row_kind", "")) == "GOODS" or is_structural_work
                 or (is_composite_work and category == "composite_structures"))
        ):
            return CategoryDecision(
                "EXISTING_CATEGORY",
                category,
                subcategory,
                confidence,
                "model_new_category_conflict_normalized_to_existing_taxonomy_pair",
                evidence,
                model_name=model_name,
            )
        if (
            confidence >= 0.65
            and category in (snapshot.categories or {})
            and category_semantic_guard(category, name + " " + quote)
            and not _has_negative_context(
                snapshot, category, None, name + " " + quote
            )
            and str(getattr(row, "row_kind", "")) == "GOODS"
        ):
            return CategoryDecision(
                "EXISTING_CATEGORY",
                category,
                None,
                confidence,
                "model_proposed_unlisted_subcategory_kept_top_level_category",
                evidence,
                model_name=model_name,
            )
        # A single parse row cannot establish recurrence across procurements.
        # New-category proposals belong to the later cross-procurement mining pass.
        reason = "proposal_requires_cross_procurement_mining"
    return CategoryDecision("OTHER_OR_UNRESOLVED", confidence=confidence,
                            reason=reason or "not_supported_by_active_taxonomy",
                            evidence_quote=evidence, model_name=model_name)


def adjudicate_rows(
    rows: list[Any], snapshot: Any, *, ai_caller: Callable[[str], str],
    model_name: str, batch_size: int = 1,
    procurement_contexts: Mapping[int | str, Mapping[str, Any]] | None = None,
) -> dict[int, CategoryDecision]:
    """Return validated decisions keyed by original row index; failures fail closed."""
    decisions: dict[int, CategoryDecision] = {}
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    model_unavailable = False
    for start in range(0, len(rows), batch_size):
        batch = rows[start:start + batch_size]
        try:
            if model_unavailable:
                raise RuntimeError("model_unavailable_for_remaining_batches")
            response = json.loads(
                ai_caller(
                    build_prompt(
                        batch,
                        snapshot,
                        0,
                        procurement_contexts=procurement_contexts,
                    )
                )
            )
            items = response.get("decisions", []) if isinstance(response, dict) else []
        except Exception:
            items = []
            model_unavailable = True
        if not isinstance(items, list):
            items = []
            model_unavailable = True
        # Some local models repeat or shift the index even under a constrained
        # schema. Preserve source order, but fail closed if the item count differs.
        ordered_items = items if len(items) == len(batch) else []
        for offset, row in enumerate(batch):
            absolute_index = start + offset
            decisions[absolute_index] = _validate_decision(
                ordered_items[offset] if ordered_items else None,
                row,
                snapshot,
                model_name,
            )
    return decisions
