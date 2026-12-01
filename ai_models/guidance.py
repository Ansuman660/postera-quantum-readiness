"""Model B: grounded guidance. Every sentence is a template filled ONLY from scan data, so nothing can be invented.
Odia text is written in full (not machine-translated) and should be reviewed by a native speaker. Includes a quality check."""
import re

def report_md(a: dict, r: dict, lang="en") -> str:
    y, lock, risky = a["confidentiality_years"], f"{a['algorithm']}-{a['key_size']}", r["mosca_violated"]
    if lang == "or":
        why = (f"ତଥ୍ୟକୁ {y} ବର୍ଷ ଗୁପ୍ତ ରଖିବାକୁ ପଡ଼ିବ, କିନ୍ତୁ ମାଇଗ୍ରେସନ୍ ଶେଷ ହେବା ପୂର୍ବରୁ କ୍ୱାଣ୍ଟମ୍ କମ୍ପ୍ୟୁଟର ଆସିପାରେ।" if risky
               else "ବର୍ତ୍ତମାନ ଏହା ସୁରକ୍ଷିତ ସୀମା ମଧ୍ୟରେ ଅଛି, ତଥାପି ପୂର୍ବରୁ ଯୋଜନା କରନ୍ତୁ।")
        steps = [f"`{lock}` ର ସମସ୍ତ ବ୍ୟବହାର ସ୍ଥାନର ତାଲିକା ପ୍ରସ୍ତୁତ କରନ୍ତୁ।", "ML-KEM-768 (କି ଏକ୍ସଚେଞ୍ଜ) ଓ ML-DSA (ଦସ୍ତଖତ) ବ୍ୟବହାର କରନ୍ତୁ।",
                 "ପ୍ରଥମେ ହାଇବ୍ରିଡ୍ ମୋଡ୍ (ପାରମ୍ପରିକ + ML-KEM) ଚଲାନ୍ତୁ, ତା'ପରେ ପୁରୁଣା କି ବନ୍ଦ କରନ୍ତୁ।", "ପୁନର୍ବାର ସ୍କାନ୍ କରି ନିଶ୍ଚିତ କରନ୍ତୁ।"]
        head = (f"## {a['name']}\n**ପ୍ରାଥମିକତା:** {r['priority']}  \n**ବିପଦ ସ୍କୋର:** {r['risk_score']}/100\n\n**ଏହା କାହିଁକି ଗୁରୁତ୍ୱପୂର୍ଣ୍ଣ:** {why}\n\n**ପଦକ୍ଷେପ:**\n")
    else:
        why = (f"Data must stay secret {y} yrs, but quantum computers may arrive before migration finishes." if risky else "Inside the safe window today, but plan ahead.")
        steps = [f"Inventory every use of `{lock}`.", "Replace with ML-KEM-768 (key exchange) and ML-DSA (signatures).",
                 "Run hybrid mode (classical + ML-KEM) first, then retire old keys.", "Re-scan to confirm."]
        head = f"## {a['name']}\n**Priority:** {r['priority']}  \n**Risk score:** {r['risk_score']}/100\n\n**Why it matters:** {why}\n\n**Steps:**\n"
    return head + "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps))

def quality_check(a: dict, r: dict, md: str, lang="en") -> dict:
    """Grounding check: every fact in the report must match the scan data. Failing reports are flagged 'needs improvement'."""
    odia, letters = len(re.findall(r"[\u0B00-\u0B7F]", md)), len(re.findall(r"[^\W\d_]", md))
    c = [("Risk score matches scan data", f"{r['risk_score']}" in md), ("Priority matches scan data", r["priority"] in md),
         ("Lock type matches scan data", f"{a['algorithm']}-{a['key_size']}" in md), ("Recommends ML-KEM and ML-DSA", "ML-KEM" in md and "ML-DSA" in md)]
    if r["mosca_violated"]: c.append(("Secrecy years match the input", str(a["confidentiality_years"]) in md))
    if lang == "or": c.append(("Odia text present", odia > 0.3 * max(letters, 1)))
    return {"passed": all(x[1] for x in c), "checks": c}
