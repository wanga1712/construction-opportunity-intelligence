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
TARGET_SELECTION_VERSION = "STAGE4_TARGET_DOCUMENTS_V3"
_ESTIMATE_TARGET = (
    r"смет", r"\b(?:лср|лсс|лс|оср|сср|ссрсс)\b",
    r"локальн[а-я]*\s+(?:расчет|смет)",
    r"объектн[а-я]*\s+смет",
    r"сводн[а-я]*\s+(?:смет|расчет|ведомост)",
)
_QUANTITY_TARGET = (
    r"\b(?:вор|вом|вмр|вм)\b",
    r"ведомост[ьи]\s+(?:объем|работ|материал|ресурс|потребност|дефект)",
    r"дефектн[а-я]*\s+ведомост",
    r"ресурсн[а-я]*\s+ведомост",
)
_SPEC_TARGET = (
    r"спецификац", r"перечень\s+(?:материал|оборудован|товар|издели)",
    r"ведомост[ьи]\s+(?:оборудован|комплект)", r"номенклатур",
)
_PROJECT_TARGET = (
    r"проектно[\s-]*сметн[а-я]*\s+документац",
    r"проектн[а-я]*\s+документац",
    r"рабоч[а-я]*\s+документац",
    # Procurement attachments often use these abbreviations by themselves,
    # including punctuation/spacing variants (П.С.Д., П Д, Р.Д., СД).
    r"\b(?:п\s*с\s*д|п\s*д|р\s*д|с\s*д)\b",
    r"пояснительн[а-я]*\s+записк",
    r"график[а-я]*\s+производств[а-я]*\s+работ",
)
_TECH_TARGET = (
    r"техническ[а-я]*\s+задани", r"\bтз\b",
    r"задани[ея]\s+на\s+проектирован", r"исходн[а-я]*\s+данн",
    r"описани[ея]\s+объект[а-я]*\s+закупк",
    r"техническ[а-я]*\s+характеристик",
    r"требовани[ея]\s+к\s+(?:товар|оборудован|материал)",
)
_SUPPORTED_DOCUMENT_EXTENSIONS = {
    ".pdf", ".xls", ".xlsx", ".xlsm", ".ods", ".doc", ".docx", ".odt",
    ".gsfx", ".csv", ".tsv",
}
_GENERIC_DOCUMENT_NAME = re.compile(
    r"(?:приложени[ея]|документаци[яи]|документ(?:ы)?|файл|вложени[ея]|"
    r"материал(?:ы)?|attachment|document|file)"
    r"(?:\s+(?:\d+[а-яa-z]?|к|закупке|закупки|контракту|контракта|"
    r"договору|договора|тендера|номер|no|дополнительн[а-я]*))*"
)


def _target_name(raw_name: str) -> str:
    return re.sub(r"[\W_]+", " ", (raw_name or "").lower().replace("ё", "е")).strip()

