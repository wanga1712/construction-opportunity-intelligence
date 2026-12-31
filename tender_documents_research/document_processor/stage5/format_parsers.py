"""Stage5-only XLS, ODS and TSV adapters; imports are lazy."""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Any

class XlsParser:
    def parse_with_meta(self,path:Path)->tuple[str,dict[int,dict[str,Any]]]:
        try: import xlrd
        except ImportError as exc: raise RuntimeError("OPTIONAL_DEPENDENCY_MISSING:xlrd") from exc
        book=xlrd.open_workbook(str(path),on_demand=True); parts=[]; meta={}; n=0
        try:
            for sheet in book.sheets():
                for ri in range(sheet.nrows):
                    vals=[str(sheet.cell_value(ri,ci)).strip().replace("\n"," ").replace("\r"," ") for ci in range(sheet.ncols)]
                    if not any(vals):continue
                    parts.append(" | ".join(vals)); n+=1
                    meta[n]={"sheet_name":sheet.name,"row_index":ri+1,
                      "cells":[{"text":v,"column_index":ci+1,"cell_address":f"{ci+1}:{ri+1}"} for ci,v in enumerate(vals) if v]}
        finally: book.release_resources()
        return "\n".join(parts),meta

class OdsParser:
    def parse_with_meta(self,path:Path)->tuple[str,dict[int,dict[str,Any]]]:
        try:
            from odf.opendocument import load
            from odf.table import Table,TableRow,TableCell
            from odf.teletype import extractText
        except ImportError as exc: raise RuntimeError("OPTIONAL_DEPENDENCY_MISSING:odfpy") from exc
        doc=load(str(path)); parts=[]; meta={}; n=0
        for sheet in doc.spreadsheet.getElementsByType(Table):
            for ri,row in enumerate(sheet.getElementsByType(TableRow),1):
                vals=[extractText(cell).strip().replace("\n"," ").replace("\r"," ") for cell in row.getElementsByType(TableCell)]
                if not any(vals):continue
                parts.append(" | ".join(vals)); n+=1
                meta[n]={"sheet_name":sheet.getAttribute("name"),"row_index":ri,
                         "cells":[{"text":v,"column_index":ci+1} for ci,v in enumerate(vals) if v]}
        return "\n".join(parts),meta

class TsvParser:
    def parse_with_meta(self,path:Path)->tuple[str,dict[int,dict[str,Any]]]:
        raw=path.read_bytes(); text=None
        for enc in ("utf-8-sig","cp1251","utf-16"):
            try:text=raw.decode(enc);break
            except UnicodeDecodeError:pass
        if text is None:raise ValueError("UNSUPPORTED_TEXT_ENCODING")
        parts=[];meta={}
        for ri,row in enumerate(csv.reader(text.splitlines(),delimiter="\t"),1):
            vals=[str(v).strip().replace("\n"," ").replace("\r"," ") for v in row]
            if not any(vals):continue
            parts.append(" | ".join(vals));meta[len(parts)]={"row_index":ri,"cells":[{"text":v,"column_index":ci+1} for ci,v in enumerate(vals) if v]}
        return "\n".join(parts),meta
