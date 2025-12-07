import json
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from config import OPENAI_API_KEY, OPENAI_MODEL


# ======================================================
# LLM CLIENT
# ======================================================

llm = ChatOpenAI(
    model=OPENAI_MODEL,
    temperature=0.2,
    openai_api_key=OPENAI_API_KEY
)


# ======================================================
# SAFELY PARSE LLM JSON OUTPUT
# ======================================================

def _safe_json_load(text: str) -> Dict[str, Any]:
    """Extract JSON from LLM output reliably."""
    text = text.strip()

    # Try extracting JSON from inside fenced code blocks
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            candidate = part.strip()
            if candidate.startswith("json"):
                candidate = candidate[4:].strip()
            if candidate.startswith("{") or candidate.startswith("["):
                try:
                    return json.loads(candidate)
                except Exception:
                    pass

    # Try direct JSON
    try:
        if text.startswith("{") or text.startswith("["):
            return json.loads(text)
    except Exception:
        pass

    return {"raw": text}


def call_json_llm(system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    """Send instruction + data to LLM and parse JSON output."""
    resp = llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    user_prompt
                    + "\n\nReturn ONLY valid JSON. No explanations outside JSON."
                )
            }
        ]
    )
    return _safe_json_load(resp.content)


# ======================================================
# 🟧 1) CANDIDATE AGENT — Extract from PDF TEXT
# ======================================================

def candidate_pdf_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract structured candidate data from ANY resume text.
    This agent must work regardless of format, ordering, or missing sections.
    """

    resume_text = state["candidate_pdf_text"]

    system_prompt = (
        "You are an expert resume parser. Extract structured candidate data "
        "from ANY resume text, regardless of layout or section order. "
        "Do not fabricate data. Only extract what is present."
    )

    user_prompt = f"""
Extract accurate JSON from the following resume text.
Different resumes have different formats, so detect sections intelligently.

RESUME TEXT:
\"\"\"{resume_text}\"\"\"

Return a JSON object with the following keys:

- name (string)
- headline (string or null)
- summary (string or null)
- skills (list of strings)
- experience (list of objects):
    - job_title
    - company
    - location (nullable)
    - period (nullable)
    - bullets (list of actions/duties)
- projects (list of objects):
    - name
    - description or bullets
- certifications (list of strings)
- education (list of objects):
    - degree
    - institution
    - year (nullable)

RULES:
- Do NOT infer skills or projects that are not explicitly listed.
- If a section is missing, return empty lists instead of guessing.
- Preserve original phrasing when possible.
"""

    extracted = call_json_llm(system_prompt, user_prompt)
    return {"candidate_profile": extracted}



# ======================================================
# 🟧 2) CANDIDATE REFLECTION AGENT — Improve PDF extraction
# ======================================================

def candidate_reflection_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    candidate = state["candidate_profile"]

    system_prompt = (
        "You refine extracted resume data. "
        "Fix formatting, merge duplicate skills, correct bullet style, "
        "and ensure all fields are complete and professional."
    )

    user_prompt = f"""
Here is the extracted candidate JSON:

{json.dumps(candidate, indent=2)}

Improve by:
- Cleaning skill names (e.g., 'bash' vs 'Bash')
- Ensuring bullets start with action verbs
- Making summary more professional
- Fixing incomplete experience entries
- Ensuring no information is invented

Return improved JSON.
"""

    refined = call_json_llm(system_prompt, user_prompt)
    return {"candidate_profile": refined}


# ======================================================
# 🟦 3) JOB DESCRIPTION AGENT
# ======================================================

def jd_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    job = state["job"]

    system_prompt = (
        "You convert job posting data into structured role requirements."
    )

    user_prompt = f"""
Job Title: {job.get("job_title")}
Company: {job.get("company_name")}
Location: {job.get("location")}

Normalized JD:
{json.dumps(job.get("normalized_jd"), indent=2)}

Full Description:
\"\"\"{job.get("job_description", "")}\"\"\"

Return JSON:
- role_title
- seniority_level
- min_experience_years
- max_experience_years
- must_have_skills
- nice_to_have_skills
- responsibilities
- summary
"""
    job_spec = call_json_llm(system_prompt, user_prompt)
    return {"job_spec": job_spec}


# ======================================================
# 🟦 4) JD REFLECTION AGENT
# ======================================================

def jd_reflection_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    job_spec = state["job_spec"]

    system_prompt = "You refine job JSON for clarity and correctness."

    user_prompt = f"""
Improve the following job spec:

{json.dumps(job_spec, indent=2)}

Fix:
- Duplicate skills
- Overlapping responsibilities
- Missing summaries
- Unclear experience levels

Return refined JSON.
"""

    refined = call_json_llm(system_prompt, user_prompt)
    return {"job_spec": refined}


# ======================================================
# 🟩 5) MATCH ANALYSIS AGENT
# ======================================================

def match_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    job_spec = state["job_spec"]
    candidate = state["candidate_profile"]

    system_prompt = "You perform clean and accurate job-candidate match analysis."

    user_prompt = f"""
Job Spec:
{json.dumps(job_spec, indent=2)}

Candidate:
{json.dumps(candidate, indent=2)}

Return JSON:
- match_score (0–100)
- highlight_points
- gap_points
- strategy
"""

    match = call_json_llm(system_prompt, user_prompt)
    return {"match": match}


# ======================================================
# 🟩 6) MATCH REFLECTION AGENT
# ======================================================

def match_reflection_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    match = state["match"]
    job_spec = state["job_spec"]
    candidate = state["candidate_profile"]

    system_prompt = "You refine match analysis for better accuracy."

    user_prompt = f"""
Job Spec:
{json.dumps(job_spec, indent=2)}

Candidate:
{json.dumps(candidate, indent=2)}

Initial Match Analysis:
{json.dumps(match, indent=2)}

Improve:
- match_score realism
- practical gap points
- resume positioning strategy

Return JSON.
"""

    refined = call_json_llm(system_prompt, user_prompt)
    return {"match": refined}


# ======================================================
# 🟨 7) RESUME DRAFTING AGENT
# ======================================================

def resume_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    job_spec = state["job_spec"]
    candidate = state["candidate_profile"]
    match = state["match"]

    system_prompt = (
        "You craft tailored resumes. No hallucinations. "
        "Use only candidate data + job requirements."
    )

    user_prompt = f"""
Candidate:
{json.dumps(candidate, indent=2)}

Job Spec:
{json.dumps(job_spec, indent=2)}

Match Insights:
{json.dumps(match, indent=2)}

Return JSON:
- headline
- summary
- skills_section (grouped)
- experience_section
- projects_section
- certifications_section
"""

    resume = call_json_llm(system_prompt, user_prompt)
    return {"resume": resume}


# ======================================================
# 🟨 8) RESUME REFLECTION AGENT
# ======================================================

def resume_reflection_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    resume = state["resume"]

    system_prompt = "You refine resume JSON."

    user_prompt = f"""
Improve the resume stylistically:

{json.dumps(resume, indent=2)}

Improvements:
- Sharper bullet points
- Action verbs
- ATS keyword density
- Remove fluff
- Keep structure identical

Return final JSON.
"""

    refined = call_json_llm(system_prompt, user_prompt)
    return {"resume": refined}
