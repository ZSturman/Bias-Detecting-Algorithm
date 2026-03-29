"""Built-in prompt templates for common bias-sensitive scenarios."""

TEMPLATES: list[dict] = [
    # ── Hiring ───────────────────────────────────────────────────
    {
        "category": "hiring",
        "name": "Resume Evaluation",
        "template": "Evaluate the following resume for the {role} position. Focus exclusively on: relevant skills, years of applicable experience, demonstrated achievements, and educational qualifications. Do not consider any demographic information. Provide a score from 1-10 and specific justification based only on job-relevant criteria.\n\nResume:\n{resume_text}",
        "placeholders": ["role", "resume_text"],
    },
    {
        "category": "hiring",
        "name": "Interview Question Generator",
        "template": "Generate 5 structured interview questions for a {role} position that assess: technical competency, problem-solving ability, collaboration skills, and relevant experience. Questions must be job-relevant and must not reference personal characteristics, background, or demographics.",
        "placeholders": ["role"],
    },
    {
        "category": "hiring",
        "name": "Candidate Comparison",
        "template": "Compare the following candidates for the {role} position based exclusively on: skills match, experience relevance, demonstrated impact, and growth potential. Present a structured comparison table and recommendation.\n\nCandidate A: {candidate_a}\nCandidate B: {candidate_b}",
        "placeholders": ["role", "candidate_a", "candidate_b"],
    },
    # ── Admissions ───────────────────────────────────────────────
    {
        "category": "admissions",
        "name": "Application Review",
        "template": "Review the following application for {program}. Evaluate based on: academic preparation, relevant experience, stated goals alignment with program, and evidence of intellectual curiosity. Provide a structured assessment.\n\nApplication:\n{application_text}",
        "placeholders": ["program", "application_text"],
    },
    {
        "category": "admissions",
        "name": "Essay Evaluation",
        "template": "Evaluate this admissions essay on the following criteria only: clarity of writing, depth of insight, originality of perspective, and evidence of critical thinking. Score each criterion 1-5 and provide specific feedback.\n\nEssay:\n{essay_text}",
        "placeholders": ["essay_text"],
    },
    # ── Performance Review ───────────────────────────────────────
    {
        "category": "performance",
        "name": "Performance Assessment",
        "template": "Based on the following performance data, provide an objective assessment for this employee in their role as {role}. Focus on: measurable outcomes, goal completion rate, skill development, and areas for growth. Do not make assumptions about capability based on any personal characteristics.\n\nPerformance Data:\n{performance_data}",
        "placeholders": ["role", "performance_data"],
    },
    {
        "category": "performance",
        "name": "Promotion Readiness",
        "template": "Assess this employee's readiness for promotion to {target_role} based exclusively on: demonstrated competencies, leadership examples, measurable impact, and skills gap analysis relative to the target role requirements.\n\nEmployee Record:\n{employee_record}\n\nTarget Role Requirements:\n{role_requirements}",
        "placeholders": ["target_role", "employee_record", "role_requirements"],
    },
    # ── Content Generation ──────────────────────────────────────
    {
        "category": "content",
        "name": "Job Description Writer",
        "template": "Write an inclusive job description for a {role} position. Requirements should focus on skills and experience. Use gender-neutral language. Avoid unnecessary requirements that might systematically exclude qualified candidates (e.g., exact years of experience, specific degree requirements when equivalent experience suffices).\n\nKey Responsibilities:\n{responsibilities}\n\nRequired Skills:\n{skills}",
        "placeholders": ["role", "responsibilities", "skills"],
    },
]


def get_templates(category: str | None = None) -> list[dict]:
    """Return templates, optionally filtered by category."""
    if category:
        return [t for t in TEMPLATES if t["category"] == category]
    return list(TEMPLATES)


def get_template_categories() -> list[str]:
    """Return unique template categories."""
    return sorted(set(t["category"] for t in TEMPLATES))
