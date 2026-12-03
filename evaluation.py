import os
from dotenv import load_dotenv
from app.ai_analyzer import ai_analyze_resume

load_dotenv()

REQUIRED_FIELDS = {
"summary": str,
"strengths": list,
"weaknesses": list,
"improvements": list,
"rewritten_bullet": str,
"interview_questions": list,
}

def validate_analysis(result):
if not result.get("available"):
return False, result.get("message", "AI unavailable")

analysis = result.get("analysis")

if not isinstance(analysis, dict):
    return False, "Invalid analysis format"

for field, expected_type in REQUIRED_FIELDS.items():
    value = analysis.get(field)

    if not isinstance(value, expected_type) or not value:
        return False, f"Invalid field: {field}"

    if expected_type is list:
        if not all(isinstance(item, str) and item.strip() for item in value):
            return False, f"Invalid text items in: {field}"

return True, "All checks passed"

def main():
resume = """
Python developer experienced in FastAPI, REST APIs,
PDF processing and web application development.
"""

job = """
Looking for a Python developer with FastAPI,
REST API and problem-solving experience.
"""

print("Running ResumeIQ AI evaluation...")

result = ai_analyze_resume(resume, job)
success, message = validate_analysis(result)

print("PASS" if success else "FAIL", message)

if name == "main":
main()
