# MicroCareer — AI-Powered Platform for Practical Experience Before Graduation

**Tagline:** *Build Experience Before Graduation.*  
**Theme:** Career-Tech | Artificial Intelligence + Data Science

MicroCareer is a full-stack Python & Streamlit web application connecting college students with beginner-friendly real-world projects, AI-generated practice projects, transparent TF-IDF + rule-based skill matching, rubric-backed mentor feedback, and shareable student portfolios.

---

## Key Features

- **Public Career-Tech Landing Page:** Complete 9-section homepage introducing MicroCareer, project categories, explainable AI matching, student/employer benefits, sample portfolio previews, and FAQs.
- **Role-Based Authentication & Security:** Separate Student, Employer, and protected Administrator login flows using salted password hashing, email uniqueness checks, and strict role-based route protection. No public admin signup exists.
- **Student Experience:**
  - Database-backed Student Dashboard with 6 KPI cards, progress bars, and interactive Plotly skill charts.
  - Profile & Skills Management separating **Self-Reported** skills from **Assessed** skills earned through approved deliverables.
  - Searchable & filterable **Project Catalogue** with pagination, bookmarks, and listing reporting.
  - **AI Recommendation Engine** combining TF-IDF cosine similarity and deterministic rule-based scoring (skill overlap, proficiency fit, interests, weekly availability) with transparent match breakdowns and next-skill suggestions.
  - **AI Practice Project Studio** generating structured practice projects on demand across skills, difficulty levels, and durations (clearly labelled as practice work, not client work).
  - **Applications & Task Workspace** supporting duplicate prevention, withdrawals, safe file uploads (extension allowlist & size limit), submission, and revision resubmissions.
  - **Feedback-Backed Portfolio & Public Sharing** (`?portfolio=<slug>`) with strict privacy controls that never expose email addresses or private files.
  - **Career-Readiness Tracker** visualizing rubric feedback trends, demonstrated skills, and next recommended projects (explicitly framed as a learning progress indicator, not an employment guarantee).
- **Employer / Mentor Experience:** Organisation profile management, project creation & drafts, applicant skill inspection, acceptance/rejection workflows, deliverable review, and 4-dimension rubric evaluation.
- **Protected Admin Governance:** Employer approval queue, project moderation & reported listing review, AI-Practice mentor review queue, user activation controls, and immutable audit logs.

---

## Project Structure

```text
microcareer/
├── app.py                      # Main Streamlit entry point & RBAC router
├── requirements.txt            # Production dependencies
├── README.md
├── .env.example                # Environment variable template
├── .gitignore
├── .streamlit/config.toml      # Brand theme & server configuration
├── assets/
│   ├── logo.png                # MicroCareer brand mark
│   └── styles.css              # Custom SaaS styling
├── components/
│   ├── dashboard_cards.py
│   ├── navbar.py
│   ├── project_card.py
│   ├── sidebar.py
│   └── theme.py
├── database/
│   ├── connection.py           # Engine, sessions, SQLite/PostgreSQL resolution
│   ├── initialize.py           # Schema initialization, migrations & core skills
│   ├── models.py               # 14 relational models
│   └── seed_data.py            # Safe idempotent demo data seeder
├── pages/                      # All 16 modular application views
├── services/                   # Auth, AI matching, practice generator, workflows
└── tests/                      # Automated pytest suite
```

---

## Local Setup & Running

### 1. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

To provision a protected Administrator account, set these variables in `.env` (never commit `.env` to Git):

```env
MICROCAREER_ADMIN_EMAIL=admin@yourdomain.edu
MICROCAREER_ADMIN_PASSWORD=YourStrongAdminPassword123!
MICROCAREER_ADMIN_NAME=Platform Administrator
```

### 3. Initialize Database & Optional Demo Data

Initialize tables and core skills:

```bash
python -m database.initialize
```

Optionally seed clearly-labelled sample students, `[Demo]` employers, and 16 varied projects for judging or demonstration:

```bash
python -m database.seed_data
```

> **Demo Accounts (created only when `database.seed_data` is run):**  
> Sample student: `aarav.sharma@student.demo` | Demo employer: `ops@greenleaf.demo`  
> Demo password for seeded demo accounts: `DemoPass123!`  
> Administrator credentials are never hardcoded and must be configured via environment variables / secrets.

### 4. Launch the Application

```bash
streamlit run app.py
```

---

## Running Automated Tests

```bash
python -m pytest -v
```

---

## Deploying to GitHub & Streamlit Community Cloud

> **Database Persistence Note:** Streamlit Community Cloud uses an ephemeral filesystem where local SQLite files are reset when containers restart or redeploy. For persistent cloud deployments, configure an external managed PostgreSQL database (such as Neon or Supabase) via `DATABASE_URL` in Streamlit Cloud Secrets.

### 1. Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit: MicroCareer full-stack platform"
git branch -M main
git remote add origin https://github.com/<your-username>/microcareer.git
git push -u origin main
```

### 2. Deploy on Streamlit Community Cloud

1. Visit [share.streamlit.io](https://share.streamlit.io/) and connect your GitHub repository.
2. Set **Main file path** to `app.py`.
3. Open **Advanced settings → Secrets** and add your TOML secrets:

```toml
DATABASE_URL = "postgresql+psycopg2://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
MICROCAREER_ADMIN_EMAIL = "admin@yourdomain.edu"
MICROCAREER_ADMIN_PASSWORD = "YourStrongAdminPassword123!"
MICROCAREER_ADMIN_NAME = "Platform Administrator"
REQUIRE_EMPLOYER_APPROVAL = "true"
REQUIRE_PROJECT_APPROVAL = "true"
AUTO_SEED_DEMO = "false"
```

4. Click **Deploy** and verify all routes, authentication, and database persistence on the live app URL.
