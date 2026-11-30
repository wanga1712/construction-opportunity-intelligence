"""Prompt and output-schema construction for estimate-row classification."""
from __future__ import annotations

import json
import re
from typing import Any, Iterable, Mapping

from .estimate_row_taxonomy import normalize_text

PROMPT_VERSION = "estimate_row_category_v30"
_ALLOWED_DECISIONS = {
    "EXISTING_CATEGORY",
    "OTHER_OR_UNRESOLVED",
    "NEW_CATEGORY_CANDIDATE",
}
ROW_CATEGORY_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "decision": {"type": "string", "enum": sorted(_ALLOWED_DECISIONS)},
                    "category_code": {"type": ["string", "null"]},
                    "subcategory_code": {"type": ["string", "null"]},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "reason": {"type": "string"},
                    "evidence_quote": {"type": "string"},
                    "new_category_name": {"type": ["string", "null"]},
                },
                "required": [
                    "index", "decision", "category_code", "subcategory_code",
                    "confidence", "reason", "evidence_quote", "new_category_name",
                ],
                "additionalProperties": False,
            },
        }
    },
    "required": ["decisions"],
    "additionalProperties": False,
}


def response_schema_for_prompt(prompt: str) -> dict[str, Any]:
    """Require one decision and source-local evidence for each input row."""
    marker = "\nRows:\n"
    if marker not in prompt:
        raise ValueError("estimate-row prompt is missing its Rows payload")
    rows = json.loads(prompt.rsplit(marker, 1)[1])
    if not isinstance(rows, list) or not rows:
        raise ValueError("estimate-row prompt must contain a non-empty row list")
    schema = json.loads(json.dumps(ROW_CATEGORY_RESPONSE_SCHEMA))
    decisions = schema["properties"]["decisions"]
    decisions["minItems"] = len(rows)
    decisions["maxItems"] = len(rows)
    item_schema = decisions["items"]
    item_schema["properties"]["index"]["enum"] = [
        int(row.get("index", offset)) for offset, row in enumerate(rows)
    ]
    evidence_values = list(dict.fromkeys(
        str(value)
        for row in rows
        for value in (row.get("name"), row.get("source_quote"))
        if str(value or "")
    ))
    item_schema["properties"]["evidence_quote"]["enum"] = evidence_values
    return schema


def _taxonomy_payload(snapshot: Any, rows: Iterable[Any] = ()) -> list[dict[str, Any]]:
    row_text = " ".join(
        normalize_text(" ".join((str(getattr(row, "name_raw", "") or ""),
                                  str(getattr(row, "source_quote", "") or ""))))
        for row in rows
    )
    narrowed: dict[str, set[str]] = {}
    if re.search(r"композит|стеклопласт|локальн\w*\s+очистн|\bлос[-\s]", row_text):
        for code in ("composites", "composite_structures", "drainage_water_management"):
            category = (snapshot.categories or {}).get(code)
            if category:
                narrowed[code] = set(category.get("subcategories", {}))
    if re.search(r"линолеум", row_text):
        narrowed["flooring"] = {
            "linoleum_pvc", "commercial_homogeneous", "commercial_heterogeneous",
            "sports_pvc", "esd_conductive", "pvc_lvt_artvinyl",
        }
    if re.search(r"наливн\w*.{0,30}пол|пол.{0,30}наливн\w*", row_text):
        narrowed["flooring"] = narrowed.get("flooring", set()) | {
            "mineral_self_leveling", "polymer_self_leveling", "self_leveling_industrial",
        }
    if re.search(r"мастик\w*.{0,120}кровельн\w*|кровельн\w*.{0,120}мастик\w*", row_text):
        narrowed["waterproofing"] = {
            "membrane_roof", "polymer_coatings", "coating", "foundation_basement", "parking_basement",
        }
    if re.search(r"подземн\w*|фундамент\w*|подвал\w*|соприкасающ\w*.{0,50}грунт", row_text):
        narrowed["waterproofing"] = narrowed.get("waterproofing", set()) | {
            "foundation_basement", "parking_basement", "coating", "polymer_coatings", "membrane_roof",
        }
    result = []
    categories = snapshot.categories or {}
    # Strong product cues are adjudicated within their relevant category only.
    # This avoids asking a small local model to compare unrelated taxonomies.
    selected_codes = set(narrowed) if narrowed else set(categories)
    for code, category in sorted(categories.items()):
        if code not in selected_codes:
            continue
        subcategories = []
        for subcode, sub in sorted(category.get("subcategories", {}).items()):
            if code in narrowed and subcode not in narrowed[code]:
                continue
            subcategories.append(
                {
                    "code": subcode,
                    "name": sub.subcategory_name,
                    "positive_examples": list(sub.search_phrases[:2]),
                    "negative_contexts": list(sub.negative_phrases[:2]),
                }
            )
        result.append(
            {"code": code, "name": category.get("category_name", code),
             "subcategories": subcategories}
        )
    return result


