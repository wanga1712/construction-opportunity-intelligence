"""Document routing for project, construction and computer procurements."""
from __future__ import annotations

import re
import hashlib
import json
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
TARGET_SELECTION_VERSION = "STAGE4_TARGET_DOCUMENTS_V2"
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


def normalize_stage4_recovery(plan: dict) -> dict:
    """Canonical supplemental acquisition contract; contains no raw source URLs."""
    def positive(value):
        return type(value) is int and value > 0

    def digest(value):
        return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

    if not isinstance(plan, dict) or plan.get("version") != "STAGE4_RECOVERY_V1":
        raise ValueError("invalid stage4 recovery version")
    if not digest(plan.get("manifest_sha256")) or not positive(plan.get("original_queue_id")):
        raise ValueError("recovery requires verified manifest and original queue")
    acquire, retain = plan.get("acquire"), plan.get("retain")
    if not isinstance(acquire, list) or not acquire or not isinstance(retain, list):
        raise ValueError("recovery requires a nonempty acquisition list and retained references")
    pairs, keys, source_ids = set(), set(), set()
    for item in acquire:
        if not isinstance(item, dict) or not positive(item.get("source_document_id")) or not digest(item.get("physical_download_key")):
            raise ValueError("invalid V5 acquisition identity")
        pair = (item["source_document_id"], item["physical_download_key"])
        if pair in pairs or pair[1] in keys:
            raise ValueError("duplicate V5 acquisition identity")
        pairs.add(pair)
        keys.add(pair[1])
        source_ids.add(pair[0])
    retained_ids = set()
    clean_retained = []
    for item in retain:
        if (not isinstance(item, dict) or not positive(item.get("file_id"))
                or not positive(item.get("source_document_id"))
                or not digest(item.get("sha256"))
                or not isinstance(item.get("pipeline_generation"), str)
                or not item["pipeline_generation"]
                or not isinstance(item.get("physical_download_key"), str)
                or not item["physical_download_key"]):
            raise ValueError("invalid retained artifact reference")
        if item["file_id"] in retained_ids or item["source_document_id"] in source_ids:
            raise ValueError("retained and acquisition sources overlap or repeat")
        retained_ids.add(item["file_id"])
        clean_retained.append({key: item[key] for key in
            ("file_id","source_document_id","sha256","pipeline_generation","physical_download_key")})
    return {"version": "STAGE4_RECOVERY_V1", "manifest_sha256": plan["manifest_sha256"],
            "original_queue_id": plan["original_queue_id"],
            "acquire": [{"source_document_id": sid, "physical_download_key": key}
                        for sid, key in sorted(pairs)],
            "retain": sorted(clean_retained, key=lambda item: item["file_id"])}


