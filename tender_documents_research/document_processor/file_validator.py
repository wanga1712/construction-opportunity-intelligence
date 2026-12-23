from pathlib import Path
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
