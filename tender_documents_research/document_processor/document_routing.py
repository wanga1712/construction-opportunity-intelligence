"""Document routing for project, construction and computer procurements."""
from __future__ import annotations

import re
import hashlib
from pathlib import PurePath
from dataclasses import dataclass
from typing import Iterable, Any


_PROJECT_PATTERNS = (
    r"\u043f\u0440\u043e\u0435\u043a\u0442\u0438\u0440",
    r"\u043f\u0440\u043e\u0435\u043a\u0442\u043d",
    r"\u0440\u0430\u0431\u043e\u0447[\u0430-\u044f]* \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442\u0430\u0446",
    r"\u043f\u043e\u043b\u043e\u0436\u0438\u0442\u0435\u043b\u044c\u043d[\u0430-\u044f]* \u0437\u0430\u043a\u043b\u044e\u0447\u0435\u043d",
    r"\u0437\u0430\u0434\u0430\u043d\u0438[\u0435\u044f] \u043d\u0430 \u043f\u0440\u043e\u0435\u043a\u0442\u0438\u0440\u043e\u0432\u0430\u043d",
)
_CONSTRUCTION_PATTERNS = (
    r"\u0441\u0442\u0440\u043e\u0438\u0442\u0435\u043b",
    r"\u043a\u0430\u043f\u0438\u0442\u0430\u043b\u044c\u043d[\u0430-\u044f]* \u0440\u0435\u043c\u043e\u043d\u0442",
    r"\u043a\u0430\u043f\u0440\u0435\u043c\u043e\u043d\u0442",
    r"\u0440\u0435\u043a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0446",
    r"\u0440\u0435\u043c\u043e\u043d\u0442",
    r"\u0441\u043d\u043e\u0441",
)
_COMPUTER_PATTERNS = (
    r"\u043d\u043e\u0443\u0442\u0431\u0443\u043a",
    r"\u043a\u043e\u043c\u043f\u044c\u044e\u0442\u0435\u0440",
    r"\u043c\u043e\u043d\u043e\u0431\u043b\u043e\u043a",
    r"\u0441\u0435\u0440\u0432\u0435\u0440",
    r"\u043c\u043e\u043d\u0438\u0442\u043e\u0440",
    r"\u043f\u0440\u0438\u043d\u0442\u0435\u0440",
    r"\u043c\u0444\u0443",
    r"ssd",
    r"\u043f\u0440\u043e\u0446\u0435\u0441\u0441\u043e\u0440",
)



# Acquisition scope, not evidence or a product-category decision. Names are
# metadata signals only; unselected documents remain unobserved.
TARGET_SELECTION_VERSION = "STAGE4_TARGET_DOCUMENTS_V1"
_COST_TARGET = (
    r"смет", r"\b(?:лср|лсс|лс|оср|сср|ссрсс|вор|вм|вмр)\b",
    r"ведомост[ьи]\s+(?:объем|работ|материал|ресурс|потребност|дефект)",
    r"дефектн[а-я]*\s+ведомост", r"ресурсн[а-я]*\s+ведомост",
    r"локальн[а-я]*\s+(?:расчет|смет)", r"сводн[а-я]*\s+ведомост",
)
_SPEC_TARGET = (
    r"спецификац", r"перечень\s+(?:материал|оборудован|товар|издели)",
    r"ведомост[ьи]\s+(?:оборудован|комплект)",
    r"номенклатур",
)
_TECH_TARGET = (
    r"техническ[а-я]*\s+задани", r"\bтз\b",
    r"задани[ея]\s+на\s+проектирован", r"исходн[а-я]*\s+данн",
    r"описани[ея]\s+объект[а-я]*\s+закупк",
    r"техническ[а-я]*\s+характеристик", r"требовани[ея]\s+к\s+(?:товар|оборудован|материал)",
)
_PROJECT_PACKAGE = (
    r"\bпсд\b", r"проектно\s+сметн", r"проектн[а-я]*\s+документац",
    r"рабоч[а-я]*\s+документац", r"\b(?:пд|рд)\b",
)
_ADMIN_ARCHIVE = (
    r"протокол", r"извещени", r"форм[а-я]*\s+заявк",
    r"проект\s+договор", r"проект\s+контракт",
    r"дополнительн[а-я]*\s+соглашени", r"банковск[а-я]*\s+гаранти",
    r"инструкци[яи]\s+участник",
)

