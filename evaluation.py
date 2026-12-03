"""Small optional live-Groq response-shape evaluation."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from app.ai_analyzer import ai_analyze_resume, validate_analysis

load_dotenv()


def main() -> int:
    if not os.getenv("GROQ_API_KEY"):
        print("SKIP: set GROQ_API_KEY to run the live Groq evaluation.")
        return 2
    resume = "Python developer experienced in FastAPI, REST APIs, PDF processing and web application development."
    job = "Python developer with FastAPI, REST API and problem-solving experience."
    result = ai_analyze_resume(resume, job)
    if not result.get("available") or not validate_analysis(result.get("analysis")):
        print("FAIL: AI response unavailable or invalid.")
        return 1
    print("PASS: valid AI analysis response.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
