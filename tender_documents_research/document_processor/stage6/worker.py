"""Stage6 category search over persisted Stage5 results."""
from __future__ import annotations
import os, socket, time, logging, sys, json
from collections import defaultdict
import psycopg2
import psycopg2.extras
from document_processor.backends.factory import _load_s13_dsn
from document_processor.crm_taxonomy_loader import CrmTaxonomyLoader
from document_processor.match_engine import MatchEngine
GEN="S13_STAGE6_CATEGORY_SEARCH_V2"
def connect(): return psycopg2.connect(**_load_s13_dsn())
def taxonomy():
 snap=CrmTaxonomyLoader(contour_code="procurement").load_snapshot(); terms=defaultdict(list); neg={}
 for t in snap.terms:
  if t.term_type in ("search","brand"): terms[t.phrase.lower()].append(t)
 for cat in snap.categories.values():
  for sub in cat["subcategories"].values(): neg[(cat["category_code"],sub.subcategory_code)]=sub.negative_phrases
 return terms,neg
def enqueue(conn):
 with conn.cursor() as c:
  c.execute("""INSERT INTO post_parse_category_jobs(procurement_id,status,requested_at,updated_at)
   SELECT j.procurement_id,'PENDING',clock_timestamp(),clock_timestamp() FROM stage5_parse_jobs j
   WHERE j.status='COMPLETED' AND EXISTS(SELECT 1 FROM stage5_parse_results r WHERE r.procurement_id=j.procurement_id)
   GROUP BY j.procurement_id ON CONFLICT(procurement_id) DO UPDATE SET status='PENDING',requested_at=clock_timestamp(),updated_at=clock_timestamp(),last_error=NULL
   WHERE post_parse_category_jobs.status IN ('FAILED','ERROR') OR (post_parse_category_jobs.status='COMPLETED' AND EXISTS
   (SELECT 1 FROM stage5_parse_results r WHERE r.procurement_id=EXCLUDED.procurement_id AND NOT EXISTS (SELECT 1 FROM document_matches dm WHERE dm.source_table='stage5_parse_results' AND dm.source_id=r.id AND dm.pipeline_generation=%s)))""",(GEN,))
 conn.commit()
def line_meta(raw):
 if not isinstance(raw,dict): return {}
 out={}
 for k,v in raw.items():
  try: n=int(k)
  except (ValueError,TypeError): continue
  if isinstance(v,dict):
   if v.get("cells") and (v.get("row_index") is not None or v.get("sheet_name")):
    v.setdefault("table_index",0)
   out[n]=v
 return out

def row_text(meta, detail):
 extra=meta.get(int(detail.get("row_number") or -1),{})
 cells=extra.get("cells")
 if isinstance(cells,list):
  return " ".join(str(x.get("text","") if isinstance(x,dict) else x) for x in cells),extra
 return str(detail.get("row_data",{}).get("line","")),extra

def qualified_evidence(phrase, text, detail, extra):
 # Exact hits remain valid on text-only documents. Fuzzy hits need a real
 # extracted table row; MatchEngine's stem fallback is too broad for categories.
 method=str(detail.get("match_method") or "").upper()
 if method=="EXACT":
  return phrase.casefold() in text.casefold()
 if method not in {"FUZZY_RATIO","FUZZY_TOKEN_SET"}:
  return False
 cells=extra.get("cells")
 return (int(detail.get("score") or 0)>=88 and isinstance(cells,list)
         and any((str(cell.get("text") or "").strip() if isinstance(cell,dict) else str(cell).strip()) for cell in cells))
def preview(limit=20):
 conn=connect()
 try:
  terms,negative=taxonomy(); out=[]
  with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as c:
   c.execute("""SELECT DISTINCT j.procurement_id FROM stage5_parse_jobs j JOIN stage5_parse_results r USING(procurement_id)
    WHERE j.status='COMPLETED' AND (length(r.text_content)>0 OR r.structured_data<>'{}'::jsonb) ORDER BY j.procurement_id LIMIT %s""",(int(limit),)); pids=[int(x['procurement_id']) for x in c.fetchall()]
   for pid in pids:
    c.execute("""SELECT id,document_file_id,outcome,text_content,structured_data FROM stage5_parse_results WHERE procurement_id=%s ORDER BY id""",(pid,)); docs=c.fetchall(); cats={}; samples=[]
    engine=MatchEngine(keywords=list(terms),min_score=75,match_table_all_rows=True,match_table_enrich=False)
    for d in docs:
     text=d['text_content'] or ''; meta=line_meta(d['structured_data'])
     if not text.strip() and not d['structured_data']: continue
     for detail in engine.process_text(text,meta):
      m=dict(vars(detail)); rowtext,extra=row_text(meta,m)
      phrase=m.get('matched_term','').lower()
      if not qualified_evidence(phrase,rowtext,m,extra): continue
      for t in terms.get(phrase,[]):
       if any(n.lower() in rowtext.lower() for n in negative.get((t.category_code,t.subcategory_code),[])): continue
       key=(t.category_code,t.subcategory_code); cats[key]=cats.get(key,0)+1
       if len(samples)<3: samples.append({'document_file_id':d['document_file_id'],'outcome':d['outcome'],'category':t.category_code,'subcategory':t.subcategory_code,'term':t.phrase,'method':m.get('match_method'),'score':m.get('score'),'row':int(m.get('row_number') or 0),'source_row_index':extra.get('row_index'),'source_cells':extra.get('cells') if isinstance(extra.get('cells'),list) else m.get('row_data',{})})
    out.append({'procurement_id':pid,'stage5_documents':len(docs),'category_subcategory_matches':len(cats),'matches':sum(cats.values()),'categories':sorted({x[0] for x in cats}),'samples':samples})
  return out
 finally: conn.close()
