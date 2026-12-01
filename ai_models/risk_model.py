"""Model A: Mosca's inequality  T_secret + T_migrate > T_Qarrival -> risk score, priority, attributions."""
import math
SHOR = {"RSA","ECC","ECDSA","DH","DSA","ECDH"}
GROVER = {"AES","3DES"}
SENS = {"low":1,"medium":2,"high":3,"critical":4}

def score_asset(a: dict, t_q: float = 12.0) -> dict:
    algo, bits = a["algorithm"].upper(), a["key_size"]
    vuln = 1.0 if algo in SHOR else (0.5 if algo in GROVER and bits < 256 else 0.1)
    s = SENS[a["sensitivity"]]; t_s = a["confidentiality_years"]
    t_m = a.get("migration_years") or (s + (1 if bits >= 3072 else 0))          # heuristic migration years
    margin = t_s + t_m - t_q
    risk = round(100 * vuln * (1 / (1 + math.exp(-margin / 3))), 1)
    raw = {"algorithm_vulnerability": vuln*40, "data_lifetime": t_s*2.5, "migration_time": t_m*2.5,
           "data_sensitivity": s*5, "quantum_arrival_time": -t_q*1.5}
    tot = sum(abs(v) for v in raw.values()) or 1
    weights = {k: round(v/tot, 3) for k, v in raw.items()}   # SHAP-style signed shares
    prio = "P1" if risk >= 75 else "P2" if risk >= 50 else "P3" if risk >= 25 else "P4"
    return {"risk_score": risk, "priority": prio, "mosca_violated": margin > 0, "margin_years": margin, "feature_weights": weights}