def stage4_recovery_generation_hash(procurement_id: int, plan: dict) -> str:
    payload = json.dumps([procurement_id, normalize_stage4_recovery(plan)],
                         sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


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

    def select_target_links(self, links: list[Any], context: RoutingContext, *, recovery=None):
        """Return selected link tuples and an auditable pre-download plan.

        Preserve all positively identified documents, not merely top N.
        Every supported archive that passed the existing source skip-list is
        selected irrespective of other targets or procurement mode. GSFX is
        a native estimate container and is selected by extension, not unpacked
        as a generic ZIP. Incomplete RAR groups and unsupported archive
        formats require review; ordinary non-target attachments stay deferred.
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
            suffix = PurePath(raw_name.replace("\\", "/")).suffix.lower()
            native_estimate = suffix == ".gsfx"
            unsupported_archive = suffix in {".7z", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".cab", ".z", ".001"}
            direct = mode == "computer_tz"
            target = (spec or tech or (cost and not direct))
            if mode == "construction_docs":
                target = cost or spec
            reason = ("ESTIMATE_OR_QUANTITY" if cost and not direct else
                      "SPECIFICATION" if spec else "TECHNICAL_REQUIREMENT" if tech else None)
            if native_estimate:
                target, reason = True, "NATIVE_ESTIMATE_GSFX"
            if unsupported_archive:
                target, reason = False, "UNSUPPORTED_ARCHIVE_FORMAT"
            row = dict(link=item, group=group, entry=entry, target=target,
                       tech=tech, unsupported_archive=unsupported_archive,
                       reason=reason if target or unsupported_archive else None)
            rows.append(row)
            if group:
                groups.setdefault(group, []).append(row)

        # Construction technical assignments are useful if no named estimate,
        # quantity statement or specification is available.
        if mode == "construction_docs" and not any(r["target"] for r in rows):
            for r in rows:
                if r["tech"] and not r["unsupported_archive"]:
                    r.update(target=True, reason="TECHNICAL_FALLBACK")

        selected_groups = set()
        incomplete_groups = set()
        for group, members in groups.items():
            if not any(r["entry"] for r in members):
                incomplete_groups.add(group)
                continue
            selected_groups.add(group)

        selected, decisions = [], []
        for r in rows:
            item, group = r["link"], r["group"]
            if group in selected_groups:
                take = True
                reason = r["reason"] or "ARCHIVE_CONTENT_REQUIRED"
            elif group:
                take = False
                reason = "ARCHIVE_ENTRY_MISSING"
            else:
                take = r["target"]
                reason = r["reason"] if take or r["unsupported_archive"] else "NO_TARGET_NAME_SIGNAL"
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
        plan = {
            "policy_version": TARGET_SELECTION_VERSION,
            "routing_mode": mode,
            "eligible_link_count": len(links),
            "selected_link_count": len(selected),
            "deferred_link_count": len(links) - len(selected),
            "selection_scope": "TARGETED_NOT_EXHAUSTIVE",
            "review_required": not selected and bool(links) or any(
                d["reason"] in ("ARCHIVE_ENTRY_MISSING", "UNSUPPORTED_ARCHIVE_FORMAT")
                for d in decisions),
            "decisions": decisions,
        }
        if recovery is not None:
            # The approved manifest is authoritative for acquisition scope.
            # Pass ALL source-eligible links, not only the name-selected subset.
            return self.select_recovery_links([row["link"] for row in rows], plan, recovery)
        return selected, plan

    def select_recovery_links(self, eligible: list[Any], selection: dict, recovery: dict):
        """Select exact approved V5 identities from the source-eligible population.

        Only NO_TARGET_NAME_SIGNAL may be overridden. Unsupported archive
        formats and missing entries still fail closed; the upstream source
        skip list is unchanged. No additions outside the manifest.
        """
        recovery = normalize_stage4_recovery(recovery)
        wanted = {(x["source_document_id"], x["physical_download_key"])
                  for x in recovery["acquire"]}
        found = {}
        rar_groups = {}
        for item in eligible:
            if len(item) < 4:
                raise ValueError("live target selection lacks source identity")
            pair = (item[2], item[3])
            if pair in wanted:
                if pair in found:
                    raise ValueError("ambiguous recovery source identity")
                found[pair] = item
            group, entry = _archive_group(str(item[1] or ""))
            if group and group.startswith("rar"):
                rar_groups.setdefault(group, []).append((pair, entry, str(item[1] or "").lower()))
        if set(found) != wanted:
            raise ValueError("approved recovery identity missing from current eligible source links")
        for members in rar_groups.values():
            if any(pair in wanted for pair, _, _ in members):
                if (not all(pair in wanted for pair, _, _ in members)
                        or sum(entry for _, entry, _ in members) != 1
                        or len({name for _, _, name in members}) != len(members)):
                    raise ValueError("recovery RAR set is split or ambiguous")
                # For numbered sets require a contiguous sequence; the existing router
                # requires an entry but does not validate gaps between volume numbers.
                numbers = []
                for _, _, name in members:
                    match = re.search(r"\.part(\d+)\.rar$|\.r(\d\d)$", name)
                    if match:
                        numbers.append(int(match.group(1) or match.group(2)))
                if numbers:
                    start = 1 if any(".part" in name and name.endswith(".rar") for _, _, name in members) else 0
                    if sorted(numbers) != list(range(start, max(numbers) + 1)):
                        raise ValueError("recovery RAR set has missing volume numbers")
        decisions, proven = [], set()
        for decision in selection["decisions"]:
            item = dict(decision)
            pair = (item["source_document_id"], item["physical_download_key"])
            if pair in wanted:
                if pair in proven:
                    raise ValueError("duplicate recovery selection evidence")
                if item["decision"] != "SELECTED" and item["reason"] != "NO_TARGET_NAME_SIGNAL":
                    raise ValueError("approved recovery source blocked by non-name selection rule")
                item["original_decision"] = item["decision"]
                item["original_reason"] = item["reason"]
                item.update(decision="SELECTED", reason="APPROVED_EXACT_RECOVERY")
                proven.add(pair)
            else:
                item.update(decision="DEFERRED", reason="OUTSIDE_APPROVED_RECOVERY")
            decisions.append(item)
        if proven != wanted:
            raise ValueError("recovery selection evidence incomplete")
        result = dict(selection, selection_scope="EXACT_SUPPLEMENTAL_RECOVERY",
                      selected_link_count=len(found),
                      deferred_link_count=selection["eligible_link_count"] - len(found),
                      review_required=False, stage4_recovery=recovery, decisions=decisions)
        return [item for item in eligible if (item[2], item[3]) in wanted], result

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
