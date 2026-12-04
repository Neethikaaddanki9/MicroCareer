"""Safe, idempotent demo data seeding script for MicroCareer demonstrations."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy import func, select

from database.connection import db_session
from database.initialize import init_db
from database.models import (
    Application,
    EmployerProfile,
    Feedback,
    Notification,
    PortfolioItem,
    Project,
    ProjectSkill,
    StudentProfile,
    StudentSkill,
    Submission,
    User,
)
from services.auth_service import get_or_create_skill, hash_password


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def seed_demo_data(only_if_empty: bool = True) -> Dict[str, int]:
    """
    Populate sample students, clearly-labelled demo employers, 16 varied projects,
    applications, submissions, feedback, portfolio items, and notifications.
    Never creates hardcoded production admin accounts.
    """
    with db_session() as session:
        existing_projects = int(session.scalar(select(func.count(Project.id))) or 0)
        if only_if_empty and existing_projects > 0:
            return {"skipped": 1, "projects": existing_projects}

        # Check if demo student already exists to stay idempotent
        if session.scalar(select(User).where(User.email == "aarav.sharma@student.demo")):
            return {"skipped": 1, "projects": existing_projects}

        demo_pw_hash = hash_password("DemoPass123!")

        # 1. Sample Students
        students_spec = [
            {
                "full_name": "Aarav Sharma (Sample Student)",
                "email": "aarav.sharma@student.demo",
                "college": "National Institute of Technology",
                "course": "B.Tech Computer Science & Data Science",
                "academic_year": "3rd Year",
                "about_me": "Undergraduate exploring Python data pipelines, SQL analytics, and applied machine learning through short real-world projects.",
                "interests": "Data Science, Analytics, Python Automation",
                "preferred_categories": "Data Science & Analytics, Artificial Intelligence & ML",
                "hours": 10,
                "github": "https://github.com/example-student-aarav",
                "slug": "aarav-sharma-demo",
                "skills": [
                    ("Python", "Intermediate", "assessed", 1),
                    ("Pandas", "Intermediate", "assessed", 1),
                    ("Excel", "Beginner", "self_reported", 0),
                    ("SQL", "Beginner", "self_reported", 0),
                ],
            },
            {
                "full_name": "Meera Nair (Sample Student)",
                "email": "meera.nair@student.demo",
                "college": "St. Xavier's College of Engineering",
                "course": "B.Sc Information Technology",
                "academic_year": "2nd Year",
                "about_me": "Aspiring frontend developer and UI/UX designer focused on accessible interfaces and clean responsive web apps.",
                "interests": "Web Development, UI/UX, Product Design",
                "preferred_categories": "Software & Web Development, UI/UX & Graphic Design",
                "hours": 12,
                "github": "https://github.com/example-student-meera",
                "slug": "meera-nair-demo",
                "skills": [
                    ("HTML/CSS", "Intermediate", "assessed", 1),
                    ("JavaScript", "Beginner", "self_reported", 0),
                    ("UI/UX", "Intermediate", "self_reported", 0),
                    ("Figma", "Beginner", "self_reported", 0),
                ],
            },
            {
                "full_name": "Rohan Verma (Sample Student)",
                "email": "rohan.verma@student.demo",
                "college": "City Commerce & Analytics University",
                "course": "BBA Business Analytics",
                "academic_year": "Final Year",
                "about_me": "Business analytics student passionate about Excel operations reporting, SQL querying, and digital growth metrics.",
                "interests": "Business Operations, Excel, Digital Marketing",
                "preferred_categories": "Business & Excel Operations, Content & Digital Marketing",
                "hours": 8,
                "github": "https://github.com/example-student-rohan",
                "slug": "rohan-verma-demo",
                "skills": [
                    ("Excel", "Intermediate", "self_reported", 0),
                    ("Data Analysis", "Beginner", "self_reported", 0),
                    ("SQL", "Beginner", "self_reported", 0),
                    ("Digital Marketing", "Beginner", "self_reported", 0),
                ],
            },
        ]

        student_profiles: List[StudentProfile] = []
        for sp in students_spec:
            u = User(
                email=sp["email"],
                password_hash=demo_pw_hash,
                role="student",
                full_name=sp["full_name"],
                is_active=True,
                is_verified=True,
            )
            session.add(u)
            session.flush()

            prof = StudentProfile(
                user_id=u.id,
                college=sp["college"],
                course=sp["course"],
                academic_year=sp["academic_year"],
                about_me=sp["about_me"],
                interests=sp["interests"],
                preferred_categories=sp["preferred_categories"],
                weekly_availability_hours=sp["hours"],
                github_url=sp["github"],
                portfolio_public=True,
                portfolio_slug=sp["slug"],
            )
            session.add(prof)
            session.flush()

            for sk_name, level, src, v_count in sp["skills"]:
                sk = get_or_create_skill(session, sk_name, is_custom=False)
                session.add(
                    StudentSkill(
                        student_id=prof.id,
                        skill_id=sk.id,
                        proficiency=level,
                        source_type=src,
                        verified_project_count=v_count,
                    )
                )
            student_profiles.append(prof)

        # 2. Clearly Labelled Demo Employers
        employers_spec = [
            {
                "name": "Priya Menon",
                "email": "mentor@civicpulse.demo",
                "org": "[Demo] CivicPulse Analytics Lab",
                "type": "Research & Civic Tech Lab",
                "desc": "Sample demo organisation posting beginner-friendly public data cleaning and analytics micro-projects.",
                "location": "Bengaluru (Remote)",
                "status": "approved",
            },
            {
                "name": "Arjun Kapoor",
                "email": "ops@greenleaf.demo",
                "org": "[Demo] GreenLeaf Retail Studio",
                "type": "Small Business / E-Commerce",
                "desc": "Sample demo sustainable goods storefront offering short Excel, SQL, and marketing analytics tasks.",
                "location": "Mumbai (Remote)",
                "status": "approved",
            },
            {
                "name": "Neha Kulkarni",
                "email": "design@pixelcraft.demo",
                "org": "[Demo] PixelCraft Learning Co.",
                "type": "EdTech Startup",
                "desc": "Sample demo edtech startup mentoring students on responsive web interfaces, UI/UX wireframes, and content.",
                "location": "Pune (Remote)",
                "status": "approved",
            },
            {
                "name": "Vikram Iyer",
                "email": "founder@finbridge.demo",
                "org": "[Demo] FinBridge Campus Tools",
                "type": "Startup",
                "desc": "Sample demo student-budgeting startup awaiting admin verification for new postings.",
                "location": "Hyderabad (Remote)",
                "status": "pending",
            },
        ]

        employer_profiles: List[EmployerProfile] = []
        for ep in employers_spec:
            u = User(
                email=ep["email"],
                password_hash=demo_pw_hash,
                role="employer",
                full_name=ep["name"],
                is_active=True,
                is_verified=True,
            )
            session.add(u)
            session.flush()
            emp = EmployerProfile(
                user_id=u.id,
                organisation_name=ep["org"],
                organisation_type=ep["type"],
                organisation_description=ep["desc"],
                location=ep["location"],
                approval_status=ep["status"],
                is_demo=True,
            )
            session.add(emp)
            session.flush()
            employer_profiles.append(emp)

        # 3. 16 Varied Sample Projects (Demo Real-Business + AI-Practice)
        today = date.today()
        projects_spec = [
            {
                "emp_idx": 0,
                "title": "[Demo] Student Performance Data Analysis",
                "desc": "Analyse a sample dataset of semester exam scores, attendance, and lab participation to uncover key learning trends and build clear charts.",
                "cat": "Data Science & Analytics",
                "diff": "Beginner",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 3,
                "pay": "Volunteer",
                "ptype": "Real-Business",
                "skills": ["Python", "Pandas", "Data Visualisation"],
                "deliv": "Jupyter notebook or Python script + 3 charts + 1-page insight summary.",
                "eval": "Data cleaning accuracy, chart readability, actionable observations.",
            },
            {
                "emp_idx": 1,
                "title": "[Demo] Monthly Retail Inventory & Sales Excel Dashboard",
                "desc": "Clean a 500-row sample retail sales export and build a dynamic Excel summary showing top SKUs, low-stock alerts, and weekly revenue.",
                "cat": "Business & Excel Operations",
                "diff": "Beginner",
                "dur": "1 Week",
                "weeks": 1,
                "pos": 2,
                "pay": "Paid",
                "ptype": "Real-Business",
                "skills": ["Excel", "Data Analysis"],
                "deliv": "Clean .xlsx workbook with Pivot Tables and KPI summary tab.",
                "eval": "Formula accuracy, clean formatting, zero duplicate records.",
            },
            {
                "emp_idx": 2,
                "title": "[Demo] Responsive Workshop Landing Page Rebuild",
                "desc": "Design and code a mobile-responsive event registration page for a student coding bootcamp with inline form validation.",
                "cat": "Software & Web Development",
                "diff": "Beginner",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 2,
                "pay": "Paid",
                "ptype": "Real-Business",
                "skills": ["Web Development", "HTML/CSS", "JavaScript"],
                "deliv": "GitHub repository with HTML/CSS/JS and live preview link.",
                "eval": "Mobile responsiveness, accessible contrast, clean JS validation.",
            },
            {
                "emp_idx": 0,
                "title": "[Demo] Public Transit Delay SQL Query Pack",
                "desc": "Write analytical SQL queries over a sample transit schedule database to identify peak delay routes and average turnaround times.",
                "cat": "Data Science & Analytics",
                "diff": "Intermediate",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 2,
                "pay": "Volunteer",
                "ptype": "Real-Business",
                "skills": ["SQL", "Data Analysis"],
                "deliv": "SQL script with 10 documented queries and CSV result exports.",
                "eval": "Query correctness, efficient joins/aggregations, clear comments.",
            },
            {
                "emp_idx": 2,
                "title": "[Demo] Mobile Onboarding Flow UI/UX Redesign",
                "desc": "Audit a 4-screen mobile onboarding flow and produce clean Figma wireframes reducing friction for first-time student users.",
                "cat": "UI/UX & Graphic Design",
                "diff": "Beginner",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 2,
                "pay": "Volunteer",
                "ptype": "Real-Business",
                "skills": ["UI/UX", "Figma"],
                "deliv": "Figma prototype link or PDF walkthrough with UX rationale.",
                "eval": "Flow clarity, visual hierarchy, accessibility considerations.",
            },
            {
                "emp_idx": 1,
                "title": "[Demo] Eco-Packaging Social Campaign Graphic Kit",
                "desc": "Create 5 cohesive social media visual templates and concise product captions for an eco-friendly campus stationery launch.",
                "cat": "UI/UX & Graphic Design",
                "diff": "Beginner",
                "dur": "1 Week",
                "weeks": 1,
                "pos": 3,
                "pay": "Paid",
                "ptype": "Real-Business",
                "skills": ["Graphic Design", "Content Writing"],
                "deliv": "5 exported PNG/PDF graphics + caption copy sheet.",
                "eval": "Brand consistency, typography legibility, concise messaging.",
            },
            {
                "emp_idx": 0,
                "title": "[Demo] Customer Churn Baseline Classifier (Scikit-learn)",
                "desc": "Explore a sample subscription dataset, handle missing values, and build an interpretable logistic regression / tree baseline to flag churn risk.",
                "cat": "Artificial Intelligence & ML",
                "diff": "Intermediate",
                "dur": "3 Weeks",
                "weeks": 3,
                "pos": 2,
                "pay": "Paid",
                "ptype": "Real-Business",
                "skills": ["Python", "Machine Learning", "Pandas"],
                "deliv": "Python notebook/module with ROC-AUC/F1 evaluation and feature analysis.",
                "eval": "Data leakage prevention, clean pipeline, clear interpretation.",
            },
            {
                "emp_idx": 1,
                "title": "[Demo] Campus Newsletter Funnel & SEO Audit",
                "desc": "Analyse sample blog traffic and email open-rate metrics to recommend 5 actionable content and SEO improvements.",
                "cat": "Content & Digital Marketing",
                "diff": "Beginner",
                "dur": "1 Week",
                "weeks": 1,
                "pos": 2,
                "pay": "Volunteer",
                "ptype": "Real-Business",
                "skills": ["Digital Marketing", "Content Writing", "Excel"],
                "deliv": "Audit deck/PDF + keyword & headline improvement sheet.",
                "eval": "Data-backed recommendations, writing clarity, realistic action plan.",
            },
            {
                "emp_idx": 2,
                "title": "[Demo] Interactive Python Quiz Micro-App (Streamlit)",
                "desc": "Build a lightweight Streamlit quiz app that loads MCQ questions from JSON, tracks scores, and displays topic-level review hints.",
                "cat": "Software & Web Development",
                "diff": "Intermediate",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 2,
                "pay": "Paid",
                "ptype": "Real-Business",
                "skills": ["Python", "Streamlit", "Git/GitHub"],
                "deliv": "GitHub repo with runnable Streamlit app and sample question bank.",
                "eval": "Session state stability, clean UI layout, code modularity.",
            },
            {
                "emp_idx": 0,
                "title": "[Demo] Weather & Air Quality Trend Visualiser",
                "desc": "Process historical daily air-quality CSV readings and build multi-city comparison charts highlighting seasonal spikes.",
                "cat": "Data Science & Analytics",
                "diff": "Intermediate",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 3,
                "pay": "Volunteer",
                "ptype": "Real-Business",
                "skills": ["Python", "Pandas", "Matplotlib", "Data Visualisation"],
                "deliv": "Python script + exported visualisations + written summary.",
                "eval": "Time-series handling, chart labelling, insight clarity.",
            },
            {
                "emp_idx": 2,
                "title": "[Demo] Java CLI Task Scheduler & Priority Queue",
                "desc": "Implement a console-based academic deadline planner in Java supporting priority sorting, search, and file persistence.",
                "cat": "Software & Web Development",
                "diff": "Intermediate",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 2,
                "pay": "Volunteer",
                "ptype": "Real-Business",
                "skills": ["Java", "Git/GitHub"],
                "deliv": "Java source files, unit tests, and README instructions.",
                "eval": "OOP design, input validation, persistence reliability.",
            },
            {
                "emp_idx": 1,
                "title": "[Demo] E-Commerce Cohort Retention SQL & Dashboard",
                "desc": "Compute monthly repeat-purchase cohorts using SQL window functions and summarise retention drops in a visual report.",
                "cat": "Data Science & Analytics",
                "diff": "Advanced",
                "dur": "4 Weeks",
                "weeks": 4,
                "pos": 1,
                "pay": "Paid",
                "ptype": "Real-Business",
                "skills": ["SQL", "Data Analysis", "Data Visualisation"],
                "deliv": "SQL scripts + cohort heatmap + executive recommendations.",
                "eval": "Window function accuracy, business storytelling, clean SQL.",
            },
            # AI-Practice catalog items
            {
                "emp_idx": None,
                "title": "[Practice] Python Student Marks & GPA Calculator",
                "desc": "Practice building a clean Python CLI application that validates marks, computes weighted GPA, and exports a CSV grade card.",
                "cat": "Software & Web Development",
                "diff": "Beginner",
                "dur": "1 Week",
                "weeks": 1,
                "pos": 99,
                "pay": "Practice Only",
                "ptype": "AI-Practice",
                "skills": ["Python", "Git/GitHub"],
                "deliv": "Python script, 5 unit tests, and sample CSV output.",
                "eval": "Input validation, clean functions, clear README.",
            },
            {
                "emp_idx": None,
                "title": "[Practice] Clean & Summarise Messy Attendance Sheet",
                "desc": "Practice standardising dates, removing duplicates, and building attendance threshold alerts in Excel.",
                "cat": "Business & Excel Operations",
                "diff": "Beginner",
                "dur": "1 Week",
                "weeks": 1,
                "pos": 99,
                "pay": "Practice Only",
                "ptype": "AI-Practice",
                "skills": ["Excel", "Data Analysis"],
                "deliv": "Cleaned .xlsx workbook with summary formulas.",
                "eval": "Data hygiene, formula accuracy, summary clarity.",
            },
            {
                "emp_idx": None,
                "title": "[Practice] Campus Store Monthly Sales Analysis",
                "desc": "Practice loading 6 months of retail CSV records in Pandas, computing category KPIs, and plotting monthly trends.",
                "cat": "Data Science & Analytics",
                "diff": "Intermediate",
                "dur": "2 Weeks",
                "weeks": 2,
                "pos": 99,
                "pay": "Practice Only",
                "ptype": "AI-Practice",
                "skills": ["Python", "Pandas", "Data Visualisation", "Matplotlib"],
                "deliv": "Analysis script/notebook + 4 charts + short findings note.",
                "eval": "Analytical rigour, chart clarity, clean Pandas code.",
            },
            {
                "emp_idx": None,
                "title": "[Practice] Student Club Registration Webpage",
                "desc": "Practice semantic HTML5, responsive CSS Grid/Flexbox, and JavaScript form validation for a campus event page.",
                "cat": "Software & Web Development",
                "diff": "Beginner",
                "dur": "1 Week",
                "weeks": 1,
                "pos": 99,
                "pay": "Practice Only",
                "ptype": "AI-Practice",
                "skills": ["Web Development", "HTML/CSS", "JavaScript"],
                "deliv": "HTML/CSS/JS repository and screenshots.",
                "eval": "Responsiveness, client-side validation, clean markup.",
            },
        ]

        created_projects: List[Project] = []
        for idx, ps in enumerate(projects_spec):
            emp = employer_profiles[ps["emp_idx"]] if ps["emp_idx"] is not None else None
            owner_user_id = emp.user_id if emp else student_profiles[0].user_id
            proj = Project(
                employer_id=emp.id if emp else None,
                created_by_user_id=owner_user_id,
                title=ps["title"],
                description=ps["desc"],
                problem_statement=ps["desc"],
                objectives=f"Complete deliverables using {', '.join(ps['skills'])} within {ps['dur']}.",
                instructions=f"1. Review requirements.\n2. Build solution using {', '.join(ps['skills'])}.\n3. Submit repository/demo link and explanation.",
                category=ps["cat"],
                difficulty=ps["diff"],
                estimated_duration=ps["dur"],
                duration_weeks=ps["weeks"],
                deadline=(today + timedelta(weeks=ps["weeks"] + 2)).isoformat(),
                positions_available=ps["pos"],
                payment_status=ps["pay"],
                project_type=ps["ptype"],
                requirements=f"Recommended skills: {', '.join(ps['skills'])}",
                deliverables=ps["deliv"],
                evaluation_criteria=ps["eval"],
                provider_label=emp.organisation_name if emp else "MicroCareer AI Practice Studio (Practice Project)",
                status="open",
                is_demo=True,
            )
            session.add(proj)
            session.flush()
            for sk_name in ps["skills"]:
                sk = get_or_create_skill(session, sk_name, category=ps["cat"], is_custom=False)
                session.add(
                    ProjectSkill(
                        project_id=proj.id,
                        skill_id=sk.id,
                        required_proficiency=ps["diff"],
                        is_required=True,
                    )
                )
            created_projects.append(proj)

        # 4. Sample Applications, Submissions, Feedback & Portfolio Items
        aarav = student_profiles[0]
        meera = student_profiles[1]

        # Aarav completed Practice #15 (Campus Store Monthly Sales Analysis) -> Approved + Portfolio
        app1 = Application(
            student_id=aarav.id,
            project_id=created_projects[14].id,
            message="Excited to apply my Python and Pandas skills to analyse monthly campus sales data.",
            relevant_skills="Python, Pandas",
            portfolio_link="https://github.com/example-student-aarav",
            status="Accepted",
        )
        session.add(app1)
        session.flush()
        sub1 = Submission(
            application_id=app1.id,
            student_id=aarav.id,
            project_id=created_projects[14].id,
            title="Campus Store 6-Month Sales & Category Trend Analysis",
            description="Cleaned 1,200 synthetic sales rows, handled missing SKUs, and built revenue & seasonality visualisations.",
            written_explanation="Used Pandas groupby aggregations and Matplotlib subplots to compare textbook vs stationery sales across exam months.",
            github_url="https://github.com/example-student-aarav/campus-sales-analysis",
            demo_url="",
            status="Approved",
            submitted_at=_utcnow() - timedelta(days=5),
        )
        session.add(sub1)
        session.flush()
        fb1 = Feedback(
            submission_id=sub1.id,
            reviewer_user_id=employer_profiles[0].user_id,
            work_quality_score=4,
            technical_skill_score=5,
            communication_score=4,
            timeliness_score=5,
            overall_score=4.5,
            written_feedback="Strong Pandas aggregation logic and clear chart titles. Your handling of missing category labels was well documented.",
            improvement_suggestions="Consider adding an executive KPI summary table at the top of the notebook.",
            assessed_skills="Python, Pandas",
        )
        session.add(fb1)
        session.add(
            PortfolioItem(
                student_id=aarav.id,
                submission_id=sub1.id,
                project_id=created_projects[14].id,
                title=sub1.title,
                summary=sub1.description,
                skills_demonstrated="Python, Pandas, Data Visualisation",
                github_url=sub1.github_url,
                overall_score=4.5,
                feedback_excerpt=fb1.written_feedback,
                is_featured=True,
                completed_at=_utcnow() - timedelta(days=4),
            )
        )

        # Aarav accepted on Project 0 ([Demo] Student Performance Data Analysis) -> In Progress
        app2 = Application(
            student_id=aarav.id,
            project_id=created_projects[0].id,
            message="I recently completed a Pandas sales analysis and would love to help analyse student performance trends.",
            relevant_skills="Python, Pandas",
            portfolio_link="https://github.com/example-student-aarav",
            status="Accepted",
        )
        session.add(app2)
        session.flush()
        session.add(
            Submission(
                application_id=app2.id,
                student_id=aarav.id,
                project_id=created_projects[0].id,
                title="Student Performance Exploratory Report (Draft)",
                description="Initial exploratory script computing correlation between attendance and midterm scores.",
                status="In Progress",
            )
        )

        # Aarav has an Under Review application on Project 3 (SQL)
        session.add(
            Application(
                student_id=aarav.id,
                project_id=created_projects[3].id,
                message="Interested in strengthening my SQL joins and aggregation skills on transit delay logs.",
                relevant_skills="SQL, Python",
                status="Under Review",
            )
        )

        # Meera completed Project 2 ([Demo] Responsive Workshop Landing Page Rebuild) -> Approved + Portfolio
        app3 = Application(
            student_id=meera.id,
            project_id=created_projects[2].id,
            message="I enjoy building clean mobile-first landing pages using semantic HTML5 and CSS Grid.",
            relevant_skills="HTML/CSS, JavaScript",
            portfolio_link="https://github.com/example-student-meera",
            status="Accepted",
        )
        session.add(app3)
        session.flush()
        sub3 = Submission(
            application_id=app3.id,
            student_id=meera.id,
            project_id=created_projects[2].id,
            title="Responsive Coding Bootcamp Registration Page",
            description="Built a responsive single-page event registration form with real-time email and year-level validation.",
            written_explanation="Implemented CSS Grid breakpoints for mobile/tablet/desktop and accessible ARIA error states.",
            github_url="https://github.com/example-student-meera/bootcamp-landing-demo",
            demo_url="https://example.org/demo-bootcamp-page",
            status="Approved",
            submitted_at=_utcnow() - timedelta(days=3),
        )
        session.add(sub3)
        session.flush()
        fb3 = Feedback(
            submission_id=sub3.id,
            reviewer_user_id=employer_profiles[2].user_id,
            work_quality_score=5,
            technical_skill_score=4,
            communication_score=5,
            timeliness_score=4,
            overall_score=4.5,
            written_feedback="Very clean responsive spacing and thoughtful keyboard navigation on the registration form.",
            improvement_suggestions="Add a subtle loading spinner state on form submit.",
            assessed_skills="HTML/CSS, Web Development",
        )
        session.add(fb3)
        session.add(
            PortfolioItem(
                student_id=meera.id,
                submission_id=sub3.id,
                project_id=created_projects[2].id,
                title=sub3.title,
                summary=sub3.description,
                skills_demonstrated="HTML/CSS, JavaScript, Web Development",
                github_url=sub3.github_url,
                demo_url=sub3.demo_url,
                overall_score=4.5,
                feedback_excerpt=fb3.written_feedback,
                is_featured=True,
                completed_at=_utcnow() - timedelta(days=2),
            )
        )

        # Sample Submitted work awaiting Employer 0 review (from Rohan on Project 1)
        rohan = student_profiles[2]
        app4 = Application(
            student_id=rohan.id,
            project_id=created_projects[1].id,
            message="I have hands-on Excel Pivot Table coursework and can clean the retail export quickly.",
            relevant_skills="Excel, Data Analysis",
            status="Accepted",
        )
        session.add(app4)
        session.flush()
        session.add(
            Submission(
                application_id=app4.id,
                student_id=rohan.id,
                project_id=created_projects[1].id,
                title="GreenLeaf Retail Sales Cleanup & KPI Workbook",
                description="Standardised SKU codes, removed 14 duplicate rows, and created weekly revenue Pivot summaries.",
                written_explanation="Added conditional formatting to flag items below reorder threshold.",
                demo_url="https://example.org/demo-excel-summary",
                status="Submitted",
                submitted_at=_utcnow() - timedelta(hours=12),
            )
        )

        # Sample Rejected application for realism
        session.add(
            Application(
                student_id=rohan.id,
                project_id=created_projects[11].id,
                message="Eager to learn advanced SQL cohort queries.",
                relevant_skills="SQL",
                status="Rejected",
            )
        )

        # Notifications
        session.add_all(
            [
                Notification(
                    user_id=aarav.user_id,
                    title="Submission Approved & Added to Portfolio",
                    message="'[Practice] Campus Store Monthly Sales Analysis' scored 4.5/5.0 (Approved).",
                    notification_type="success",
                    link_page="portfolio",
                    is_read=False,
                ),
                Notification(
                    user_id=aarav.user_id,
                    title="Application Accepted",
                    message="Your application for '[Demo] Student Performance Data Analysis' was accepted!",
                    notification_type="success",
                    link_page="submissions",
                    is_read=False,
                ),
                Notification(
                    user_id=employer_profiles[1].user_id,
                    title="New Work Submitted",
                    message="Rohan Verma (Sample Student) submitted deliverables for '[Demo] Monthly Retail Inventory & Sales Excel Dashboard'.",
                    notification_type="submission",
                    link_page="review_applications",
                    is_read=False,
                ),
            ]
        )

        return {
            "skipped": 0,
            "students": len(student_profiles),
            "employers": len(employer_profiles),
            "projects": len(created_projects),
        }


if __name__ == "__main__":
    init_db(seed_demo_if_empty=False)
    summary = seed_demo_data(only_if_empty=False)
    print(f"Demo seed summary: {summary}")
