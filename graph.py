from typing import TypedDict, Optional, Dict, Any
from langgraph.graph import StateGraph, END
from agents import (
    candidate_pdf_agent,
    candidate_reflection_agent,
    jd_agent,
    jd_reflection_agent,
    match_agent,
    match_reflection_agent,
    resume_agent,
    resume_reflection_agent,
)

class ResumeState(TypedDict):
    job: Dict[str, Any]
    candidate_pdf_text: str
    candidate_profile: Optional[Dict[str, Any]]
    job_spec: Optional[Dict[str, Any]]
    candidate_view: Optional[Dict[str, Any]]
    match: Optional[Dict[str, Any]]
    resume: Optional[Dict[str, Any]]

graph = StateGraph(ResumeState)

graph.add_node("candidate_pdf", candidate_pdf_agent)
graph.add_node("candidate_reflect", candidate_reflection_agent)
graph.add_node("jd", jd_agent)
graph.add_node("jd_reflect", jd_reflection_agent)
graph.add_node("match", match_agent)
graph.add_node("match_reflect", match_reflection_agent)
graph.add_node("resume", resume_agent)
graph.add_node("resume_reflect", resume_reflection_agent)

graph.set_entry_point("candidate_pdf")
graph.add_edge("candidate_pdf", "candidate_reflect")
graph.add_edge("candidate_reflect", "jd")
graph.add_edge("jd", "jd_reflect")
graph.add_edge("jd_reflect", "match")
graph.add_edge("match", "match_reflect")
graph.add_edge("match_reflect", "resume")
graph.add_edge("resume", "resume_reflect")
graph.add_edge("resume_reflect", END)

app = graph.compile()
