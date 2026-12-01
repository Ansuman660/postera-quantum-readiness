"""PDF export of the readiness report, built only from real scan results."""
import time
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

BURG, CREAM = colors.HexColor("#7B1E3A"), colors.HexColor("#F7F0E3")
PC = {"P1": colors.HexColor("#8E1F3A"), "P2": colors.HexColor("#C9962E"), "P3": colors.HexColor("#B07A4B"), "P4": colors.HexColor("#5C8A66")}
SS = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=SS["Title"], textColor=BURG, fontSize=20, alignment=0)
H2 = ParagraphStyle("h2", parent=SS["Heading2"], textColor=BURG, spaceBefore=10)
B = ParagraphStyle("b", parent=SS["BodyText"], fontSize=9, leading=12)
C = ParagraphStyle("c", parent=B, fontSize=8, leading=10)
def P(x, s=B): return Paragraph(str(x), s)
def table(rows, widths, pcol=None):
    t = Table([[P(c, C) for c in r] for r in rows], colWidths=[w * mm for w in widths], repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), BURG), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#D9C8AE")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM])]
    if pcol is not None:
        st += [("BACKGROUND", (pcol, i), (pcol, i), PC[r[pcol]]) for i, r in enumerate(rows[1:], 1) if r[pcol] in PC]
    t.setStyle(TableStyle(st)); return t

def report_pdf(rows, t_q):
    rows = [r for r in rows if r.get("details")]; n = len(rows)
    ready = sum(r["details"]["kx"]["status"] == "hybrid" for r in rows); avg = round(sum(r["risk_score"] for r in rows) / n, 1) if n else 0
    S = [P("POSTERA Quantum Readiness Report", H1), P(f"Generated {time.strftime('%d %b %Y, %H:%M')} | Assumed years until quantum computers break today's locks (T_Q): {t_q:g}", C),
         P("1. Summary", H2),
         table([["Websites scanned", "Quantum-safe key exchange", "Need attention", "Average risk", "Readiness"], [n, ready, n - ready, avg, f"{round(100 - avg, 1)}/100" if n else "-"]], [34, 48, 34, 30, 30])]
    if not n: return build(S + [P("No websites have been scanned yet.")])
    S += [P("2. How to read this report", H2),
          P("<b>Risk score (0-100)</b> comes from Mosca's rule: if (years the data must stay secret + years needed to migrate) is more than the years until quantum computers arrive (T_Q), the data is at risk. "
            "The score also depends on how breakable the lock is. <b>Priority</b>: P1 = 75 or more, P2 = 50-74, P3 = 25-49, P4 = below 25. "
            "<b>Key exchange</b> protects recorded traffic (urgent). <b>Certificate signatures</b> matter later and cannot be used on traffic recorded earlier."),
          P("3. Scanned websites", H2),
          table([["Website", "TLS", "Certificate lock", "Key exchange", "Issuer", "Expires (days)", "Risk", "Priority"]] +
                [[r["name"], r["details"]["tls"], f"{r['details']['cert_algorithm']}-{r['details']['cert_bits']}", r["details"]["kx"]["group"] or "unverified", r["details"]["issuer"],
                  r["details"]["days"], r["risk_score"], r["priority"]] for r in rows], [34, 14, 24, 32, 32, 16, 12, 14], pcol=7),
          P("4. Recommended upgrade order (highest risk first)", H2),
          table([["#", "Website", "Risk now", "Risk after hybrid key exchange", "Actions"]] +
                [[i, r["name"], r["risk_score"], r["after"], "<br/>".join("&bull; " + a for a in r["actions"])] for i, r in enumerate(rows, 1)], [8, 34, 16, 28, 94]),
          P("5. Assumptions and limitations", H2),
          P("T_Q, default migration times and the priority cut-offs are adjustable assumptions, not official figures. Scans read only what a website shows publicly (TLS version, certificate, key exchange) "
            "and cannot see internal systems. The key-exchange test can misreport a server that supports hybrid but prefers a classical group. Verify every change on the real system before go-live.")]
    return build(S)

def build(story):
    buf = BytesIO()
    def foot(c, d): c.setFont("Helvetica", 8); c.setFillColor(colors.grey); c.drawString(15 * mm, 8 * mm, "POSTERA | Quantum Readiness Report"); c.drawRightString(195 * mm, 8 * mm, f"Page {d.page}")
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=16 * mm).build(story, onFirstPage=foot, onLaterPages=foot)
    return buf.getvalue()