def _target_name(raw_name: str) -> str:
    return re.sub(r"[\W_]+", " ", (raw_name or "").lower().replace("ё", "е")).strip()

def _archive_group(raw_name: str) -> tuple[str | None, bool]:
    """Group the existing ZIP/RAR formats, including all volumes."""
    name = PurePath((raw_name or "").replace("\\", "/")).name.lower()
    match = re.fullmatch(r"(.+)\.part(\d+)\.rar", name)
    if match:
        return "rar-part:" + match[1], int(match[2]) == 1
    match = re.fullmatch(r"(.+)\.r(\d\d)", name)
    if match:
        return "rar:" + match[1], int(match[2]) == 0
    if name.endswith(".rar"):
        return "rar:" + name[:-4], True
    if name.endswith(".zip"):
        return "zip:" + name[:-4], True
    return None, False


@dataclass(frozen=True)
class RoutingContext:
    title: str = ""
    okpd_code: str = ""
    okpd_name: str = ""
    contour_code: str = "procurement"


@dataclass(frozen=True)
class RoutingDecision:
    mode: str
    reason: str


class DocumentRouter:
    def detect(self, context: RoutingContext) -> RoutingDecision:
        title = (context.title or "").lower()
        okpd_code = (context.okpd_code or "").strip()
        okpd_name = (context.okpd_name or "").lower()
        haystack = f"{title} {okpd_name}".strip()

        if context.contour_code == "computers" or okpd_code.startswith("26.20"):
            return RoutingDecision("computer_tz", "computer_contour")
        if self._has_any(haystack, _COMPUTER_PATTERNS):
            return RoutingDecision("computer_tz", "computer_title_signal")
        if okpd_code.startswith("71") or self._has_any(haystack, _PROJECT_PATTERNS):
            return RoutingDecision("project_tz", "project_signal")
        if okpd_code.startswith(("41", "42", "43")) or self._has_any(haystack, _CONSTRUCTION_PATTERNS):
            return RoutingDecision("construction_docs", "construction_signal")
        return RoutingDecision("generic_docs", "fallback")

    def prioritize_links(
        self,
        links: list[Any],
        context: RoutingContext,
        *,
        limit: int = 0,
    ) -> list[Any]:
        decision = self.detect(context)
        scored = []
        for item in links:
            url = item[0]
            file_name = item[1]
            score = self._score_name(decision.mode, file_name or url)
            scored.append((score, item))
        
        scored.sort(key=lambda pair: pair[0], reverse=True)
        prioritized = [item for _, item in scored]

        if decision.mode in {"project_tz", "computer_tz"}:
            strong = [item for item in prioritized if self._score_name(decision.mode, item[1] or item[0]) >= 60]
            if strong:
                prioritized = strong + [item for item in prioritized if item not in strong]
        elif decision.mode == "construction_docs":
            dense = [item for item in prioritized if self._score_name(decision.mode, item[1] or item[0]) >= 45]
            if dense:
                prioritized = dense + [item for item in prioritized if item not in dense]
        return prioritized[:limit] if limit and limit > 0 else prioritized

    def select_target_links(self, links: list[Any], context: RoutingContext):
        """Return selected link tuples and an auditable pre-download plan.

        Preserve all positively identified documents, not merely top N.
        Unknown archives are deferred when explicit targets exist. If none
        exist, a single plausible complete archive group is the only automatic
        fallback; several ambiguous groups require review. Never fall back to
        downloading the entire link list.
        """
        mode = self.detect(context).mode
        rows = []
        groups = {}
        for item in self.prioritize_links(links, context):
            raw_name = str(item[1] or "")
            name = _target_name(raw_name)
            group, entry = _archive_group(raw_name)
            cost = self._has_any(name, _COST_TARGET)
            spec = self._has_any(name, _SPEC_TARGET)
            tech = self._has_any(name, _TECH_TARGET)
            package = bool(group and self._has_any(name, _PROJECT_PACKAGE))
            admin = bool(group and self._has_any(name, _ADMIN_ARCHIVE))
            direct = mode == "computer_tz"
            target = (spec or tech or (cost and not direct))
            if mode == "construction_docs":
                target = cost or spec
            reason = ("ESTIMATE_OR_QUANTITY" if cost and not direct else
                      "SPECIFICATION" if spec else "TECHNICAL_REQUIREMENT" if tech else None)
            row = dict(link=item, group=group, entry=entry, target=target,
                       tech=tech, package=package, admin=admin,
                       reason=reason if target else None)
            rows.append(row)
            if group:
                groups.setdefault(group, []).append(row)

        # Construction technical assignments are useful if no named estimate,
        # quantity statement or specification is available.
        if mode == "construction_docs" and not any(r["target"] for r in rows):
            for r in rows:
                if r["tech"]:
                    r.update(target=True, reason="TECHNICAL_FALLBACK")

        selected_groups = set()
        incomplete_groups = set()
        for group, members in groups.items():
            if not any(r["entry"] for r in members):
                incomplete_groups.add(group)
                continue
            if any(r["target"] for r in members):
                selected_groups.add(group)

        explicit = any(r["target"] and not r["group"] for r in rows) or bool(selected_groups)
        if not explicit:
            named = {g for g, members in groups.items()
                     if g not in incomplete_groups and any(r["package"] for r in members)
                     and not any(r["admin"] for r in members)}
            if named:
                selected_groups.update(named)
            else:
                ambiguous = {g for g, members in groups.items()
                             if g not in incomplete_groups and not any(r["admin"] for r in members)}
                if len(ambiguous) == 1:
                    selected_groups.update(ambiguous)

        selected, decisions = [], []
        for r in rows:
            item, group = r["link"], r["group"]
            if group in selected_groups:
                take = True
                reason = r["reason"] or (
                    "TARGET_ARCHIVE_VOLUME" if any(x["target"] for x in groups[group])
                    else "PROJECT_PACKAGE_FALLBACK" if any(x["package"] for x in groups[group])
                    else "SINGLE_AMBIGUOUS_ARCHIVE_FALLBACK")
            elif group:
                take = False
                reason = ("ARCHIVE_ENTRY_MISSING" if group in incomplete_groups else
                          "ADMINISTRATIVE_ARCHIVE" if r["admin"] else "ARCHIVE_DEFERRED")
            else:
                take = r["target"]
                reason = r["reason"] if take else "NO_TARGET_NAME_SIGNAL"
            if take:
                selected.append(item)
            decisions.append({
                "source_document_id": item[2] if len(item) > 2 else None,
                "physical_download_key": item[3] if len(item) > 3 else None,
                "url_sha256": hashlib.sha256(str(item[0]).encode("utf-8")).hexdigest(),
                "file_name": item[1],
                "decision": "SELECTED" if take else "DEFERRED",
                "reason": reason,
            })
        return selected, {
            "policy_version": TARGET_SELECTION_VERSION,
            "routing_mode": mode,
            "eligible_link_count": len(links),
            "selected_link_count": len(selected),
            "deferred_link_count": len(links) - len(selected),
            "selection_scope": "TARGETED_NOT_EXHAUSTIVE",
            "review_required": not selected and bool(links) or any(
                d["reason"] in ("ARCHIVE_ENTRY_MISSING", "ARCHIVE_DEFERRED")
                for d in decisions),
            "decisions": decisions,
        }

    def _score_name(self, mode: str, raw_name: str) -> int:
        name = (raw_name or "").lower()
        if mode == "project_tz":
            return self._weighted_score(
                name,
                positives=(
                    (r"\u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a[\u0430-\u044f]* \u0437\u0430\u0434\u0430\u043d\u0438", 100),
                    (r"\b\u0442\u0437\b", 95),
                    (r"\u0437\u0430\u0434\u0430\u043d\u0438[\u0435\u044f] \u043d\u0430 \u043f\u0440\u043e\u0435\u043a\u0442\u0438\u0440\u043e\u0432\u0430\u043d", 95),
                    (r"\u0438\u0441\u0445\u043e\u0434\u043d[\u0430-\u044f]* \u0434\u0430\u043d\u043d", 70),
                    (r"\u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446", 55),
                    (r"\u043f\u043e\u044f\u0441\u043d\u0438\u0442\u0435\u043b\u044c\u043d[\u0430-\u044f]* \u0437\u0430\u043f\u0438\u0441", 45),
                ),
                negatives=((r"\u0444\u043e\u0440\u043c\u0430 \u0437\u0430\u044f\u0432\u043a", -60), (r"\u0434\u043e\u0433\u043e\u0432\u043e\u0440", -25), (r"\u043f\u0440\u043e\u0442\u043e\u043a\u043e\u043b", -25)),
            )
        if mode == "computer_tz":
            return self._weighted_score(
                name,
                positives=(
                    (r"\u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a[\u0430-\u044f]* \u0437\u0430\u0434\u0430\u043d\u0438", 100),
                    (r"\b\u0442\u0437\b", 95),
                    (r"\u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446", 90),
                    (r"\u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a", 85),
                    (r"\u043a\u043e\u043d\u0444\u0438\u0433\u0443\u0440\u0430\u0446", 75),
                    (r"\u043e\u043f\u0438\u0441\u0430\u043d\u0438[\u0435\u044f] \u043e\u0431\u044a\u0435\u043a\u0442\u0430 \u0437\u0430\u043a\u0443\u043f\u043a\u0438", 70),
                ),
                negatives=((r"\u043f\u0440\u043e\u0435\u043a\u0442 \u0434\u043e\u0433\u043e\u0432\u043e\u0440", -50), (r"\u043f\u0440\u043e\u0442\u043e\u043a\u043e\u043b", -30), (r"\u0437\u0430\u044f\u0432\u043a", -25)),
            )
        if mode == "construction_docs":
            return self._weighted_score(
                name,
                positives=(
                    (r"\u0441\u0432\u043e\u0434\u043d[\u0430-\u044f]* \u0432\u0435\u0434\u043e\u043c", 100),
                    (r"\u0432\u0435\u0434\u043e\u043c\u043e\u0441\u0442[\u044c\u044f] \u043e\u0431\u044a\u0435\u043c", 95),
                    (r"\u043b\u043e\u043a\u0430\u043b\u044c\u043d[\u0430-\u044f]* \u0441\u043c\u0435\u0442", 92),
                    (r"\u0441\u043c\u0435\u0442", 88),
                    (r"\u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446", 80),
                    (r"\u0432\u0435\u0434\u043e\u043c\u043e\u0441\u0442[\u044c\u044f] \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b", 75),
                    (r"\u0440\u0430\u0431\u043e\u0447[\u0430-\u044f]* \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442\u0430\u0446", 55),
                    (r"\u0447\u0435\u0440\u0442\u0435\u0436", 45),
                ),
                negatives=((r"\u0444\u043e\u0440\u043c\u0430 \u0437\u0430\u044f\u0432\u043a", -60), (r"\u043f\u0440\u043e\u0442\u043e\u043a\u043e\u043b", -30), (r"\u0434\u043e\u0433\u043e\u0432\u043e\u0440", -20)),
            )
        return self._weighted_score(
            name,
            positives=((r"\u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446", 45), (r"\u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a[\u0430-\u044f]* \u0437\u0430\u0434\u0430\u043d\u0438", 45), (r"\u0441\u043c\u0435\u0442", 40)),
            negatives=((r"\u0437\u0430\u044f\u0432\u043a", -30),),
        )

    @staticmethod
    def _has_any(text: str, patterns: Iterable[str]) -> bool:
        return any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns)

    @staticmethod
    def _weighted_score(name: str, *, positives: tuple[tuple[str, int], ...], negatives: tuple[tuple[str, int], ...]) -> int:
        score = 0
        for pattern, weight in positives:
            if re.search(pattern, name, flags=re.IGNORECASE):
                score += weight
        for pattern, penalty in negatives:
            if re.search(pattern, name, flags=re.IGNORECASE):
                score += penalty
        return score
