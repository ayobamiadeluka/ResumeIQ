"""ResumeIQ FastAPI application."""

from __future__ import annotations

import re
import time
import uuid
from collections import Counter
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from starlette.concurrency import run_in_threadpool

from app.ai_analyzer import ai_analyze_resume
from app.parser import ResumePDFError, extract_pdf_text

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_JOB_DESCRIPTION_CHARS = 20_000
MAX_REPORTS = 100
REPORT_TTL_SECONDS = 60 * 60 * 2

app = FastAPI(title="ResumeIQ", version="1.1.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Deliberately limited, process-local report cache: uploaded resume text is never persisted.
REPORTS: dict[str, tuple[float, dict[str, Any]]] = {}

# The skill catalog supports transparent keyword matching, not a hiring decision.
SKILLS = (
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "golang", "rust", "php", "ruby", "swift", "kotlin",
    "html", "css", "react", "next.js", "node.js", "express", "fastapi", "django", "flask", "spring", ".net",
    "sql", "postgresql", "mysql", "sqlite", "mongodb", "redis", "elasticsearch", "data analysis", "data science",
    "machine learning", "deep learning", "artificial intelligence", "natural language processing", "computer vision", "pandas", "numpy", "pytorch", "tensorflow", "scikit-learn", "tableau", "power bi",
    "aws", "azure", "google cloud", "gcp", "docker", "kubernetes", "terraform", "linux", "ci/cd", "git", "github",
    "rest api", "graphql", "microservices", "api design", "cybersecurity", "testing", "automation", "agile", "scrum",
    "project management", "product management", "communication", "leadership", "customer service", "sales", "marketing", "figma", "user research", "financial analysis", " бухгалтер",
)
SKILL_PATTERNS = {
    skill: re.compile(r"(?<![\w+#.])" + re.escape(skill) + r"(?![\w+#.])", re.IGNORECASE)
    for skill in SKILLS
}
SECTION_PATTERNS = {
    "experience": re.compile(r"\b(experience|employment|professional history|work history)\b", re.I),
    "education": re.compile(r"\b(education|academic|qualification)\b", re.I),
    "projects": re.compile(r"\b(projects?|portfolio)\b", re.I),
}


def find_skills(text: str) -> list[str]:
    return [skill for skill, pattern in SKILL_PATTERNS.items() if pattern.search(text)]


def _quality_score(text: str, skills: list[str], word_count: int) -> tuple[int, dict[str, int], dict[str, bool]]:
    sections = {name: bool(pattern.search(text)) for name, pattern in SECTION_PATTERNS.items()}
    has_contact = bool(re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)) or bool(re.search(r"(?:\+?\d[\d ()-]{7,}\d)", text))
    has_metrics = bool(re.search(r"(?:\b\d+(?:\.\d+)?%|\$\s?\d[\d,.]*|\b\d[\d,.]*\+?\s*(?:users|clients|customers|projects|hours|days|weeks|months|years|employees))", text, re.I))
    parts = {
        "skills": min(25, len(skills) * 3),
        "structure": round(sum(sections.values()) / len(sections) * 35),
        "impact": 20 if has_metrics else 7,
        "length": 10 if 250 <= word_count <= 1200 else (5 if 120 <= word_count <= 1600 else 0),
        "contact": 10 if has_contact else 0,
    }
    return min(100, sum(parts.values())), parts, {**sections, "contact": has_contact, "metrics": has_metrics}


def _compatibility(text: str, job_description: str, resume_skills: list[str], job_skills: list[str]) -> tuple[int | None, list[str], list[str]]:
    if not job_description.strip():
        return None, [], []
    matched = [skill for skill in job_skills if skill in resume_skills]
    missing = [skill for skill in job_skills if skill not in resume_skills]
    # Skill coverage is the explicit signal. Limited token overlap adds context but
    # cannot substitute for experience, seniority, or domain judgment.
    if job_skills:
        coverage = len(matched) / len(job_skills)
        score = round(coverage * 85 + (15 if SECTION_PATTERNS["experience"].search(text) else 0))
    else:
        score = 0
    return min(100, score), matched, missing


