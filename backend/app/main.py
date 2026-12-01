import os, json, re, asyncio
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import String, Integer, select, text, delete
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from ai_models.risk_model import score_asset
from ai_models.guidance import report_md, quality_check
from ai_models.scanner import scan_site, findings
from ai_models.pdf_report import report_pdf

engine = create_async_engine(os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./p.db"))
Session = async_sessionmaker(engine, expire_on_commit=False)
class Base(DeclarativeBase): pass
class Asset(Base):
    __tablename__ = "assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120)); algorithm: Mapped[str] = mapped_column(String(20))
    key_size: Mapped[int] = mapped_column(Integer); sensitivity: Mapped[str] = mapped_column(String(10))
    confidentiality_years: Mapped[int] = mapped_column(Integer)
    migration_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[str | None] = mapped_column(String, nullable=True)      # JSON of real scan results
class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(Integer); lang: Mapped[str] = mapped_column(String(5))
    helpful: Mapped[int] = mapped_column(Integer); note: Mapped[str] = mapped_column(String(300))
class AssetIn(BaseModel):
    name: str; algorithm: str; key_size: int; sensitivity: str = "medium"; confidentiality_years: int = 5; migration_years: int | None = None
async def db():
    async with Session() as s: yield s

app = FastAPI(title="Postera")
STATE = {"t_q": 12.0}

@app.on_event("startup")
async def init():
    async with engine.begin() as c: await c.run_sync(Base.metadata.create_all)
    for sql in ("ALTER TABLE assets ADD COLUMN migration_years INTEGER", "ALTER TABLE assets ADD COLUMN details TEXT"):   # upgrade older databases
        try:
            async with engine.begin() as c: await c.execute(text(sql))
        except Exception: pass
    async with engine.begin() as c: await c.execute(text("DELETE FROM assets WHERE details IS NULL"))   # purge old demo / pre-scan rows

def actions(d):
    a, kx = [], d["kx"]["status"]
    if kx == "classical": a.append("Enable hybrid key exchange (X25519MLKEM768) on the web server or CDN")
    elif kx == "unknown": a.append("Verify key exchange manually: openssl s_client -groups X25519MLKEM768")
    if d["tls"] != "TLSv1.3": a.append("Upgrade to TLS 1.3")
    if d["days"] < 30: a.append("Renew the certificate soon")
    a.append("Plan post-quantum certificates (ML-DSA) when your certificate authority supports them")
    return a
def view(a):
    d = {k: getattr(a, k) for k in AssetIn.model_fields}; d["id"] = a.id
    det = json.loads(a.details) if a.details else None
    out = {**d, **score_asset(d, STATE["t_q"]), "details": det}
    if det:
        out["after"] = score_asset({**d, "algorithm": "ML-KEM", "key_size": 768}, STATE["t_q"])["risk_score"]; out["actions"] = actions(det)
    return out
async def rows(s): return sorted([view(r) for r in (await s.scalars(select(Asset))).all()], key=lambda x: -x["risk_score"])

@app.get("/api/assets")
async def listing(s: AsyncSession = Depends(db)): return await rows(s)
@app.delete("/api/assets")
async def clear(s: AsyncSession = Depends(db)): await s.execute(delete(Asset)); await s.commit(); return {"ok": True}
class Tq(BaseModel): t_q: float
@app.post("/api/tq")
async def set_tq(b: Tq): STATE["t_q"] = max(3.0, min(40.0, b.t_q)); return STATE
@app.get("/api/report/{id}")
async def report(id: int, lang: str = "en", s: AsyncSession = Depends(db)):
    a = await s.get(Asset, id)
    if not a: raise HTTPException(404)
    v = view(a); md = report_md(v, v, lang); return {"markdown": md, "quality": quality_check(v, v, md, lang), "weights": v["feature_weights"]}
@app.get("/api/export/report.pdf")
async def export(s: AsyncSession = Depends(db)):
    return Response(report_pdf(await rows(s), STATE["t_q"]), media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="postera-readiness-report.pdf"'})

@app.get("/api/graph")
async def graph(s: AsyncSession = Depends(db)):
    nodes, links = {}, []
    def add(i, label, typ, **k): nodes.setdefault(i, {"id": i, "label": label, "type": typ, **k})
    for r in await rows(s):
        d = r["details"]; kx = d["kx"]; kxl = kx["group"] or "unverified"; lock = f"{d['cert_algorithm']}-{d['cert_bits']}"
        sid = f"s{r['id']}"
        add(sid, r["name"], "site", status={"hybrid": "ready", "classical": "attention"}.get(kx["status"], "monitor"), risk=r["risk_score"], priority=r["priority"],
            after=r["after"], tls=d["tls"], cipher=d["cipher"], lock=lock, kx=kxl, issuer=d["issuer"], days=d["days"])
        for i, l, t in ((f"i:{d['issuer']}", d["issuer"], "issuer"), (f"k:{kxl}", kxl, "kx"), (f"l:{lock}", lock, "lock")):
            add(i, l, t); links.append({"source": sid, "target": i})
    return {"nodes": list(nodes.values()), "links": links}

class ScanIn(BaseModel):
    url: str; sensitivity: str = "high"; confidentiality_years: int = 10; migration_years: int | None = None
@app.post("/api/scan")
async def scan(b: ScanIn, s: AsyncSession = Depends(db)):
    try: r = await asyncio.to_thread(scan_site, b.url)
    except Exception as e: raise HTTPException(400, f"Could not scan: {e}")
    now, future = findings(r); hy = r["key_exchange"]["status"] == "hybrid"
    m = re.search(r"O=([^,]+)", r["issuer"]) or re.search(r"CN=([^,]+)", r["issuer"])
    det = {"tls": r["tls_version"], "cipher": r["cipher"], "cert_algorithm": r["cert_algorithm"], "cert_bits": r["key_size"],
           "issuer": m.group(1) if m else "Unknown issuer", "days": r["days_to_expiry"], "kx": r["key_exchange"]}
    await s.execute(delete(Asset).where(Asset.name == r["host"]))       # one row per website
    row = Asset(name=r["host"], algorithm="ML-KEM" if hy else r["cert_algorithm"], key_size=768 if hy else r["key_size"], sensitivity=b.sensitivity,
                confidentiality_years=b.confidentiality_years, migration_years=b.migration_years, details=json.dumps(det))
    s.add(row); await s.commit(); v = view(row)
    verdict = ("Quantum-safe key exchange detected. Remaining risk: certificate signatures (later, lower urgency). " if hy else "NOT quantum-safe: this site will need migration. " if v["mosca_violated"] else "Not urgent yet, but still not quantum-safe. ") + f"Priority {v['priority']}." + (" Key exchange could not be verified." if r["key_exchange"]["status"] == "unknown" else "")
    return {"scan": r, "now": now, "future": future, "assessment": v, "verdict": verdict}

class FbIn(BaseModel):
    asset_id: int; lang: str = "en"; helpful: bool; note: str = ""
@app.post("/api/feedback")
async def feedback(b: FbIn, s: AsyncSession = Depends(db)):
    s.add(Feedback(asset_id=b.asset_id, lang=b.lang, helpful=int(b.helpful), note=b.note[:300])); await s.commit(); return {"ok": True}
@app.get("/api/feedback/stats")
async def feedback_stats(s: AsyncSession = Depends(db)):
    f = (await s.scalars(select(Feedback))).all()
    return {"total": len(f), "helpful": sum(x.helpful for x in f), "needs_improvement": sum(1 - x.helpful for x in f)}
