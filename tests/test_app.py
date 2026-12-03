from io import BytesIO

from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app import main
from app.parser import ResumePDFError, extract_pdf_text


def make_pdf(text: str) -> bytes:
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=letter)
    y = 750
    for line in text.splitlines():
        pdf.drawString(50, y, line[:110])
        y -= 18
    pdf.save()
    return output.getvalue()


def test_extract_pdf_text():
    text, pages = extract_pdf_text(make_pdf("Jane Doe\nExperience\nPython FastAPI"))
    assert pages == 1
    assert "Python" in text


def test_reject_invalid_pdf():
    try:
        extract_pdf_text(b"not a PDF")
    except ResumePDFError as exc:
        assert "valid PDF" in str(exc)
    else:
        raise AssertionError("Expected invalid PDF to be rejected")


def test_home_health_and_static():
    client = TestClient(main.app)
    assert client.get("/").status_code == 200
    assert "ResumeIQ" in client.get("/").text
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/static/script.js").status_code == 200


def test_analysis_and_report(monkeypatch):
    monkeypatch.setattr(main, "ai_analyze_resume", lambda *_: {"available": False, "message": "Not configured"})
    client = TestClient(main.app)
    text = "Jane Doe\njane@example.com\nExperience\nEducation\nProjects\nPython FastAPI SQL\nBuilt an API for 25 users.\n" + "Developed reliable software. " * 80
    response = client.post("/analyze", files={"file": ("resume.pdf", make_pdf(text), "application/pdf")}, data={"job_description": "Python FastAPI Docker"})
    assert response.status_code == 200
    result = response.json()
    assert result["score"] > 0
    assert result["match"] is not None
    assert "python" in result["matched"]
    assert "docker" in result["missing"]
    pdf_response = client.get(f"/download-report/{result['report_id']}")
    assert pdf_response.status_code == 200
    assert pdf_response.headers["content-type"] == "application/pdf"
    assert pdf_response.content.startswith(b"%PDF")


def test_reject_wrong_extension():
    response = TestClient(main.app).post("/analyze", files={"file": ("resume.txt", b"anything", "text/plain")})
    assert response.status_code == 400
