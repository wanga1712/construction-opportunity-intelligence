import hashlib
import re
import shutil
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from typing import List


class ArchiveExtractor:
    """
    Отвечает за распаковку ZIP и RAR архивов.
    Поддерживает многотомные RAR-архивы и рекурсивную распаковку "архив в архиве".
    """
    def __init__(self, logger):
        self.logger = logger
        self._logical_member_paths = {}

    @staticmethod
    def _bounded_component(component: str, max_bytes: int = 220) -> str:
        encoded=component.encode("utf-8")
        if len(encoded) <= max_bytes:
            return component
        suffix=Path(component).suffix
        if len(suffix.encode("utf-8",errors="ignore")) > 24:
            suffix=""
        stem=component[:-len(suffix)] if suffix else component
        digest=hashlib.sha256(encoded).hexdigest()[:20]
        budget=max_bytes-len(suffix.encode("utf-8"))-len(digest)-1
        kept=[]
        used=0
        for char in stem:
            size=len(char.encode("utf-8"))
            if used+size > budget:
                break
            kept.append(char)
            used+=size
        return "".join(kept)+"~"+digest+suffix

    def original_member_path(self, path: Path) -> str:
        return self._logical_member_paths.get(Path(path).resolve(), Path(path).name)

    def original_member_name(self, path: Path) -> str:
        return self.original_member_path(path).rsplit("/",1)[-1]

    def _sanitize_name(self, name: str) -> str:
        """
        Очистка имени файла (копия логики из http_client).
        """
        import os
        if not name:
            return "unknown_file"

        forbidden_chars = [
            "/", "\\", ":", "*", "?", "<", ">", "|", '"',
            "+", "%", "#", "&", "{", "}", "[", "]", "=", ";", ",", "'", "@", "!", "$", "`", "^"
        ]

        cleaned = name
        for char in forbidden_chars:
            cleaned = cleaned.replace(char, "_")

        cleaned = "".join(ch for ch in cleaned if ord(ch) >= 32)
        cleaned = cleaned.replace("(", "_").replace(")", "_").replace("~", "_")

        while "__" in cleaned:
            cleaned = cleaned.replace("__", "_")

        cleaned = cleaned.strip(" ._")

        if not cleaned:
            return "unknown_file"

        if len(cleaned) > 200:
            base, ext = os.path.splitext(cleaned)
            if len(ext) > 10:
                ext = ""
            limit = 200 - len(ext)
            cleaned = base[:limit] + ext

        return cleaned

    def is_archive(self, path: Path) -> bool:
        return self._is_zip(path) or self._is_rar_entry_point(path)

    def validate_source_file(self, path: Path, *, multipart_volume: bool = False) -> tuple[bool, str]:
        """Validate one downloaded source without extracting a secondary volume."""
        from document_processor.file_validator import validate_downloaded_payload
        return validate_downloaded_payload(Path(path), self.logger, multipart_volume=multipart_volume)

    def _is_zip(self, path: Path) -> bool:
        # Recognize by extension so corrupt ZIPs reach extraction diagnostics
        # instead of being silently treated as unsupported ordinary files.
        try:
            return path.suffix.lower() == ".zip"
        except Exception:
            return False

    def _is_rar(self, path: Path) -> bool:
        try:
            return path.suffix.lower() in (".rar", ".r00")
        except Exception:
            return False

    def _is_rar_entry_point(self, path: Path) -> bool:
        """Возвращает True только для первой части многочастного RAR (.rar или .r00).
        Части .r01, .r02 и т.д., а также .part2.rar, .part3.rar — не точки входа."""
        suffix = path.suffix.lower()
        name = path.name.lower()

        # Проверка для нового формата именования WinRAR (.partN.rar)
        if ".part" in name and name.endswith(".rar"):
            # Точкой входа считается только part1.rar (или part01.rar и т.д.)
            import re
            return bool(re.search(r'\.part0*1\.rar$', name))

        return suffix == ".rar" or suffix == ".r00"

    def _extract_zip_and_collect(self, zip_path: Path, dest_dir: Path) -> List[Path]:
        extracted: List[Path] = []
        try:
            with zipfile.ZipFile(str(zip_path), "r") as zf:
                for member in zf.infolist():
                    try:
                        # Нормализуем имя для кириллицы (cp437 → utf-8)
                        try:
                            name = member.filename.encode("cp437").decode("utf-8")
                        except Exception:
                            name = member.filename
                        extracted_path = Path(zf.extract(member, path=str(dest_dir)))
                        if extracted_path.is_file():
                            extracted.append(extracted_path)
                    except Exception as exc:
                        self.logger.warning(
                            f"ZIP member extraction failed in {zip_path.name}: "
                            f"{member.filename}: {exc}",
                            exc_info=True,
                        )
        except Exception as exc:
            self.logger.error(
                f"ZIP extraction failed for {zip_path.name}: {exc}",
                exc_info=True,
            )
            return []
        # Do not delete the canonical durable source archive here.  S13_V2
        # records document_files.local_path for the downloaded source file and
        # that path must survive parser/matcher failures.  Future retention
        # cleanup may remove it explicitly, but extraction is not that owner.
        return extracted

    def _extract_rar_and_collect(self, rar_path: Path, dest_dir: Path, *, include_existing: bool = False) -> List[Path]:
        """Запускает unrar на первой части архива. Остальные части (.r01, .r02...)
        unrar найдёт автоматически если они лежат в той же папке."""
        extracted_before: set = set()
        try:
            extracted_before = {p.resolve() for p in dest_dir.rglob("*") if p.is_file()}
        except Exception:
            pass
        try:
            # unrar uses the single-letter `x` command and `-o+` switch.
            # The previous GNU-style long options are not valid for this CLI.
            cmd = ["unrar", "x", "-o+", "-idq", str(rar_path), str(dest_dir) + "/"]
            result = subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            if result.returncode != 0:
                self.logger.warning(f"unrar вернул ошибку для {rar_path.name}: {result.stderr[:200]}")
                return []
        except Exception as e:
            self.logger.warning(f"unrar недоступен: {e}")
            return []
        try:
            extracted = sorted(
                (p for p in dest_dir.rglob("*") if p.is_file() and (include_existing or p.resolve() not in extracted_before)),
                key=lambda p: p.as_posix(),
            )
        except Exception:
            extracted = []
        # Do not delete the canonical durable source archive here.
        return extracted

    def _is_split_zip_entry(self, archive_path: Path) -> bool:
        pattern = re.compile(re.escape(archive_path.stem) + r"\.z\d{2,}$", re.IGNORECASE)
        return any(pattern.fullmatch(path.name) for path in archive_path.parent.iterdir())

    def _extract_split_zip_and_collect(self, archive_path: Path, member_dir: Path,
                                       logical_prefix: str = "") -> List[Path]:
        """Extract a split ZIP through the installed 7-Zip CLI after safe member checks."""
        import stat

        try:
            with zipfile.ZipFile(archive_path) as zf:
                members = []
                names = set()
                physical_targets = {}
                for member in zf.infolist():
                    try:
                        logical_name = member.filename.encode("cp437").decode("utf-8")
                    except (UnicodeEncodeError, UnicodeDecodeError):
                        logical_name = member.filename
                    name = PurePosixPath(logical_name)
                    if (name.is_absolute() or ".." in name.parts
                            or "\\" in logical_name or not name.parts):
                        raise ValueError(f"unsafe ZIP member: {member.filename}")
                    normalized = name.as_posix()
                    if normalized in names:
                        raise ValueError(f"duplicate ZIP member: {member.filename}")
                    names.add(normalized)
                    if not member.is_dir() and stat.S_IFMT(member.external_attr >> 16) == stat.S_IFLNK:
                        raise ValueError(f"symbolic link ZIP member: {member.filename}")
                    physical_relative = "/".join(self._bounded_component(part) for part in name.parts)
                    prior_name = physical_targets.get(physical_relative)
                    if prior_name is not None and prior_name != normalized:
                        raise ValueError(f"bounded ZIP member path collision: {prior_name} / {normalized}")
                    physical_targets[physical_relative] = normalized
                    members.append((member, name, physical_relative))

                file_members = [item for item in members if not item[0].is_dir()]
                member_dir.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(prefix=".splitzip-", dir=str(member_dir.parent)) as temp_dir:
                    staging = Path(temp_dir)
                    command = ["7z", "x", "-y", "-bd", "-p-", "-sccUTF-8",
                               f"-o{staging}", str(archive_path)]
                    result = subprocess.run(command, capture_output=True, timeout=180, check=False)
                    if result.returncode != 0:
                        detail = result.stderr.decode("utf-8", "replace")[:300]
                        raise ValueError(f"7-Zip split ZIP extraction failed ({result.returncode}): {detail}")

                    extracted = []
                    for candidate in staging.rglob("*"):
                        if candidate.is_symlink():
                            raise ValueError("split ZIP extraction produced a symbolic link")
                        if not candidate.is_file():
                            continue
                        candidate.resolve().relative_to(staging.resolve())
                        digest = 0
                        size = 0
                        with candidate.open("rb") as stream:
                            for block in iter(lambda: stream.read(1024 * 1024), b""):
                                digest = zlib.crc32(block, digest)
                                size += len(block)
                        extracted.append((candidate, size, digest & 0xffffffff))

                    if len(extracted) != len(file_members):
                        raise ValueError("split ZIP extracted file count does not match its directory")
                    by_signature = {}
                    for candidate, size, crc in extracted:
                        by_signature.setdefault((size, crc), []).append(candidate)
                    expected_signatures = {}
                    for member, _, _ in file_members:
                        expected_signatures.setdefault((member.file_size, member.CRC), 0)
                        expected_signatures[(member.file_size, member.CRC)] += 1
                    if {key: len(value) for key, value in by_signature.items()} != expected_signatures:
                        raise ValueError("split ZIP extracted contents do not match member CRCs")
                    for candidates in by_signature.values():
                        if len(candidates) > 1:
                            hashes = set()
                            for candidate in candidates:
                                digest = hashlib.sha256()
                                with candidate.open("rb") as stream:
                                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                                        digest.update(block)
                                hashes.add(digest.hexdigest())
                            if len(hashes) != 1:
                                raise ValueError("split ZIP member-to-file mapping is ambiguous")

                    raw = []
                    for member, name, physical_relative in file_members:
                        path = member_dir.joinpath(*physical_relative.split("/"))
                        path.resolve().relative_to(member_dir.resolve())
                        path.parent.mkdir(parents=True, exist_ok=True)
                        candidate = by_signature[(member.file_size, member.CRC)].pop()
                        shutil.copyfile(candidate, path)
                        if not path.is_file() or path.is_symlink():
                            raise ValueError(f"missing split ZIP member: {member.filename}")
                        logical = (logical_prefix + "!" if logical_prefix else "") + name.as_posix()
                        self._logical_member_paths[path.resolve()] = logical
                        raw.append(path)
                    return raw
        except subprocess.TimeoutExpired as exc:
            raise ValueError("split ZIP extraction timed out") from exc

    def _extract_isolated(self, archive_path: Path, dest_dir: Path, depth: int,
                          logical_prefix: str = "") -> List[Path]:
        """Strict stage-4 extraction with bounded physical names and source identity."""
        if depth > 3:
            raise ValueError(f"archive nesting limit exceeded: {archive_path}")
        member_dir = dest_dir / "members"
        member_dir.mkdir(parents=True, exist_ok=True)
        if self._is_zip(archive_path) and self._is_split_zip_entry(archive_path):
            raw = self._extract_split_zip_and_collect(archive_path, member_dir, logical_prefix)
        elif self._is_zip(archive_path):
            raw = []
            names = set()
            physical_targets = {}
            with zipfile.ZipFile(archive_path) as zf:
                for member in zf.infolist():
                    try:
                        logical_name = member.filename.encode("cp437").decode("utf-8")
                    except (UnicodeEncodeError, UnicodeDecodeError):
                        logical_name = member.filename
                    name = PurePosixPath(logical_name)
                    if (name.is_absolute() or ".." in name.parts
                            or "\\" in logical_name or not name.parts):
                        raise ValueError(f"unsafe ZIP member: {member.filename}")
                    normalized = name.as_posix()
                    if normalized in names:
                        raise ValueError(f"duplicate ZIP member: {member.filename}")
                    names.add(normalized)
                    physical_relative="/".join(self._bounded_component(part) for part in name.parts)
                    prior_name=physical_targets.get(physical_relative)
                    if prior_name is not None and prior_name != normalized:
                        raise ValueError(f"bounded ZIP member path collision: {prior_name} / {normalized}")
                    physical_targets[physical_relative]=normalized
                    path=member_dir.joinpath(*physical_relative.split("/"))
                    path.resolve().relative_to(member_dir.resolve())
                    if member.is_dir():
                        path.mkdir(parents=True,exist_ok=True)
                        continue
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with zf.open(member,"r") as src, path.open("wb") as dst:
                        shutil.copyfileobj(src,dst)
                    if not path.is_file():
                        raise ValueError(f"missing ZIP member: {member.filename}")
                    logical=(logical_prefix+"!" if logical_prefix else "")+normalized
                    self._logical_member_paths[path.resolve()]=logical
                    raw.append(path)
        elif self._is_rar_entry_point(archive_path):
            raw = self._extract_rar_and_collect(archive_path, member_dir, include_existing=True)
            for path in raw:
                rel=path.relative_to(member_dir).as_posix()
                self._logical_member_paths.setdefault(path.resolve(),(logical_prefix+"!" if logical_prefix else "")+rel)
        else:
            return [archive_path]
        if not raw:
            raise ValueError(f"empty or failed archive extraction: {archive_path}")
        result = []
        for path in raw:
            if self.is_archive(path):
                relative = self.original_member_path(path)
                token = hashlib.sha256(relative.encode("utf-8")).hexdigest()
                result.extend(self._extract_isolated(
                    path, dest_dir / "nested" / token, depth + 1, logical_prefix=relative))
            else:
                result.append(path)
        return result

    def extract_recursive(self, archive_path: Path, dest_dir: Path, depth: int = 0,
                          *, isolate_nested: bool = False) -> List[Path]:
        """Рекурсивное извлечение архивов (ZIP, RAR). Архивы внутри архивов тоже распаковываются."""
        if isolate_nested:
            return self._extract_isolated(archive_path, dest_dir, depth)
        MAX_DEPTH = 3
        if depth > MAX_DEPTH:
            self.logger.warning(f"Достигнут лимит глубины вложенности архивов ({MAX_DEPTH}): {archive_path.name}")
            return []

        if archive_path.suffix.lower() == ".zip":
            raw = self._extract_zip_and_collect(archive_path, dest_dir)
        elif self._is_rar_entry_point(archive_path):
            raw = self._extract_rar_and_collect(archive_path, dest_dir)
        else:
            return [archive_path]

        result: List[Path] = []
        for p in raw:
            if p.suffix.lower() == ".zip" and zipfile.is_zipfile(p):
                result.extend(self.extract_recursive(p, dest_dir, depth + 1))
            elif self._is_rar_entry_point(p):
                result.extend(self.extract_recursive(p, dest_dir, depth + 1))
            else:
                result.append(p)
        return result
