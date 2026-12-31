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
    markers=sorted(set(m.group(0).lower() for m in CONTENT.finditer(text or ""))); rows=len(line_meta or {})
    if len(markers)>=2 or (rows>=3 and markers):return "TARGET_BY_CONTENT",{"content_markers":markers[:30],"table_rows":rows}
    if not (text or "").strip() and not rows:return "UNDETERMINED",{"content_markers":[],"table_rows":0}
    return "REVIEW_REQUIRED",{"content_markers":markers[:30],"table_rows":rows}
