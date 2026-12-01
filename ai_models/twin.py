"""Digital Twin: dependency graph, migration simulation, upgrade planning, posture history, evidence."""
import copy, random, time, math, collections
from ai_models.risk_model import score_asset
RATE, HSM_COST = 3000, 150000   # ASSUMPTIONS: INR per person-day; HSM firmware/replacement
BASE = {"database": 6, "hardware": 10, "server": 4, "app": 5, "service": 3, "device": 8}
EXTRA = {"old_tls_lib": 3, "hsm_fixed": 7, "legacy_clients": 2, "small_packets": 3}
SENSW = {"low": 1, "medium": 2, "high": 3, "critical": 4}
def N(i, n, t, a, k, s, y, d, f): return {"id": i, "name": n, "type": t, "algorithm": a, "key_size": k, "sensitivity": s, "years": y, "depends_on": d, "flags": f}
SAMPLE = [N("db","Student Database","database","AES",128,"critical",25,[],["old_tls_lib"]),
          N("hsm","Key Vault (HSM)","hardware","RSA",2048,"critical",20,[],["hsm_fixed"]),
          N("auth","Login / SSO Server","server","RSA",2048,"high",10,["hsm","db"],[]),
          N("portal","Student Portal","app","RSA",2048,"high",10,["auth"],["legacy_clients"]),
          N("erp","College ERP","app","ECDSA",256,"high",15,["auth","db"],["old_tls_lib"]),
          N("vpn","Campus VPN","service","RSA",2048,"medium",5,["auth"],["legacy_clients"]),
          N("cctv","CCTV / IoT Gateway","device","ECDSA",256,"low",3,["vpn"],["small_packets"])]
NODES, HIST, PENDING, LAST = copy.deepcopy(SAMPLE), [], {}, {}

def get(i): return next(n for n in NODES if n["id"] == i)
def name(i): return get(i)["name"]
def target(n): return ("AES", 256) if n["algorithm"] == "AES" else ("ML-KEM", 768)
def is_safe(n): return n["algorithm"] in ("ML-KEM", "ML-DSA") or (n["algorithm"] == "AES" and n["key_size"] >= 256)
def dependents(nid):
    seen, q = set(), collections.deque([nid])
    while q:
        c = q.popleft()
        for n in NODES:
            if c in n["depends_on"] and n["id"] not in seen: seen.add(n["id"]); q.append(n["id"])
    return seen
def effort(n):
    d = BASE[n["type"]] * (1 + 0.25 * len(dependents(n["id"]))) + sum(EXTRA[f] for f in n["flags"])
    return round(d, 1), round(d * RATE + (HSM_COST if "hsm_fixed" in n["flags"] else 0))
def rate(n, t_q): return score_asset({"algorithm": n["algorithm"], "key_size": n["key_size"], "sensitivity": n["sensitivity"], "confidentiality_years": n["years"]}, t_q)
def view(t_q):
    out = []
    for n in NODES:
        r = rate(n, t_q); d, c = effort(n)
        out.append({**n, "risk": r["risk_score"], "priority": r["priority"], "mosca_violated": r["mosca_violated"],
                    "top_factor": max(r["feature_weights"].items(), key=lambda x: abs(x[1]))[0],
                    "dependents": [name(i) for i in dependents(n["id"])], "effort_days": d, "cost_inr": c, "safe": is_safe(n)})
    return out
def readiness(t_q): v = view(t_q); return round(100 - sum(x["risk"] for x in v) / len(v), 1)

MSGS = {"old_tls_lib": ("FAIL", "Crypto/TLS library has no ML-KEM support. Upgrade it first (e.g. OpenSSL 3.5+)."),
        "hsm_fixed": ("FAIL", "HSM firmware cannot do ML-KEM/ML-DSA. Needs vendor firmware or replacement."),
        "legacy_clients": ("WARN", "Old browsers/Android versions may fail a hybrid handshake. Run hybrid mode and monitor errors."),
        "small_packets": ("WARN", "ML-KEM handshakes are about 1 KB larger; may fragment on small-MTU or IoT links.")}

def simulate(nid, t_q):
    n = get(nid); algo, bits = target(n); deps = [name(i) for i in dependents(nid)]
    if is_safe(n): return {"id": nid, "name": n["name"], "verdict": "Already quantum-safe", "checks": [], "blocked": True, "before": 0, "after": 0, "from": "", "to": ""}
    checks = [("Dependencies", "WARN" if deps else "PASS", f"{len(deps)} system(s) rely on it: {', '.join(deps)}" if deps else "No other system depends on it")]
    for f in n["flags"]: checks.append((f.replace("_", " ").title(),) + MSGS[f])
    before = rate(n, t_q)["risk_score"]; after = rate({**n, "algorithm": algo, "key_size": bits}, t_q)["risk_score"]
    checks.append(("Risk reduction", "PASS" if after < before else "WARN", f"{before} -> {after}"))
    blocked = any(c[1] == "FAIL" for c in checks)
    v = "BLOCKED: fix prerequisites first" if blocked else "SAFE TO APPLY (with warnings)" if any(c[1] == "WARN" for c in checks) else "SAFE TO APPLY"
    res = {"id": nid, "name": n["name"], "from": f"{n['algorithm']}-{n['key_size']}", "to": f"{algo}-{bits}", "before": before, "after": after,
           "checks": checks, "deps": deps, "verdict": v, "blocked": blocked, "time": time.strftime("%Y-%m-%d %H:%M"), "t_q": t_q}
    LAST[nid] = dict(res)
    if not blocked: res["code"] = PENDING[nid] = f"{random.randint(0, 999999):06d}"   # step 2: approval code
    return res

