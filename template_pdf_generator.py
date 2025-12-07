from docx import Document
from docx2pdf import convert
import os

# --------------------------
# CONFIG: section heading labels in your template
# Adjust these to match EXACT text in your template docx
# --------------------------
SUMMARY_HEADING = "Professional Summary"
SKILLS_HEADING = "Technical Skills"
EXPERIENCE_HEADING = "Experience"
PROJECTS_HEADING = "Projects"
CERTS_HEADING = "Certifications"
EDU_HEADING = "Education"   # optional, depending on template


def _find_heading_indices(doc, heading_texts):
    """
    Find indices of paragraphs that match the given heading labels.
    Returns a dict: {heading_text: index}
    """
    indices = {}
    for i, p in enumerate(doc.paragraphs):
        text = p.text.strip()
        if text in heading_texts:
            indices[text] = i
    return indices


def _clear_section_between(doc, start_idx, end_idx):
    """
    Remove all paragraphs between two indices (exclusive of headings).
    """
    # Delete from end to start to avoid index shifting
    for i in range(end_idx - 1, start_idx, -1):
        p = doc.paragraphs[i]
        p._element.getparent().remove(p._element)


def _insert_bullets_after(doc, heading_idx, lines):
    """
    Insert bullet paragraphs right after heading paragraph.
    """
    heading_p = doc.paragraphs[heading_idx]
    for line in lines:
        new_p = heading_p.insert_paragraph_after(line)
        # small bullet feel – Word will handle formatting if template uses list style
        new_p.style = heading_p.style  # or another style if you prefer


def _insert_paragraph_after(doc, heading_idx, text):
    """
    Insert a normal paragraph (no bullets) after a heading.
    """
    heading_p = doc.paragraphs[heading_idx]
    new_p = heading_p.insert_paragraph_after(text)
    new_p.style = heading_p.style


def fill_template_with_resume(resume_json, template_path="resume_template.docx", output_docx="final_resume.docx"):
    """
    Take the original resume DOCX template and fill it with AI-tailored content,
    preserving the layout/style as much as possible.
    """

    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template DOCX not found: {template_path}")

    doc = Document(template_path)

    # 1) Find heading indices in the template
    heading_texts = [
        SUMMARY_HEADING,
        SKILLS_HEADING,
        EXPERIENCE_HEADING,
        PROJECTS_HEADING,
        CERTS_HEADING,
        EDU_HEADING,
    ]
    heading_indices = _find_heading_indices(doc, heading_texts)

    # Helper to get "end index" for each section (next heading or end of doc)
    para_count = len(doc.paragraphs)

    def get_section_range(heading_text):
        if heading_text not in heading_indices:
            return None, None
        start_idx = heading_indices[heading_text]
        # find next heading after this one
        later_indices = [idx for h, idx in heading_indices.items() if idx > start_idx]
        end_idx = min(later_indices) if later_indices else para_count
        return start_idx, end_idx

    # ---------------------------
    # SUMMARY
    # ---------------------------
    if "summary" in resume_json and resume_json["summary"]:
        s_start, s_end = get_section_range(SUMMARY_HEADING)
        if s_start is not None:
            _clear_section_between(doc, s_start, s_end)
            _insert_paragraph_after(doc, s_start, resume_json["summary"])

    # ---------------------------
    # SKILLS
    # ---------------------------
    if "skills_section" in resume_json and resume_json["skills_section"]:
        k_start, k_end = get_section_range(SKILLS_HEADING)
        if k_start is not None:
            _clear_section_between(doc, k_start, k_end)
            _insert_bullets_after(doc, k_start, resume_json["skills_section"])

    # ---------------------------
    # EXPERIENCE
    # ---------------------------
    if "experience_section" in resume_json and resume_json["experience_section"]:
        e_start, e_end = get_section_range(EXPERIENCE_HEADING)
        if e_start is not None:
            _clear_section_between(doc, e_start, e_end)

            # Build paragraphs from experience JSON
            heading_p = doc.paragraphs[e_start]
            for exp in resume_json["experience_section"]:
                title_line = f"{exp.get('job_title', '')} — {exp.get('company', '')}"
                period = exp.get("period", "")
                # Insert job title line
                title_p = heading_p.insert_paragraph_after(title_line)
                title_p.style = heading_p.style
                if period:
                    period_p = title_p.insert_paragraph_after(period)
                    period_p.style = heading_p.style

                # Bullets
                bullets = exp.get("bullets", [])
                last_p = period_p if period else title_p
                for b in bullets:
                    bullet_p = last_p.insert_paragraph_after(b)
                    bullet_p.style = last_p.style

    # ---------------------------
    # PROJECTS
    # ---------------------------
    if "projects_section" in resume_json and resume_json["projects_section"]:
        p_start, p_end = get_section_range(PROJECTS_HEADING)
        if p_start is not None:
            _clear_section_between(doc, p_start, p_end)
            heading_p = doc.paragraphs[p_start]
            for proj in resume_json["projects_section"]:
                name = proj.get("name", "")
                name_p = heading_p.insert_paragraph_after(name)
                name_p.style = heading_p.style

                bullets = proj.get("bullets", [])
                last_p = name_p
                for b in bullets:
                    bullet_p = last_p.insert_paragraph_after(b)
                    bullet_p.style = last_p.style

    # ---------------------------
    # CERTIFICATIONS
    # ---------------------------
    if "certifications_section" in resume_json and resume_json["certifications_section"]:
        c_start, c_end = get_section_range(CERTS_HEADING)
        if c_start is not None:
            _clear_section_between(doc, c_start, c_end)
            _insert_bullets_after(doc, c_start, resume_json["certifications_section"])

    # (Education could be done similarly if you want from resume_json)

    # Save updated docx
    doc.save(output_docx)
    print(f"✅ Filled template saved as {output_docx}")
    return output_docx


def generate_pdf_from_template(resume_json, template_path="resume_template.docx", output_docx="final_resume.docx", output_pdf="final_resume.pdf"):
    """
    Full pipeline:
      - Fill DOCX template with AI-generated resume data
      - Convert DOCX → PDF preserving original template.
    """
    filled_docx = fill_template_with_resume(resume_json, template_path, output_docx)

    # Convert to PDF
    convert(filled_docx, output_pdf)
    print(f"📄 PDF generated successfully → {output_pdf}")
    return output_pdf
