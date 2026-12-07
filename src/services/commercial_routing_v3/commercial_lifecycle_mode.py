"""Pure evidence resolver for post-award commercial lifecycle mode.

This module does not write or mutate procurement/opportunity state. Existing
scope, form, track, AI, and object-classification values are returned as audit
evidence; none is accepted as the lifecycle mode authority by itself.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

from src.services.commercial_routing_v3.procurement_form import (
    strong_direct_goods_evidence,
    strong_object_procurement_evidence,
)
DIRECT_SUPPLY = "DIRECT_SUPPLY"
OBJECT_MODE = "OBJECT_MODE"
REVIEW_REQUIRED = "REVIEW_REQUIRED"
_VALID_MODES = {DIRECT_SUPPLY, OBJECT_MODE, REVIEW_REQUIRED}
_MODE_SOURCE_ACQUISITION = "TITLE_DWELLING_ACQUISITION"
_MODE_SOURCE_SUBJECT_ACQUISITION = "TITLE_DWELLING_SUBJECT_ACQUISITION"

# Small pure compatibility predicates ported from the accepted 3A1 rules:
# product_candidate_materializer.is_dwelling_acquisition(_by_subject) and
# pre_research_scope_gate.classify_pre_research_scope ambiguity branches.
# No runtime dependency on either helper module is required on S13.
_WS_RE = re.compile(r"\s+")
_PARENTHETICAL_RE = re.compile(r"\([^)]*\)")
_DWELLING_ACQ_VERB_RE = re.compile(r"(?:приобретени|покупк|выкуп)\w*")
_DWELLING_TERM_RE = re.compile(
    r"(?:(?<![а-яёa-z])квартир\w*"
    r"|(?<![а-яёa-z])жил(?:ое|ого|ому|ым|ом|ых|ой|ые|ая|ыми)\s+помещени\w*)"
)
_DWELLING_SUBJECT_RE = re.compile(
    r"(?<![а-яёa-z])(?:квартир\w*"
    r"|жил(?:ое|ого|ому|ым|ом|ых|ой|ые|ая|ыми)\s+помещени\w*)"
)
_DWELLING_WORKS_RE = re.compile(
    r"строительств\w*|реконструкц\w*|ремонт\w*|проектиров\w*|благоустройств\w*"
    r"|монтаж\w*|устройств\w*|выполнени\w*\s+работ\w*"
)
_DWELLING_PROGRAM_RE = re.compile(
    r"переселен\w*|расселен\w*|обеспечени\w*\s+жил\w*|жилищн\w*\s+обеспечени\w*"
    r"|предоставлени\w*\s+жил\w*|приобретени\w*\s+в\s+собственност\w*|доступност\w*\s+жил\w*"
)
_SUPPLY_RE = re.compile(r"поставк|приобретени|закупк\w*\s+товар", re.I)
_WORK_RE = re.compile(
    r"строительств|реконструкц|капитальн\w*\s+ремонт|текущ\w*\s+ремонт|"
    r"устройств\w+\s+(дорог|сет|полотн)|выполнени\w*\s+работ", re.I
)
_DESIGN_RE = re.compile(
    r"проектн\w*\s+документац|разработк\w*\s+проект|проектирован|"
    r"инженерн\w*\s+изыскани|рабоч\w*\s+документац", re.I
)
_INSTALL_RE = re.compile(r"монтаж|пусконалад|установк", re.I)
_IT_SERVICE_RE = re.compile(
    r"лиценз|неисключительн\w+\s+прав|информационн\w+\s+безопасност|"
    r"техническ\w+\s+поддержк|сертификат\w+\s+тп", re.I
)
_SOFTWARE_ONLY_RE = re.compile(r"программн\w*\s+обеспечени", re.I)
_HARDWARE_RE = re.compile(
    r"ноутбук|компьютер|сервер|системн\w+\s+блок|моноблок|планшет|"
    r"рабоч\w+\s+станц|оборудовани|аппаратн", re.I
)


def _dwelling_acquisition_source(title: str, okpd_code: Any) -> Optional[str]:
    folded = _WS_RE.sub(" ", str(title or "").lower().replace("ё", "е")).strip()
    if not folded:
        return None
    aside_spans = [(m.start(), m.end()) for m in _PARENTHETICAL_RE.finditer(folded)]
    for verb in _DWELLING_ACQ_VERB_RE.finditer(folded):
        if any(start <= verb.start() < end for start, end in aside_spans):
            continue
        if _DWELLING_TERM_RE.search(folded[verb.end():verb.end() + 130]):
            return _MODE_SOURCE_ACQUISITION

    okpd = _WS_RE.sub("", str(okpd_code or ""))
    subject = _DWELLING_SUBJECT_RE.search(folded)
    allowed_okpd = okpd.startswith("41.20.10") or (
        okpd in {"41.2", "41.20"} and _DWELLING_PROGRAM_RE.search(folded)
    )
    if not allowed_okpd or subject is None:
        return None
    if _DWELLING_WORKS_RE.search(folded[:subject.start()]):
        return None
    return _MODE_SOURCE_SUBJECT_ACQUISITION


def _mixed_scope_evidence(title: str) -> Optional[str]:
    """Port the v1.1 ambiguity branches only; other scope rules are not copied."""
    text = str(title or "")
    supply = bool(_SUPPLY_RE.search(text))
    work = bool(_WORK_RE.search(text))
    design = bool(_DESIGN_RE.search(text))
    if _IT_SERVICE_RE.search(text) or (
        _SOFTWARE_ONLY_RE.search(text) and not _HARDWARE_RE.search(text)
    ):
        return None
    if design and work and supply:
        return "MIXED"
    if supply and _INSTALL_RE.search(text):
        return "EQUIPMENT_AND_INSTALLATION"
    return None


def _main_work_with_goods_title(title: str) -> bool:
    """Catch mixed contracts where works are the grammatical procurement item.

    This deliberately uses a few stable title phrases, not a new regex rule
    set. "Supply for works" remains a direct purchase; "works to supply / build"
    stays in review unless a stronger object rule resolves it.
    """
    text = " ".join(str(title or "").casefold().split())
    return text.startswith(("выполнение работ", "выполнение комплекса работ")) or (
        " и выполнение работ" in text
    )


def resolve_commercial_lifecycle_mode(
    procurement: Dict[str, Any],
    *,
    opportunity_track: Optional[str] = None,
    procurement_form: Optional[str] = None,
    scope_type: Optional[str] = None,
    scope_method: Optional[str] = None,
    object_classification: Optional[Dict[str, Any]] = None,
    ai_proposed_procurement_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve whether an award ends the sale or leaves an object-sales path.

    Direct/object decisions require existing strong title/OKPD evidence. Housing
    acquisition uses the existing canonical override. Mixed or insufficient
    cases fail closed to ``REVIEW_REQUIRED``.
    """
    proc = dict(procurement or {})
    title = str(proc.get("title") or proc.get("auction_name") or "")
    okpd_code = proc.get("okpd_code")
    form = str(procurement_form or proc.get("procurement_form") or "").strip().upper()
    track = str(opportunity_track or proc.get("opportunity_track") or "").strip().upper()
    scope = str(scope_type or proc.get("procurement_scope_type") or "").strip().upper()
    object_row = dict(object_classification or proc.get("object_classification") or {})

    mixed_scope_type = _mixed_scope_evidence(title)
    housing_source = _dwelling_acquisition_source(title, okpd_code)
    direct, direct_reason = strong_direct_goods_evidence(proc)
    object_evidence, object_reason = strong_object_procurement_evidence(proc)
    mixed_scope = mixed_scope_type is not None or scope in {
        "MIXED", "EQUIPMENT_AND_INSTALLATION", "DESIGN_PROJECT"
    }
    main_work_title = _main_work_with_goods_title(title)

    object_status = str(object_row.get("classification_status") or "").upper()
    object_mode = str(object_row.get("procurement_mode") or "").upper()
    resolved_object = object_mode in {"OBJECT", "OBJECT_MODE"} and object_status in {
        "RESOLVED_HIGH_CONFIDENCE",
        "RESOLVED_REVIEWED",
    }
    resolved_direct = object_mode in {"DIRECT", "DIRECT_SUPPLY"} and object_status in {
        "DIRECT_NA",
        "RESOLVED_REVIEWED",
    }

    evidence = [
        {"source": "strong_direct_goods_evidence", "result": direct, "reason": direct_reason},
        {"source": "strong_object_procurement_evidence", "result": object_evidence, "reason": object_reason},
        {
            "source": "dwelling_acquisition_override",
            "result": housing_source is not None,
            "reason": housing_source,
        },
        {
            "source": "pre_research_scope_v1_1_ambiguity_predicate",
            "result": mixed_scope_type,
            "reason": "ported ambiguity branches only" if mixed_scope_type else None,
        },
        {"source": "persisted_scope_authority", "result": scope or None, "reason": scope_method},
        {"source": "opportunity_track", "result": track or None},
        {"source": "procurement_form", "result": form or None},
        {"source": "object_classifier", "result": object_mode or None, "reason": object_status or None},
        {"source": "ai_proposed_procurement_type", "result": ai_proposed_procurement_type},
    ]

    if housing_source is not None:
        mode, reason = DIRECT_SUPPLY, housing_source
    elif mixed_scope or (main_work_title and direct) or (direct and object_evidence):
        mode, reason = REVIEW_REQUIRED, "MIXED_WORKS_AND_GOODS_EVIDENCE"
    elif direct and not object_evidence and not resolved_object:
        mode, reason = DIRECT_SUPPLY, direct_reason
    elif object_evidence and not direct and not resolved_direct:
        mode, reason = OBJECT_MODE, object_reason
    else:
        mode, reason = REVIEW_REQUIRED, "INSUFFICIENT_OR_CONFLICTING_STRONG_EVIDENCE"

    if mode not in _VALID_MODES:  # defensive contract guard
        mode, reason = REVIEW_REQUIRED, "INVALID_MODE_GUARDED"
    return {"mode": mode, "reason": reason, "evidence": evidence}
