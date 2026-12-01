\# Postera: Post-Quantum Readiness Dashboard



Scan a website, see how exposed it is to future quantum computers, and get a prioritised, plain-language fix plan in English and Odia. Built by Team Nodal.



\## What it does

\- Live TLS scanner: reads the TLS version, certificate lock, issuer and expiry of any public website

\- Detects hybrid post-quantum key exchange (X25519MLKEM768) with a hand-built TLS 1.3 handshake

\- Risk score (0-100) and priority (P1-P4) using Mosca's inequality

\- Explainable score with SHAP-style attribution bars

\- Crypto dependency graph showing which websites depend on which certificate issuer, lock and key exchange

\- Migration guidance in English and Odia, with a quality check against the scan data

\- PDF readiness report



\## Screenshots

!\[Dashboard](docs/dashboard.png)

!\[Dependency graph](docs/graph.png)



\## Tech stack

React, Vite, Tailwind CSS, Recharts | Python, FastAPI, SQLAlchemy | SQLite locally, PostgreSQL in Docker | Python ssl and cryptography | ReportLab



\## Run locally

Backend: `pip install -r backend/requirements.txt`, then `set PYTHONPATH=.` (Windows) and `uvicorn backend.app.main:app --port 8000`



Frontend: `cd frontend`, `npm install`, `npm run dev`, then open http://localhost:5173



Docker files are included but have not been tested.



\## How the score works

Risk is high when (years the data must stay secret + years needed to migrate) is greater than the years until quantum computers arrive (T\_Q, assumed 12). The score is 100 x lock vulnerability x sigmoid(margin / 3).



\## Limitations

\- The risk engine is rule-based, not a trained ML model. T\_Q, migration times and thresholds are adjustable assumptions.

\- Scans see only publicly visible encryption details.

\- The key-exchange test can misreport a server that supports hybrid but prefers a classical group.

\- The Odia text should be reviewed by a native speaker.



\## Responsible use

Scan only websites you own or have permission to test.



\## Team

Team Nodal

