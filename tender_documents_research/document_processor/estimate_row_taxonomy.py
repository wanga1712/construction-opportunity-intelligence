"""Deterministic taxonomy projection over structured estimate rows."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, Optional


_FLOORING_CONTEXT_RE = re.compile(
    r"(?:пол(?:а|у|ом|ы|ов)?\b|напольн\w*|стяжк\w*|"
    r"полимерн\w*\s+покрыт\w*|наливн\w*\s+пол\w*|"
    r"линолеум\w*|ламинат\w*|паркет\w*|керамогранит\w*|"
    r"напольн\w*\s+плитк\w*)",
    re.IGNORECASE,
)
_FLOORING_ACCESSORY_ONLY_RE = re.compile(
    r"(?:\u0433\u0440\u0443\u043d\u0442\u043e\u0432\u043a\w*|\u043f\u0440\u0430\u0439\u043c\u0435\u0440\w*|"
    r"\u0448\u043d\u0443\u0440\w*|\u043b\u0435\u043d\u0442\w*|\u043f\u043b\u0438\u043d\u0442\u0443\u0441\w*|"
    r"\u043a\u043b\u0435\u0439\w*)",
    re.IGNORECASE,
)
_FLOORING_NON_PRODUCT_CONTEXT_RE = re.compile(
    r"(?:\u043d\u0430\u043f\u043e\u043b\u044c\u043d\w*\s+\u043f\u043e\u043a\u0440\u044b\u0442\w*\s+"
    r"\u0434\u043e\u043b\u0436\w*|\u043d\u0430\u043b\u0438\u0447\u0438\u0435\s+\u043f\u043b\u0438\u043d\u0442\u0443\u0441\w*)",
    re.IGNORECASE,
)
_FLOORING_WORK_ONLY_RE = re.compile(
    r"(?:\u0432\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435\s+"
    r"\u0440\u0430\u0431\u043e\u0442|\u0440\u0430\u0431\u043e\u0442\u044b?)\s+(?:\u043f\u043e\s+)?"
    r"(?:\u0443\u043a\u043b\u0430\u0434\w*|\u043c\u043e\u043d\u0442\u0430\u0436\w*|"
    r"\u0443\u0441\u0442\u0440\u043e\u0439\u0441\u0442\u0432\w*|\u0443\u0441\u0442\u0430\u043d\u043e\u0432\w*)|"
    r"(?:\u0443\u0441\u0442\u0440\u043e\u0439\u0441\u0442\u0432\w*|\u0443\u043a\u043b\u0430\u0434\w*|"
    r"\u043c\u043e\u043d\u0442\u0430\u0436\w*|\u0443\u0441\u0442\u0430\u043d\u043e\u0432\w*)\s+"
    r"(?:\u043f\u043e\u043a\u0440\u044b\u0442\w*|\u043f\u043e\u043b\w*|\u043b\u0438\u043d\u043e\u043b\u0435\u0443\u043c\w*)",
    re.IGNORECASE,
)
_LIGHTING_EXCLUDED_PRODUCT_RE = re.compile(
    r"(?:светофор\w*|"
    r"боллард\w*.*(?:гидравлическ\w*|электромеханическ\w*|"
    r"время\s+опускан\w*|подъемн\w*\s+сил\w*|ударопрочн\w*)|"
    r"(?:гидравлическ\w*|электромеханическ\w*)\s+боллард\w*)",
    re.IGNORECASE,
)
_LIGHTING_PRODUCT_RE = re.compile(
    r"(?:светильник\w*|прожектор\w*|фонар\w*|ламп\w*|"
    r"освещен\w*|опор\w*\s+освещен\w*|"
    r"контроллер\w*\s+управлен\w*\s+светильник\w*)",
    re.IGNORECASE,
)
_LIGHTING_NON_PRODUCT_CONTEXT_RE = re.compile(
    r"(?:вертикальн\w*\s+разметк\w*|"
    r"(?:нанесен\w*|устройств\w*)\s+(?:дорожн\w*\s+)?разметк\w*|"
    r"разметк\w*.{0,80}наклейк\w*|наклейк\w*.{0,80}разметк\w*)",
    re.IGNORECASE,
)
_DRAINAGE_PRODUCT_RE = re.compile(
    r"дождепри[её]м|водоотвод|водосток|дренаж|ливнев|водосбор|"
    r"канализац|водопри[её]мн|лоток\s+(?:водоотвод|дренаж)", re.IGNORECASE,
)
_WATERPROOFING_PRODUCT_RE = re.compile(
    r"\u0433\u0438\u0434\u0440\u043e\u0438\u0437\u043e\u043b|\u0433\u0438\u0434\u0440\u043e\u0444\u043e\u0431|"
    r"\u0432\u043e\u0434\u043e\u043e\u0442\u0442\u0430\u043b\u043a\u0438\u0432\u0430\u044e\u0449|"
    r"\u0432\u043e\u0434\u043e\u043d\u0435\u043f\u0440\u043e\u043d\u0438\u0446\u0430\u0435\u043c|"
    r"\u0433\u0435\u0440\u043c\u0435\u0442\u0438\u0437|"
    r"\u0434\u0435\u0444\u043e\u0440\u043c\u0430\u0446\u0438\u043e\u043d\w*\s+(?:\u0448\u043e\u0432\w*|\u0448\u0432\w*)|"
    r"\u043e\u0442\u0441\u0435\u0447\u043d\w*\s+\u0438\u0437\u043e\u043b\u044f\u0446|"
    r"\u043f\u0440\u043e\u043d\u0438\u043a\u0430\u044e\u0449\w*\s+\u0438\u0437\u043e\u043b\u044f\u0446|"
    r"(?:\u043a\u0440\u043e\u0432\u0435\u043b\u044c\u043d\w*.{0,120}\u043c\u0430\u0441\u0442\u0438\u043a\w*|"
    r"\u043c\u0430\u0441\u0442\u0438\u043a\w*.{0,120}\u043a\u0440\u043e\u0432\u0435\u043b\u044c\u043d\w*|"
    r"(?:\u043f\u043e\u0434\u0437\u0435\u043c\u043d\w*|\u0444\u0443\u043d\u0434\u0430\u043c\u0435\u043d\u0442\w*|"
    r"\u043f\u043e\u0434\u0432\u0430\u043b\w*|\u0441\u043e\u043f\u0440\u0438\u043a\u0430\u0441\u0430\u044e\u0449\w*.{0,50}"
    r"\u0433\u0440\u0443\u043d\u0442\w*).{0,120}\u043c\u0430\u0441\u0442\u0438\u043a\w*|"
    r"\u043c\u0430\u0441\u0442\u0438\u043a\w*.{0,120}(?:\u043f\u043e\u0434\u0437\u0435\u043c\u043d\w*|"
    r"\u0444\u0443\u043d\u0434\u0430\u043c\u0435\u043d\u0442\w*|\u043f\u043e\u0434\u0432\u0430\u043b\w*|\u0433\u0440\u0443\u043d\u0442\w*))",
    re.IGNORECASE,
)
_WATERPROOFING_WORK_ONLY_RE = re.compile(
    r"(?:\u043e\u0431\u043c\u0430\u0437\u043a\w*.{0,160}(?:\u043f\u043e\u0432\u0435\u0440\u0445\u043d\u043e\u0441\u0442\w*|"
    r"\u0433\u0440\u0443\u043d\u0442\w*|\u043c\u0430\u0441\u0442\u0438\u043a\w*)|"
    r"(?:\u0440\u0430\u0431\u043e\u0442\u044b?\s+(?:\u043f\u043e\s+)?|\u0443\u0441\u0442\u0440\u043e\u0439\u0441\u0442\u0432\w*\s+)"
    r"(?:\u0433\u0438\u0434\u0440\u043e\u0438\u0437\u043e\u043b\w*|\u0433\u0435\u0440\u043c\u0435\u0442\u0438\u0437\w*))",
    re.IGNORECASE,
)
_STRUCTURAL_PRODUCT_RE = re.compile(
    r"армир|арматур|усилен\w*\s+конструкц|углеродн\w*\s+волокн|"
    r"углеволокн|хомут|анкеровк|трещин\w*\s+(?:бетон|конструкц)", re.IGNORECASE,
)
_COMPOSITE_MATERIAL_RE = re.compile(
    r"(?:\u043a\u043e\u043c\u043f\u043e\u0437\u0438\u0442\w*|\u0441\u0442\u0435\u043a\u043b\u043e\u043f\u043b\u0430\u0441\u0442\w*|\bfrp\b)",
    re.IGNORECASE,
)
_COMPOSITE_PRODUCT_RE = re.compile(
    r"(?:\u043f\u0435\u0440\u0438\u043b\w*|\u043e\u0433\u0440\u0430\u0436\u0434\w*|\u043b\u0435\u0441\u0442\u043d\w*|"
    r"\u0440\u0435\u0448\u0435\u0442\w*|\u043d\u0430\u0441\u0442\u0438\u043b\w*|\u043f\u0440\u043e\u0444\u0438\u043b\w*|"
    r"\u043b\u043e\u0442\u043e\u043a\w*)",
    re.IGNORECASE,
)
_COMPOSITE_DRAINAGE_RE = re.compile(
    r"(?:\u0434\u0440\u0435\u043d\u0430\u0436\w*|\u0432\u043e\u0434\u043e\u043e\u0442\u0432\u043e\u0434\w*|\u043b\u0438\u0432\u043d\u0435\u0432\w*)",
    re.IGNORECASE,
)
_COMPOSITE_WORK_ONLY_RE = re.compile(
    r"(?:\u0432\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435\s+\u0440\u0430\u0431\u043e\u0442|"
    r"\u0440\u0430\u0431\u043e\u0442\u044b?|\u0443\u0441\u0442\u0440\u043e\u0439\u0441\u0442\u0432\u043e|"
    r"\u043c\u043e\u043d\u0442\u0430\u0436|\u0443\u0441\u0442\u0430\u043d\u043e\u0432\u043a\w*|"
    r"\u0438\u0437\u0433\u043e\u0442\u043e\u0432\u043b\u0435\u043d\w*)\s+(?:\u0438\s+)?"
    r"(?:\u0443\u0441\u0442\u0430\u043d\u043e\u0432\u043a\w*\s+)?"
    r"(?:\u043a\u043e\u043c\u043f\u043e\u0437\u0438\u0442\w*|\u0441\u0442\u0435\u043a\u043b\u043e\u043f\u043b\u0430\u0441\u0442\w*|"
    r"\u043f\u0435\u0440\u0438\u043b\w*|\u043e\u0433\u0440\u0430\u0436\u0434\w*)",
    re.IGNORECASE,
)


def category_semantic_guard(category_code: str, text: Any, *, allow_installation: bool = False) -> bool:
    """Reject broad accessory words that do not identify the product itself."""
    normalized = normalize_text(text)
    category = str(category_code or "").strip()
    if category == "computers" and "светофор" in normalized:
        # Traffic-light columns are not computer speakers. The broad term
        # "колонки" must never promote road-signal work into IT equipment.
        return False
    if category == "flooring":
        if _FLOORING_ACCESSORY_ONLY_RE.search(normalized):
            return False
        if _FLOORING_NON_PRODUCT_CONTEXT_RE.search(normalized):
            return False
        if _FLOORING_WORK_ONLY_RE.search(normalized):
            return False
        if not _FLOORING_CONTEXT_RE.search(normalized):
            return False
    if category == "lighting":
        # A mention of an existing lighting pole is not evidence that the row
        # supplies lighting equipment (e.g. reflective road-marking stickers).
        if _LIGHTING_NON_PRODUCT_CONTEXT_RE.search(normalized):
            return False
        if not _LIGHTING_PRODUCT_RE.search(normalized):
            return False
        if (
            _LIGHTING_EXCLUDED_PRODUCT_RE.search(normalized)
            and not _LIGHTING_PRODUCT_RE.search(normalized)
        ):
            return False
    if category == "drainage_water_management" and not _DRAINAGE_PRODUCT_RE.search(normalized):
        return False
    if category == "waterproofing":
        waterproofing_text = re.sub(
            r"[^0-9a-z\u0430-\u044f\u0451]+", " ", str(text or "").lower()
        )
        if _WATERPROOFING_WORK_ONLY_RE.search(waterproofing_text):
            return False
        if not _WATERPROOFING_PRODUCT_RE.search(waterproofing_text):
            return False
    if category == "structural_reinforcement" and not _STRUCTURAL_PRODUCT_RE.search(normalized):
        return False
    if category == "composite_structures":
        if _COMPOSITE_DRAINAGE_RE.search(normalized):
            return False
        if not (_COMPOSITE_MATERIAL_RE.search(normalized) and (
            _COMPOSITE_PRODUCT_RE.search(normalized)
            or (allow_installation and re.search(r"\u043e\u0447\u0438\u0441\u0442\u043d", normalized))
        )):
            return False
        if not allow_installation and _COMPOSITE_WORK_ONLY_RE.search(normalized):
            return False
    return True


def normalize_text(value: Any) -> str:
    text = str(value or "").lower().replace("ё", "е")
    text = re.sub(r"[^0-9a-zа-я]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _term_pattern(phrase: str) -> re.Pattern[str]:
    normalized = normalize_text(phrase)
    if not normalized:
        return re.compile(r"(?!x)x")
    escaped = re.escape(normalized)
    if re.search(r"[a-z0-9]", normalized):
        return re.compile(rf"(?<!\w){escaped}(?!\w)")
    if normalized.endswith(("ый", "ий", "ой")):
        suffix = (
            r"(?:ая|яя|ое|ее|ые|ие|ого|его|ому|ему|ым|им|ом|ем|"
            r"ую|юю|ых|их|ыми|ими|ой|ей)?"
        )
    else:
        suffix = r"(?:а|я|у|ю|ом|ем|е|ы|и|ов|ев|ей|ам|ям|ами|ями|ах|ях)?"
    return re.compile(rf"(?<!\w){escaped}{suffix}(?!\w)")


@dataclass(frozen=True)
class TaxonomyTerm:
    category_code: str
    subcategory_code: str
    phrase: str
    weight: int
    term_type: str
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class TaxonomyResolution:
    category_code: Optional[str]
    subcategory_code: Optional[str]
    score: float
    matched_terms: tuple[str, ...]
    reason: str


RULE_DECISION_VERSION = "estimate_row_taxonomy_rule_v1"


def build_row_category_decision(
    *,
    row: dict[str, Any],
    row_kind: str,
    resolution: TaxonomyResolution,
    taxonomy_snapshot_hash: str,
    prompt_version: str = RULE_DECISION_VERSION,
) -> dict[str, Any]:
    """Create provenance-bound decisions; only uniquely matched GOODS are accepted."""
    evidence = str(row.get("source_quote") or "").strip()
    context_quote = str(row.get("source_context_quote") or "").strip()
    if context_quote:
        evidence = f"{evidence}\nCONTEXT: {context_quote}" if evidence else context_quote
    has_provenance = bool(row.get("source_document_id") and row.get("row_ref") and evidence)
    accepted = (
        str(row_kind).upper() == "GOODS"
        and resolution.reason == "single_best"
        and bool(resolution.category_code and resolution.subcategory_code)
        and bool(resolution.matched_terms)
        and has_provenance
    )
    matched = ", ".join(resolution.matched_terms)
    if accepted:
        reason = (
            "Unique active taxonomy term match; source row is GOODS and has "
            f"document/row provenance. matched_terms={matched}; "
            f"source_document_id={row['source_document_id']}; row_ref={row['row_ref']}; "
            f"context={'PRESENT' if context_quote else 'NONE'}"
        )
        return {
            "estimate_row_id": int(row["id"]), "decision_code": "RULE_FALLBACK",
            "category_code": resolution.category_code,
            "subcategory_code": resolution.subcategory_code, "confidence": 1.0,
            "reason": reason, "evidence_quote": evidence, "model_name": None,
            "prompt_version": prompt_version,
            "taxonomy_snapshot_hash": taxonomy_snapshot_hash,
        }
    return {
        "estimate_row_id": int(row["id"]), "decision_code": "RULE_UNRESOLVED",
        "category_code": None, "subcategory_code": None, "confidence": None,
        "reason": (
            f"Not accepted: row_kind={row_kind}; resolution={resolution.reason}; "
            f"category={resolution.category_code}; subcategory={resolution.subcategory_code}; "
            f"source_provenance={'COMPLETE' if has_provenance else 'INCOMPLETE'}; "
            f"matched_terms={matched or 'NONE'}"
        ),
        "evidence_quote": evidence, "model_name": None,
        "prompt_version": prompt_version,
        "taxonomy_snapshot_hash": taxonomy_snapshot_hash,
    }


class EstimateTaxonomy:
    def __init__(self, terms: Iterable[TaxonomyTerm]):
        self.terms = tuple(terms)
        self._positive: dict[tuple[str, str], list[TaxonomyTerm]] = {}
        self._negative: dict[tuple[str, str], list[TaxonomyTerm]] = {}
        self._positive_index: dict[str, list[TaxonomyTerm]] = {}
        self._negative_index: dict[str, list[TaxonomyTerm]] = {}
        for term in self.terms:
            target = (
                self._negative
                if term.term_type == "negative"
                else self._positive
            )
            target.setdefault(
                (term.category_code, term.subcategory_code), []
            ).append(term)
            first = normalize_text(term.phrase).split(maxsplit=1)[0]
            index = (
                self._negative_index
                if term.term_type == "negative"
                else self._positive_index
            )
            index.setdefault(first[:4], []).append(term)

    @classmethod
    def from_rows(cls, rows: Iterable[Any]) -> "EstimateTaxonomy":
        terms: list[TaxonomyTerm] = []
        for row in rows:
            if isinstance(row, dict):
                category, subcategory, term_type, phrase, weight = (
                    row["category_code"],
                    row["subcategory_code"],
                    row["term_type"],
                    row["phrase"],
                    row["weight"],
                )
            else:
                category, subcategory, term_type, phrase, weight = row
            if str(term_type) not in {"search", "negative"}:
                continue
            terms.append(
                TaxonomyTerm(
                    category_code=str(category),
                    subcategory_code=str(subcategory),
                    phrase=str(phrase),
                    weight=int(weight or 100),
                    term_type=str(term_type),
                    pattern=_term_pattern(str(phrase)),
                )
            )
        return cls(terms)

    def resolve(self, text: str) -> TaxonomyResolution:
        normalized = normalize_text(text)
        if not normalized:
            return TaxonomyResolution(
                None, None, 0.0, (), "empty_text"
            )
        tokens = normalized.split()
        candidate_prefixes = {token[:4] for token in tokens if token}
        candidates = [
            term
            for prefix in candidate_prefixes
            for term in self._positive_index.get(prefix, ())
        ]
        negative_candidates = [
            term
            for prefix in candidate_prefixes
            for term in self._negative_index.get(prefix, ())
        ]
        scores: dict[tuple[str, str], float] = {}
        matched: dict[tuple[str, str], list[str]] = {}
        semantic_rejections = 0
        for term in candidates:
            key = (term.category_code, term.subcategory_code)
            if any(
                negative.pattern.search(normalized)
                for negative in negative_candidates
                if (
                    negative.category_code,
                    negative.subcategory_code,
                ) == key
            ):
                continue
            if term.pattern.search(normalized):
                if not category_semantic_guard(term.category_code, normalized):
                    semantic_rejections += 1
                    continue
                scores[key] = scores.get(key, 0.0) + term.weight
                matched.setdefault(key, []).append(term.phrase)
        if not scores:
            return TaxonomyResolution(
                None,
                None,
                0.0,
                (),
                (
                    "semantic_guard_rejected"
                    if semantic_rejections
                    else "no_match"
                ),
            )
        ranked = sorted(
            scores.items(),
            key=lambda item: (-item[1], item[0][0], item[0][1]),
        )
        best_score = ranked[0][1]
        top = [item for item in ranked if item[1] == best_score]
        categories = {category for (category, _subcategory), _score in top}
        if len(top) == 1:
            (category, subcategory), score = top[0]
            return TaxonomyResolution(
                category,
                subcategory,
                score,
                tuple(sorted(matched[(category, subcategory)])),
                "single_best",
            )
        if len(categories) == 1:
            category = next(iter(categories))
            return TaxonomyResolution(
                category,
                None,
                best_score,
                tuple(
                    sorted(
                        phrase
                        for key, phrases in matched.items()
                        if key[0] == category
                        for phrase in phrases
                    )
                ),
                "ambiguous_subcategory",
            )
        return TaxonomyResolution(
            None,
            None,
            best_score,
            tuple(
                sorted(
                    phrase
                    for key, phrases in matched.items()
                    if key in {item[0] for item in top}
                    for phrase in phrases
                )
            ),
            "ambiguous_category",
        )


TAXONOMY_SQL = """
    SELECT c.category_code, s.subcategory_code,
           t.term_type, t.phrase, t.weight
      FROM crm_product_categories c
      JOIN crm_product_subcategories s ON s.category_id = c.id
      JOIN crm_product_subcategory_terms t ON t.subcategory_id = s.id
     WHERE c.is_active = TRUE
       AND c.contour_code = 'procurement'
       AND s.is_active = TRUE
       AND t.is_active = TRUE
       AND t.term_type IN ('search', 'negative')
"""


def load_taxonomy(conn: Any) -> EstimateTaxonomy:
    with conn.cursor() as cur:
        cur.execute(TAXONOMY_SQL)
        return EstimateTaxonomy.from_rows(cur.fetchall())
