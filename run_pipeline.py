import json
from pdf_extractor import extract_pdf_text
from graph import app
from template_pdf_generator import generate_pdf_from_template


# ============================================================
# 1️⃣ LOAD THE JOB FROM jobs_data.json
# ============================================================

def load_job(job_file="jobs_data.json"):
    with open(job_file, "r", encoding="utf-8") as f:
        jobs = json.load(f)

    if not jobs:
        raise ValueError("❌ No jobs found in jobs_data.json")

    print(f"📌 Loaded {len(jobs)} jobs from {job_file}")
    return jobs[0]      # for now take the first job


# ============================================================
# 2️⃣ LOAD THE CANDIDATE’S RESUME PDF + EXTRACT CLEAN TEXT
# ============================================================

def load_candidate_resume(pdf_path="Yashvant-Hange_Cyber_resume.pdf"):
    print(f"📄 Extracting text from: {pdf_path}")
    text = extract_pdf_text(pdf_path)

    if not text.strip():
        raise ValueError("❌ Resume PDF extraction returned empty text!")

    print("✅ Resume text extracted successfully.")
    return text


# ============================================================
# 3️⃣ RUN THE MULTI-AGENT PIPELINE THROUGH LANGGRAPH
# ============================================================

def run_pipeline(job, resume_text):
    initial_state = {
        "job": job,
        "candidate_pdf_text": resume_text,   # needed for candidate_pdf_agent
        "candidate_profile": None,
        "job_spec": None,
        "candidate_view": None,
        "match": None,
        "resume": None,
    }

    print("\n🚀 Running LangGraph multi-agent workflow...\n")

    # STREAMING MODE — Guaranteed final state!!
    last_event = None
    for event in app.stream(initial_state):
        print("➡️ Pipeline Event:", event)
        last_event = event

    print("\n🏁 Pipeline finished.")
    return last_event  # this IS the final state


# ============================================================
# 4️⃣ SAVE TAILORED RESUME JSON
# ============================================================

def save_result_json(data, filename="tailored_resume.json"):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"💾 Tailored resume JSON saved -> {filename}")


# ============================================================
# MAIN ENTRY POINT
# ============================================================

if __name__ == "__main__":
    print("\n================= JOB-RESUME AI PIPELINE =================\n")

    # Load job listing
    job = load_job("jobs_data.json")
    print(f"\n🎯 Using Job: {job['job_title']} at {job['company_name']}")

    # Load resume PDF text
    resume_text = load_candidate_resume("candidate_resume.pdf")

    # Run the full multi-agent pipeline
    final_state = run_pipeline(job, resume_text)

    # Extract final tailored resume JSON
    final_resume = final_state.get("resume")
    if final_resume is None:
        raise RuntimeError("❌ Resume was not generated. Check agents or graph wiring.")

    print("\n🎉 FINAL TAILORED RESUME JSON:\n")
    print(json.dumps(final_resume, indent=2, ensure_ascii=False))

    # Save JSON output
    save_result_json(final_resume, "tailored_resume.json")

    # Generate DOCX + PDF while preserving user’s template design
    generate_pdf_from_template(
        final_resume,
        template_path="resume_template.docx",
        output_docx="final_resume.docx",
        output_pdf="final_resume.pdf"
    )

    print("\n✨ Pipeline complete! PDF saved as final_resume.pdf\n")
