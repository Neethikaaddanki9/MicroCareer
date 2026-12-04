"""AI-Generated Practice Project Generator with deterministic template fallback."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List, Tuple

from sqlalchemy import select

from database.connection import db_session
from database.models import Application, Project, ProjectSkill, StudentProfile, Submission
from services.auth_service import get_or_create_skill

PRACTICE_TEMPLATES: Dict[Tuple[str, str], Dict] = {
    ("Python", "Beginner"): {
        "title": "Student Marks & GPA Calculator CLI Tool",
        "problem_statement": "First-year students often track semester grades manually in scattered notes. Build a clean Python CLI application that validates subject marks, calculates weighted GPA, and exports a formatted report.",
        "objectives": "1. Practice Python functions, dictionaries, and input validation.\n2. Handle edge cases like invalid marks or empty subjects.\n3. Export summary results to CSV or JSON.",
        "instructions": "1. Create a Python script accepting student name, subjects, credits, and marks (0-100).\n2. Map percentage marks to letter grades and grade points.\n3. Compute semester GPA and generate a summary file.\n4. Include at least 5 unit tests verifying edge cases.",
        "skills": ["Python", "Git/GitHub"],
        "deliverables": "GitHub repository with source code, sample output report, and README explaining how to run it.",
        "evaluation_criteria": "Code readability (30%), input validation & edge cases (30%), accurate GPA calculation (25%), documentation (15%).",
    },
    ("Python", "Intermediate"): {
        "title": "Automated Expense Categoriser & Monthly Budget Reporter",
        "problem_statement": "Students living on a monthly allowance struggle to see where their spending goes. Build a Python script that ingests raw bank/UPI CSV exports, categorises expenses using keyword rules, and produces a monthly spending breakdown.",
        "objectives": "1. Process CSV transaction logs cleanly using Python/Pandas.\n2. Categorise transactions into Food, Transport, Study, Utilities, and Other.\n3. Flag top spending categories and anomalies.",
        "instructions": "1. Create a sample CSV dataset of 50+ student transactions.\n2. Write modular parsing and rule-based categorisation functions.\n3. Output a summary CSV and terminal report showing category totals and budget alerts.",
        "skills": ["Python", "Pandas", "Data Analysis"],
        "deliverables": "Python package/script, sample dataset, generated summary output, and README.",
        "evaluation_criteria": "Modular architecture (30%), categorisation accuracy (30%), error handling (20%), clear output (20%).",
    },
    ("Python", "Advanced"): {
        "title": "Resume-to-Job Keyword Gap Analyser API & Report",
        "problem_statement": "Applicants rarely know which technical skills are missing from their resume before applying. Build a Python NLP pipeline using TF-IDF and skill extraction to compare a resume against job descriptions.",
        "objectives": "1. Implement text preprocessing and TF-IDF cosine similarity.\n2. Extract matched vs missing technical skills.\n3. Generate a structured JSON/Markdown readiness report.",
        "instructions": "1. Build a text cleaner and skill dictionary matcher.\n2. Score similarity across 5 sample job descriptions.\n3. Rank matching roles and highlight top 3 skills to learn next.",
        "skills": ["Python", "Machine Learning", "Data Analysis"],
        "deliverables": "Source repository, sample inputs/outputs, unit tests, and architecture notes.",
        "evaluation_criteria": "Algorithmic accuracy (35%), clean modular design (30%), test coverage (20%), documentation (15%).",
    },
    ("Excel", "Beginner"): {
        "title": "Clean & Summarise a Student Attendance Dataset",
        "problem_statement": "Raw attendance spreadsheets exported from campus portals often contain duplicate rows, inconsistent date formats, and missing values. Clean a sample attendance sheet and build a summary table.",
        "objectives": "1. Standardise dates, student IDs, and attendance status labels.\n2. Remove duplicates and handle missing entries.\n3. Calculate attendance percentages per student using formulas/Pivot Tables.",
        "instructions": "1. Create or load a 40-row messy attendance sheet.\n2. Use TRIM, PROPER, COUNTIF, and conditional formatting to flag students below 75%.\n3. Add a summary dashboard tab.",
        "skills": ["Excel", "Data Analysis"],
        "deliverables": "Cleaned `.xlsx` workbook with raw data tab, cleaned tab, and summary dashboard tab + brief writeup.",
        "evaluation_criteria": "Data cleanliness (35%), formula accuracy (30%), visual clarity (20%), summary insights (15%).",
    },
    ("Data Analysis", "Intermediate"): {
        "title": "Analyse Monthly Campus Store Sales & Create Visualisations",
        "problem_statement": "A campus bookstore wants to understand seasonal demand across textbooks, stationery, and electronics. Analyse 6 months of sales records and present actionable visualisations.",
        "objectives": "1. Clean and aggregate sales data by month and product category.\n2. Identify peak periods, top-revenue items, and slow-moving stock.\n3. Build 4 clear charts communicating findings.",
        "instructions": "1. Load the sales CSV into Pandas.\n2. Compute monthly revenue trends, average order value, and category shares.\n3. Create Matplotlib/Plotly charts and write a 1-page executive summary.",
        "skills": ["Data Analysis", "Pandas", "Data Visualisation", "Matplotlib"],
        "deliverables": "Jupyter Notebook or Python script, exported charts, and written insight summary.",
        "evaluation_criteria": "Analytical depth (35%), chart clarity & labelling (30%), code hygiene (20%), business recommendations (15%).",
    },
    ("SQL", "Beginner"): {
        "title": "Library Book Lending Relational Database & Queries",
        "problem_statement": "Design a clean relational SQLite/SQL schema for a college library tracking books, student borrowers, and loan due dates, and write analytical queries to detect overdue books.",
        "objectives": "1. Design normalised tables with primary and foreign keys.\n2. Populate realistic sample records.\n3. Write JOIN, GROUP BY, and HAVING queries.",
        "instructions": "1. Write `schema.sql` with `books`, `members`, and `loans` tables.\n2. Insert at least 15 books and 10 loans.\n3. Write 8 queries covering most-borrowed books, overdue loans, and active borrowers.",
        "skills": ["SQL", "Data Analysis"],
        "deliverables": "`.sql` schema + seed script, query file with expected outputs, and brief explanation.",
        "evaluation_criteria": "Schema normalisation (30%), query correctness (40%), edge case coverage (15%), clarity (15%).",
    },
    ("Web Development", "Beginner"): {
        "title": "Responsive Student Event Registration Webpage",
        "problem_statement": "A college tech club needs a clean, mobile-friendly registration webpage for an upcoming coding workshop with client-side form validation.",
        "objectives": "1. Structure semantic HTML5 sections (hero, agenda, registration form).\n2. Style responsively with CSS Flexbox/Grid.\n3. Validate email, college year, and track selection in JavaScript.",
        "instructions": "1. Build `index.html`, `styles.css`, and `script.js`.\n2. Add clear inline validation feedback and confirmation banner on submit.\n3. Verify layout on desktop and mobile widths.",
        "skills": ["Web Development", "HTML/CSS", "JavaScript"],
        "deliverables": "GitHub repo or live demo URL with HTML/CSS/JS files and screenshots.",
        "evaluation_criteria": "Responsive layout (30%), form validation UX (30%), clean semantic HTML/CSS (25%), accessibility (15%).",
    },
    ("UI/UX", "Beginner"): {
        "title": "Campus Study Room Booking Mobile App Wireframe",
        "problem_statement": "Students struggle to find available group study rooms during exam weeks. Design a clean 4-screen mobile user flow for discovering, filtering, and booking study rooms.",
        "objectives": "1. Map the user journey from search to booking confirmation.\n2. Design consistent typography, colour hierarchy, and empty states.\n3. Document usability choices.",
        "instructions": "1. Create wireframes/mockups in Figma for Home, Room Detail, Time Picker, and Booking Confirmation.\n2. Ensure clear status badges (Available / Reserved) and accessible contrast.\n3. Export interactive prototype link or PDF walkthrough.",
        "skills": ["UI/UX", "Figma", "Graphic Design"],
        "deliverables": "Figma share link or PDF design deck with rationale.",
        "evaluation_criteria": "User flow clarity (35%), visual consistency (30%), accessibility & contrast (20%), rationale (15%).",
    },
    ("Machine Learning", "Intermediate"): {
        "title": "Student Study-Habit & Exam Score Predictor Baseline",
        "problem_statement": "Explore how study hours, attendance, and practice quiz scores correlate with final exam outcomes using an interpretable Scikit-learn regression model.",
        "objectives": "1. Perform exploratory data analysis and train/test split.\n2. Train Linear Regression and Random Forest baselines.\n3. Evaluate RMSE/R2 and interpret feature importance responsibly.",
        "instructions": "1. Generate or load a clean synthetic student study dataset (200+ rows).\n2. Compare two models using cross-validation.\n3. Document model limitations and ethical considerations.",
        "skills": ["Machine Learning", "Python", "Pandas", "Data Visualisation"],
        "deliverables": "Notebook/Python script, evaluation metrics table, and model card summary.",
        "evaluation_criteria": "Proper train/test hygiene (35%), evaluation metrics & charts (30%), code clarity (20%), ethical framing (15%).",
    },
}

DURATION_MAP = {
    "1 Week": 1,
    "2 Weeks": 2,
    "3 Weeks": 3,
    "4 Weeks": 4,
}


def generate_practice_brief(
    skill: str,
    difficulty: str,
    duration: str,
    category: str,
) -> Dict:
    """Generate a structured AI practice project brief using curated templates + dynamic adaptation."""
    skill_clean = (skill or "Python").strip()
    diff_clean = difficulty if difficulty in ("Beginner", "Intermediate", "Advanced") else "Beginner"
    dur_clean = duration if duration in DURATION_MAP else "2 Weeks"
    cat_clean = category or "Software & Web Development"

    template = PRACTICE_TEMPLATES.get((skill_clean, diff_clean))
    if not template:
        # Match by skill across nearest difficulty, or synthesize cleanly
        for fallback_diff in ("Beginner", "Intermediate", "Advanced"):
            if (skill_clean, fallback_diff) in PRACTICE_TEMPLATES:
                template = dict(PRACTICE_TEMPLATES[(skill_clean, fallback_diff)])
                template["title"] = f"[{diff_clean}] {template['title']}"
                break

    if not template:
        template = {
            "title": f"{skill_clean} {diff_clean} Applied Mini-Project ({cat_clean})",
            "problem_statement": (
                f"Real teams rely on practical {skill_clean} deliverables to solve day-to-day operational challenges. "
                f"In this {diff_clean.lower()} practice project for {cat_clean}, build a focused solution demonstrating core {skill_clean} workflows."
            ),
            "objectives": (
                f"1. Apply {skill_clean} fundamentals to a realistic {cat_clean} scenario.\n"
                f"2. Document assumptions, edge cases, and testing steps.\n"
                f"3. Package a portfolio-ready deliverable with clear screenshots or outputs."
            ),
            "instructions": (
                f"1. Define a small, realistic dataset or user scenario tailored to {cat_clean}.\n"
                f"2. Implement the core {skill_clean} solution cleanly in modular steps.\n"
                f"3. Verify outputs against edge cases and write a concise README summary."
            ),
            "skills": [skill_clean, "Git/GitHub"] if skill_clean != "Git/GitHub" else ["Git/GitHub", "Python"],
            "deliverables": f"Working {skill_clean} project files/repository, sample outputs, and a short reflection README.",
            "evaluation_criteria": (
                f"Core {skill_clean} execution (35%), problem-solving clarity (25%), "
                "code/output organisation (25%), documentation (15%)."
            ),
        }

    return {
        "title": f"[Practice] {template['title']}",
        "description": template["problem_statement"],
        "problem_statement": template["problem_statement"],
        "objectives": template["objectives"],
        "instructions": template["instructions"],
        "required_skills": template["skills"],
        "deliverables": template["deliverables"],
        "evaluation_criteria": template["evaluation_criteria"],
        "estimated_duration": dur_clean,
        "duration_weeks": DURATION_MAP.get(dur_clean, 2),
        "difficulty": diff_clean,
        "category": cat_clean,
        "project_type": "AI-Practice",
        "payment_status": "Practice Only",
        "provider_label": "MicroCareer AI Practice Studio (Practice Project)",
    }


def save_and_start_practice_project(user_id: int, brief: Dict) -> Tuple[bool, str, int]:
    """Persist an AI-generated practice project and enroll the student directly into a task workspace."""
    weeks = int(brief.get("duration_weeks", 2))
    deadline_str = (date.today() + timedelta(weeks=weeks)).isoformat()

    with db_session() as session:
        profile = session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))
        if not profile:
            return False, "Student profile not found.", 0

        proj = Project(
            employer_id=None,
            created_by_user_id=user_id,
            title=brief["title"],
            description=brief["description"],
            problem_statement=brief["problem_statement"],
            objectives=brief["objectives"],
            instructions=brief["instructions"],
            category=brief["category"],
            difficulty=brief["difficulty"],
            estimated_duration=brief["estimated_duration"],
            duration_weeks=weeks,
            deadline=deadline_str,
            positions_available=99,
            payment_status="Practice Only",
            project_type="AI-Practice",
            requirements=f"Target skill focus: {', '.join(brief['required_skills'])}",
            deliverables=brief["deliverables"],
            evaluation_criteria=brief["evaluation_criteria"],
            provider_label="MicroCareer AI Practice Studio (Practice Project)",
            status="open",
            is_demo=False,
        )
        session.add(proj)
        session.flush()

        for sk_name in brief.get("required_skills", []):
            sk = get_or_create_skill(session, sk_name, category=brief["category"], is_custom=True)
            session.add(
                ProjectSkill(
                    project_id=proj.id,
                    skill_id=sk.id,
                    required_proficiency=brief["difficulty"],
                    is_required=True,
                )
            )

        # Auto-accept enrollment for student practice mode so workspace opens immediately
        app = Application(
            student_id=profile.id,
            project_id=proj.id,
            message="Started via AI Practice Project Generator.",
            relevant_skills=", ".join(brief.get("required_skills", [])),
            portfolio_link=profile.github_url or profile.portfolio_url or "",
            status="Accepted",
        )
        session.add(app)
        session.flush()

        sub = Submission(
            application_id=app.id,
            student_id=profile.id,
            project_id=proj.id,
            title=f"Practice Submission: {brief['title']}",
            status="In Progress",
        )
        session.add(sub)
        session.flush()

        return True, "Practice project saved and added to your Task Workspace!", proj.id
