from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from ai_models import twin as T
from ai_models.pdf_report import report_pdf, evidence_pdf
router = APIRouter(prefix="/api/twin")
class Sim(BaseModel): node_id: str; t_q: float = 12.0
class Apply(BaseModel): node_id: str; code: str; t_q: float = 12.0
def dl(md, fn): return Response(md, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{fn}"'})
@router.get("")
def twin(t_q: float = 12.0): return {"nodes": T.view(t_q), "readiness": T.readiness(t_q)}
@router.post("/simulate")
def sim(b: Sim): return T.simulate(b.node_id, b.t_q)
@router.post("/apply")
def apply(b: Apply): return T.apply(b.node_id, b.code, b.t_q)
@router.post("/prereq")
def prereq(b: Sim): T.prereq(b.node_id, b.t_q); return {"ok": True}
@router.get("/plan")
def plan(t_q: float = 12.0, capacity: float = 20, focus: str = "balanced"): return T.plan(t_q, capacity, focus)
@router.get("/history")
def history(): return {"history": [{k: h[k] for k in ("time", "label", "readiness", "p1", "t_q")} for h in T.HIST[-10:]], "changes": T.changes()}
@router.post("/snapshot")
def snap(b: Sim): T.snapshot("Manual snapshot", b.t_q); return {"ok": True}
@router.post("/reset")
def reset(): import copy; T.NODES[:] = copy.deepcopy(T.SAMPLE); T.HIST.clear(); T.PENDING.clear(); T.LAST.clear(); T.snapshot("Baseline", 12.0); return {"ok": True}
@router.get("/evidence/{nid}")
def evidence(nid: str):
    md = evidence_pdf(nid)
    if not md: raise HTTPException(404, "Run a simulation first")
    return dl(md, f"migration-evidence-{nid}.pdf")
@router.get("/report")
def report(t_q: float = 12.0): return dl(report_pdf(t_q), "postera-readiness-report.pdf")
