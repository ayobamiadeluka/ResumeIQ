
import os
import uuid
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.ai_analyzer import ai_analyze_resume


load_dotenv()

app = FastAPI(title="ResumeIQ")

BASE_DIR = Path(__file__).resolve().parent.parent

STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
REPORTS_DIR = BASE_DIR / "reports"

STATIC_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)

SKILLS = [
    "python", "javascript", "typescript", "java",
    "c++", "c#", "html", "css", "react",
    "node.js", "fastapi", "django", "flask",
    "sql", "mongodb", "git", "github", "docker",
    "aws", "azure", "machine learning",
    "artificial intelligence", "data analysis",
    "rest api", "linux", "figma"
]

REPORTS = {}


@app.get("/", response_class=HTMLResponse)
def home():
    index_file = TEMPLATES_DIR / "index.html"

    if not index_file.exists():
        raise HTTPException(
            status_code=500,
            detail="Homepage template not found."
        )

    return index_file.read_text(encoding="utf-8")


@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    job_description: str = Form("")
):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file."
        )

    # Limit uploads to 10 MB
    pdf_data = await file.read(10 * 1024 * 1024 + 1)

    if len(pdf_data) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="PDF file is too large. Maximum size is 10 MB."
        )

    if not pdf_data:
        raise HTTPException(
            status_code=400,
            detail="The uploaded PDF is empty."
        )

    safe_name = Path(file.filename).name

    try:
        reader = PdfReader(BytesIO(pdf_data))

        if reader.is_encrypted:
            raise HTTPException(
                status_code=400,
                detail="Password-protected PDFs are not supported."
            )

        text = ""

        for page in reader.pages:
            text += (page.extract_text() or "") + "\n"

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not read this PDF. Please upload a valid PDF."
        )

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="The uploaded PDF contains no readable text."
        )

    text_lower = text.lower()
    job_lower = job_description.lower()

    # Resume skill detection
    detected = [
        skill for skill in SKILLS
        if skill in text_lower
    ]

    # Job description skills
    job_skills = [
        skill for skill in SKILLS
        if skill in job_lower
    ]

    matched = [
        skill for skill in job_skills
        if skill in text_lower
    ]

    missing = [
        skill for skill in job_skills
        if skill not in text_lower
    ]

    # Job match calculation
    if job_skills:
        match = round(
            len(matched) / len(job_skills) * 100
        )
    else:
        match = min(100, 40 + len(detected) * 5)

    # Resume quality
    word_count = len(text.split())

    has_experience = "experience" in text_lower
    has_education = "education" in text_lower
    has_projects = "projects" in text_lower
    has_contact = "@" in text

    quality = 0

    quality += min(len(detected) * 4, 25)
    quality += 20 if has_experience else 0
    quality += 20 if has_education else 0
    quality += 15 if has_projects else 0
    quality += 10 if has_contact else 0
    quality += 10 if word_count >= 250 else 0

    quality = min(quality, 100)

    score = round((quality + match) / 2)

    # Recommendations
    recommendations = []

    if not has_contact:
        recommendations.append(
            "Add clear contact information."
        )

    if not has_experience:
        recommendations.append(
            "Add a professional experience section."
        )

    if not has_projects:
        recommendations.append(
            "Add projects that demonstrate practical skills."
        )

    if not has_education:
        recommendations.append(
            "Add your education background."
        )

    if missing:
        recommendations.append(
            "Consider adding relevant missing skills where you genuinely have them."
        )

    if word_count < 250:
        recommendations.append(
            "Add more measurable achievements and relevant details."
        )

    if not recommendations:
        recommendations.append(
            "Your resume has a strong basic structure. "
            "Focus on measurable achievements and tailoring it to each role."
        )

    # Rating
    if score >= 80:
        rating = "Strong"
    elif score >= 60:
        rating = "Good"
    elif score >= 40:
        rating = "Needs Improvement"
    else:
        rating = "Needs Major Improvement"

    # Summary
    summary = (
        f"Your resume received a {score}/100 overall score "
        f"and a {match}% job match. "
        f"ResumeIQ detected {len(detected)} relevant skills."
    )

    # AI Analysis
    ai_result = ai_analyze_resume(
        text,
        job_description
    )

    # Store report
    report_id = str(uuid.uuid4())

    report = {
        "filename": safe_name,
        "score": score,
        "match": match,
        "word_count": word_count,
        "skills": detected,
        "matched": matched,
        "missing": missing,
        "recommendations": recommendations,
        "rating": rating,
        "summary": summary,
        "ai": ai_result
    }

    REPORTS[report_id] = report

    return {
        "report_id": report_id,
        **report
    }


