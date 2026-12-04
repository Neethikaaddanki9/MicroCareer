"""End-to-end tests covering student, employer, and admin workflows plus security edge cases."""

from __future__ import annotations

from services.admin_service import (
    get_audit_logs,
    get_platform_stats,
    list_all_employers,
    moderate_project,
    set_employer_approval,
)
from services.application_service import (
    apply_to_project,
    get_student_applications,
    update_application_status,
    withdraw_application,
)
from services.auth_service import create_admin_account, register_employer, register_student
from services.career_service import get_career_readiness_summary
from services.feedback_service import submit_evaluation_feedback
from services.notification_service import get_unread_count
from services.portfolio_service import get_public_portfolio_by_slug, get_student_portfolio_by_user
from services.project_service import (
    create_or_update_employer_project,
    get_employer_profile_by_user,
    list_open_projects,
    report_project,
)
from services.student_service import (
    get_student_profile_by_user,
    remove_student_skill,
    update_student_profile,
    upsert_student_skill,
)
from services.submission_service import (
    get_student_tasks,
    save_or_submit_task,
    validate_submission_attachment,
)


def test_full_end_to_end_student_employer_admin_workflow():
    # 1. Admin setup
    adm = create_admin_account("admin@platform.local", "AdminPass123!")
    assert adm.success is True

    # 2. Register Student & Employer
    stu = register_student(
        full_name="Meera Student",
        email="meera@college.edu",
        password="Password123",
        confirm_password="Password123",
        college="City Engineering College",
        course="B.Tech IT",
        academic_year="3rd Year",
        skills=["Python"],
        interests=["Data Science"],
    )
    emp = register_employer(
        employer_name="Arjun Mentor",
        organisation_name="CivicLabs Demo",
        email="arjun@civiclabs.org",
        password="Password123",
        confirm_password="Password123",
        organisation_description="Civic data analysis micro-projects.",
        organisation_type="Startup",
    )
    emp2 = register_employer(
        employer_name="Other Employer",
        organisation_name="Other Org",
        email="other@org.org",
        password="Password123",
        confirm_password="Password123",
        organisation_description="Another org.",
        organisation_type="Startup",
    )
    assert stu.success and emp.success and emp2.success

    # 3. Unapproved employer cannot publish (can save draft)
    ok_draft, _, draft_id = create_or_update_employer_project(
        user_id=emp.user_id,
        title="Sales CSV Cleaner",
        description="Clean and summarise monthly CSV records using Python and Pandas.",
        category="Data Science & Analytics",
        required_skills=["Python", "Pandas"],
        difficulty="Beginner",
        estimated_duration="2 Weeks",
        duration_weeks=2,
        deadline="2027-01-15",
        positions_available=2,
        payment_status="Paid",
        deliverables="Cleaned CSV and Python script",
        evaluation_criteria="Accuracy and clean code",
        save_as_draft=True,
    )
    assert ok_draft is True

    ok_pub_early, _, _ = create_or_update_employer_project(
        user_id=emp.user_id,
        title="Should Fail Publish",
        description="Pending approval employer cannot publish.",
        category="Data Science & Analytics",
        required_skills=["Python"],
        difficulty="Beginner",
        estimated_duration="1 Week",
        duration_weeks=1,
        deadline="2027-01-15",
        positions_available=1,
        payment_status="Volunteer",
        deliverables="Code",
        evaluation_criteria="Clarity",
        save_as_draft=False,
    )
    assert ok_pub_early is False

    # 4. Admin approves employer and then approves project
    emp_profile = get_employer_profile_by_user(emp.user_id)
    assert emp_profile is not None
    ok_app_emp, _ = set_employer_approval(adm.user_id, emp_profile["employer_id"], "approved")
    assert ok_app_emp is True

    ok_pub, _, proj_id = create_or_update_employer_project(
        user_id=emp.user_id,
        title="Sales CSV Cleaner",
        description="Clean and summarise monthly CSV records using Python and Pandas.",
        category="Data Science & Analytics",
        required_skills=["Python", "Pandas"],
        difficulty="Beginner",
        estimated_duration="2 Weeks",
        duration_weeks=2,
        deadline="2027-01-15",
        positions_available=2,
        payment_status="Paid",
        deliverables="Cleaned CSV and Python script",
        evaluation_criteria="Accuracy and clean code",
        save_as_draft=False,
        project_id=draft_id,
    )
    assert ok_pub is True and proj_id == draft_id

    # Cross-employer ownership check: emp2 cannot edit emp's project
    ok_hijack, _, _ = create_or_update_employer_project(
        user_id=emp2.user_id,
        title="Hijacked",
        description="Should not work",
        category="Data Science & Analytics",
        required_skills=["Python"],
        difficulty="Beginner",
        estimated_duration="1 Week",
        duration_weeks=1,
        deadline="2027-01-15",
        positions_available=1,
        payment_status="Volunteer",
        deliverables="Code",
        evaluation_criteria="Clarity",
        save_as_draft=True,
        project_id=proj_id,
    )
    assert ok_hijack is False

    # Admin approves pending project
    ok_mod, _ = moderate_project(adm.user_id, proj_id, "open")
    assert ok_mod is True
    assert len(list_open_projects(search_query="Sales CSV")) == 1

    # 5. Student updates profile & skills
    ok_prof, _ = update_student_profile(
        user_id=stu.user_id,
        full_name="Meera Student",
        college="City Engineering College",
        course="B.Tech IT",
        academic_year="3rd Year",
        about_me="Building practical Python analytics projects.",
        interests=["Data Science"],
        preferred_categories=["Data Science & Analytics"],
        weekly_availability_hours=12,
        github_url="https://github.com/meera-test",
        portfolio_url="",
        portfolio_public=True,
    )
    assert ok_prof is True
    upsert_student_skill(stu.user_id, "Pandas", "Intermediate")

    # 6. Student applies, duplicate blocked
    ok_apply, _ = apply_to_project(
        stu.user_id,
        proj_id,
        "I have Python and Pandas skills and can deliver within 2 weeks.",
        "Python, Pandas",
        "https://github.com/meera-test",
    )
    assert ok_apply is True
    assert get_unread_count(emp.user_id) >= 1

    ok_dup_apply, _ = apply_to_project(
        stu.user_id,
        proj_id,
        "Trying to apply twice to the same project.",
        "Python",
    )
    assert ok_dup_apply is False

    # 7. Employer accepts application
    apps = get_student_applications(stu.user_id)
    assert len(apps) == 1
    ok_accept, _ = update_application_status(emp.user_id, apps[0]["id"], "Accepted")
    assert ok_accept is True
    assert get_unread_count(stu.user_id) >= 1

    # Cannot withdraw once accepted
    ok_wd, _ = withdraw_application(stu.user_id, apps[0]["id"])
    assert ok_wd is False

    # 8. Invalid upload blocked, valid submission succeeds
    bad_ext, _ = validate_submission_attachment("malware.exe", b"123")
    assert bad_ext is False
    empty_file, _ = validate_submission_attachment("notes.txt", b"")
    assert empty_file is False

    tasks = get_student_tasks(stu.user_id)
    assert len(tasks) == 1
    sub_id = tasks[0]["submission_id"]

    ok_sub, _ = save_or_submit_task(
        user_id=stu.user_id,
        submission_id=sub_id,
        title="Sales CSV Cleaner Script",
        description="Cleaned 500 retail rows and generated summary report.",
        written_explanation="Used Pandas dropna and groupby.",
        github_url="https://github.com/meera-test/sales-cleaner",
        demo_url="",
        submit_final=True,
        attachment_filename="cleaner.py",
        attachment_bytes=b"print('cleaned')\n",
    )
    assert ok_sub is True

    # 9. Employer requests revision -> Student resubmits -> Employer approves
    ok_rev, _ = submit_evaluation_feedback(
        reviewer_user_id=emp.user_id,
        submission_id=sub_id,
        work_quality_score=3,
        technical_skill_score=4,
        communication_score=4,
        timeliness_score=5,
        written_feedback="Good start, please add unit tests for empty CSV rows.",
        improvement_suggestions="Add pytest check.",
        decision="Revision Requested",
    )
    assert ok_rev is True

    ok_resub, _ = save_or_submit_task(
        user_id=stu.user_id,
        submission_id=sub_id,
        title="Sales CSV Cleaner Script v2",
        description="Cleaned 500 retail rows, added edge-case tests and README.",
        written_explanation="Added unit tests for empty inputs.",
        github_url="https://github.com/meera-test/sales-cleaner",
        demo_url="",
        submit_final=True,
    )
    assert ok_resub is True

    ok_appr, _ = submit_evaluation_feedback(
        reviewer_user_id=emp.user_id,
        submission_id=sub_id,
        work_quality_score=5,
        technical_skill_score=5,
        communication_score=4,
        timeliness_score=5,
        written_feedback="Excellent revision with clean error handling and tests.",
        improvement_suggestions="Try Plotly charts next.",
        decision="Approved",
    )
    assert ok_appr is True

    # 10. Skills promoted to assessed & protected from deletion
    student_prof = get_student_profile_by_user(stu.user_id)
    assert student_prof is not None
    assessed = [s for s in student_prof["skills"] if s["source_type"] == "assessed"]
    assert len(assessed) == 2
    ok_del_assessed, _ = remove_student_skill(stu.user_id, assessed[0]["student_skill_id"])
    assert ok_del_assessed is False

    # 11. Portfolio & Public privacy check
    port = get_student_portfolio_by_user(stu.user_id)
    assert port is not None
    assert len(port["items"]) == 1
    assert port["items"][0]["overall_score"] == 4.75

    pub_port = get_public_portfolio_by_slug(port["portfolio_slug"])
    assert pub_port is not None
    assert "email" not in pub_port  # Private email never exposed publicly

    # Toggle private and verify public view denies access
    update_student_profile(
        user_id=stu.user_id,
        full_name="Meera Student",
        college="City Engineering College",
        course="B.Tech IT",
        academic_year="3rd Year",
        about_me="Building practical Python analytics projects.",
        interests=["Data Science"],
        preferred_categories=["Data Science & Analytics"],
        weekly_availability_hours=12,
        github_url="https://github.com/meera-test",
        portfolio_url="",
        portfolio_public=False,
    )
    assert get_public_portfolio_by_slug(port["portfolio_slug"]) is None

    # 12. Career tracker & Admin audit logs / reporting
    career = get_career_readiness_summary(stu.user_id)
    assert career["completed_projects_count"] == 1
    assert career["readiness_index"] > 0

    ok_rep, _ = report_project(proj_id, "Testing moderation report flow.")
    assert ok_rep is True
    stats = get_platform_stats(adm.user_id)
    assert stats["reported_projects"] == 1
    assert len(list_all_employers(adm.user_id)) == 2
    logs = get_audit_logs(adm.user_id)
    assert len(logs) >= 2