_PROCUREMENT_CONTEXT_FIELDS = frozenset(
    {
        "context_status",
        "source_table",
        "source_id",
        "contract_number",
        "auction_name",
        "customer",
        "delivery_region",
        "crm_stage",
        "award_status",
        "source_status",
        "trading_platform",
        "initial_price",
        "final_price",
        "procurement_mode",
        "object_applicable",
        "object_sector",
        "object_type",
        "object_subtype",
        "object_context",
        "application_area",
        "classification_status",
        "classification_source",
        "classification_method",
        "confidence",
        "classification_version",
        "matched_terms",
    }
)


def _row_payload(row: Any, index: int) -> dict[str, Any]:
    return {
        "index": index,
        "procurement_id": getattr(row, "procurement_id", None),
        "name": str(getattr(row, "name_raw", "") or "")[:500],
        "row_kind": str(getattr(row, "row_kind", "") or ""),
        "special_work_family": str(getattr(row, "special_work_family", "") or ""),
        "section": str(getattr(row, "section_name", "") or "")[:300],
        "source_quote": str(getattr(row, "source_quote", "") or "")[:1200],
        "quantity": getattr(row, "quantity_raw", None),
        "unit": getattr(row, "unit_raw", None),
        "unit_price": getattr(row, "unit_price_raw", None),
        "total": getattr(row, "total_raw", None),
        "technical_attributes": getattr(row, "technical_attributes", []) or [],
        "keyword_hypothesis": {
            "category_code": getattr(row, "category_code", None),
            "subcategory_code": getattr(row, "subcategory_code", None),
        },
    }