def apply(nid, code, t_q):
    if not PENDING.get(nid) or PENDING[nid] != code: return {"ok": False, "error": "Wrong or expired verification code"}
    PENDING.pop(nid); n = get(nid); algo, bits = target(n); n["algorithm"], n["key_size"] = algo, bits
    LAST[nid]["applied"] = time.strftime("%Y-%m-%d %H:%M"); snapshot(f"Upgraded {n['name']} to {algo}-{bits}", t_q); return {"ok": True}
def prereq(nid, t_q):
    n = get(nid); n["flags"] = [f for f in n["flags"] if f not in ("old_tls_lib", "hsm_fixed")]; snapshot(f"Prerequisite done: {n['name']}", t_q)

def snapshot(label, t_q):
    v = view(t_q)
    HIST.append({"time": time.strftime("%H:%M:%S"), "label": label, "t_q": t_q, "readiness": readiness(t_q), "p1": sum(x["priority"] == "P1" for x in v),
                 "risks": {x["id"]: x["risk"] for x in v}, "prio": {x["id"]: x["priority"] for x in v}})
def changes():
    if len(HIST) < 2: return []
    a, b = HIST[-2], HIST[-1]; out = []
    for i, r in b["risks"].items():
        d = round(r - a["risks"].get(i, 0), 1)
        if abs(d) >= 0.1:
            new = d > 0 and b["prio"][i] in ("P1", "P2") and a["prio"].get(i) not in ("P1", "P2")
            out.append({"name": name(i), "delta": d, "flag": "NEW RISK" if new else "worse" if d > 0 else "improved"})
    return out

def plan(t_q, capacity=20, focus="balanced"):
    todo = [x for x in view(t_q) if not x["safe"]]
    def val(x):
        k = 1 + 0.15 * len(x["dependents"])
        if focus == "low_cost": return x["risk"] * k / max(x["cost_inr"], 1)
        if focus == "data_protection": return x["risk"] * SENSW[x["sensitivity"]] * k / x["effort_days"]
        return x["risk"] * k / x["effort_days"]
    todo.sort(key=val, reverse=True); cum, rows = 0, []
    for i, x in enumerate(todo, 1):
        cum += x["effort_days"]
        rows.append({"order": i, "id": x["id"], "name": x["name"], "priority": x["priority"], "risk": x["risk"], "effort_days": x["effort_days"], "cost_inr": x["cost_inr"],
                     "month": math.ceil(cum / max(capacity, 1)), "why": f"risk {x['risk']}, {len(x['dependents'])} dependent system(s), about {x['effort_days']} days"})
    return {"rows": rows, "total_days": round(cum, 1), "total_cost": sum(r["cost_inr"] for r in rows), "months": math.ceil(cum / max(capacity, 1)) if rows else 0}

def evidence_md(nid):
    r = LAST.get(nid)
    if not r: return None
    L = [f"# Migration Test Evidence: {r['name']}", f"Generated: {r['time']} | T_Q assumed: {r['t_q']} years", "",
         f"- Change tested: {r['from']} -> {r['to']}", f"- Risk score: {r['before']} -> {r['after']}", f"- Verdict: **{r['verdict']}**",
         f"- Applied after two-step approval: {r.get('applied', 'not applied')}", "", "## Checks", "| Check | Result | Detail |", "|---|---|---|"]
    L += [f"| {c[0]} | {c[1]} | {c[2]} |" for c in r["checks"]]
    L += ["", "## Verify on the real system before go-live", "- Hybrid key exchange test: `openssl s_client -connect HOST:443 -groups X25519MLKEM768` (OpenSSL 3.5+)",
          "- Re-scan the site in Postera and compare reports.", "", "_This is a rule-based simulation in the Postera digital twin, not a test on the live system._"]
    return "\n".join(L)

def report_md(t_q):
    v, p = view(t_q), plan(t_q)
    L = ["# POSTERA Quantum Readiness Report", f"Generated: {time.strftime('%Y-%m-%d %H:%M')} | T_Q assumed: {t_q} years", "", f"**Readiness score: {readiness(t_q)}/100**", "",
         "## Systems", "| System | Algorithm | Risk | Priority | Depended on by |", "|---|---|---|---|---|"]
    L += [f"| {x['name']} | {x['algorithm']}-{x['key_size']} | {x['risk']} | {x['priority']} | {', '.join(x['dependents']) or '-'} |" for x in v]
    L += ["", "## Recommended upgrade order", "| # | System | Month | Days | Est. cost (INR) |", "|---|---|---|---|---|"]
    L += [f"| {r['order']} | {r['name']} | {r['month']} | {r['effort_days']} | {r['cost_inr']:,} |" for r in p["rows"]]
    L += ["", f"Total: {p['total_days']} person-days, about INR {p['total_cost']:,}. Costs assume INR {RATE}/person-day (adjustable).", "", "## Posture history"]
    L += [f"- {h['time']}: {h['label']} (readiness {h['readiness']})" for h in HIST[-8:]]
    return "\n".join(L)
snapshot("Baseline", 12.0)