def _archive_group(raw_name: str) -> tuple[str | None, bool]:
    """Group the existing ZIP/RAR formats, including all volumes."""
    name = PurePath((raw_name or "").replace("\\", "/")).name.lower()
    match = re.fullmatch(r"(.+)\.part(\d+)\.rar", name)
    if match:
        stem = re.sub(r"\b\u0447\u0430\u0441\u0442\u044c\s*\d+\b", "\u0447\u0430\u0441\u0442\u044c", match[1])
        return "rar-part:" + stem, int(match[2]) == 1
    match = re.fullmatch(r"(.+)\.r(\d\d)", name)
    if match:
        return "rar:" + match[1], int(match[2]) == 0
    if name.endswith(".rar"):
        return "rar:" + name[:-4], True
    match = re.fullmatch(r"(.+)\.z(\d{2,})", name)
    if match:
        return "zip:" + match[1], False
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
    if (not isinstance(acquire, list) or not isinstance(retain, list)
            or (not acquire and not retain)):
        raise ValueError("recovery requires acquisition or verified retained references")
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
    result = {"version": "STAGE4_RECOVERY_V1", "manifest_sha256": plan["manifest_sha256"],
              "original_queue_id": plan["original_queue_id"],
              "acquire": [{"source_document_id": sid, "physical_download_key": key}
                          for sid, key in sorted(pairs)],
              "retain": sorted(clean_retained, key=lambda item: item["file_id"])}
    retry_of = plan.get("retry_of_queue_id")
    retry_manifest = plan.get("retry_of_manifest_sha256")
    continue_from = plan.get("continue_from_queue_id")
    continue_manifest = plan.get("continue_from_manifest_sha256")
    if retry_of is not None and continue_from is not None:
        raise ValueError("recovery cannot retry and continue from predecessors together")
    if retry_of is not None:
        if not positive(retry_of):
            raise ValueError("invalid failed recovery predecessor")
        result["retry_of_queue_id"] = retry_of
        if retry_manifest is not None:
            if not isinstance(retry_manifest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", retry_manifest):
                raise ValueError("invalid failed recovery predecessor manifest")
            result["retry_of_manifest_sha256"] = retry_manifest.lower()
    elif retry_manifest is not None:
        raise ValueError("retry predecessor manifest requires retry_of_queue_id")
    if continue_from is not None:
        if not positive(continue_from) or not isinstance(continue_manifest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", continue_manifest):
            raise ValueError("completed recovery continuation requires queue id and manifest")
        result["continue_from_queue_id"] = continue_from
        result["continue_from_manifest_sha256"] = continue_manifest.lower()
    elif continue_manifest is not None:
        raise ValueError("continuation manifest requires continue_from_queue_id")
    return result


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

    def select_target_links(self, links: list[Any], context: RoutingContext, *, recovery=None,
                            include_retained: bool = False):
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
            if not raw_name.strip():
                raw_name = PurePath(str(item[0]).split("?", 1)[0].replace("\\", "/")).name
            name = _target_name(raw_name)
            group, entry = _archive_group(raw_name)
            estimate = self._has_any(name, _ESTIMATE_TARGET)
            quantity = self._has_any(name, _QUANTITY_TARGET)
            spec = self._has_any(name, _SPEC_TARGET)
            project = self._has_any(name, _PROJECT_TARGET)
            tech = self._has_any(name, _TECH_TARGET)
            suffix = PurePath(raw_name.replace("\\", "/")).suffix.lower()
            stem = _target_name(PurePath(raw_name.replace("\\", "/")).stem)
            native_estimate = suffix == ".gsfx"
            unsupported_archive = suffix in {".7z", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".cab", ".z", ".001"}
            direct = mode == "computer_tz"
            priority = (1 if estimate else 2 if quantity else 3 if spec else
                        4 if project else 5 if tech else None)
            target = priority is not None
            if direct:
                target = spec or tech
            generic_object_document = (
                mode in {"construction_docs", "project_tz"}
                and _GENERIC_DOCUMENT_NAME.fullmatch(stem) is not None
                and (not suffix or suffix in _SUPPORTED_DOCUMENT_EXTENSIONS)
            )
            if generic_object_document and not direct and not target:
                # Keep opaque but supported attachments in the object/project
                # contour. Specific files retain higher priority.
                target, priority = True, 6
            reason = (
                "ESTIMATE" if estimate else "QUANTITY_OR_DEFECT_STATEMENT" if quantity else
                "SPECIFICATION" if spec else "PROJECT_DOCUMENTATION" if project else
                "TECHNICAL_REQUIREMENT" if tech else
                "GENERIC_OBJECT_PROJECT_DOCUMENT" if generic_object_document else None
            )
            if native_estimate:
                target, reason, priority = True, "NATIVE_ESTIMATE_GSFX", 1
            if unsupported_archive:
                target, reason, priority = False, "UNSUPPORTED_ARCHIVE_FORMAT", None
            elif (not group and target and suffix not in _SUPPORTED_DOCUMENT_EXTENSIONS
                  and not native_estimate and not (generic_object_document and not suffix)):
                target, reason, priority = False, "UNSUPPORTED_DOCUMENT_FORMAT", None
            row = dict(link=item, group=group, entry=entry, target=target,
                       tech=tech, unsupported_archive=unsupported_archive,
                       priority=priority,
                       review_required=not bool(raw_name.strip()) or
                           (not PurePath(raw_name.replace("\\", "/")).suffix
                            and not generic_object_document),
                       reason=reason if target or unsupported_archive or reason == "UNSUPPORTED_DOCUMENT_FORMAT" else None)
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
                reason = (r["reason"] if r["reason"] else
                          "NO_NAME_OR_EXTENSION_REVIEW" if r["review_required"] else
                          "NO_TARGET_NAME_SIGNAL")
            if take:
                selected.append(item)
            decisions.append({
                "source_document_id": item[2] if len(item) > 2 else None,
                "physical_download_key": item[3] if len(item) > 3 else None,
                "url_sha256": hashlib.sha256(str(item[0]).encode("utf-8")).hexdigest(),
                "file_name": item[1],
                "decision": "SELECTED" if take else "DEFERRED",
                "reason": reason,
                "priority": r["priority"],
            })
        plan = {
            "policy_version": TARGET_SELECTION_VERSION,
            "routing_mode": mode,
            "eligible_link_count": len(links),
            "selected_link_count": len(selected),
            "deferred_link_count": len(links) - len(selected),
            "selection_scope": "TARGETED_NOT_EXHAUSTIVE",
            "review_required": not selected and bool(links) or any(
                d["reason"] in ("ARCHIVE_ENTRY_MISSING", "UNSUPPORTED_ARCHIVE_FORMAT",
                                "UNSUPPORTED_DOCUMENT_FORMAT", "NO_NAME_OR_EXTENSION_REVIEW")
                for d in decisions),
            "decisions": decisions,
        }
        if recovery is not None:
            # The approved manifest is authoritative for acquisition scope.
            # Pass ALL source-eligible links, not only the name-selected subset.
            return self.select_recovery_links([row["link"] for row in rows], plan, recovery,
                                              include_retained=include_retained)
        return selected, plan

    def select_recovery_links(self, eligible: list[Any], selection: dict, recovery: dict,
                              *, include_retained: bool = False):
        """Select exact approved V5 identities from the source-eligible population.

        Only NO_TARGET_NAME_SIGNAL may be overridden. Unsupported archive
        formats and missing entries still fail closed; the upstream source
        skip list is unchanged. No additions outside the manifest.
        """
        recovery = normalize_stage4_recovery(recovery)
        wanted = {(x["source_document_id"], x["physical_download_key"])
                  for x in recovery["acquire"]}
        retained = {(x["source_document_id"], x["physical_download_key"]): x
                    for x in recovery["retain"]}
        scoped = wanted | set(retained)
        found = {}
        rar_groups = {}
        zip_groups = {}
        for item in eligible:
            if len(item) < 4:
                raise ValueError("live target selection lacks source identity")
            pair = (item[2], item[3])
            if pair in scoped:
                if pair in found:
                    raise ValueError("ambiguous recovery source identity")
                found[pair] = item
            group, entry = _archive_group(str(item[1] or ""))
            if group and group.startswith("rar"):
                rar_groups.setdefault(group, []).append((pair, entry, str(item[1] or "").lower()))
            elif group and group.startswith("zip:"):
                zip_groups.setdefault(group, []).append((pair, entry, str(item[1] or "").lower()))
        if set(found) != scoped:
            raise ValueError("approved recovery identity missing from current eligible source links")
        for members in rar_groups.values():
            if any(pair in scoped for pair, _, _ in members):
                # Same-name standalone .rar documents are separate physical sources.
                # V5 identity and storage isolate them. A numbered .rNN companion is
                # required before treating same-stem files as one multipart set.
                names = [name for _, _, name in members]
                has_numbered_volume = any(re.search(r"\.r\d\d$", name) for name in names)
                has_part_volume = any(re.search(r"\.part\d+\.rar$", name) for name in names)
                if (not has_numbered_volume and not has_part_volume
                        and all(name.endswith(".rar") for name in names)):
                    continue
                if (not all(pair in scoped for pair, _, _ in members)
                        or sum(entry for _, entry, _ in members) != 1
                        or len(set(names)) != len(members)):
                    raise ValueError("recovery RAR set is split or ambiguous")
                numbers = []
                for _, _, name in members:
                    match = re.search(r"\.part(\d+)\.rar$|\.r(\d\d)$", name)
                    if match:
                        numbers.append(int(match.group(1) or match.group(2)))
                if numbers:
                    start = 1 if any(".part" in name and name.endswith(".rar") for _, _, name in members) else 0
                    if sorted(numbers) != list(range(start, max(numbers) + 1)):
                        raise ValueError("recovery RAR set has missing volume numbers")
        for members in zip_groups.values():
            if not any(pair in scoped for pair, _, _ in members):
                continue
            names = [name for _, _, name in members]
            numbers = [int(match.group(1)) for name in names
                       if (match := re.search(r"\.z(\d{2,})$", name))]
            if not numbers:
                continue
            if (not all(pair in scoped for pair, _, _ in members)
                    or sum(entry for _, entry, _ in members) != 1
                    or len(set(names)) != len(members)
                    or sorted(numbers) != list(range(1, max(numbers) + 1))):
                raise ValueError("recovery split ZIP set is split or missing volumes")
        decisions, proven = [], set()
        for decision in selection["decisions"]:
            item = dict(decision)
            pair = (item["source_document_id"], item["physical_download_key"])
            if pair in scoped:
                if pair in proven:
                    raise ValueError("duplicate recovery selection evidence")
                if item["decision"] != "SELECTED" and item["reason"] != "NO_TARGET_NAME_SIGNAL":
                    raise ValueError("approved recovery source blocked by non-name selection rule")
                item["original_decision"] = item["decision"]
                item["original_reason"] = item["reason"]
                item.update(decision="SELECTED", reason=("APPROVED_EXACT_RECOVERY_REUSE"
                    if pair in retained else "APPROVED_EXACT_RECOVERY"))
                proven.add(pair)
            else:
                item.update(decision="DEFERRED", reason="OUTSIDE_APPROVED_RECOVERY")
            decisions.append(item)
        if proven != scoped:
            raise ValueError("recovery selection evidence incomplete")
        result = dict(selection, selection_scope="EXACT_SUPPLEMENTAL_RECOVERY",
                      selected_link_count=len(found),
                      deferred_link_count=selection["eligible_link_count"] - len(found),
                      review_required=False, stage4_recovery=recovery, decisions=decisions)
        acquired = [item for item in eligible if (item[2], item[3]) in wanted]
        if include_retained:
            retained_links = [dict(retained[(item[2], item[3])], link=item)
                              for item in eligible if (item[2], item[3]) in retained]
            return acquired, result, retained_links
        if retained:
            raise ValueError("retained recovery artifacts require include_retained=True")
        return acquired, result

    def _score_name(self, mode: str, raw_name: str) -> int:
        name = _target_name(raw_name)
        # Priority orders all positively selected documents; it never truncates
        # the selection. Project archives remain eligible with opaque names.
        if self._has_any(name, _ESTIMATE_TARGET) or str(raw_name).lower().endswith(".gsfx"):
            return 500
        if self._has_any(name, _QUANTITY_TARGET):
            return 400
        if self._has_any(name, _SPEC_TARGET):
            return 300
        if self._has_any(name, _PROJECT_TARGET):
            return 200
        if self._has_any(name, _TECH_TARGET):
            return 100
        if _archive_group(raw_name)[0]:
            return 50
        return 0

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
