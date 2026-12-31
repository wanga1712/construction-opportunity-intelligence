import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from utils.logger_config import get_logger


class GsfxParser:
    """Parser for .gsfx (SmetaWIZARD) XML containers.

    Attribute values are first-class source fields in GSFX, not only element
    text. parse_with_meta preserves each XML element, its attributes, and text.
    """

    def __init__(self):
        self.logger = get_logger()

    def parse_with_meta(self, path: Path) -> tuple[str, dict[int, dict[str, Any]]]:
        self.logger.info(f"GsfxParser: parsing {path.name}...")
        try:
            if not zipfile.is_zipfile(path):
                self.logger.warning(f"GsfxParser: {path.name} is not a valid zip file")
                return "", {}
            lines: list[str] = []
            rows: dict[int, dict[str, Any]] = {}
            with zipfile.ZipFile(path) as archive:
                xml_names = [name for name in archive.namelist() if name.lower().endswith(".xml")]
                preferred = [name for name in ("Data.xml", "Properties.xml") if name in xml_names]
                xml_names = preferred + [name for name in xml_names if name not in preferred]
                for xml_name in xml_names:
                    try:
                        root = ET.fromstring(archive.read(xml_name))
                    except Exception as exc:
                        self.logger.warning(f"GsfxParser: failed to parse {xml_name} in {path.name}: {exc}")
                        continue
                    for elem in root.iter():
                        text = " ".join(part.strip() for part in (elem.text, elem.tail) if part and part.strip())
                        attrs = {str(key): str(value) for key, value in elem.attrib.items()}
                        if not attrs and not text:
                            continue
                        row: dict[str, Any] = {
                            "xml_file": xml_name,
                            "element": elem.tag.rsplit("}", 1)[-1],
                        }
                        if attrs:
                            row["attributes"] = attrs
                            lines.extend(f"{key}: {value}" for key, value in attrs.items())
                        if text:
                            row["text"] = text
                            lines.append(text)
                        rows[len(rows) + 1] = row
            self.logger.info(f"GsfxParser: finished {path.name}, extracted {len(rows)} structured XML rows")
            return "\n".join(lines), rows
        except Exception as exc:
            self.logger.error(f"GsfxParser error processing {path.name}: {exc}")
            return "", {}

    def parse(self, path: Path) -> str:
        text, _ = self.parse_with_meta(path)
        return text
