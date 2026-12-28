from pathlib import Path
import re
import zipfile
from utils.logger_config import get_logger

def validate_open(path: Path, logger=None) -> bool:
    """
    Проверяет, что файл валиден и может быть открыт соответствующим парсером.
    Поддерживаются форматы: .pdf, .docx, .xlsx, .xlsm, .gsfx.
    Остальные форматы считаются валидными по умолчанию.
    """
    logger = logger or get_logger()
    ext = path.suffix.lower()

    try:
        if ext == ".pdf":
            from PyPDF2 import PdfReader
            PdfReader(str(path))
        elif ext == ".docx":
            import docx
            docx.Document(str(path))
        elif ext in (".xlsx", ".xlsm"):
            from openpyxl import load_workbook
            load_workbook(filename=str(path), read_only=True, data_only=True)
        elif ext == ".gsfx":
            # Native estimate ZIP container: validate physical integrity here,
            # not the semantics of estimate positions (stage 5).
            with zipfile.ZipFile(path) as archive:
                if not any(not member.is_dir() and member.filename.lower().endswith(".xml")
                           for member in archive.infolist()):
                    logger.error(f"GSFX has no XML document: {path.name}")
                    return False
                damaged = archive.testzip()
                if damaged is not None:
                    logger.error(f"GSFX CRC check failed: {path.name}: {damaged}")
                    return False
        return True
    except Exception as e:
        logger.error(f"Файл поврежден ({ext}): {path.name} - {str(e)}")
        return False


def validate_downloaded_payload(path: Path, logger=None, *, multipart_volume: bool = False) -> tuple[bool, str]:
    """Validate downloaded bytes before SUCCESS or local reuse.

    Secondary archive volumes are validated as volumes only. They are never
    expected to open or extract independently; the archive entry point owns
    whole-set integrity and extraction.
    """
    logger = logger or get_logger()
    path = Path(path)
    if not path.is_file() or path.stat().st_size <= 0:
        return False, "empty or missing downloaded file"

    try:
        with path.open("rb") as stream:
            prefix = stream.read(8192)
    except OSError as exc:
        return False, f"local file read failed: {type(exc).__name__}: {exc}"

    name = path.name.lower()
    ext = path.suffix.lower()
    probe = prefix.lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if ext != ".html" and (probe.startswith(b"<!doctype html") or probe.startswith(b"<html")
            or probe.startswith(b"<head") or probe.startswith(b"<body")):
        return False, "HTML response received instead of document payload"
    if ext == ".gsfx":
        return (True, "valid GSFX") if validate_open(path, logger) else (False, "invalid GSFX container")

    if ext == ".zip":
        try:
            if not zipfile.is_zipfile(path):
                return False, "payload is not a ZIP archive"
            if not multipart_volume:
                with zipfile.ZipFile(path) as archive:
                    damaged = archive.testzip()
                if damaged is not None:
                    return False, f"ZIP CRC failure in {Path(damaged).name}"
            return True, "valid ZIP archive"
        except Exception as exc:
            return False, f"invalid ZIP archive: {type(exc).__name__}: {exc}"

    rar_secondary = bool(re.search(r"\.r(?:0[1-9]|[1-9][0-9])$", name)
                         or re.search(r"\.part0*[2-9][0-9]*\.rar$", name))
    if ext == ".rar" or ext == ".r00" or (".part" in name and ext == ".rar"):
        if not rar_secondary and not prefix.startswith((b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00")):
            return False, "payload is not a RAR archive"
        return True, "valid RAR archive volume"

    if re.search(r"\.z\d{2,}$", name):
        if not prefix.startswith((b"PK\x03\x04", b"PK\x07\x08", b"PK\x05\x06")):
            return False, "payload is not a ZIP volume"
        return True, "valid ZIP archive volume"

    if ext in (".pdf", ".docx", ".xlsx", ".xlsm"):
        return (True, "valid document") if validate_open(path, logger) else (False, "document parser rejected payload")
    if multipart_volume:
        return True, "nonempty multipart archive volume"
    return True, "nonempty file"