def draw_wrapped_text(
    pdf,
    text,
    x,
    y,
    max_width=500,
    font="Helvetica",
    font_size=10
):
    pdf.setFont(font, font_size)

    words = str(text).encode(
        "latin-1", "replace"
    ).decode("latin-1").split()

    line = ""

    for word in words:
        test_line = f"{line} {word}".strip()

        if pdf.stringWidth(
            test_line, font, font_size
        ) > max_width:

            if line:
                if y < 55:
                    pdf.showPage()
                    y = A4[1] - 55
                    pdf.setFont(font, font_size)

                pdf.drawString(x, y, line)
                y -= font_size + 5

            line = word

        else:
            line = test_line

    if line:
        if y < 55:
            pdf.showPage()
            y = A4[1] - 55
            pdf.setFont(font, font_size)

        pdf.drawString(x, y, line)
        y -= font_size + 5

    return y


def draw_section(pdf, heading, items, y):
    if y < 85:
        pdf.showPage()
        y = A4[1] - 55

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, heading)
    y -= 23

    if not items:
        items = ["No information available."]

    for item in items:
        y = draw_wrapped_text(
            pdf,
            "- " + str(item),
            60,
            y,
            max_width=480
        )

    return y - 18


@app.get("/download-report/{report_id}")
def download_report(report_id: str):

    report = REPORTS.get(report_id)

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found. It may have expired after a server restart."
        )

    filename = (
        "ResumeIQ_Report_"
        + report_id[:8]
        + ".pdf"
    )

    path = REPORTS_DIR / filename

    pdf = canvas.Canvas(
        str(path),
        pagesize=A4
    )

    width, height = A4
    y = height - 60

    # Header
    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawString(50, y, "ResumeIQ")

    y -= 35

    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, y, "Resume Analysis Report")

    y -= 40

    # Overall results
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(
        50, y,
        f"Overall Score: {report['score']}/100"
    )

    y -= 25

    pdf.setFont("Helvetica", 11)
    pdf.drawString(
        50, y,
        f"Job Match: {report['match']}%"
    )

    y -= 20

    pdf.drawString(
        50, y,
        f"Resume Words: {report['word_count']}"
    )

    y -= 20

    pdf.drawString(
        50, y,
        f"Rating: {report['rating']}"
    )

    y -= 35

    y = draw_wrapped_text(
        pdf,
        report["summary"],
        50,
        y,
        max_width=500
    )

    y -= 15

    # Skills
    y = draw_section(
        pdf,
        "Skills Detected",
        report["skills"],
        y
    )

    y = draw_section(
        pdf,
        "Matched Skills",
        report["matched"],
        y
    )

    y = draw_section(
        pdf,
        "Missing Skills",
        report["missing"],
        y
    )

    y = draw_section(
        pdf,
        "Recommendations",
        report["recommendations"],
        y
    )

    # AI Analysis
    ai_data = report.get("ai", {})

    if ai_data.get("available"):
        analysis = ai_data.get("analysis", {})

        y = draw_section(
            pdf,
            "AI Summary",
            [analysis.get("summary", "")],
            y
        )

        y = draw_section(
            pdf,
            "AI Strengths",
            analysis.get("strengths", []),
            y
        )

        y = draw_section(
            pdf,
            "AI Weaknesses",
            analysis.get("weaknesses", []),
            y
        )

        y = draw_section(
            pdf,
            "AI Improvements",
            analysis.get("improvements", []),
            y
        )

        y = draw_section(
            pdf,
            "Rewritten Resume Bullet",
            [analysis.get("rewritten_bullet", "")],
            y
        )

        y = draw_section(
            pdf,
            "Interview Questions",
            analysis.get("interview_questions", []),
            y
        )

    else:
        y = draw_section(
            pdf,
            "AI Analysis",
            [
                ai_data.get(
                    "message",
                    "AI analysis is currently unavailable."
                )
            ],
            y
        )

    pdf.save()

    return FileResponse(
        str(path),
        media_type="application/pdf",
        filename=filename
    )
