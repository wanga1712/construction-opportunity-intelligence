"""Conservative name/content filter: unknown content is retained for review."""
from __future__ import annotations
import re
TARGET=re.compile(r"смет|лср|лс\b|оср|сср|gsfx|ведомост.{0,20}(объ[её]м|материал|ресурс|дефект)|спецификац|проектн.{0,12}докум|рабоч.{0,12}докум|псд|пд\b|рд\b|сд\b|объект.{0,12}закуп|quantity|estimate|bill.of.quantities|specification",re.I)
NON_TARGET=re.compile(r"протокол|доверенност|декларац|подпис|лицензи|анкета|извещени|изменени.{0,8}извещени",re.I)
CONTENT=re.compile(r"смет|локальн.{0,10}(расчет|смет)|лср|оср|сср|ведомост.{0,20}(объ[её]м|ресурс|материал)|спецификац|наименован.{0,20}(работ|ресурс|материал)|количеств|единиц.{0,8}измер|цена|стоимост|итого|расценк|quantity|unit price|total",re.I)
def classify_name(name:str, member_path:str|None=None)->str:
    s=" ".join(x for x in (name,member_path or "") if x)
    if any(part.startswith("~$") for part in re.split(r"[/\\\\]+", s)):
        return "NON_TARGET_BY_NAME"
    if TARGET.search(s):return "TARGET_BY_NAME"
    if NON_TARGET.search(s):return "NON_TARGET_BY_NAME"
    return "UNKNOWN"
def classify_content(text:str,line_meta:dict|None)->tuple[str,dict]:
    markers=sorted(set(m.group(0).lower() for m in CONTENT.finditer(text or "")))
    # Parsers include plain prose lines in line_meta too. Count only records
    # carrying actual extracted cells, and require a multi-row table before
    # considering content markers evidence of a successful structured parse.
    table_rows=[]
    for row in (line_meta or {}).values():
        if not isinstance(row,dict):
            continue
        cells=row.get("cells")
        if isinstance(cells,list) and sum(
            1 for cell in cells
            if isinstance(cell,dict) and str(cell.get("text") or "").strip()
        ) >= 2:
            table_rows.append(row)
    details={"content_markers":markers[:30],"table_rows":len(table_rows)}
    if len(table_rows)>=2 and markers:
        return "TARGET_BY_CONTENT",details
    if not (text or "").strip() and not line_meta:
        return "UNDETERMINED",details
    return "REVIEW_REQUIRED",details
