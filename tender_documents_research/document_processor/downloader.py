import os
import hashlib
import zipfile
import re
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Optional, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

from database_work.database_connection import DatabaseManager
from utils.logger_config import get_logger

from .http_client import HttpFileClient
from .concurrency_manager import DownloadCoordinator
from .archive_extractor import ArchiveExtractor
from .yandex_client import YandexDiskClient
from .file_skip_list import filter_links
from .resume_constants import STATUS_COMPLETED, STATUS_PENDING_RESUME, STATUS_PROCESSING
from .registry_contract_locator import RegistryContractLocator
from .documentation_links_loader import DocumentationLinksLoader
from .registry_tables import links_table_for_source
from .document_routing import DocumentRouter, RoutingContext

@dataclass
class DownloadFailure:
    source_link_id: Optional[int]
    source_url: str
    url_hash: str
    error_class: str
    http_status: Optional[int]
    error_message: str
    latency_ms: int

@dataclass
class DownloadBatchResult:
    source_links_count: int
    attempted_count: int
    downloaded_count: int
    skipped_count: int
    failed_count: int
    files: List[Path]
    failures: List[DownloadFailure]
    metrics: dict = None

    @property
    def transient_failed_count(self) -> int:
        return sum(1 for f in self.failures if f.error_class == "TRANSIENT")

    @property
    def permanent_failed_count(self) -> int:
        return sum(1 for f in self.failures if f.error_class == "PERMANENT")


