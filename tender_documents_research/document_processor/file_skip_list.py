"""
Модуль фильтрации бесполезных файлов тендерной документации.

Файлы фильтруются ДО скачивания, чтобы сэкономить время и трафик.
Фильтр работает по:
  1. Точному совпадению имени файла (без расширения) — SKIP_EXACT_NAMES
  2. Совпадению начала имени — SKIP_PREFIXES
  3. Расширению файла — SKIP_EXTENSIONS
  4. Файлам без расширения — skip_no_extension
"""

import json
import hashlib
import os
import re
from pathlib import Path
from typing import Any, List, Optional, Set, Tuple

from utils.logger_config import get_logger

logger = get_logger()

# ----- Встроенный список бесполезных файлов -----

# Точные имена (без расширения), которые нужно пропускать
SKIP_EXACT_NAMES: Set[str] = {
    "информация о контракте",
    "извещение о проведении электронного аукциона",
    "автоматический контроль",
    "!! в_помощь_участникам_закупок",
    "подписи заключивших контракт",
}

# Префиксы имён файлов (без расширения), которые нужно пропускать.
# Совпадение проверяется по началу имени (lower).
SKIP_PREFIXES: List[str] = [
    "печатная форма контракта",
    "печатная форма доп. соглашения",
    "печатная форма электронного контракта",
    "контракт с учетом доп. соглашений",
    "доп. соглашение",
    "электронный контракт",
    "результат контроля",
    "положительный результат контроля",
    "control99",
]

# Расширения файлов, которые точно не содержат полезных данных
# (контракты xml ЕИС, подписи, изображения печатей)
SKIP_EXTENSIONS: Set[str] = {
    ".xml",
    ".sig",
    ".p7s",
}


def _load_custom_skip_list() -> Optional[dict]:
    """Загружает дополнительные правила из skip_files.json, если он есть."""
    path_env = os.getenv("SKIP_FILES_JSON")
    candidates = []
    if path_env:
        candidates.append(Path(path_env))
    candidates.append(Path("skip_files.json"))

    for path in candidates:
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception as e:
            logger.warning(f"Ошибка загрузки skip-list из {path}: {e}")
    return None


def _build_skip_sets():
    """Собирает финальные множества из встроенных + пользовательских правил."""
    exact = set(SKIP_EXACT_NAMES)
    prefixes = list(SKIP_PREFIXES)
    extensions = set(SKIP_EXTENSIONS)

    custom = _load_custom_skip_list()
    if custom:
        for name in custom.get("exact_names", []):
            if isinstance(name, str):
                exact.add(name.lower().strip())
        for prefix in custom.get("prefixes", []):
            if isinstance(prefix, str):
                prefixes.append(prefix.lower().strip())
        for ext in custom.get("extensions", []):
            if isinstance(ext, str):
                ext = ext.strip().lower()
                if not ext.startswith("."):
                    ext = "." + ext
                extensions.add(ext)

    return exact, prefixes, extensions


# Инициализация при импорте
_EXACT, _PREFIXES, _EXTENSIONS = _build_skip_sets()


def skip_reason(file_name: Optional[str]) -> Optional[dict]:
    """Return a stable audit reason for definitive filename-only exclusions."""
    if not file_name or not file_name.strip():
        return None
    name = file_name.strip()
    path = Path(name)
    ext = path.suffix.lower()
    stem = path.stem.lower().strip()
    if not ext:
        return None
    if ext in {".sig", ".p7s"}:
        return {"reason": "SIGNATURE_SIDECAR", "rule": ext}
    if stem in _EXACT:
        return {"reason": "SKIP_EXACT_NAME", "rule": stem}
    for prefix in _PREFIXES:
        if stem.startswith(prefix):
            return {"reason": "SKIP_NAME_PREFIX", "rule": prefix}
    return None


def should_skip_file(file_name: Optional[str]) -> bool:
    """Return whether a file matches an existing definitive skip-list rule."""
    return skip_reason(file_name) is not None

def filter_links(
    links: List[Any], *, include_decisions: bool = False,
) -> Tuple[List[Any], int] | Tuple[List[Any], int, List[dict]]:
    """
    Фильтрует список ссылок, убирая бесполезные файлы.

    :param links: Список кортежей, содержащих file_name на 2-й позиции
    :return: (отфильтрованный список, количество пропущенных)
    """
    filtered = []
    decisions = []
    for link in links:
        file_name = link[1]
        reason = skip_reason(file_name)
        if reason:
            decisions.append({
                "source_document_id": link[2] if len(link) > 2 else None,
                "physical_download_key": link[3] if len(link) > 3 else None,
                "file_name": file_name,
                "url_sha256": hashlib.sha256(str(link[0]).encode("utf-8")).hexdigest(),
                "decision": "DEFERRED",
                **reason,
            })
        else:
            filtered.append(link)
    if include_decisions:
        return filtered, len(decisions), decisions
    return filtered, len(decisions)