def process(conn,terms,negative):
 with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as c:
  c.execute("""WITH pick AS(SELECT procurement_id FROM post_parse_category_jobs WHERE status='PENDING' OR (status='PROCESSING' AND claimed_at<clock_timestamp()-interval '30 minutes') ORDER BY requested_at,procurement_id FOR UPDATE SKIP LOCKED LIMIT 1)
   UPDATE post_parse_category_jobs q SET status='PROCESSING',claimed_at=clock_timestamp(),updated_at=clock_timestamp(),attempt_count=attempt_count+1 FROM pick WHERE q.procurement_id=pick.procurement_id RETURNING q.procurement_id""")
  picked=c.fetchone()
  if not picked: conn.rollback(); return False
  pid=int(picked['procurement_id'])
  c.execute("""SELECT r.id,r.document_file_id,r.outcome,r.text_content,r.structured_data,f.file_name FROM stage5_parse_results r LEFT JOIN document_files f ON f.id=r.document_file_id
   WHERE r.procurement_id=%s AND NOT EXISTS(SELECT 1 FROM document_matches dm WHERE dm.source_table='stage5_parse_results' AND dm.source_id=r.id AND dm.pipeline_generation=%s) ORDER BY r.created_at,r.id""",(pid,GEN)); docs=c.fetchall(); found=[]
  engine=MatchEngine(keywords=list(terms),min_score=75,match_table_all_rows=True,match_table_enrich=False)
  for d in docs:
   if not ((d['text_content'] or '').strip() or d['structured_data']): continue
   meta=line_meta(d['structured_data']);
   for detail in engine.process_text(d['text_content'] or '',meta):
    m=dict(vars(detail)); phrase=str(m.get('matched_term','')).lower(); rowtext,extra=row_text(meta,m); m.update(extra)
    if not qualified_evidence(phrase,rowtext,m,extra): continue
    for t in terms.get(phrase,[]):
     if any(n.lower() in rowtext.lower() for n in negative.get((t.category_code,t.subcategory_code),[])): continue
     found.append((d,t,m))
  by_doc={d['id']:[] for d in docs}
  for item in found: by_doc[item[0]['id']].append(item)
  for d in docs:
   matches=by_doc[d['id']]
   c.execute("""INSERT INTO document_matches(queue_id,file_id,result_id,procurement_id,source_table,source_id,document_name,match_count,score,worker_id,pipeline_generation)
    VALUES(NULL,%s,NULL,%s,'stage5_parse_results',%s,%s,%s,%s,0,%s) RETURNING id""",(d['document_file_id'],pid,d['id'],d.get('file_name') or 'Stage5 result',len(matches),max([x[2].get('score',0) for x in matches] or [0]),GEN)); mid=c.fetchone()['id']
   for _,t,m in matches:
    row={k:v for k,v in m.items() if k not in ('matched_line','context_before','context_after')}
    c.execute("""INSERT INTO document_match_details(match_id,procurement_id,category_code,subcategory_code,matched_term,term_type,score,row_data,page_or_sheet,row_number,worker_id,pipeline_generation,match_method,rule_term,matched_text,document_id,source_row_index,cell_address,validation_status,validation_method,validation_reason)
    VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,0,%s,%s,%s,%s,%s,%s,%s,'UNKNOWN','STAGE6_SEARCH','Search match found; analyst confirmation remains available')""",
    (mid,pid,t.category_code,t.subcategory_code,t.phrase,t.term_type,m.get('score',0),psycopg2.extras.Json(row),str(m.get('sheet_name') or m.get('page_or_sheet') or ''),int(m.get('row_number') or m.get('line_number') or 0),GEN,m.get('match_method','UNKNOWN'),t.phrase,str(m.get('matched_line') or m.get('row_data',{}).get('line') or ''),d['document_file_id'],m.get('row_index'),m.get('cell_address')))
  c.execute("UPDATE post_parse_category_jobs SET status='COMPLETED',completed_at=clock_timestamp(),updated_at=clock_timestamp(),last_error=NULL WHERE procurement_id=%s",(pid,))
 conn.commit(); return True
def run_once():
 conn=connect()
 try: enqueue(conn); terms,negative=taxonomy(); return process(conn,terms,negative)
 finally: conn.close()
def main():
 interval=max(5,int(os.getenv('STAGE6_POLL_SECONDS','30')))
 while True:
  try:
   if not run_once(): time.sleep(interval)
  except Exception: logging.exception('Stage6 iteration failed'); time.sleep(min(interval,60))
if __name__=='__main__':
 if '--preview' in sys.argv: print(json.dumps(preview(int(sys.argv[sys.argv.index('--preview')+1]) if len(sys.argv)>sys.argv.index('--preview')+1 else 20),ensure_ascii=False))
 else: main()
