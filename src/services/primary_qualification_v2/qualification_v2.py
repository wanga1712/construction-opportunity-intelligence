import json
from typing import Any, Mapping

CONTRACT_VERSION="primary_qualification.v2"
SOURCE_CONTOURS={"PUBLIC_44FZ","CORPORATE_223FZ","UNKNOWN"}
PROCUREMENT_CHARACTERS={"OBJECT_PROJECT","DESIGN","DIRECT_SUPPLY","OTHER","UNKNOWN"}
WORK_TYPES={"CONSTRUCTION","RECONSTRUCTION","REPAIR","INSTALLATION","DESIGN","ENGINEERING_SURVEYS","GOODS_SUPPLY","OTHER","UNKNOWN"}
OBJECT_SECTORS={"SOCIAL","RESIDENTIAL","COMMERCIAL","INDUSTRIAL","INFRASTRUCTURE","URBAN_IMPROVEMENT","TRANSPORT","ENGINEERING","OTHER","UNKNOWN"}
MEDALS={"GOLD","SILVER","BRONZE","WOOD"}
RATIONALE_KEYS={"source_contour","procurement_character","object_classification","preliminary_medal"}
class ContractError(ValueError): pass

def validate_primary_qualification_v2(v:Any)->dict[str,Any]:
    keys={"contract_version","normalized_title","source_contour","procurement_character","work_type","object_classification","preliminary_medal","rationale","insufficient_data","missing_data"}
    if not isinstance(v,dict) or set(v)!=keys: raise ContractError("root fields/type mismatch")
    if v["contract_version"]!=CONTRACT_VERSION or not isinstance(v["normalized_title"],str) or not v["normalized_title"].strip() or len(v["normalized_title"])>240 or v["source_contour"] not in SOURCE_CONTOURS or v["procurement_character"] not in PROCUREMENT_CHARACTERS or v["work_type"] not in WORK_TYPES or v["preliminary_medal"] not in MEDALS: raise ContractError("unsupported contract enum/version")
    o=v["object_classification"]
    if not isinstance(o,dict) or set(o)!={"sector","type","subtype"} or o["sector"] not in OBJECT_SECTORS: raise ContractError("invalid object_classification")
    if any(not isinstance(o[k],str) or not o[k].strip() or len(o[k])>120 for k in ("type","subtype")): raise ContractError("invalid object type/subtype")
    r=v["rationale"]
    if not isinstance(r,dict) or set(r)!=RATIONALE_KEYS or any(not isinstance(s,str) or not s.strip() or len(s)>500 for s in r.values()): raise ContractError("invalid rationale")
    m=v["missing_data"]
    if type(v["insufficient_data"]) is not bool or not isinstance(m,list) or len(m)>20 or any(not isinstance(x,str) or not x.strip() for x in m) or len(set(m))!=len(m) or v["insufficient_data"]!=bool(m): raise ContractError("invalid missing-data flags")
    return v

SYSTEM_PROMPT_V2="""Сначала выдели из официального названия короткий предмет закупки. Убери канцелярские формулировки, длинные юридические наименования и адреса. Сохрани существенные виды работ, товары и назначение объекта. Не придумывай факты; верни название в normalized_title.
Определи коммерческий характер закупки по одному из сценариев OBJECT_PROJECT, DESIGN, DIRECT_SUPPLY, OTHER, UNKNOWN. Отдельно укажи фактический вид работ в work_type. Не смешивай эти два понятия.
Верни один JSON-объект primary_qualification.v2 без Markdown. Обязательные поля: normalized_title (короткое русское название); source_contour = PUBLIC_44FZ | CORPORATE_223FZ | UNKNOWN; procurement_character = OBJECT_PROJECT | DESIGN | DIRECT_SUPPLY | OTHER | UNKNOWN; work_type = CONSTRUCTION | RECONSTRUCTION | REPAIR | INSTALLATION | DESIGN | ENGINEERING_SURVEYS | GOODS_SUPPLY | OTHER | UNKNOWN; object_classification.sector = SOCIAL | RESIDENTIAL | COMMERCIAL | INDUSTRIAL | INFRASTRUCTURE | URBAN_IMPROVEMENT | TRANSPORT | ENGINEERING | OTHER | UNKNOWN, type и subtype — краткие названия или UNKNOWN; preliminary_medal = GOLD | SILVER | BRONZE | WOOD.
OBJECT_PROJECT — объектные строительство, реконструкция, ремонт, монтаж и иные работы. DESIGN — проектирование, проектно-изыскательские работы и разработка будущих проектных решений. DIRECT_SUPPLY — непосредственная закупка товаров, оборудования или материалов. OTHER — прочие услуги/закупки вне сценариев; UNKNOWN — данных недостаточно. Для объектных работ укажи точный work_type. Не назначай OBJECT_PROJECT только по слову «монтаж»: учитывай предмет и контекст. Не выводи наличие коммерческих товарных категорий из OBJECT_PROJECT.
Контур определи по закону/реестру; конфликт — UNKNOWN. Для характера учитывай название, точный ОКПД и описание вместе. Объект классифицируй по его назначению, не по предмету работ или заказчику; неизвестные уровни — UNKNOWN.
Медали и правила их назначения оставить качественными: GOLD — актуальное окно и сильные подтверждённые основания; SILVER — перспективна с ограничениями/неполными фактами; BRONZE — нужны проверки или заметны ограничения срока/стадии; WOOD — подтверждённые существенные ограничения. Учитывай имеющиеся сроки, стадию и сравнительные цены с размером выборки; высокая НМЦК сама по себе не даёт GOLD. Если comparative_price.okpd_code_linkage.status=UNVERIFIED, не используй эту выборку для обоснования медали. Недостаток данных сам по себе не означает WOOD. Не используй числовой скоринг.
Дай по одному короткому предложению в rationale.source_contour, procurement_character, object_classification и preliminary_medal. insufficient_data=true тогда и только тогда, когда missing_data непуст; укажи только существенные отсутствующие факты.
Строгая форма:
{"contract_version":"primary_qualification.v2","normalized_title":"Монтаж видеонаблюдения здания","source_contour":"CORPORATE_223FZ","procurement_character":"OBJECT_PROJECT","work_type":"INSTALLATION","object_classification":{"sector":"SOCIAL","type":"Общественное здание","subtype":"МФЦ"},"preliminary_medal":"WOOD","rationale":{"source_contour":"Реестр указывает на 223-ФЗ.","procurement_character":"Объектные монтажные работы.","object_classification":"Назначение объекта указано во входных фактах.","preliminary_medal":"Подтверждённые сроки ограничивают приоритет."},"insufficient_data":false,"missing_data":[]}"""

