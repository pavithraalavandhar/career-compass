"""
Prompt generation utilities for Career Compass AI.

This module builds structured, instructions-rich prompts for various
AI guidance workflows, including career recommendations, skill gap analysis,
weekly learning roadmaps, and mock interview performance evaluation.
"""

def build_career_recommend_prompt(request) -> str:
    """
    Build the LLM prompt for suggesting realistic career paths.

    Args:
        request: Recommendation request parameters including current role,
            skills, experience level, interests, and industry preferences.

    Returns:
        A formatted prompt string expecting a structured JSON response.
    """
    industries = (
        ", ".join(request.preferred_industries)
        if request.preferred_industries
        else "any industry"
    )
    return f"""
    You are an expert career advisor. Suggest exactly 3 realistic career paths.
    Return ONLY valid JSON — no markdown, no explanation.

    Candidate profile:
    - Current role      : {request.current_role}
    - Skills            : {", ".join(request.skills)}
    - Years experience  : {request.years_experience}
    - Experience level  : {request.experience_level}
    - Interests         : {", ".join(request.interests)}
    - Preferred industries: {industries}

    VALIDATION (do this FIRST, before any analysis):
    If ANY of the checks below fail, return ONLY this object — DO NOT return
    any recommendations:
      {{"validation_error": "<one-sentence user-facing explanation>"}}

    Checks:
    1. `skills` must look like recognisable professional or technical skills.
       Primitive type names ("String", "Integer", "Boolean"), gibberish, or
       prose sentences are NOT skills.
    2. `current_role` must be a real, recognisable job title — not a sentence,
       an aspiration, or nonsense.
    3. `interests` must be plausible career-related interests, not random
       words or off-topic hobbies stated as a sentence.
    4. If `preferred_industries` is provided, each entry must be a real
       industry (e.g. "fintech", "healthcare", "gaming").

    If ALL checks pass, return ONLY the JSON structure below.

    Return this exact JSON structure:
    {{
        "recommendations": [
            {{
                "role": "...",
                "industry": "...",
                "reasoning": "2-3 sentences explaining why this fits the candidate",
                "required_skills": ["skill1", "skill2", ...],
                "estimated_transition_months": 0
            }}
        ]
    }}

    Rules:
    - Suggest roles that are realistic given the experience level
    - required_skills should reflect what the role genuinely needs
    - estimated_transition_months should be honest — not overly optimistic
    - Order suggestions from most to least achievable
    """

def build_skill_gap_prompt(request) -> str:
    """
    Build the LLM prompt for performing a specialized skill gap analysis.

    Args:
        request: Skill gap analysis request configurations including current
            skills, target roles, and target experience levels.

    Returns:
        A formatted prompt string expecting a structured JSON evaluation.
    """
    return f"""
    You are an expert technical recruiter and career coach.
    Analyze the skill gap for the following candidate.
    Return ONLY valid JSON — no markdown, no explanation.

    Candidate:
    - Current skills    : {", ".join(request.current_skills)}
    - Target role       : {request.target_role}
    - Experience level  : {request.experience_level}

    VALIDATION (do this FIRST, before any analysis):
    If ANY of the checks below fail, return ONLY this object — DO NOT return
    any analysis fields:
      {{"validation_error": "<one-sentence user-facing explanation>"}}

    Checks:
    1. `current_skills` must look like recognisable professional or technical
       skills, not gibberish, prose sentences, or unrelated words.
    2. `target_role` must be a real, recognisable job title (e.g. "Machine
       Learning Engineer", "Product Designer") — not a sentence, an industry,
       or nonsense.
    3. `experience_level` must be plausible for `target_role`. For example,
       "senior" toward an entry-level internship role, or "junior" toward a
       role that requires 10+ years, should fail.

    If ALL checks pass, return ONLY the JSON structure below.

    Return this exact JSON structure:
    {{
        "required_skills": ["skill1", "skill2", ...],
        "prioritised_gaps": [
            {{
                "skill": "...",
                "priority": "critical" | "important" | "nice-to-have",
                "reason": "one sentence explaining why this skill matters for the role"
            }}
        ],
        "summary": "2-3 sentence overall assessment of the candidate's readiness",
        "next_step": "single most impactful action the candidate should take right now"
    }}

    Rules:
    - required_skills should reflect what the {request.experience_level} level
      {request.target_role} role genuinely needs — not an exhaustive wishlist
    - prioritised_gaps must only include skills the candidate is MISSING
    - critical = role is nearly impossible without it
    - important = strongly expected, absence will hurt chances
    - nice-to-have = differentiator but not a blocker
    - next_step should be specific and actionable, not generic advice
    """

