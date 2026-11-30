"""Temporary OLE XLS conversion followed by the shared structural XLSX reader."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .xlsx_table_reader import TableFact, read_tables


class XlsConversionError(RuntimeError):
    """A legacy XLS conversion failed and must not appear as a zero-row parse."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        super().__init__(f"{code}: {detail}" if detail else code)


def _stderr_text(result: subprocess.CompletedProcess) -> str:
    raw = result.stderr or b""
    if isinstance(raw, bytes):
        raw = raw.decode(errors="replace")
    return str(raw).strip()[-500:]


def _convert_xls(
    path: Path,
    output_dir: Path,
    profile_dir: Path,
    *,
    runner=subprocess.run,
) -> Path:
    command = [
        "soffice", "--headless", "--norestore", "--nolockcheck",
        "--nodefault", f"-env:UserInstallation={profile_dir.as_uri()}",
        "--convert-to", "xlsx", "--outdir", str(output_dir), str(path),
    ]
    try:
        result = runner(command, capture_output=True, timeout=240, check=False)
    except FileNotFoundError as exc:
        raise XlsConversionError("SOFFICE_MISSING", str(exc)) from exc
    except subprocess.TimeoutExpired as exc:
        raise XlsConversionError("CONVERSION_TIMEOUT", str(exc)) from exc
    except OSError as exc:
        raise XlsConversionError("CONVERSION_EXECUTION_FAILED", str(exc)) from exc

    if result.returncode != 0:
        raise XlsConversionError(
            "CONVERSION_NONZERO_EXIT",
            f"returncode={result.returncode}; stderr={_stderr_text(result)}",
        )
    converted = sorted(output_dir.glob("*.xlsx"))
    if not converted:
        raise XlsConversionError("CONVERSION_OUTPUT_MISSING")
    if len(converted) != 1:
        raise XlsConversionError(
            "CONVERSION_OUTPUT_AMBIGUOUS", f"xlsx_files={len(converted)}"
        )
    return converted[0]


def read_xls_tables(
    path: Path,
    *,
    runner=subprocess.run,
) -> list[TableFact]:
    """Convert legacy XLS explicitly, then read worksheet cells structurally."""
    with tempfile.TemporaryDirectory(prefix="estimate-xls-structural-") as tmp:
        root = Path(tmp)
        output_dir = root / "converted"
        profile_dir = root / "profile"
        output_dir.mkdir()
        profile_dir.mkdir()
        converted = _convert_xls(path, output_dir, profile_dir, runner=runner)
        # Empty rows are valid only after successful conversion and structural
        # inspection of the resulting workbook.
        return read_tables(converted, include_descriptive=True)