def build_prompt(
    rows: Iterable[Any],
    snapshot: Any,
    start_index: int = 0,
    procurement_contexts: Mapping[int | str, Mapping[str, Any]] | None = None,
) -> str:
    """Build a bounded, category-agnostic prompt for one small row batch."""
    batch_rows = list(rows)
    payload = [_row_payload(row, start_index + i) for i, row in enumerate(batch_rows)]
    context_payload: dict[str, dict[str, Any]] = {}
    for row in batch_rows:
        procurement_id = getattr(row, "procurement_id", None)
        if procurement_id is None:
            continue
        raw_context = (procurement_contexts or {}).get(procurement_id)
        if raw_context is None:
            raw_context = (procurement_contexts or {}).get(str(procurement_id))
        context_payload[str(procurement_id)] = (
            {
                key: value
                for key, value in raw_context.items()
                if key in _PROCUREMENT_CONTEXT_FIELDS
            }
            if isinstance(raw_context, Mapping)
            else {"context_status": "NOT_AVAILABLE"}
        )
    taxonomy = _taxonomy_payload(snapshot, batch_rows)
    selected_codes = {category["code"] for category in taxonomy}
    if selected_codes and selected_codes <= {"composites", "composite_structures", "drainage_water_management"}:
        # Ollama's current runtime reserves only 2050 input tokens. The full
        # taxonomy was silently truncated (~9900 tokens), losing instructions.
        # Keep real active codes/names, omit verbose unrelated examples/context.
        compact = [
            {"code": category["code"], "name": category["name"],
             "subcategories": [{"code": sub["code"], "name": sub["name"]}
                               for sub in category["subcategories"]]}
            for category in taxonomy
        ]
        compact_rows = [{key: row[key] for key in (
            "index", "name", "row_kind", "special_work_family", "keyword_hypothesis"
        )} for row in payload]
        return (
            "Classify each source line using ONLY the existing codes below. "
            "Return EXISTING_CATEGORY or OTHER_OR_UNRESOLVED; never invent codes. "
            "Use null subcategory if uncertain. Copy evidence_quote exactly from "
            "the row name. Composite railings: composite_structures / "
            "composite_guardrails_stairs. Composite water-drainage trays: "
            "drainage_water_management / composite_bridge_drainage. Cable trays "
            "are not water drainage. Local treatment plants: choose a listed "
            "treatment subcategory only if its name fits. Installation work stays "
            "work; classify its explicitly named product without treating the "
            "compound estimate amount as product price. A keyword hypothesis is "
            "fallible. Preserve the supplied index. Return JSON {\"decisions\": "
            "[{\"index\":0,\"decision\":\"EXISTING_CATEGORY\",\"category_code\":null,"
            "\"subcategory_code\":null,\"confidence\":0.0,\"reason\":\"...\","
            "\"evidence_quote\":\"exact row name\",\"new_category_name\":null}]}.\n"
            "Active taxonomy:\n" + json.dumps(compact, ensure_ascii=False)
            + "\nRows:\n" + json.dumps(compact_rows, ensure_ascii=False, default=str)
        )
    category_guidance = ""
    if "waterproofing" in (snapshot.categories or {}):
        category_guidance = (
            " Category rule: a goods row explicitly naming a deformation joint "
            "(деформационный шов) is relevant to waterproofing and maps to "
            "the exact code pair category_code=waterproofing and "
            "subcategory_code=parking_basement. These are different JSON fields. "
            "Do not "
            "reject it just because the line omits the word waterproofing."
        )
        category_guidance += (
            " Waterproofing application rule: a waterproofing product explicitly "
            "identified as roofing or roof mastic maps to the existing pair "
            "category_code=waterproofing, subcategory_code=membrane_roof. "
            "A waterproofing product explicitly for foundations, basements, or "
            "surfaces in contact with soil maps to "
            "category_code=waterproofing, subcategory_code=foundation_basement; "
            "an explicitly named parking structure maps to "
            "category_code=waterproofing, subcategory_code=parking_basement. "
            "Use these existing pairs instead of proposing a new category. "
            "Do not put a subcategory code in category_code."
        )
        category_guidance += (
            " For a row whose product name explicitly says 'кровельная мастика' "
            "or 'мастика кровельная', return decision=EXISTING_CATEGORY with "
            "category_code=waterproofing and subcategory_code=membrane_roof."
        )
    if "drainage_water_management" in (snapshot.categories or {}):
        category_guidance += (
            " Category rule: a goods row explicitly naming a дождеприемник, "
            "including its grate, maps to the exact code pair "
            "category_code=drainage_water_management and "
            "subcategory_code=point_drainage."
        )
    if "curbstone" in (snapshot.categories or {}):
        category_guidance += (
            " Category rule: a GOODS product explicitly named камни бортовые, "
            "бортовой камень, or a concrete BR (БР) road-curbstone model maps "
            "to category_code=curbstone and subcategory_code=road_curbstone. "
            "Both BR 100.30.18 and BR 100.20.8 are included positive examples."
        )
    if "composite_structures" in (snapshot.categories or {}):
        category_guidance += (
            " Category rule: a composite-material railing, guardrail, or railing "
            "section maps to category_code=composite_structures and "
            "subcategory_code=composite_guardrails_stairs. This is an existing "
            "subcategory, not a new-category proposal. A non-water-drainage "
            "composite or fiberglass tray maps to the existing pair "
            "category_code=composite_structures and subcategory_code=composite_trays. "
            "A composite or fiberglass "
            "cable/electrical tray is not a water-drainage channel: never map it "
            "to composite_drainage_channels. If it is clearly a composite tray "
            "but no existing subcategory fits, return category_code="
            "composite_structures and subcategory_code=null for taxonomy review. "
            "Composite drainage and water-outlet channels are outside this target."
        )
    if "flooring" in (snapshot.categories or {}):
        category_guidance += (
            " Flooring product rules: a GOODS row naming linoleum is an existing "
            "flooring product even when its keyword_hypothesis is empty. For every "
            "such row return decision=EXISTING_CATEGORY and "
            "category_code=flooring. Map ordinary PVC linoleum, including "
            "'Линолеум ПВХ без подосновы повышенной влагостойкости', to the "
            "existing subcategory_code=linoleum_pvc; use "
            "commercial_homogeneous or commercial_heterogeneous only when the "
            "row explicitly identifies that construction, sports_pvc for sports "
            "linoleum, and esd_conductive for explicitly conductive flooring. "
            "Never map a row that says linoleum to pvc_lvt_artvinyl or propose a "
            "new category. PVC alone does not mean LVT or Art Vinyl; use "
            "pvc_lvt_artvinyl only when the product itself is explicitly identified "
            "as LVT, Art Vinyl, or vinyl tile. These are existing subcategories. "
            "A clearly named self-leveling or industrial floor is also flooring: "
            "use mineral_self_leveling for cement/mineral mixes, "
            "polymer_self_leveling for epoxy/polyurethane/polymer systems, and "
            "self_leveling_industrial when industrial self-leveling is explicit "
            "but composition is not. Always keep category_code=flooring and put "
            "the specific subcategory in subcategory_code."
        )
    return (
        "Classify estimate lines using the active taxonomy supplied below. "
        "The keyword_hypothesis is fallible and must not constrain your choice. "
        "A null or empty keyword_hypothesis is not evidence against a category; "
        "classify independently from the line and active taxonomy. "
        "Classify every row independently and return exactly one decision per "
        "input row in the same order as supplied; do not use neighboring rows "
        "to weaken or strengthen another row's classification. "
        "Use the actual supplied line and source quote, not procurement title or "
        "object context alone. Procurement context is supporting metadata only: "
        "it cannot prove that a product category is present. Use a hierarchy "
        "classification only when its classification_status is a resolved "
        "canonical status and retain its provenance; unknown context stays "
        "unknown. Generic work rows are not product goods. A row explicitly "
        "marked SPECIAL_WORK_REVIEW with special_work_family="
        "structural_reinforcement may be classified only into the existing "
        "structural_reinforcement category, and must remain identifiable as a "
        "work rather than a material. A SPECIAL_WORK_REVIEW row with family "
        "composite_product_installation may identify an explicitly named composite "
        "product in the composite_structures category only. It remains an installation "
        "work with a compound estimate amount, never a product-only price. "
        "Other work rows are not category goods. "
        "A keyword or accessory "
        "mention alone is not proof that the row belongs to a category. "
        "Choose EXISTING_CATEGORY when the product itself clearly fits a "
        "category, even when no subcategory is certain; in that case set "
        "subcategory_code to null. Do not reject a clear category solely because "
        "the subcategory is unclear. Otherwise choose OTHER_OR_UNRESOLVED. "
        "When Active taxonomy contains only one top-level category for this "
        "request, do not propose a new category for a product clearly belonging "
        "to it; choose that existing top-level category and use null when no "
        "listed subcategory fits. If a proposed subcategory code is not in the "
        "listed taxonomy, keep the valid top-level category and set the "
        "subcategory to null when the product still clearly fits that category. "
        "Hierarchy fields are strict: category_code must be a top-level code "
        "listed directly in Active taxonomy; never put a subcategory code there. "
        "subcategory_code must be a code nested under that category, or null. "
        "The decision field is a separate enum and must be exactly one of "
        "EXISTING_CATEGORY, OTHER_OR_UNRESOLVED, or NEW_CATEGORY_CANDIDATE; "
        "never put any category code in decision. "
        "If category_code or subcategory_code names an existing taxonomy entry, "
        "decision must be EXISTING_CATEGORY. Use NEW_CATEGORY_CANDIDATE only "
        "when no existing category or subcategory fits and the product family "
        "is recurring enough to review. "
        "This call classifies one estimate row; do not propose "
        "NEW_CATEGORY_CANDIDATE here. New taxonomy proposals require a separate "
        "cross-procurement review. Return an existing code pair or unresolved. "
        "For every positive classification, return an exact evidence_quote copied "
        "from the row name or source quote. NEW_CATEGORY_CANDIDATE is only a review "
        "proposal for a distinct recurring product family, never create taxonomy. "
        + category_guidance + " "
        "The index is local to this request and starts at 0. "
        "Return JSON only: {\"decisions\":[{\"index\":0,\"decision\":"
        "\"EXISTING_CATEGORY|OTHER_OR_UNRESOLVED|NEW_CATEGORY_CANDIDATE\","
        "\"category_code\":null,\"subcategory_code\":null,"
        "\"confidence\":0.0,\"reason\":\"...\","
        "\"evidence_quote\":\"exact substring from source quote or name\","
        "\"new_category_name\":null}]}\n"
        "Active taxonomy:\n" + json.dumps(_taxonomy_payload(snapshot, batch_rows), ensure_ascii=False)
        + "\nProcurement context by procurement_id (metadata, not category evidence):\n"
        + json.dumps(context_payload, ensure_ascii=False, default=str)
        + "\nRows:\n" + json.dumps(payload, ensure_ascii=False, default=str)
    )
