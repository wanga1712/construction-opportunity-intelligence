"""Conservative, evidence-linked offline checks for primary_qualification.v2."""
from __future__ import annotations
import re
from typing import Any, Mapping
from .qualification_v2 import ContractError, validate_primary_qualification_v2


def _norm(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").lower().replace("ё", "е")).strip()


def _excerpt(value: Any, limit: int = 240) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _issue(code: str, severity: str, field: str, source_excerpt: str, answer_excerpt: str, reason: str) -> dict[str, Any]:
    return {"issue_code": code, "severity": severity, "field": field,
            "evidence": {"input_excerpt": _excerpt(source_excerpt), "output_excerpt": _excerpt(answer_excerpt)},
            "reason": reason}


def _get_source(source: Mapping[str, Any]) -> Mapping[str, Any]:
    if isinstance(source.get("procurement"), Mapping):
        return source["procurement"]
    payload = source.get("payload", source)
    if not isinstance(payload, Mapping) and isinstance(source.get("source_request"), Mapping):
        payload = source["source_request"].get("payload", {})
    for message in payload.get("messages", []):
        if message.get("role") == "user":
            import json
            parsed = json.loads(message.get("content", ""))
            if isinstance(parsed, Mapping) and isinstance(parsed.get("procurement"), Mapping):
                return parsed["procurement"]
    raise ValueError("source must contain procurement facts or saved user message")


def _check_title(src: Mapping[str, Any], ans: Mapping[str, Any]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    title = str(src.get("title") or "")
    norm_title = _norm(title); out = _norm(ans.get("normalized_title"))
    review: list[dict[str, str]] = []; warnings: list[dict[str, str]] = []
    if not norm_title or not out: return review, warnings
    checks = [
        (("видеонаблюден",), ("видеонаблюден",), "видеонаблюдение"),
        (("структурированн кабельн сет", "скс"), ("структурированн кабельн сет", "скс"), "структурированная кабельная сеть / СКС"),
        (("электроснабжен",), ("электроснабжен", "электрическ сет"), "электроснабжение"),
    ]
    for src_needles, out_needles, label in checks:
        source_phrase = next((title[max(0, norm_title.find(n)-35):norm_title.find(n)+len(n)+50] for n in src_needles if n in norm_title), None)
        if source_phrase and not any(n in out for n in out_needles):
            review.append(_issue("MISSING_INDEPENDENT_SCOPE", "REVIEW", "normalized_title", source_phrase, ans.get("normalized_title", ""), f"Во входном фрагменте есть {label}, а в названии ответа этот самостоятельный предмет отсутствует."))
    if "электроснабжен" in norm_title and "рабочих мест" in norm_title and "рабоч" not in out:
        i=norm_title.find("электроснабжен")
        warnings.append(_issue("LOST_SIGNIFICANT_QUALIFIER", "WARNING", "normalized_title", title[max(0,i-24):i+85], ans.get("normalized_title", ""), "Может быть потеряно уточнение назначения электроснабжения; самостоятельный вид работ сохранён."))
    for phrase in re.findall(r"[^,;.!]*(?:ввод(?:а|у|ом)?\s+в\s+эксплуатац)[^,;.!]*", title, flags=re.I):
        if not re.search(r"ввод(?:а|у|ом)?\s+в\s+эксплуатац", out):
            review.append(_issue("MISSING_INDEPENDENT_SCOPE", "REVIEW", "normalized_title", phrase, ans.get("normalized_title", ""), "Во входе прямо указан отдельный этап ввода в эксплуатацию, отсутствующий в названии ответа."))
            break
    # Multiple explicit line segments are review-worthy only when output collapses the count.
    clauses = re.findall(r"линия\s+воздушная[^;,.]*", title, flags=re.I)
    if len(clauses)>1 and len(re.findall(r"линия\s+воздушная", ans.get("normalized_title", ""), flags=re.I)) < len(clauses) and not re.search(r"\b(?:две|2|нескольк\w*)\s+линии\b", out):
        review.append(_issue("MISSING_INDEPENDENT_SCOPE", "REVIEW", "normalized_title", " | ".join(clauses), ans.get("normalized_title", ""), "Во входе перечислено несколько трасс; ответ не сохраняет их раздельность или количество."))
    return review, warnings


def _check_object(src: Mapping[str, Any], ans: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    obj = ans.get("object_classification") or {}
    fields = ("title", "official_description", "object_purpose", "object_description")
    evidence = " ".join(str(src.get(k) or "") for k in fields)
    normalized_evidence = _norm(evidence)
    term = str(obj.get("type") or "")
    subtype = str(obj.get("subtype") or "")
    issues: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    def supported(label: str) -> bool:
        normalized = _norm(label)
        if not normalized or normalized == "unknown":
            return True
        if normalized in normalized_evidence:
            return True
        words = re.findall(r"[a-z\u0400-\u04ff0-9]+", normalized)
        evidence_words = re.findall(r"[a-z\u0400-\u04ff0-9]+", normalized_evidence)
        significant = [word for word in words if len(word) > 3]
        return bool(significant) and all(
            any(word[:4] in evidence_word for evidence_word in evidence_words)
            for word in significant
        )

    if term and term.upper() != "UNKNOWN" and not (supported(term) or supported(subtype)):
        source_excerpt = str(src.get("title") or evidence)
        item = _issue(
            "UNSUPPORTED_OBJECT_CLASSIFICATION", "REVIEW", "object_classification.type",
            source_excerpt, term,
            "The specific object type is not stated in the supplied title, description, or purpose; customer_name is excluded as evidence.",
        )
        if ans.get("procurement_character") == "DIRECT_SUPPLY" and ans.get("work_type") == "GOODS_SUPPLY":
            warnings.append({
                **item,
                "issue_code": "UNVERIFIED_PRODUCT_TYPE_LABEL",
                "severity": "WARNING",
                "reason": "This may be a product-family label rather than a construction-object claim; the heuristic cannot verify taxonomy equivalence.",
            })
        else:
            issues.append(item)
    return issues, warnings

def _check_character(src: Mapping[str, Any], ans: Mapping[str, Any]) -> list[dict[str, str]]:
    title=str(src.get("title") or ""); n=_norm(title); char=ans.get("procurement_character"); work=ans.get("work_type"); out=[]
    install=re.search(r"\b(?:монтаж|установк\w*)\b",n); goods=re.search(r"\b(?:поставк\w*|приобретени\w*)\b",n)
    if install and char=="DIRECT_SUPPLY" and work=="GOODS_SUPPLY":
        phrase=title[install.start():install.end()+90]
        out.append(_issue("WORK_SCOPE_CONTRADICTS_SUPPLY","INVALID","procurement_character/work_type",phrase,f"{char} / {work}","Название прямо задаёт монтаж/установку, а ответ одновременно классифицирует предмет как прямую поставку товаров."))
    if goods and work in {"CONSTRUCTION","RECONSTRUCTION","REPAIR","INSTALLATION"}:
        phrase=title[goods.start():goods.end()+90]
        out.append(_issue("WORK_TYPE_CONTRADICTS_GOODS_SCOPE","INVALID","work_type",phrase,str(work),"Название прямо задаёт поставку/приобретение, тогда как ответ указывает вид строительных или монтажных работ."))
    if work=="RECONSTRUCTION" and not re.search(r"реконструкц",n):
        out.append(_issue("UNSUPPORTED_WORK_TYPE","REVIEW","work_type",title,str(work),"Во входном названии не найдено прямое подтверждение реконструкции; это недостаточно для INVALID."))
    if work=="REPAIR" and not re.search(r"ремонт",n):
        out.append(_issue("UNSUPPORTED_WORK_TYPE","REVIEW","work_type",title,str(work),"Во входном названии не найдено прямое подтверждение ремонта; это недостаточно для INVALID."))
    return out


def _comparative(source: Mapping[str, Any]) -> Mapping[str, Any]:
    cp = source.get("comparative_price")
    if isinstance(cp, Mapping):
        return cp
    cp = source.get("_comparative_price")
    if isinstance(cp, Mapping):
        return cp
    payload = source.get("payload", source)
    if not isinstance(payload, Mapping) and isinstance(source.get("source_request"), Mapping):
        payload = source["source_request"].get("payload", {})
    for message in payload.get("messages", []):
        if message.get("role") == "user":
            import json
            parsed = json.loads(message.get("content", ""))
            if isinstance(parsed, Mapping):
                cp = parsed.get("comparative_price")
                if isinstance(cp, Mapping):
                    return cp
    return {}


def _check_medal(src: Mapping[str, Any], ans: Mapping[str, Any]) -> list[dict[str, str]]:
    rationale=_norm((ans.get("rationale") or {}).get("preliminary_medal")); cp=_comparative(src); medal=ans.get("preliminary_medal"); out=[]
    uses_price=any(x in rationale for x in ("медиан","сравнительн цен","ценов"))
    linkage=(cp.get("okpd_code_linkage") or {}).get("status")
    if uses_price and linkage=="UNVERIFIED":
        out.append(_issue("UNVERIFIED_PRICE_COMPARISON_USED","REVIEW","rationale.preliminary_medal",str(cp),rationale,"Обоснование ссылается на сравнение, связь которого с ОКПД помечена UNVERIFIED."))
    elif uses_price and not cp:
        out.append(_issue("UNSUPPORTED_PRICE_REFERENCE","REVIEW","rationale.preliminary_medal","(сравнительные цены отсутствуют во входном JSON)",rationale,"Обоснование использует ценовые факты, которых нет во входе."))
    if re.search(r"(?:нет|отсутствуют|не найден\w*)\s+(?:цен|сравнительн|аналог)",rationale):
        linked=linkage=="VERIFIED"; rows=[cp.get(k,{}) for k in ("historical","current")]
        if linked and any(row.get("sample_sufficiency")=="SUFFICIENT" and (row.get("sample_size") or 0)>0 for row in rows):
            out.append(_issue("PRICE_DATA_CONTRADICTION","INVALID","rationale.preliminary_medal",str(cp),rationale,"Ответ утверждает отсутствие ценовых данных при наличии подтверждённой достаточной выборки."))
    if medal=="WOOD" and re.search(r"(?:недостат|неполнот|отсутств|неизвестн|не хватает)",rationale) and not re.search(r"(?:остал\w*\s+(?:\d|один|одна)|\bодин день\b|дн\w*\s+до|срок подачи|истек|завершен|закрыт|стадия|невозможн\w*\s+участ)",rationale):
        out.append(_issue("WOOD_BASED_ONLY_ON_MISSING_DATA","REVIEW","rationale.preliminary_medal",str({k:src.get(k) for k in ("remaining_days","stage_end_status","comparative_price")}),rationale,"WOOD обоснована только отсутствующими данными без названного фактического ограничения."))
    return out


def evaluate_quality(source_json: Mapping[str, Any], answer_json: Any) -> dict[str, Any]:
    """Return contract status and evidence-backed findings; never edits the answer."""
    try: validate_primary_qualification_v2(answer_json)
    except (ContractError,TypeError,ValueError) as exc:
        issue=_issue("CONTRACT_INVALID","INVALID","$",str(exc),_excerpt(answer_json),"Ответ не проходит существующий валидатор primary_qualification.v2.")
        return {"quality_status":"INVALID","issues":[issue],"warnings":[],"requires_review":True}
    try: src=_get_source(source_json)
    except (ValueError,TypeError,KeyError) as exc:
        issue=_issue("SOURCE_INVALID","INVALID","source",str(exc),_excerpt(answer_json),"Невозможно сопоставить ответ с фактическим входом закупки.")
        return {"quality_status":"INVALID","issues":[issue],"warnings":[],"requires_review":True}
    issues=[]; warnings=[]
    ti,tw=_check_title(src,answer_json); issues.extend(ti); warnings.extend(tw)
    oi, ow = _check_object(src, answer_json); issues.extend(oi); warnings.extend(ow)
    issues.extend(_check_character(src,answer_json))
    cp=_comparative(source_json)
    if cp: src={**src,"comparative_price":cp}
    issues.extend(_check_medal(src,answer_json))
    status="INVALID" if any(i["severity"]=="INVALID" for i in issues) else ("REVIEW" if issues else "PASS")
    return {"quality_status":status,"issues":issues,"warnings":warnings,"requires_review":status in {"REVIEW","INVALID"}}