def build_v2_user_input(saved:Mapping[str,Any], canonical_data:Mapping[str,Any]|None=None)->dict[str,Any]:
    payload=saved.get("payload",saved); msgs=payload.get("messages",[])
    users=[m for m in msgs if m.get("role")=="user"]
    if len(users)!=1: raise ValueError("expected one saved user message")
    source=json.loads(users[0]["content"]); p=source["procurement"]; cp=source["comparative_price"]
    if not p.get("title") or set(cp)!={"historical","current"}: raise ValueError("saved title/comparisons required")
    fields=("assessed_at","source_id","source_table","procurement_number","title","official_description","okpd_code","okpd_name","source_contour","customer_name","customer_inn","initial_price","normalized_lifecycle","procurement_start_at","procurement_end_at","procurement_age_days","remaining_days","remaining_ratio","stage_end_date","stage_end_status","execution_active","execution_remaining_days","contract_execution_end_at","delivery_start_at","delivery_end_at")
    q={k:p[k] for k in fields if k in p}
    # Fresh read-only canonical Qwen card takes precedence over stale saved diagnostics.
    if canonical_data:
        for key in ("source_id","source_table","procurement_number","title","official_description","okpd_code","okpd_name","source_contour","customer_name","customer_inn","initial_price","procurement_start_at","procurement_end_at","okpd_codes","okpd_names","okpd_hierarchy"):
            if key in canonical_data:
                q[key]=canonical_data[key]
    # Match the production Qwen handoff: its canonical V3 model input carries
    # okpd_codes, okpd_names and okpd_hierarchy. Preserve all supplied entries.
    v3=p.get("v3_model_input") or source.get("v3_model_input") or {}
    if canonical_data and any(k in canonical_data for k in ("okpd_codes","okpd_names","okpd_hierarchy")):
        v3={k:canonical_data.get(k,[]) for k in ("okpd_codes","okpd_names","okpd_hierarchy")}
    if not isinstance(v3,dict): v3={}
    for key in ("okpd_codes","okpd_names","okpd_hierarchy"):
        value=v3.get(key,p.get(key,source.get(key,[])))
        q[key]=value if isinstance(value,list) else []
    codes=q["okpd_codes"]
    names=q["okpd_names"]
    if q.get("okpd_code") is None and codes: q["okpd_code"]=codes[0]
    if q.get("okpd_name") is None and names: q["okpd_name"]=names[0]
    for k in ("official_description","okpd_code","okpd_name"): q.setdefault(k,None)
    q.setdefault("source_contour","UNKNOWN")
    cp=dict(cp)
    has_okpd_basis=any("okpd_code" in (row.get("comparison_basis") or []) for row in cp.values() if isinstance(row,dict))
    if has_okpd_basis:
        cp["okpd_code_linkage"]={"status":"UNVERIFIED","reason":"comparison_basis names okpd_code but the source does not identify the matched code set; do not assume exact-code comparability."}
    return {"contract_version":CONTRACT_VERSION,"procurement":q,"comparative_price":cp}
def build_v2_user_content(saved:Mapping[str,Any])->str:
    return json.dumps(build_v2_user_input(saved),ensure_ascii=False,separators=(",",":"),sort_keys=True)
