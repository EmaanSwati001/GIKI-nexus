# GIKI Nexus

GIKI Nexus is an academic and research discovery platform designed for the Ghulam Ishaq Khan Institute of Engineering Sciences and Technology (GIKI). It enables students, faculty, and researchers to explore courses, faculties, research areas, and publications, while laying the foundation for an intelligent project teammate discovery engine.

---

## 1. Project Overview

GIKI Nexus addresses two core problem areas:

1. **Academic & Research Discovery:**
   - Explore academic units (faculties and departments), faculty profiles, publications, and normalized research domains.
   - Trace course offerings, credit breakdowns, and prerequisite sequences across degree programs.
   - Establish relationship graphs connecting researchers, academic disciplines, and curricula.
2. **Project Teammate Discovery:**
   - Voluntary student profiles highlighting skills, interests, and project experience.
   - Transparent, privacy-conscious matching based on complementary skillsets and shared research topics.

> **Note on CourseHub Isolation:** CourseHub is an external reference project. GIKI Nexus maintains an independent codebase, data models, backend, and database. No direct database or API connection to CourseHub is established; static data snapshots are used for initial seed cross-checks.

---

## 2. Features

- **Academic discovery:** units, faculty, courses (with prerequisite chains), publications, research areas, programs, a knowledge graph, and CourseHub resource links.
- **AI Academic Assistant:** answers from the dataset, separating verified facts from missing or uncertain data. Works offline; uses Gemini or Groq when an API key is set.
- **Teammate Finder:** voluntary student profiles, project recruiting, explainable matching, applications with consent-based contact sharing, withdrawing requests, removing or leaving team members, automatic closing when a team is full, and in-app notifications (My Space → Notifications).
- **GIKI sign-in (optional):** "Sign in with Google" restricted to `@giki.edu.pk`. Signed-in students manage their own profiles and projects without ownership keys. Off unless `GOOGLE_CLIENT_ID` is set; ownership keys work either way.
- **Rate limiting:** per-IP limits on the assistant, sign-in, and Teammate Finder writes.

---

## 3. Project Structure

```text
GIKI-nexus/
├── backend/app/
│   ├── api/routes/        # FastAPI routes: academic, teammates, assistant, auth
│   ├── core/              # config, GIKI sign-in (auth.py), rate limiting
│   ├── database/          # SQLite session + academic repository
│   ├── data_processing/   # cleaning, validation, and pipeline
│   ├── graph/             # in-memory knowledge graph (networkx)
│   ├── models/ schemas/   # SQLAlchemy models, Pydantic schemas
│   └── services/          # teammate, matching, assistant, LLM client
├── backend/tests/         # API, workflow, sign-in, rate-limit tests
├── frontend/              # React + Vite + Tailwind app
│   ├── src/               # pages, components, contexts, hooks
│   ├── e2e/               # Playwright browser tests
│   └── standalone_dashboard.html  # legacy single-file dashboard (/dashboard)
├── GIKI_Nexus_dataset/    # tracked seed dataset (read-only source)
├── data/                  # processed/ (auto-built), raw/, sample/, teammates.db
├── scripts/               # pipeline, validation, seeding, audits
├── tests/                 # data processing, assistant, matching tests
├── .github/workflows/     # CI: backend tests, frontend build, browser tests
├── Dockerfile, docker-compose.yml
├── Makefile, run_dev.sh, run_app.sh   # macOS / Linux
└── run_dev.bat, run_app.bat           # Windows
```

---

## 4. Getting Started

### Prerequisites
- Python 3.10+ (CI uses 3.12; tested locally on 3.13)
- Node.js 18+ and npm

### Install
```bash
pip install -r requirements.txt
npm ci --prefix frontend
```
Or on macOS / Linux: `make install`.

Optional settings live in `.env` (copy `.env.example`). Everything has a working default.

### Run
| | macOS / Linux | Windows |
|---|---|---|
| **Development** (API on :8000 with reload, Vite on :5173) | `./run_dev.sh` or `make dev` | `run_dev.bat` |
| **Single server** (builds frontend, serves all on :8000) | `./run_app.sh` or `make app` | `run_app.bat` |
| **Docker** (http://localhost:8000) | `docker compose up --build` | same |

On first start the backend builds `data/processed/` from `GIKI_Nexus_dataset/out/` and creates the SQLite database (`data/teammates.db`), adding any missing tables to an existing one. Set `SEED_DEMO_DATA=false` to skip the sample profiles and projects.

### Turn on GIKI sign-in
1. In Google Cloud Console, create an OAuth client of type **Web application**.
2. Add your site under **Authorized JavaScript origins** (e.g. `http://localhost:8000` and `http://localhost:5173`).
3. In `.env`, set `GOOGLE_CLIENT_ID=<client id>` and a fixed `SESSION_SECRET` (`python3 -c "import secrets; print(secrets.token_hex(32))"`).
4. Restart. A "Sign in with Google" button appears in the sidebar. Set `REQUIRE_SIGN_IN=true` to require it for new profiles.

### Data pipeline and validation
```bash
python scripts/run_pipeline.py                         # rebuild data/processed
python scripts/validate_data.py --target data/processed
```
The pipeline normalizes text and credits, resolves the research-area ID collision, removes 97 duplicate publication citations, flags prospectus name mismatches, builds the curation queue in `data/processed/needs_review.json`, and leaves the source files untouched.

### Tests
```bash
python -m pytest tests backend/tests -q   # 151 backend tests
make e2e                                  # Playwright browser tests (builds frontend first)
```
Before the first browser test run: `cd frontend && npx playwright install chromium`.

CI (`.github/workflows/ci.yml`) runs the backend tests, data validation, the frontend build, and the browser tests on every push to `main` and on pull requests.

---

## 5. Dataset Summary

| Entity | Raw Records | Processed Records | Key Characteristics |
|---|---|---|---|
| **Academic Units** | 9 | 9 | FCSE, FEE, FME, FBS, FMCE (with DMSE & DChE), DCvE, MGS |
| **Faculty Profiles** | 181 | 181 | 161 verified; 31 designation discrepancies parsed; 1 dual appointment (`fbs`, `fee`) |
| **Courses** | 647 | 647 | 100% assigned to units (536 prospectus-verified + 111 prefix-mapped; 0 unresolved); 5 missing prerequisite codes tracked |
| **Publications** | 2,893 | 2,796 | 97 duplicate citations removed; 2,663 with verified years |
| **Research Areas** | 657 | 656 | 1 ID collision resolved; normalized topic labels |
| **Programs** | 15 | 15 | Bachelor of Science degree programs |
| **Other Personnel** | 20 | 20 | Non-faculty / former staff isolated from active faculty graph |
| **Instructor Links** | 190 | 190 | 124 matched, 6 suggested, 17 needs_review, 43 unmatched (100% preserved) |
| **Curation Queue** | 36 | 378 | Categorized into 142 resolved, 63 needs_review, 173 informational |

For comprehensive master documentation of the entire project, refer to [PROJECT_MASTER_DOCUMENTATION.md](PROJECT_MASTER_DOCUMENTATION.md).  
For detailed field descriptions, refer to [docs/data_dictionary.md](docs/data_dictionary.md).  
For the complete data quality analysis, refer to [docs/data_audit_report.md](docs/data_audit_report.md).