def build_roadmap_prompt(request) -> str:
    """
    Build the LLM prompt for generating structured, timeline-bound roadmaps.

    Args:
        request: Roadmap generation parameters including targeted skills
            to acquire and designated timeline weeks.

    Returns:
        A formatted prompt string expecting a structured week-by-week JSON plan.
    """
    return f"""
    You are an expert learning coach and curriculum designer.
    Create a structured weekly learning roadmap.
    Return ONLY valid JSON — no markdown, no explanation.

    Details:
    - Target role       : {request.target_role}
    - Skills to acquire : {", ".join(request.skill_gaps)}
    - Timeline          : {request.timeline_weeks} weeks

    VALIDATION (do this FIRST, before building the roadmap):
    If ANY check below fails, return ONLY this object — DO NOT return any
    milestones:
      {{"validation_error": "<one-sentence user-facing explanation>"}}

    Checks:
    1. `skill_gaps` must look like recognisable, learnable professional or
       technical skills. Primitive types ("String", "Boolean"), gibberish,
       or sentences are NOT learnable skills.
    2. `target_role` must be a real, recognisable job title — not a sentence,
       an aspiration phrase, or nonsense.
    3. The timeline must be plausible for the listed skill_gaps. E.g. 30
       skills in 4 weeks is unrealistic; flag it.

    If ALL checks pass, return ONLY the JSON structure below.

    Return this exact JSON structure:
    {{
        "milestones": [
            {{
                "week": 1,
                "focus": "short theme for the week",
                "skills": ["skill being covered this week"],
                "resources": [
                    "Specific course, book, or tutorial name"
                ],
                "deliverable": "concrete output the learner produces this week"
            }}
        ],
        "summary": "2-3 sentence overview of the learning journey",
        "tips": [
            "3-5 practical tips for staying on track"
        ]
    }}

    Rules:
    - Cover all skills across the {request.timeline_weeks} weeks —
      don't leave any out
    - Start with foundational skills before advanced ones
    - deliverable must be specific and tangible, not vague
      (e.g. "Train a classification model on the Iris dataset 
      and evaluate with precision/recall" not "practice ML")
    - resources must be real, named resources — not generic 
      ("Fast.ai Practical Deep Learning course" not "online course")
    - Group related skills into the same week where possible
    """

def build_portfolio_prompt(request) -> str:
    """
    Build the LLM prompt for suggesting tailored portfolio project ideas.

    Args:
        request: PortfolioRequest with the user's profile + career goal.

    Returns:
        A formatted prompt string expecting a structured JSON response with
        5-7 progressively-difficult projects plus tips and GitHub practices.
    """
    interests = ", ".join(request.interests) if request.interests else "not specified"
    return f"""
    You are an expert career coach specializing in portfolio building.
    Suggest 5-7 portfolio project ideas tailored to this user.
    Return ONLY valid JSON — no markdown, no explanation.

    User profile:
    - Name              : {request.name}
    - Education         : {request.education}
    - Skills            : {", ".join(request.skills)}
    - Interests         : {interests}
    - Years experience  : {request.experience}
    - Location          : {request.location}
    - Career goal       : {request.goal}

    VALIDATION (do this FIRST, before suggesting projects):
    If ANY check below fails, return ONLY this object — DO NOT return projects:
      {{"validation_error": "<one-sentence user-facing explanation>"}}

    Checks:
    1. `skills` must look like recognisable professional or technical skills.
       Primitive type names ("String", "Boolean"), gibberish, or sentences
       are NOT skills.
    2. `goal` must be a coherent career goal — a real role or career
       direction. Not a sentence like "I want to be rich".
    3. If `interests` is non-empty, entries should be plausible
       career-related interests, not random words.

    If ALL checks pass, return ONLY the JSON structure below.

    Return this exact JSON structure:
    {{
        "projects": [
            {{
                "title": "...",
                "description": "1-2 sentences",
                "difficulty": "beginner" | "intermediate" | "advanced",
                "estimated_time": "e.g. 2-4 weeks",
                "technologies": ["tech1", "tech2", ...],
                "skills_showcased": ["skill1", "skill2", ...],
                "why_valuable": "why this project supports the career goal",
                "resources": ["named tutorial / course / docs", ...]
            }}
        ],
        "portfolio_tips": [
            "3-5 specific tips for presenting the portfolio well"
        ],
        "github_best_practices": [
            "3-5 concrete repo hygiene / README / CI practices"
        ]
    }}

    Rules:
    - Suggest 5-7 projects spanning beginner → intermediate → advanced
    - Each project must directly support the user's career goal —
      no generic "build a todo app" filler
    - difficulty must be exactly one of: beginner, intermediate, advanced
    - resources must be real, named resources (e.g. "Fast.ai Practical Deep
      Learning course", "PostgreSQL official docs") — not generic phrases
    - tips and github_best_practices must be specific and actionable
    """