class Downloader:
    """
    Главный класс-оркестратор для скачивания и распаковки файлов тендеров.
    Делегирует работу профильным клиентам.
    """
    def __init__(self, base_dir: Optional[Path] = None, db: Optional[DatabaseManager] = None, db_alias: str = "tender_monitor", state_repo=None):
        self.base_dir = base_dir or Path("downloads")
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.approved_storage_root = self._resolve_approved_storage_root()

        if db is None:
            db_configs = {
                "tender_monitor": {
                    "host": os.getenv("DB_HOST_TENDER"),
                    "name": os.getenv("DB_DATABASE_TENDER"),
                    "user": os.getenv("DB_USER_TENDER"),
                    "password": os.getenv("DB_PASSWORD_TENDER"),
                    "port": os.getenv("DB_PORT_TENDER"),
                }
            }
            db = DatabaseManager(db_configs)

        self.db = db
        self.db_alias = db_alias
        self.logger = get_logger()

        # Инициализация подмодулей
        proxy_url = os.getenv("DOCUMENT_PROXY_URL")
        proxy_mode = os.getenv("DOCUMENT_PROXY_MODE", "endpoint")
        self.http_client = HttpFileClient(proxy_url, proxy_mode, self.logger)

        self.archive_extractor = ArchiveExtractor(self.logger)

        yandex_token = os.getenv("YANDEX_DISK_TOKEN")
        yandex_webdav_user = os.getenv("YANDEX_DISK_WEBDAV_USER")
        yandex_webdav_password = os.getenv("YANDEX_DISK_WEBDAV_PASSWORD")
        yandex_path_template = os.getenv("YANDEX_DISK_PATH_TEMPLATE", "{base}/{registry_type}/{contract_number}")
        self.yandex_client = YandexDiskClient(
            yandex_token, yandex_webdav_user, yandex_webdav_password,
            yandex_path_template, self.logger, self.http_client
        )

        self.state_repo = state_repo
        self.contract_locator = RegistryContractLocator(self.db, self.db_alias, self.logger)
        self.links_loader = DocumentationLinksLoader(
            self.db, self.db_alias,
            physical_identity_v5=(getattr(state_repo, 'pipeline_generation', None)
                                  == 'S13_V5_PHYSICAL_IDENTITY'
                                  and getattr(state_repo, 'strict_download_identity', False) is True),
        )
        self.document_router = DocumentRouter()
        self.download_coordinator = DownloadCoordinator(self.db_alias)
        # Bind the existing EIS boundary without taking a second concurrency slot.
        request_guard = getattr(self.download_coordinator, "request_guard", None)
        if callable(request_guard):
            self.http_client.set_request_gate(request_guard)

    def _resolve_approved_storage_root(self) -> Optional[Path]:
        if os.getenv("PROCESSING_BACKEND") not in ("S13_V2", "S13_V4"):
            return None
        raw = os.getenv("DOCUMENT_STORAGE_ROOT")
        if not raw:
            raise RuntimeError("S13_V2 requires DOCUMENT_STORAGE_ROOT; refusing /opt downloads fallback")
        root = Path(raw).expanduser().resolve()
        if not root.is_absolute() or not root.exists() or not root.is_dir():
            raise RuntimeError(f"Invalid S13_V2 DOCUMENT_STORAGE_ROOT={root}")
        base = self.base_dir.expanduser().resolve()
        try:
            base.relative_to(root)
        except ValueError as exc:
            raise RuntimeError(f"S13_V2 download base_dir must be under approved storage root: {base} not under {root}") from exc
        return root

    @staticmethod
    def _is_recovery_split_zip_entry(name: str, names: List[str]) -> bool:
        entry = re.fullmatch(r"(.+)\.zip", Path(name).name, re.IGNORECASE)
        if not entry:
            return False
        stem = entry.group(1).casefold()
        return any(
            (volume := re.fullmatch(r"(.+)\.z(\d{2,})", Path(candidate).name, re.IGNORECASE))
            and volume.group(1).casefold() == stem
            for candidate in names
        )

    def _is_reusable_local_path(self, path: Path, *, multipart_volume: bool = False) -> bool:
        if not path.exists() or not path.is_file() or path.stat().st_size <= 0:
            return False
        approved_storage_root = getattr(self, "approved_storage_root", None)
        if approved_storage_root is not None:
            try:
                path.resolve().relative_to(approved_storage_root)
            except ValueError:
                return False
        try:
            multipart_volume = (multipart_volume or self._is_rar_part(path)
                                or bool(re.search(r"\.z\d{2,}$", path.name.lower())))
            valid, reason = self.archive_extractor.validate_source_file(
                path, multipart_volume=multipart_volume)
            if not valid:
                self.logger.warning(f"Saved source file rejected before reuse: {path.name}: {reason}")
            return valid
        except Exception as exc:
            self.logger.warning(f"Saved source file validation failed before reuse: {path.name}: {exc}")
            return False

    def _get_links_with_skip_decisions(self, contract_reg_number: str, table_source: str):
        lookup = self.contract_locator.lookup(contract_reg_number, table_source)
        if not lookup.confirmed_ids:
            self.logger.debug(
                f"???????? {contract_reg_number} ?? ?????? ?? ? ????? ???? ??????? ({lookup.fz_type})"
            )
            return [], []

        links_table = links_table_for_source(table_source)
        result = self.links_loader.load_for_contract(
            links_table,
            contract_reg_number,
            list(lookup.confirmed_ids),
        )
        if lookup.canonical_table:
            self.logger.debug(
                f"???????? {contract_reg_number}: ?????={lookup.canonical_table} "
                f"(id={lookup.canonical_id}), ????={RegistryContractLocator.format_hits_summary(lookup.hits)}"
            )
        self.logger.debug(
            f"???????? ??????: {len(result)} ??? ????????? {contract_reg_number} ?? {links_table}"
        )

        result, skipped, skip_decisions = filter_links(result, include_decisions=True)
        if skipped > 0:
            self.logger.info(f"????????? {skipped} ??????????? ?????? ??? {contract_reg_number} (???????? {len(result)})")
        context = self._load_routing_context(contract_reg_number, table_source)
        prioritized = self.document_router.prioritize_links(result, context)
        decision = self.document_router.detect(context)
        self.logger.info(
            f"??????????? ??????? {contract_reg_number}: mode={decision.mode} reason={decision.reason} title={context.title[:120]}"
        )
        return prioritized, skip_decisions

    def get_links(self, contract_reg_number: str, table_source: str) -> List[Tuple[str, Optional[str]]]:
        """Resolve links, apply the existing skip list, and prioritize retained links."""
        links, _ = self._get_links_with_skip_decisions(contract_reg_number, table_source)
        return links

    def plan_target_download(self, contract_reg_number: str, table_source: str, *, recovery=None,
                             include_retained: bool = False):
        """Read-only plan using the same resolver, skip list and router as stage 4."""
        links, skip_decisions = self._get_links_with_skip_decisions(contract_reg_number, table_source)
        context = self._load_routing_context(contract_reg_number, table_source)
        if recovery is not None:
            if (getattr(self.state_repo, 'pipeline_generation', None) != 'S13_V5_PHYSICAL_IDENTITY'
                    or getattr(self.state_repo, 'strict_download_identity', False) is not True):
                raise RuntimeError('supplemental acquisition requires strict V5 storage')
            recovery_result = self.document_router.select_target_links(
                links, context, recovery=recovery, include_retained=include_retained)
            if include_retained:
                selected, plan, retained = recovery_result
            else:
                selected, plan = recovery_result
                retained = []
        else:
            selected, plan = self.document_router.select_target_links(links, context)
            retained = []
        plan["decisions"].extend(skip_decisions)
        plan["skip_list_excluded_count"] = len(skip_decisions)
        return (selected, plan, retained) if recovery is not None and include_retained else (selected, plan)

    def _load_routing_context(self, contract_reg_number: str, table_source: str) -> RoutingContext:
        sql = f"""
            SELECT
                COALESCE(t.auction_name, '') AS auction_name,
                COALESCE(cco.main_code, cco.sub_code, '') AS okpd_code,
                COALESCE(cco.name, '') AS okpd_name
            FROM {table_source} t
            LEFT JOIN collection_codes_okpd cco ON cco.id = t.okpd_id
            WHERE t.contract_number = %s
            LIMIT 1
        """
        try:
            rows = self.db.execute_query(self.db_alias, sql, (contract_reg_number,), fetch=True) or []
        except Exception as exc:
            self.logger.warning(f"?? ??????? ????????? ???????? ??????? {contract_reg_number}: {exc}")
            rows = []
        if not rows:
            return RoutingContext(title='', okpd_code='', okpd_name='', contour_code='procurement')
        row = rows[0]
        return RoutingContext(
            title=str(row[0] or ''),
            okpd_code=str(row[1] or ''),
            okpd_name=str(row[2] or ''),
            contour_code='procurement',
        )

    @staticmethod
    def build_registry_link(table_source: str, contract_number: str) -> str:
        if "44" in table_source:
            return f"https://zakupki.gov.ru/epz/contract/contractCard/common-info.html?reestrNumber={contract_number}"
        else:
            return f"https://zakupki.gov.ru/223/contract/public/contract/view/general-information.html?regNumber={contract_number}"

    @staticmethod
    def _physical_storage_token(item: Any) -> str:
        url = str(item[0])
        canonical_id = item[2] if len(item) > 2 else None
        physical_key = item[3] if len(item) > 3 else None
        identity = physical_key if physical_key not in (None, "") else canonical_id
        if identity in (None, ""):
            identity = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return hashlib.sha256(str(identity).encode("utf-8")).hexdigest()[:32]

    @staticmethod
    def _rar_group_stem(name: str) -> tuple[str | None, bool]:
        lower = Path(name.replace("\\", "/")).name.lower()
        match = re.fullmatch(r"(.+)\.part(\d+)\.rar", lower)
        if match:
            stem = re.sub(r"\b\u0447\u0430\u0441\u0442\u044c\s*\d+\b", "\u0447\u0430\u0441\u0442\u044c", match.group(1))
            return f"part:{stem}", int(match.group(2)) == 1
        match = re.fullmatch(r"(.+)\.r(\d{2})", lower)
        if match:
            return f"classic:{match.group(1)}", int(match.group(2)) == 0
        if lower.endswith(".rar"):
            return f"classic:{lower[:-4]}", True
        return None, False

    @classmethod
    def _link_storage_dirs(cls, task_dir: Path, links: List[Any]) -> List[Path]:
        """Use physical source identity for files; keep unambiguous RAR volumes together."""
        groups: dict[str, list[Any]] = {}
        for item in links:
            stem, _ = cls._rar_group_stem(str(item[1] or ""))
            if stem:
                groups.setdefault(stem, []).append(item)
        shared_group_token = {}
        for stem, members in groups.items():
            entries = [item for item in members if cls._rar_group_stem(str(item[1] or ""))[1]]
            if len(entries) == 1:
                shared_group_token[stem] = cls._physical_storage_token(entries[0])
        result = []
        for item in links:
            name = str(item[1] or "")
            stem, _ = cls._rar_group_stem(name)
            token = shared_group_token.get(stem) if stem else None
            token = token or cls._physical_storage_token(item)
            result.append(task_dir / "sources" / token)
        return result

    @staticmethod
    def _child_url_hash(parent_url_hash: str, child_path: Path, task_dir: Path,
                        logical_member_path: Optional[str] = None) -> str:
        """Give extracted members stable identities without pretending they have URLs."""
        relative = logical_member_path or child_path.relative_to(task_dir).as_posix()
        material = f"{parent_url_hash}\0{relative}".encode("utf-8")
        return hashlib.sha256(material).hexdigest()

    def download_and_extract_legacy(self, task_id: int, links: List[Tuple[str, Optional[str]]], registry_type: Optional[str] = None, contract_number: Optional[str] = None, table_source: Optional[str] = None) -> List[Path]:
        res = self.download_and_extract(task_id, links, registry_type, contract_number, table_source)
        return res.files

    def download_and_extract(
        self,
        task_id: int,
        links: List[Any],
        registry_type: Optional[str] = None,
        contract_number: Optional[str] = None,
        table_source: Optional[str] = None,
        procurement_id: Optional[int] = None,
        source_id: Optional[int] = None,
        retained_artifacts: Optional[List[dict]] = None,
    ) -> DownloadBatchResult:
        task_dir = self.base_dir / str(task_id)
        task_dir.mkdir(parents=True, exist_ok=True)

        try:
            max_links = int(os.getenv("DOCUMENT_MAX_LINKS", "0"))
        except Exception:
            max_links = 0
        effective_links = links[:max_links] if max_links and max_links > 0 else links
        self.logger.info(f"[{task_id}] Начинаю скачивание {len(effective_links)} ссылок")

        raw_files: List[Path] = []
        failures: List[DownloadFailure] = []
        retained_by_path = {}
        remote_dir, safe_prefix = self.yandex_client.build_remote_dir_and_prefix(registry_type, contract_number, None)

        resolved_source_id: Optional[int] = source_id
        if resolved_source_id is None and table_source and contract_number:
            resolved_source_id = self.contract_locator.resolve_tender_id(contract_number, table_source)
        # S13_V2 queue procurement_id is the local processing identity.
        # The registry/native tender id belongs in document_files.source_id.
        tender_id: Optional[int] = procurement_id if procurement_id is not None else resolved_source_id

        try:
            max_workers = int(os.getenv("DOWNLOAD_PARALLEL", "4"))
        except ValueError:
            max_workers = 4

        file_identity_map = {}
        source_dirs = self._link_storage_dirs(task_dir, effective_links)
        recovery_names = [str(item[1] or "") for item in effective_links]
        recovery_names.extend(str(item["link"][1] or "") for item in (retained_artifacts or []))

        # Этап 1: скачиваем ВСЕ файлы (без распаковки) в каталог физического источника.
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for item, source_dir in zip(effective_links, source_dirs):
                url = item[0]
                db_file_name = item[1]
                canonical_id = item[2] if len(item) > 2 else None
                phys_key = item[3] if len(item) > 3 else None

                futures.append((executor.submit(
                    self._process_single_link,
                    task_id, source_dir, url, db_file_name,
                    tender_id, table_source, remote_dir, safe_prefix, resolved_source_id,
                    canonical_id, phys_key,
                    self._is_recovery_split_zip_entry(str(db_file_name or ""), recovery_names)
                ), url))

            for future, source_url in futures:
                try:
                    result_files, failure, canonical_id, phys_key, u_hash = future.result()
                    if result_files:
                        raw_files.extend(result_files)
                        for f_path in result_files:
                            file_identity_map[str(f_path)] = (canonical_id, phys_key, u_hash, source_url)
                    if failure:
                        failures.append(failure)
                except Exception as exc:
                    self.logger.error(f"[{task_id}] Ошибка при параллельном скачивании файла: {exc}", exc_info=True)
                    failures.append(DownloadFailure(
                        source_link_id=None, source_url=source_url,
                        url_hash=hashlib.sha256(source_url.encode("utf-8")).hexdigest(),
                        error_class="UNKNOWN", http_status=None,
                        error_message=f"{type(exc).__name__}: {exc}", latency_ms=0))

        self.logger.info(f"[{task_id}] Скачано {len(raw_files)} файлов. Начинаю распаковку архивов...")

        # Этап 2: каждый архив распаковывается в собственный каталог вложений.
        files: List[Path] = []
        extracted_paths: List[Path] = []
        for retained in retained_artifacts or []:
            link = retained["link"]
            url, name, source_doc_id, physical_key = link[:4]
            file_id = retained["file_id"]
            url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()
            status_row = self.state_repo.get_file_status(
                tender_id, table_source, str(name or ""), url_hash,
                physical_key, source_doc_id, file_id=file_id)
            if (retained.get("pipeline_generation") != getattr(self.state_repo, "pipeline_generation", None)
                    or status_row[0] not in ("FAILED", "COMPLETED")
                    or status_row[2] != physical_key or status_row[3] is not False
                    or status_row[4] != source_doc_id or len(status_row) < 6
                    or status_row[5] != url_hash):
                raise RuntimeError("retained V5 identity/status no longer matches approved manifest")
            retained_path = Path(status_row[1] or "")
            retained_is_split_entry = self._is_recovery_split_zip_entry(
                str(name or ""), recovery_names)
            if not self._is_reusable_local_path(
                    retained_path, multipart_volume=retained_is_split_entry):
                raise RuntimeError("retained V5 artifact path or content is not reusable")
            digest = hashlib.sha256()
            with retained_path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            if digest.hexdigest() != retained["sha256"]:
                raise RuntimeError("retained V5 artifact checksum mismatch")
            raw_files.append(retained_path)
            file_identity_map[str(retained_path)] = (source_doc_id, physical_key, url_hash, url)
            retained_by_path[retained_path] = {**retained, "expected_local_path": str(retained_path)}

        # Separate source IDs retain separate V5 paths. For duplicate multipart
        # RAR sets, expose checksum-proven identical volumes to each extraction
        # in a temporary directory instead of merging source files.
        verified_rar_groups = self._verified_duplicate_multipart_rar_groups(raw_files)
        recovery_rar_groups = self._verified_recovery_multipart_rar_groups(raw_files)
        recovery_zip_groups = self._verified_recovery_multipart_zip_groups(raw_files)
        recovery_zip_volumes = {
            volume for entry, volumes in recovery_zip_groups.items() for volume in volumes if volume != entry
        }
        for f in raw_files:
            canonical_id, phys_key, u_hash, parent_url = file_identity_map.get(str(f), (None, None, None, None))
            parent_identity = {}
            strict_identity = getattr(self.state_repo, "strict_download_identity", False) is True
            if self.archive_extractor.is_archive(f):
                if strict_identity and tender_id is not None and table_source:
                    parent_identity = {"file_id": self.state_repo.ensure_download_file(
                        task_id, tender_id, table_source, parent_url, u_hash, f.name,
                        source_id=resolved_source_id, canonical_source_document_id=canonical_id,
                        physical_download_key=phys_key)}
                extraction_dir = f.parent / "extracted"
                extraction_dir.mkdir(parents=True, exist_ok=True)
                extraction_source = f
                temporary_group = None
                try:
                    companions = (recovery_rar_groups.get(f) or verified_rar_groups.get(f)
                                  or recovery_zip_groups.get(f))
                    if companions:
                        temporary_group = tempfile.TemporaryDirectory(prefix=".archive-verified-", dir=str(f.parent))
                        group_dir = Path(temporary_group.name)
                        for volume in companions:
                            temp_name = self._recovery_rar_temp_name(f.name, volume.name)
                            shutil.copy2(volume, group_dir / temp_name)
                        extraction_source = group_dir / self._recovery_rar_temp_name(f.name, f.name)
                    extracted = self.archive_extractor.extract_recursive(
                        extraction_source, extraction_dir, **({"isolate_nested": True} if strict_identity else {}))
                except (ValueError, OSError, zipfile.BadZipFile) as exc:
                    self.logger.error(f"[{task_id}] Archive extraction failed: {f.name}: {exc}")
                    extracted = []
                finally:
                    if temporary_group is not None:
                        temporary_group.cleanup()
                if extracted:
                    extracted_paths.extend(extracted)
                    self.logger.info(f"[{task_id}] Распаковано из {f.name}: {len(extracted)} файлов")
                    if tender_id is not None and table_source and self.state_repo:
                        if f in retained_by_path:
                            retained = retained_by_path[f]
                            self.state_repo.promote_verified_existing(
                                tender_id, f.name, local_path=f, file_id=retained["file_id"],
                                canonical_source_document_id=retained["source_document_id"],
                                physical_download_key=retained["physical_download_key"],
                                url_hash=file_identity_map[str(f)][2],
                                expected_local_path=retained["expected_local_path"])
                        else:
                            self.state_repo.finalize_download_status(
                                tender_id, table_source, f.name, u_hash, True, None, local_path=f, **parent_identity
                            )
                        for volume in (companions or [f]):
                            if volume in retained_by_path:
                                retained = retained_by_path[volume]
                                self.state_repo.promote_verified_existing(
                                    tender_id, volume.name, local_path=volume, file_id=retained["file_id"],
                                    canonical_source_document_id=retained["source_document_id"],
                                    physical_download_key=retained["physical_download_key"],
                                    url_hash=file_identity_map[str(volume)][2],
                                    expected_local_path=retained["expected_local_path"])
                        # Записываем mapping для каждого распакованного из архива файла
                        for child in extracted:
                            logical_member_path = self.archive_extractor.original_member_path(child)
                            logical_member_name = self.archive_extractor.original_member_name(child)
                            child_hash = self._child_url_hash(
                                u_hash, child, task_dir, logical_member_path=logical_member_path)
                            child_physical_key = hashlib.sha256(
                                f"{phys_key or u_hash}\0{child_hash}".encode("utf-8")).hexdigest()
                            child_id = self.state_repo.ensure_download_file(
                                task_id, tender_id, table_source, url=parent_url, url_hash=child_hash, file_name=logical_member_name,
                                source_id=resolved_source_id,
                                canonical_source_document_id=None,
                                physical_download_key=child_physical_key
                            )
                            child_identity = {"file_id": child_id} if strict_identity else {}
                            if not child.is_file() or child.stat().st_size <= 0:
                                self.state_repo.finalize_download_status(
                                    tender_id, table_source, logical_member_name, child_hash, False,
                                    "empty archive member", **child_identity)
                                continue
                            self.state_repo.finalize_download_status(
                                tender_id, table_source, logical_member_name, child_hash, True, None, local_path=child,
                                **child_identity
                            )
                            files.append(child)
                else:
                    error_message = f"archive extraction failed: {f.name}"
                    self.logger.warning(
                        f"[{task_id}] Распаковка архива не дала файлов: {f.name}"
                    )
                    failures.append(DownloadFailure(
                        source_link_id=None, source_url=parent_url or "",
                        url_hash=u_hash or "", error_class="PERMANENT", http_status=None,
                        error_message=error_message, latency_ms=0))
                    if tender_id is not None and table_source and self.state_repo:
                        self.state_repo.finalize_download_status(
                            tender_id,
                            table_source,
                            f.name,
                            u_hash,
                            False,
                            error_message,
                            **parent_identity,
                        )
            elif self._is_rar_part(f):
                # Части многотомного RAR (.r01, .r02, ...) — пропускаем,
                # они уже были использованы при распаковке .rar/.r00 точки входа
                continue
            else:
                files.append(f)
                if f in retained_by_path:
                    retained = retained_by_path[f]
                    self.state_repo.promote_verified_existing(
                        tender_id, f.name, local_path=f, file_id=retained["file_id"],
                        canonical_source_document_id=retained["source_document_id"],
                        physical_download_key=retained["physical_download_key"],
                        url_hash=file_identity_map[str(f)][2],
                        expected_local_path=retained["expected_local_path"])

        hashes = []
        for child in extracted_paths:
            try:
                digest = hashlib.sha256(child.read_bytes()).hexdigest()
            except OSError:
                continue
            hashes.append(digest)
        source_identities = set()
        archive_count = 0
        for f in raw_files:
            identity = file_identity_map.get(str(f), (None, None, None, None))[1]
            source_identities.add(identity or str(f.resolve()))
            archive_count += int(self.archive_extractor.is_archive(f))
        metrics = {
            "source_downloaded_documents": max(0, len(source_identities) - len(retained_by_path)),
            "reused_source_documents": len(retained_by_path),
            "archives": archive_count,
            "unique_nested_files": len(set(hashes)),
            "repeated_nested_files": max(0, len(hashes) - len(set(hashes))),
            "documents_ready_for_parsing": len(files),
        }
        self.logger.info(f"[{task_id}] Готово. Итого файлов для обработки: {len(files)}")
        return DownloadBatchResult(
            source_links_count=len(links),
            attempted_count=len(effective_links),
            downloaded_count=len(files),
            skipped_count=len(links) - len(effective_links),
            failed_count=len(failures),
            files=files,
            failures=failures,
            metrics=metrics,
        )

    @staticmethod
    def _recovery_rar_temp_name(entry_name: str, volume_name: str) -> str:
        """Present verified recovery volumes under one common RAR basename to unrar."""
        entry = re.fullmatch(r"(.+)\.part\d+\.rar", entry_name, re.IGNORECASE)
        volume = re.fullmatch(r".+(\.part\d+\.rar)", volume_name, re.IGNORECASE)
        if entry and volume:
            return entry.group(1) + volume.group(1)
        return volume_name

    @staticmethod
    def _verified_recovery_multipart_rar_groups(raw_files: List[Path]) -> dict[Path, list[Path]]:
        groups = {}
        for path in raw_files:
            stem, entry = Downloader._rar_group_stem(path.name)
            if stem:
                groups.setdefault(stem, []).append((path, entry))
        result = {}
        for stem, members in groups.items():
            if len(members) < 2:
                continue
            entries = [path for path, entry in members if entry]
            names = [path.name.lower() for path, _ in members]
            if stem.startswith("classic:"):
                companions = [path for path, _ in members if re.search(r"\.r\d{2}$", path.name.lower())]
                # Separate standalone archives can share a basename while retaining
                # different V5 physical identities. Only group classic RAR when a
                # numbered companion proves that the files are one volume set.
                if not companions:
                    continue
            if len(entries) != 1 or len(set(names)) != len(names):
                raise ValueError("recovery multipart RAR set is ambiguous")
            if stem.startswith("part:"):
                numbers = sorted(int(re.search(r"\.part(\d+)\.rar$", path.name, re.I).group(1)) for path,_ in members)
                if numbers != list(range(1,max(numbers)+1)):
                    raise ValueError("recovery multipart RAR set has missing volumes")
            result[entries[0]] = [path for path,_ in members]
        return result

    @staticmethod
    def _verified_recovery_multipart_zip_groups(raw_files: List[Path]) -> dict[Path, list[Path]]:
        """Group a complete retained/acquired split-ZIP set by exact filename stem."""
        groups: dict[str, dict[str, list[tuple[Path, int | None]]]] = {}
        for path in raw_files:
            name = path.name
            volume = re.fullmatch(r"(.+)\.z(\d{2,})", name, re.IGNORECASE)
            entry = re.fullmatch(r"(.+)\.zip", name, re.IGNORECASE)
            if volume:
                stem, number = volume.group(1).casefold(), int(volume.group(2))
                groups.setdefault(stem, {"entries": [], "volumes": []})["volumes"].append((path, number))
            elif entry:
                stem = entry.group(1).casefold()
                groups.setdefault(stem, {"entries": [], "volumes": []})["entries"].append((path, None))

        result: dict[Path, list[Path]] = {}
        for members in groups.values():
            volumes = members["volumes"]
            entries = members["entries"]
            if not volumes or not entries:
                continue
            numbers = sorted(number for _, number in volumes if number is not None)
            if (len(entries) != 1 or len(numbers) != len(volumes)
                    or len(set(numbers)) != len(numbers)):
                raise ValueError("recovery multipart ZIP set is ambiguous")
            if numbers != list(range(1, max(numbers) + 1)):
                raise ValueError("recovery multipart ZIP set has missing volumes")
            result[entries[0][0]] = [path for path, _ in sorted(volumes, key=lambda item: item[1])] + [entries[0][0]]
        return result

    @staticmethod
    def _verified_duplicate_multipart_rar_groups(raw_files: List[Path]) -> dict[Path, list[Path]]:
        """Return extraction views only when duplicate multipart volumes match by SHA-256."""
        volumes: dict[str, dict[int, list[Path]]] = {}
        pattern = re.compile(r"^(.+)\.part(\d+)\.rar$", re.IGNORECASE)
        for path in raw_files:
            match = pattern.fullmatch(path.name)
            if match:
                stem, number = match.group(1).lower(), int(match.group(2))
                volumes.setdefault(stem, {}).setdefault(number, []).append(path)

        result: dict[Path, list[Path]] = {}
        for by_number in volumes.values():
            entries = by_number.get(1, [])
            if len(entries) < 2 or sorted(by_number) != list(range(1, max(by_number) + 1)):
                continue
            representatives = []
            safe = True
            for number in sorted(by_number):
                members = by_number[number]
                if len(members) < 2:
                    safe = False
                    break
                hashes = set()
                for member in members:
                    digest = hashlib.sha256()
                    try:
                        with member.open("rb") as stream:
                            for block in iter(lambda: stream.read(1024 * 1024), b""):
                                digest.update(block)
                    except OSError:
                        safe = False
                        break
                    hashes.add(digest.hexdigest())
                if not safe or len(hashes) != 1:
                    safe = False
                    break
                representatives.append(members[0])
            if safe:
                for entry in entries:
                    result[entry] = representatives
        return result

    @staticmethod
    def _is_rar_part(path: Path) -> bool:
        """Возвращает True для частей многотомного RAR (.r00-.r99, .partN.rar), кроме .rar и .part1.rar"""
        import re
        suffix = path.suffix.lower()
        name = path.name.lower()

        # Старый формат (.r01, .r02...)
        if re.match(r'^\.r\d{2,}$', suffix):
            return True

        # Новый формат (.partN.rar)
        if ".part" in name and name.endswith(".rar"):
            # Если это .part1.rar (или part01.rar), то это НЕ "часть" в контексте пропуска, а точка входа
            is_entry = bool(re.search(r'\.part0*1\.rar$', name))
            return not is_entry

        return False

    @staticmethod
    def _bounded_local_filename(name: str, max_bytes: int = 180) -> str:
        """Keep the on-disk component portable while preserving extension and identity metadata."""
        import hashlib
        cleaned = str(name or "unknown_file")
        if len(cleaned.encode("utf-8")) <= max_bytes:
            return cleaned

        lower = cleaned.lower()
        multipart = re.search(r"(\.part0*\d+\.rar)$", lower)
        rar_volume = re.search(r"(\.r\d{2,})$", lower)
        suffix_len = len(multipart.group(1)) if multipart else (len(rar_volume.group(1)) if rar_volume else 0)
        if not suffix_len:
            suffix = Path(cleaned).suffix
            suffix_len = len(suffix) if len(suffix.encode("utf-8")) <= 24 else 0
        stem = cleaned[:-suffix_len] if suffix_len else cleaned
        suffix_text = cleaned[-suffix_len:] if suffix_len else ""
        digest = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:12]
        trailer = f"_{digest}{suffix_text}"
        budget = max_bytes - len(trailer.encode("utf-8"))
        if budget < 1:
            raise ValueError("max_bytes is too small for a stable local filename")
        prefix_chars = []
        used = 0
        for char in stem:
            width = len(char.encode("utf-8"))
            if used + width > budget:
                break
            prefix_chars.append(char)
            used += width
        return "".join(prefix_chars).rstrip(" ._") + trailer

    def _process_single_link(self, task_id: int, task_dir: Path, url: str, db_file_name: Optional[str],
                             tender_id: Optional[int], table_source: Optional[str],
                             remote_dir: Optional[str], safe_prefix: Optional[str],
                             source_id: Optional[int] = None,
                             canonical_source_document_id: Optional[int] = None,
                             physical_download_key: Optional[str] = None,
                             recovery_split_zip_entry: bool = False) -> Tuple[List[Path], Optional[DownloadFailure], Optional[int], Optional[str], Optional[str]]:
        # V5 passes an isolated directory for each physical source. The HTTP client
        # writes directly into it, so create it before the request can complete.
        task_dir.mkdir(parents=True, exist_ok=True)
        self.logger.debug(f"[{task_id}] Обработка ссылки: {url} (имя из БД: {db_file_name})")

        url_derived_name = self.http_client.sanitize_name(self.http_client.predict_filename(url))
        safe_predicted = self.http_client.sanitize_name(db_file_name) if db_file_name else url_derived_name
        local_filename = self._bounded_local_filename(safe_predicted)

        import hashlib
        url_hash = hashlib.sha256(url.encode('utf-8')).hexdigest()

        identity = {}
        strict_identity = getattr(self.state_repo, "strict_download_identity", False) is True
        if tender_id is not None and table_source and self.state_repo:
            registered_id = self.state_repo.ensure_download_file(
                task_id, tender_id, table_source, url, url_hash, safe_predicted, source_id=source_id,
                canonical_source_document_id=canonical_source_document_id,
                physical_download_key=physical_download_key
            )
            if strict_identity:
                identity = {"file_id": registered_id}
                status_row = self.state_repo.get_file_status(tender_id, table_source, safe_predicted, url_hash, **identity)
            else:
                status_row = self.state_repo.get_file_status(tender_id, table_source, safe_predicted, url_hash, physical_download_key, source_id)
            current_status = status_row[0] if status_row else None

            # S13_V2 uses UPPERCASE, Legacy uses lowercase for processing. Normalize here for checks.
            check_status = current_status.upper() if current_status else None
            if check_status == "PROCESSING":
                self.logger.info(
                    f"[{task_id}] Файл в processing (возможно завис) — перескачиваю: {safe_predicted}"
                )
                self.state_repo.mark_file_status(
                    tender_id, table_source, safe_predicted, url_hash, current_status, **identity
                )
            if check_status == "COMPLETED":
                if os.getenv("REPROCESS_COMPLETED") != "1":
                    target_path = Path(status_row[1]) if len(status_row) > 1 and status_row[1] else task_dir / local_filename
                    physical_matches = (
                        len(status_row) < 3
                        or status_row[2] == physical_download_key
                        or (not strict_identity and len(status_row) >= 5 and canonical_source_document_id is not None
                            and status_row[4] == canonical_source_document_id)
                    )
                    path_unambiguous = len(status_row) < 4 or not status_row[3]
                    if self._is_reusable_local_path(
                            target_path, multipart_volume=recovery_split_zip_entry) and physical_matches and path_unambiguous:
                        # Reuse an existing durable artifact without another HTTP request,
                        # but relocate a legacy flat path into its physical source directory.
                        if target_path.resolve().parent != task_dir.resolve():
                            task_dir.mkdir(parents=True, exist_ok=True)
                            keyed_path = task_dir / local_filename
                            if target_path.resolve() != keyed_path.resolve():
                                shutil.copy2(target_path, keyed_path)
                            target_path = keyed_path
                        if strict_identity:
                            self.state_repo.finalize_download_status(
                                tender_id, table_source, safe_predicted, url_hash, True, None,
                                local_path=target_path, **identity)
                        self.logger.info(f"[{task_id}] Пропускаю файл (уже обработан и есть локально): {safe_predicted}")
                        self.state_repo.record_download_attempt(
                            task_id,
                            tender_id,
                            url,
                            url_hash,
                            0,
                            "SKIPPED",
                            bytes_received=target_path.stat().st_size,
                            duration_ms=0,
                            **identity,
                        )
                        return [target_path], None, canonical_source_document_id, physical_download_key, url_hash
                    if self._is_reusable_local_path(target_path) and not path_unambiguous:
                        message = "saved path is shared across multiple physical identities; reconciliation required"
                        self.logger.error(f"[{task_id}] {message}: {safe_predicted}")
                        failure = DownloadFailure(
                            source_link_id=None, source_url=url, url_hash=url_hash,
                            error_class="PERMANENT", http_status=None,
                            error_message=message, latency_ms=0)
                        return [], failure, canonical_source_document_id, physical_download_key, url_hash
                    if target_path.exists():
                        self.logger.warning(
                            f"[{task_id}] S13 durable file is outside approved storage root; re-downloading: {target_path}"
                        )
                        self.state_repo.mark_file_status(tender_id, table_source, safe_predicted, url_hash, "PENDING", **identity)
                    else:
                        self.logger.info(f"[{task_id}] Файл в статусе COMPLETED, но локально отсутствует — перескачиваю: {safe_predicted}")
                else:
                    self.logger.info(f"[{task_id}] Файл обработан ранее, но разрешён REPROCESS_COMPLETED=1 — перезапускаю: {safe_predicted}")
                    self.state_repo.mark_file_status(tender_id, table_source, safe_predicted, url_hash, current_status, **identity)
            elif check_status == "PENDING_RESUME":
                self.logger.info(
                    f"[{task_id}] Повторное скачивание файла pending_resume: {safe_predicted}"
                )
                self.state_repo.mark_file_status(tender_id, table_source, safe_predicted, url_hash, current_status, **identity)

        ok_file: Optional[Path] = None
        is_rar_part = self._is_rar_part(Path(local_filename))

        # Keep DB/source metadata unchanged; only the physical path gets a byte-safe basename.
        suggested_name_for_download = local_filename

        validation_error = None
        acquisition_error = None
        for attempt in range(2):
            attempt_number = attempt + 1
            attempt_started_at = datetime.now(timezone.utc)
            attempt_start = time.monotonic()
            self.logger.debug(f"[{task_id}] Скачивание из источника (попытка {attempt_number}/2): {url}")
            local_path = self._download_single(task_dir, url, suggested_name_for_download)
            attempt_finished_at = datetime.now(timezone.utc)
            duration_ms = int((time.monotonic() - attempt_start) * 1000)
            if local_path is None:
                acquisition_error = "HTTP acquisition failed before a document payload was returned (HTML may have been rejected)"
                self.logger.warning(f"[{task_id}] Не удалось скачать: {url}")
                if tender_id is not None and table_source and self.state_repo:
                    self.state_repo.record_download_attempt(
                        task_id,
                        tender_id,
                        url,
                        url_hash,
                        attempt_number,
                        "FAILED",
                        error_class="TRANSIENT" if "zakupki.gov.ru" in url else "PERMANENT",
                        duration_ms=duration_ms,
                        started_at=attempt_started_at,
                        finished_at=attempt_finished_at,
                        **identity,
                    )
                continue

            bytes_received = local_path.stat().st_size if local_path.exists() else None

            multipart_volume = (is_rar_part or recovery_split_zip_entry
                                or bool(re.search(r"\.z\d{2,}$", local_path.name.lower())))
            valid_payload, payload_reason = self.archive_extractor.validate_source_file(
                local_path, multipart_volume=multipart_volume)
            if not valid_payload:
                validation_error = payload_reason
                self.logger.warning(
                    f"[{task_id}] Downloaded payload rejected before SUCCESS: "
                    f"{local_path.name}: {payload_reason}"
                )
                if tender_id is not None and table_source and self.state_repo:
                    self.state_repo.record_download_attempt(
                        task_id,
                        tender_id,
                        url,
                        url_hash,
                        attempt_number,
                        "FAILED",
                        error_class="TRANSIENT",
                        bytes_received=bytes_received,
                        duration_ms=duration_ms,
                        started_at=attempt_started_at,
                        finished_at=attempt_finished_at,
                        **identity,
                    )
                try:
                    local_path.unlink(missing_ok=True)
                except Exception:
                    pass
                continue

            if db_file_name and local_path.name != local_filename and local_path.name == url_derived_name:
                target_path = task_dir / local_filename
                try:
                    local_path.rename(target_path)
                    local_path = target_path
                    self.logger.debug(f"[{task_id}] Файл переименован (URL → безопасное локальное имя)")
                except Exception:
                    pass

            ok_file = local_path
            if tender_id is not None and table_source and self.state_repo:
                self.state_repo.record_download_attempt(
                    task_id,
                    tender_id,
                    url,
                    url_hash,
                    attempt_number,
                    "SUCCESS",
                    bytes_received=ok_file.stat().st_size if ok_file.exists() else bytes_received,
                    duration_ms=duration_ms,
                    started_at=attempt_started_at,
                    finished_at=attempt_finished_at,
                    **identity,
                )
            break

        if not ok_file:
            self.logger.warning(f"[{task_id}] Не удалось получить валидный файл по ссылке: {url}")
            if tender_id is not None and table_source and self.state_repo:
                final_error = validation_error or acquisition_error or "HTTP acquisition failed before archive extraction"
                self.state_repo.finalize_download_status(
                    tender_id, table_source, safe_predicted, url_hash, False, final_error, **identity)
            else:
                final_error = validation_error or acquisition_error or "HTTP acquisition failed before archive extraction"

            failure = DownloadFailure(
                source_link_id=None,
                source_url=url,
                url_hash=url_hash,
                error_class="TRANSIENT" if "zakupki.gov.ru" in url else "PERMANENT",
                http_status=None,
                error_message=final_error,
                latency_ms=0
            )
            return [], failure, canonical_source_document_id, physical_download_key, url_hash

        if tender_id is not None and table_source and self.state_repo:
            self.state_repo.finalize_download_status(
                tender_id, table_source, safe_predicted, url_hash, True, None, ok_file, **identity
            )

        # Возвращаем файл как есть — распаковка будет в download_and_extract
        return [ok_file], None, canonical_source_document_id, physical_download_key, url_hash

    def _download_single(self, task_dir: Path, url: str, suggested_filename: Optional[str] = None) -> Optional[Path]:
        """
        Улучшенное скачивание с приоритетом прямых запросов
        """
        host = self.http_client.extract_host(url) or ""
        is_zakupki_filestore = "zakupki.gov.ru" in host and "/filestore/public/1.0/download/" in url

        # Задержка между запросами
        download_delay = float(os.getenv("DOWNLOAD_DELAY_SECONDS", "2.0"))
        max_retries = max(1, int(os.getenv("MAX_DOWNLOAD_RETRIES", "2")))
        bypass_proxy = os.getenv("BYPASS_PROXY_FOR_LARGE_FILES", "true").lower() == "true"

        proxy_url = os.getenv("DOCUMENT_PROXY_URL")
        proxy_mode = (os.getenv("DOCUMENT_PROXY_MODE") or "endpoint").lower()
        use_reverse_proxy = proxy_mode in ("reverse", "revproxy", "reverse_proxy")
        prefer_proxy = os.getenv("PREFER_STUNNEL_PROXY", "0") == "1" or (
            bool(proxy_url) and use_reverse_proxy
        )

        self.logger.info(f"Скачивание файла: {url}")

        # Если настроен reverse-stunnel — сначала прокси (не нужен DNS zakupki.gov.ru)
        if prefer_proxy and proxy_url:
            path = self.http_client.try_download_with_proxy(task_dir, url, suggested_filename)
            if path:
                self.logger.info(f"✅ Скачивание через прокси успешно: {path.name}")
                return path

        # Стратегия 1: Прямое скачивание (приоритет)
        if not prefer_proxy and (bypass_proxy or is_zakupki_filestore):
            for attempt in range(max_retries):
                try:
                    self.logger.debug(f"Попытка прямого скачивания {attempt + 1}/{max_retries}")
                    with self.download_coordinator.acquire_slot():
                        direct = self.http_client.try_download_direct(task_dir, url, suggested_filename)
                    if direct:
                        file_size = direct.stat().st_size
                        self.logger.info(f"✅ Прямое скачивание успешно: {direct.name} ({file_size} байт)")
                        return direct
                except Exception as e:
                    self.logger.warning(f"Прямое скачивание неуспешно (попытка {attempt + 1}): {e}")

                if attempt < max_retries - 1:
                    time.sleep(download_delay * (attempt + 1))

        # Стратегия 2: Через прокси (только для небольших файлов)
        max_proxy_size = int(os.getenv("MAX_PROXY_FILE_SIZE", "10485760"))

        if prefer_proxy:
            return None

        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            }
            if "zakupki.gov.ru" in url:
                headers["Referer"] = "https://zakupki.gov.ru/"

            verify = self.http_client._get_verify_param()
            head_response = self.http_client.session.head(url, timeout=10, allow_redirects=True, headers=headers, verify=verify)
            content_length = head_response.headers.get("Content-Length")

            if content_length and int(content_length) > max_proxy_size:
                self.logger.info(f"Файл слишком большой для прокси ({content_length} байт), пропускаем прокси")
            else:
                self.logger.debug("Попытка скачивания через прокси")
                with self.download_coordinator.acquire_slot():
                    path = self.http_client.try_download_with_proxy(task_dir, url, suggested_filename)
                if path:
                    self.logger.info(f"✅ Скачивание через прокси успешно: {path.name}")
                    return path
        except Exception as e:
            self.logger.warning(f"Ошибка при скачивании через прокси: {e}")

        # Стратегия 3: HTML страницы и редиректы
        time.sleep(download_delay)
        if url.lower().endswith(".html") or "download.html" in url.lower() or url.split("?", 1)[0].lower().endswith(".html"):
            try:
                self.logger.debug("Попытка обработки HTML страницы")
                html_path = self.http_client.download_html_and_follow(task_dir, url)
                if html_path:
                    self.logger.info(f"✅ HTML обработка успешна: {html_path.name}")
                    return html_path
            except Exception as e:
                self.logger.warning(f"Ошибка обработки HTML: {e}")

        # Стратегия 4: Последняя попытка прямого скачивания
        if not bypass_proxy:  # Если еще не пробовали
            try:
                self.logger.debug("Финальная попытка прямого скачивания")
                with self.download_coordinator.acquire_slot():
                    direct_final = self.http_client.try_download_direct(task_dir, url, suggested_filename)
                if direct_final:
                    self.logger.info(f"✅ Финальное прямое скачивание успешно: {direct_final.name}")
                    return direct_final
            except Exception as e:
                self.logger.warning(f"Финальное прямое скачивание неуспешно: {e}")

        self.logger.error(f"❌ Не удалось скачать файл: {url}")
        return None

    def cleanup(self, task_id: int) -> None:
        try:
            path = self.base_dir / str(task_id)
            if path.exists() and path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
                self.logger.info(f"[{task_id}] Временная папка очищена")
        except Exception:
            pass

    # Делегирование методов для совместимости со старым API (daemon.py использует их)
    def upload_matched_file(self, local_path: Path, registry_type: str, contract_number: str) -> Optional[str]:
        return self.yandex_client.upload_matched_file(local_path, registry_type, contract_number)

    def upload_error_file(self, local_path: Path, registry_type: str, contract_number: str, error_message: str) -> Optional[str]:
        return self.yandex_client.upload_error_file(local_path, registry_type, contract_number, error_message)
