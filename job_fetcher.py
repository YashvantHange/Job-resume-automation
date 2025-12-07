import requests
import json
import os
import re
ADZUNA_APP_ID = "6ca79067"
ADZUNA_APP_KEY = "c558e2df59a1a16d94fe41157a1d8bac"
OUTPUT_FILE = "jobs_data.json"

# ----------------------------
# NORMALIZATION FUNCTION
# ----------------------------

def normalize_job_description(raw_text):
    """Clean and extract structured info from JD for LLM understanding."""
    
    if not raw_text:
        return {
            "experience_required": None,
            "skills": [],
            "responsibilities": [],
            "clean_text": ""
        }

    text = raw_text.replace("\n", " ").lower()

    # --- Extract Experience ---
    exp = None

    if "fresher" in text or "entry level" in text:
        exp = 0

    match = re.search(r"(\d+)\s*\+?\s*years?", text)
    if match:
        exp = int(match.group(1))

    # --- Extract Skills ---
    skills_keywords = [
        "python", "django", "flask", "rest", "rest api", "sql", "mysql",
        "docker", "git", "aws", "azure", "gcp",
        "fastapi", "linux", "api", "javascript", "react", "java",
        "machine learning", "pandas", "numpy"
    ]

    found_skills = [skill for skill in skills_keywords if skill in text]

    # --- Extract Responsibilities ---
    responsibilities = []
    action_words = ["develop", "build", "design", "maintain", "implement", "test"]

    for word in action_words:
        if word in text:
            responsibilities.append(f"{word.capitalize()} software components or features")

    return {
        "experience_required": exp,
        "skills": found_skills,
        "responsibilities": responsibilities,
        "clean_text": raw_text.strip()
    }


# ----------------------------
# FETCH JOBS FROM ADZUNA
# ----------------------------

def fetch_jobs(role="Python", location="india", page=1, results_per_page=20):

    url = f"https://api.adzuna.com/v1/api/jobs/in/search/{page}"

    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "results_per_page": results_per_page,
        "what": role,
        "where": location,
        "max_days_old": 7,
        "sort_by": "date"
    }

    print("📡 Sending request to:", url)
    print("🔧 With params:", params)

    response = requests.get(url, params=params)

    print("🔍 Status code:", response.status_code)

    if response.status_code != 200:
        print("❌ API ERROR:", response.text)
        return []

    data = response.json()
    print("📨 Raw response keys:", data.keys())

    if "results" not in data:
        print("❌ 'results' key missing!")
        print(data)
        return []

    jobs_clean = []

    # Process each job
    for job in data["results"]:

        normalized = normalize_job_description(job.get("description"))

        cleaned = {
            "job_title": job.get("title"),
            "company_name": job.get("company", {}).get("display_name"),
            "location": job.get("location", {}).get("display_name"),
            "job_description": normalized["clean_text"],
            "normalized_jd": normalized,  # NEW structured JD
            "apply_url": job.get("redirect_url"),
            "company_url": job.get("company", {}).get("url")
        }

        jobs_clean.append(cleaned)

    print(f"✅ Extracted {len(jobs_clean)} jobs.")
    return jobs_clean


# ----------------------------
# SAFE JSON SAVE
# ----------------------------

def save_jobs_to_json(jobs, filename=OUTPUT_FILE):
    """Save or append jobs to JSON safely, handling empty/corrupt files."""

    if not os.path.exists(filename):
        existing_data = []

    else:
        try:
            with open(filename, "r", encoding="utf-8") as f:
                content = f.read().strip()
                existing_data = json.loads(content) if content else []
        except:
            print("⚠️ Warning: JSON file was corrupted or empty. Resetting file.")
            existing_data = []

    existing_data.extend(jobs)

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(existing_data, f, indent=4, ensure_ascii=False)

    print(f"💾 Saved {len(jobs)} new jobs to {filename}.")
    print(f"📦 Total stored jobs: {len(existing_data)}")


# ----------------------------
# RUNNER
# ----------------------------

if __name__ == "__main__":
    jobs = fetch_jobs("python developer", "india")
    save_jobs_to_json(jobs)