def _recommendations(text: str, word_count: int, skills: list[str], missing: list[str], sections: dict[str, bool], flags: dict[str, bool]) -> list[str]:
    tips = []
    if not flags["contact"]:
        tips.append("Add a professional email address and a reliable contact number.")
    if not sections["experience"]:
        tips.append("Add a clearly labeled experience section with recent roles and responsibilities.")
    if not sections["education"]:
        tips.append("Include relevant education, training, or certifications.")
    if not sections["projects"]:
        tips.append("Add selected projects that demonstrate how you applied your skills.")
    if not flags["metrics"]:
        tips.append("Quantify outcomes where accurate (for example, time saved, scale supported, or revenue influenced); do not invent metrics.")
    if word_count < 250:
        tips.append("Add relevant detail about scope, methods, and outcomes; the resume currently has limited searchable text.")
    if word_count > 1200:
        tips.append("Consider prioritizing recent, role-relevant experience and removing repeated detail.")
    if missing:
        tips.append("Review the missing job-description skills and mention only those you can substantiate with experience.")
    if not skills:
        tips.append("Use specific, standard names for relevant tools and competencies so they are easy to identify.")
    return tips or ["Keep tailoring the resume to each role and make the impact of your contributions easy to verify."]


def _prune_reports() -> None:
    now = time.monotonic()
    expired = [key for key, (created, _) in REPORTS.items() if now - created > REPORT_TTL_SECONDS]
    for key in expired:
        REPORTS.pop(key, None)
    while len(REPORTS) >= MAX_REPORTS:
        oldest = min(REPORTS, key=lambda key: REPORTS[key][0])
        REPORTS.pop(oldest, None)


@app.get("/", response_class=HTMLResponse)
async def home() -> HTMLResponse:
    index_file = TEMPLATES_DIR / "index.html"
    if not index_file.is_file():
        raise HTTPException(status_code=500, detail="Homepage template is unavailable.")
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(file: UploadFile = File(...), job_description: str = Form(default="")) -> dict[str, Any]:
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")
    if len(job_description) > MAX_JOB_DESCRIPTION_CHARS:
        raise HTTPException(status_code=413, detail="Job description is too long (maximum 20,000 characters).")
    try:
        pdf_data = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(pdf_data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="PDF file is too large. Maximum size is 10 MB.")
        try:
            text, page_count = extract_pdf_text(pdf_data)
        except ResumePDFError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()

    word_count = len(re.findall(r"\b[\w+#.-]+\b", text))
    skills = find_skills(text)
    job_skills = find_skills(job_description)
    quality, breakdown, sections = _quality_score(text, skills, word_count)
    match, matched, missing = _compatibility(text, job_description, skills, job_skills)
    recommendations = _recommendations(
    text,
    word_count,
    skills,
    missing,
    sections,
    {**sections, "contact": breakdown["contact"] > 0, "metrics": breakdown["impact"] == 20}
    )
    rating = "Excellent structure" if quality >= 80 else "Good foundation" if quality >= 60 else "Needs improvement" if quality >= 40 else "Needs substantial work"
    ai_result = await run_in_threadpool(ai_analyze_resume, text, job_description)
    summary = (
        f"Resume structure score: {quality}/100 ({rating.lower()}). "
        f"Found {len(skills)} catalogued skills across {word_count} words. "
        + (f"Job-description skill coverage: {len(matched)} of {len(job_skills)} identified skills." if job_description.strip() else "Add a job description for a role-specific comparison.")
    )
    report_id = str(uuid.uuid4())
    report = {
        "score": quality,
        "match": match,
        "word_count": word_count,
        "page_count": page_count,
        "skills": skills,
        "job_skills": job_skills,
        "matched": matched,
        "missing": missing,
        "recommendations": recommendations,
        "rating": rating,
        "summary": summary,
        "quality_breakdown": breakdown,
        "ai": ai_result,
    }
    _prune_reports()
    REPORTS[report_id] = (time.monotonic(), report)
    return {"report_id": report_id, **report}


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    safe = escape(str(text or "")).replace("\n", "<br/>")
    return Paragraph(safe, style)


