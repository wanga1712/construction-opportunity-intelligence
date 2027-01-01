import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from utils.logger_config import get_logger


class OdtParser:
    def __init__(self):
        self.logger = get_logger()
        self.ns = {
            "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
            "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
        }

    @staticmethod
    def _column_letter(index):
        result = ""
        while index:
            index, remainder = divmod(index - 1, 26)
            result = chr(65 + remainder) + result
        return result

    @staticmethod
    def _cell_text(cell, ns):
        paragraphs = []
        for paragraph in cell.findall(".//text:p", ns):
            value = "".join(paragraph.itertext()).strip()
            if value:
                paragraphs.append(value)
        return " ".join(paragraphs)

    def parse_with_meta(self, path: Path):
        self.logger.info(f"OdtParser: parsing {path.name}...")
        try:
            if not zipfile.is_zipfile(path):
                return "", {}
            with zipfile.ZipFile(path) as archive:
                if "content.xml" not in archive.namelist():
                    return "", {}
                root = ET.fromstring(archive.read("content.xml"))
            parts, metadata = [], {}
            row_number = 0
            for table_index, table in enumerate(root.findall(".//table:table", self.ns), 1):
                table_name = table.attrib.get(
                    "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}name",
                    f"table_{table_index}",
                )
                for row_index, row in enumerate(table.findall("table:table-row", self.ns), 1):
                    values = []
                    for cell in row.findall("table:table-cell", self.ns):
                        repeated = max(1, min(10000, int(cell.attrib.get(
                            "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}number-columns-repeated", "1"
                        ))))
                        values.extend([self._cell_text(cell, self.ns)] * repeated)
                    if not any(values):
                        continue
                    row_number += 1
                    parts.append(" | ".join(values))
                    cells = []
                    for column_index, value in enumerate(values, 1):
                        column = self._column_letter(column_index)
                        cells.append({
                            "text": value,
                            "column_index": column_index,
                            "column_letter": column,
                            "cell_address": f"{column}{row_index}",
                        })
                    metadata[row_number] = {
                        "sheet_name": table_name,
                        "row_index": row_index,
                        "cells": cells,
                        "row_kind": "table",
                    }

            parents = {child: parent for parent in root.iter() for child in parent}
            paragraph_number = 0
            for elem in root.iter():
                if elem.tag not in {
                    "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}p",
                    "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}h",
                }:
                    continue
                parent = parents.get(elem)
                inside_table = False
                while parent is not None:
                    if parent.tag == "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}table":
                        inside_table = True
                        break
                    parent = parents.get(parent)
                if inside_table:
                    continue
                value = "".join(elem.itertext()).strip()
                if not value:
                    continue
                paragraph_number += 1
                row_number += 1
                parts.append(value)
                metadata[row_number] = {
                    "row_index": paragraph_number,
                    "row_kind": "paragraph",
                    "cells": [{
                        "text": value, "column_index": 1, "column_letter": "A",
                        "cell_address": f"A{paragraph_number}",
                    }],
                }
            self.logger.info(f"OdtParser: finished {path.name}, extracted {row_number} table rows")
            return "\n".join(parts), metadata
        except Exception as exc:
            self.logger.error(f"OdtParser error processing {path.name}: {exc}")
            return "", {}

    def parse(self, path: Path) -> str:
        text, _ = self.parse_with_meta(path)
        return text