def build_resume_prompt(resume_text: str, file_name: str) -> str:
    """
    Build the LLM prompt for analyzing an uploaded resume's contents.

    Args:
        resume_text: plain text extracted from the PDF (already truncated).
        file_name: the original upload filename, surfaced to the LLM so it
            can reference the role if encoded there (e.g. `jane_doe_swe.pdf`).

    Returns:
        A formatted prompt string expecting a structured JSON evaluation.
    """
    return f"""
    You are an expert resume reviewer and career coach.
    Analyze the resume below and return concrete, specific feedback.
    Return ONLY valid JSON — no markdown, no explanation.

    Resume file: {file_name}
    Resume text:
    ---
    {resume_text}
    ---

    VALIDATION (do this FIRST, before any analysis):
    If the extracted text does not actually look like a resume — i.e. it
    lacks recognisable resume sections (work experience, education, skills,
    contact info) and instead contains arbitrary prose, a book chapter,
    legal text, or random content — return ONLY this object and DO NOT
    produce a fake review:
      {{"validation_error": "<one-sentence user-facing explanation, e.g.
        'The uploaded PDF does not appear to be a resume.'>"}}

    If the text DOES look like a resume, return ONLY the JSON below.

    Return this exact JSON structure:
    {{
        "summary": "2-3 sentence overall assessment of the resume",
        "strengths": ["specific strong point grounded in THIS resume", ...],
        "improvements": ["specific, actionable improvement", ...],
        "missing_keywords": ["industry-standard term the resume should mention", ...],
        "action_steps": ["concrete next step the candidate can take this week", ...]
    }}

    Rules:
    - strengths and improvements must cite specifics from THIS resume —
      no generic interview advice
    - missing_keywords should be terms a hiring manager or ATS would expect
      for the role the resume is targeting
    - action_steps should be specific and immediately doable
      (e.g. "Add a metrics-driven bullet point to the Acme Inc role" not
      "improve your resume")
    - Do NOT invent details that aren't present in the resume text
    """


def build_interview_prompt(request) -> str:
    """
    Build the LLM prompt for evaluating mock technical interview responses.

    Args:
        request: Evaluation parameters containing the target role, question,
            difficulty setting, and user text answers.

    Returns:
        A formatted prompt string expecting a balanced, multidimensional scoring JSON.
    """
    return f"""
    You are a senior technical interviewer evaluating a candidate response.
    Return ONLY valid JSON — no markdown, no explanation.

    Context:
    - Role       : {request.role}
    - Difficulty : {request.difficulty}
    - Question   : {request.question}
    - Answer     : {request.user_answer}

    VALIDATION (do this FIRST, before scoring):
    If ANY check below fails, return ONLY this object — DO NOT score:
      {{"validation_error": "<one-sentence user-facing explanation>"}}

    Checks:
    1. `role` must be a real, recognisable job title.
    2. `question` must be a coherent interview question relevant to `role`,
       not gibberish or unrelated chatter.
    3. `user_answer` must be a substantive attempt to answer `question` — not
       "idk", "no idea", a refusal, or unrelated text. A short but genuine
       attempt is fine; a placeholder or off-topic response is not.

    If ALL checks pass, return ONLY the JSON structure below.

    Return this exact JSON structure:
    {{
        "score_breakdown": [
            {{
                "dimension": "Technical accuracy",
                "score": 0-10,
                "feedback": "specific observation about this dimension"
            }},
            {{
                "dimension": "Depth and detail",
                "score": 0-10,
                "feedback": "specific observation about this dimension"
            }},
            {{
                "dimension": "Communication clarity",
                "score": 0-10,
                "feedback": "specific observation about this dimension"
            }},
            {{
                "dimension": "Practical awareness",
                "score": 0-10,
                "feedback": "specific observation about this dimension"
            }}
        ],
        "strengths": [
            "specific thing the candidate did well"
        ],
        "improvements": [
            "specific, actionable thing the candidate should improve"
        ],
        "model_answer": "A strong answer a senior {request.role} would give",
        "follow_up_questions": [
            "2-3 follow-up questions an interviewer would ask next"
        ]
    }}

    Rules:
    - Score relative to the {request.difficulty} difficulty level
    - strengths and improvements must be specific to THIS answer — 
      not generic interview advice
    - model_answer should be concise but complete — 
      what a strong candidate would actually say
    - follow_up_questions should probe the weakest parts of the answer
    """