def _report_pdf(report: dict[str, Any]) -> bytes:
    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=A4, rightMargin=19 * mm, leftMargin=19 * mm,
        topMargin=22 * mm, bottomMargin=20 * mm, title="ResumeIQ Analysis Report",
        author="ResumeIQ",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Brand", parent=styles["Title"], textColor=colors.HexColor("#3159b7"), alignment=TA_CENTER, spaceAfter=4))
    styles.add(ParagraphStyle(name="SectionIQ", parent=styles["Heading2"], textColor=colors.HexColor("#233d7b"), spaceBefore=12, spaceAfter=6, keepWithNext=True))
    styles.add(ParagraphStyle(name="BodyIQ", parent=styles["BodyText"], leading=15, spaceAfter=5, wordWrap="CJK"))
    body = styles["BodyIQ"]
    story = [_p("ResumeIQ", styles["Brand"]), _p("Resume analysis report", styles["Normal"]), Spacer(1, 10)]
    story.extend([
        _p(f"Overall resume score: {report['score']}/100 — {report['rating']}", styles["Heading2"]),
        _p(f"Job compatibility indicator: {str(report['match']) + '%' if report['match'] is not None else 'Not calculated (no job description supplied)'}", body),
        _p(f"Resume text: {report['word_count']} words · {report['page_count']} PDF pages", body),
        _p("Scores are heuristic indicators, not predictions of hiring outcomes. Job compatibility reflects catalogued skill coverage and limited section evidence; it does not assess a candidate's full suitability.", styles["Italic"]),
        _p("ResumeIQ findings", styles["SectionIQ"]), _p(report["summary"], body),
    ])

    def add_list(title: str, items: list[Any]) -> None:
        story.append(_p(title, styles["SectionIQ"]))
        values = items or ["None identified."]
        story.append(ListFlowable(
            [ListItem(_p(item, body), leftIndent=8) for item in values],
            bulletType="bullet", leftIndent=16, bulletFontName="Helvetica", bulletFontSize=7,
        ))
        story.append(Spacer(1, 4))

    add_list("Detected skills", report["skills"])
    add_list("Matched job skills", report["matched"])
    add_list("Missing job skills", report["missing"])
    add_list("Recommendations", report["recommendations"])
    ai = report.get("ai", {})
    if ai.get("available") and isinstance(ai.get("analysis"), dict):
        analysis = ai["analysis"]
        story.append(_p("AI-powered feedback", styles["Heading1"]))
        story.append(_p("Generated from the supplied resume and job description. Review all suggestions for accuracy before use.", styles["Italic"]))
        story.extend([_p("AI summary", styles["SectionIQ"]), _p(analysis["summary"], body)])
        add_list("Strengths", analysis["strengths"])
        add_list("Weaknesses", analysis["weaknesses"])
        add_list("Improvements", analysis["improvements"])
        add_list("Rewritten achievement bullets", analysis["rewritten_bullets"])
        add_list("Interview questions", analysis["interview_questions"])
    else:
        story.extend([_p("AI feedback unavailable", styles["SectionIQ"]), _p(ai.get("message", "Configure the Groq API key to enable AI-generated feedback."), body)])

    def footer(canvas, document) -> None:
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#e5e7eb"))
        canvas.line(19 * mm, 15 * mm, A4[0] - 19 * mm, 15 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#667085"))
        canvas.drawString(19 * mm, 10 * mm, "ResumeIQ · Private analysis report")
        canvas.drawRightString(A4[0] - 19 * mm, 10 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()


@app.get("/download-report/{report_id}")
async def download_report(report_id: str) -> Response:
    entry = REPORTS.get(report_id)
    if not entry or time.monotonic() - entry[0] > REPORT_TTL_SECONDS:
        REPORTS.pop(report_id, None)
        raise HTTPException(status_code=404, detail="Report not found or expired. Please analyze the resume again.")
    try:
        pdf_data = await run_in_threadpool(_report_pdf, entry[1])
    except Exception as exc:
        raise HTTPException(status_code=500, detail="The report could not be generated. Please try again.") from exc
    return Response(
        content=pdf_data, media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="ResumeIQ_Report_{report_id[:8]}.pdf"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
