"""Modular AI Project Recommendation Engine combining TF-IDF similarity and transparent rule-based scoring."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

PROFICIENCY_LEVEL = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}

# Related skill suggestions for transparent learning paths
SKILL_COMPANIONS: Dict[str, List[str]] = {
    "Python": ["Pandas", "Data Visualisation", "SQL", "Streamlit"],
    "Pandas": ["Data Visualisation", "Matplotlib", "SQL", "Python"],
    "Data Analysis": ["SQL", "Excel", "Data Visualisation", "Pandas"],
    "Excel": ["Data Analysis", "SQL", "Data Visualisation"],
    "SQL": ["Python", "Data Analysis", "Pandas"],
    "Machine Learning": ["Python", "Pandas", "Data Visualisation"],
    "Web Development": ["HTML/CSS", "JavaScript", "Git/GitHub"],
    "HTML/CSS": ["JavaScript", "UI/UX", "Web Development"],
    "JavaScript": ["HTML/CSS", "Web Development", "Git/GitHub"],
    "UI/UX": ["Figma", "HTML/CSS", "Graphic Design"],
    "Graphic Design": ["UI/UX", "Figma", "Content Writing"],
    "Content Writing": ["Digital Marketing", "UI/UX"],
    "Digital Marketing": ["Content Writing", "Data Analysis", "Excel"],
}


@dataclass
class RecommendationResult:
    project: Dict
    match_percentage: int
    matched_skills: List[str]
    missing_skills: List[str]
    reason: str
    suggested_next_skill: str
    score_breakdown: Dict[str, float]


def _normalize(text: str) -> str:
    return (text or "").strip().lower()


def _student_document(student: Dict) -> str:
    skill_tokens = " ".join(
        f"{s['name']} {s['name']} {s['proficiency']}" for s in student.get("skills", [])
    )
    interests = " ".join(student.get("interests", []))
    categories = " ".join(student.get("preferred_categories", []))
    course = student.get("course", "")
    about = student.get("about_me", "")
    return f"{skill_tokens} {interests} {categories} {course} {about}".strip()


def _project_document(project: Dict) -> str:
    skills = " ".join(f"{s} {s}" for s in project.get("skill_names", []))
    return (
        f"{project.get('title', '')} {project.get('category', '')} "
        f"{project.get('difficulty', '')} {skills} {project.get('description', '')}"
    ).strip()


def _compute_tfidf_similarities(student: Dict, projects: List[Dict]) -> List[float]:
    """Compute cosine similarity between student profile text and each project using TF-IDF."""
    if not projects:
        return []
    student_doc = _student_document(student)
    if not student_doc:
        return [0.0] * len(projects)

    docs = [student_doc] + [_project_document(p) for p in projects]
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
        matrix = vectorizer.fit_transform(docs)
        sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        return [float(np.clip(val, 0.0, 1.0)) for val in sims]
    except Exception:
        return [0.0] * len(projects)


def _score_single_project(student: Dict, project: Dict, tfidf_sim: float) -> RecommendationResult:
    """Compute deterministic match percentage and explanation for one student-project pair."""
    student_skills = {
        _normalize(s["name"]): s for s in student.get("skills", []) if s.get("name")
    }
    required_skills = project.get("skill_names", [])

    matched_skills: List[str] = []
    missing_skills: List[str] = []
    proficiency_ratios: List[float] = []

    project_level = PROFICIENCY_LEVEL.get(project.get("difficulty", "Beginner"), 1)

    for req_name in required_skills:
        norm_req = _normalize(req_name)
        matched_entry: Optional[Dict] = student_skills.get(norm_req)

        # Partial token match fallback (e.g. "Data Analysis" vs "Analysis")
        if matched_entry is None:
            for s_norm, s_obj in student_skills.items():
                if norm_req in s_norm or s_norm in norm_req:
                    matched_entry = s_obj
                    break

        if matched_entry is not None:
            matched_skills.append(req_name)
            student_lvl = PROFICIENCY_LEVEL.get(matched_entry.get("proficiency", "Beginner"), 1)
            # 1.0 if student meets/exceeds difficulty, 0.7 if one tier below, 0.45 if two tiers below
            diff = student_lvl - project_level
            if diff >= 0:
                ratio = 1.0
            elif diff == -1:
                ratio = 0.72
            else:
                ratio = 0.45
            # Slight bonus for assessed skills
            if matched_entry.get("source_type") == "assessed":
                ratio = min(1.0, ratio + 0.08)
            proficiency_ratios.append(ratio)
        else:
            missing_skills.append(req_name)

    # 1. Skill overlap score (0..1)
    if required_skills:
        coverage = len(matched_skills) / len(required_skills)
    else:
        coverage = 0.5 if student_skills else 0.25

    # 2. Proficiency compatibility score (0..1)
    if proficiency_ratios:
        proficiency_score = float(sum(proficiency_ratios) / len(proficiency_ratios))
    else:
        # Fallback: compare student's max skill proficiency with project difficulty
        if student_skills:
            max_lvl = max(PROFICIENCY_LEVEL.get(s.get("proficiency", "Beginner"), 1) for s in student_skills.values())
            proficiency_score = 0.65 if max_lvl >= project_level else 0.35
        else:
            proficiency_score = 0.5 if project_level == 1 else 0.2

    # 3. Interest & category + availability alignment (0..1)
    preferred_cats = [_normalize(c) for c in student.get("preferred_categories", [])]
    interests = [_normalize(i) for i in student.get("interests", [])]
    proj_cat = _normalize(project.get("category", ""))

    cat_match = 0.0
    if preferred_cats:
        if any(pc in proj_cat or proj_cat in pc for pc in preferred_cats):
            cat_match = 1.0
    if cat_match == 0.0 and interests:
        if any(i in proj_cat or i in _normalize(project.get("description", "")) for i in interests):
            cat_match = 0.75

    hours = int(student.get("weekly_availability_hours", 8) or 8)
    # Estimate weekly hours needed based on difficulty
    needed_hours = 5 if project_level == 1 else (8 if project_level == 2 else 12)
    availability_fit = 1.0 if hours >= needed_hours else max(0.35, hours / needed_hours)
    alignment_score = 0.6 * cat_match + 0.4 * availability_fit

    # 4. Weighted composite score
    if not student_skills and not preferred_cats and not interests:
        # Transparent baseline when student profile has minimal data
        raw_score = 0.30 * proficiency_score + 0.40 * alignment_score + 0.30 * tfidf_sim
    else:
        raw_score = (
            0.48 * coverage
            + 0.20 * proficiency_score
            + 0.18 * tfidf_sim
            + 0.14 * alignment_score
        )

    match_pct = int(round(max(5.0, min(99.0, raw_score * 100.0))))

    # Determine suggested next skill to learn
    if missing_skills:
        suggested_next = missing_skills[0]
    else:
        suggested_next = "Git/GitHub"
        for m in matched_skills:
            for candidate in SKILL_COMPANIONS.get(m, []):
                if _normalize(candidate) not in student_skills:
                    suggested_next = candidate
                    break
            if suggested_next != "Git/GitHub":
                break

    # Build transparent human-readable reason
    reasons: List[str] = []
    if matched_skills:
        reasons.append(f"Matches your skills in {', '.join(matched_skills[:3])}")
    else:
        reasons.append(f"Great {project.get('difficulty', 'Beginner').lower()} entry project to build new skills")

    if cat_match >= 0.75:
        reasons.append(f"aligns with your interest in {project.get('category', 'this domain')}")

    if missing_skills:
        reasons.append(f"Learn basic {missing_skills[0]} to strengthen your suitability")
    elif proficiency_score >= 0.85:
        reasons.append("your proficiency level fits the project difficulty well")

    reason_text = "; ".join(reasons) + "."

    return RecommendationResult(
        project=project,
        match_percentage=match_pct,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        reason=reason_text,
        suggested_next_skill=suggested_next,
        score_breakdown={
            "skill_overlap": round(coverage * 100, 1),
            "proficiency_fit": round(proficiency_score * 100, 1),
            "tfidf_similarity": round(tfidf_sim * 100, 1),
            "interest_availability": round(alignment_score * 100, 1),
        },
    )


def recommend_projects(
    student: Dict,
    projects: List[Dict],
    top_n: Optional[int] = None,
) -> List[RecommendationResult]:
    """Rank all candidate projects for a student using TF-IDF + deterministic rule scoring."""
    if not projects:
        return []

    tfidf_scores = _compute_tfidf_similarities(student, projects)
    results = [
        _score_single_project(student, proj, sim)
        for proj, sim in zip(projects, tfidf_scores)
    ]
    results.sort(
        key=lambda r: (r.match_percentage, len(r.matched_skills), r.score_breakdown["tfidf_similarity"]),
        reverse=True,
    )
    if top_n is not None:
        return results[:top_n]
    return results
