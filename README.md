⚫ Postera: Post-Quantum Readiness Dashboard

Scan a website, see how exposed it is to future quantum computers, and get a prioritised, plain-language fix plan in English and Odia. Built by Team Nodal.

⚫ What it does

- Live TLS scanner: reads the TLS version, certificate lock, issuer and expiry of any public website.
- Detects hybrid post-quantum key exchange (`X25519MLKEM768`) with a hand-built TLS 1.3 handshake.
- Risk score (0-100) and priority (P1-P4) using Mosca's inequality.
- Explainable score with SHAP-style attribution bars.
- Crypto dependency graph showing which websites depend on which certificate issuer, lock and key exchange.
- Migration guidance in English and Odia, with a quality check against the scan data.
- PDF readiness report.

⚫ Screenshots

⚫ Dashboard

![Postera Dashboard](docs/dashboard.png)

⚫ Dependency Graph

![Postera Dependency Graph](docs/graph.png)

⚫ Tech stack

React, Vite, Tailwind CSS, Recharts | Python, FastAPI, SQLAlchemy | SQLite locally, PostgreSQL in Docker | Python ssl and cryptography | ReportLab

⚫ Run locally

**Backend**

```bash
pip install -r backend/requirements.txt
```

On Windows:

```cmd
set PYTHONPATH=.
uvicorn backend.app.main:app --port 8000
```

**Frontend**

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 in your browser.

**Docker**

Docker files are included but have not been tested.

⚫ How the score works

Risk is high when:

`Years the data must stay secret + Years needed to migrate > Years until quantum computers arrive (T_Q)`

The assumed value of `T_Q` is 12 years.

The score is calculated as:

`100 x lock vulnerability x sigmoid(margin / 3)`

⚫ Limitations

- The risk engine is rule-based, not a trained ML model. T_Q, migration times and thresholds are adjustable assumptions.
- Scans see only publicly visible encryption details.
- The key-exchange test can misreport a server that supports hybrid but prefers a classical group.
- The Odia text should be reviewed by a native speaker.

⚫ Responsible use

Scan only websites you own or have permission to test.

⚫ Team
Team Nodal

Meet the team behind Postera: Post-Quantum Readiness Dashboard.

Our Contributors

1. Sushrita Gargari | Team Lead & Domain Lead

Project planning and overall coordination.

Domain research and problem analysis.

Guiding the project's direction and objectives.

2. Ansuman Panda | Technical Lead & Prototype Developer

Prototype development and implementation.

Technical architecture and integration.

Bringing the project concepts into a working prototype.

3. Vishal Prakash Sharma | Research & Technical Support

Technology research and exploration.

Testing and validation.

Technical assistance and support.

4. Sansriti Kumari | Documentation & Presentation Lead

Project documentation.

UI/UX support.

Presentation and project communication.
