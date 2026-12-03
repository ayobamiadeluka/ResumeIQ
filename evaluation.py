
import json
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

TEST_CASES = [
    {
        "name": "Python Backend Developer",
        "resume": """
        Python developer with experience building REST APIs
        using FastAPI. Worked on PDF processing and web applications.
        Skills: Python, FastAPI, Git, HTML, CSS.
        """,
        "job": """
        Seeking a Python backend developer with experience
        in FastAPI, REST APIs, Python and Git.
        """
    },
    {
        "name": "Junior AI Engineer",
        "resume": """
        Junior developer with Python experience.
        Built a resume analysis application using FastAPI
        and integrated an LLM API.
        Skills: Python, FastAPI, AI, Git.
        """,
        "job": """
        Looking for an AI engineer familiar with Python,
        LLM APIs, prompt engineering and machine learning.
        """
    }
]


def validate_analysis(result):
    if not result.get("available"):
        return False, result.get("message", "AI unavailable")

    analysis = result.get("analysis")

    if not isinstance(analysis, dict):
        return False, "Analysis is not a JSON object"

    for field, expected_type in REQUIRED_FIELDS.items():
        value = analysis.get(field)

        if not isinstance(value, expected_type):
            return False, f"Invalid or missing field: {field}"

        if not value:
            return False, f"Empty field: {field}"

    return True, "All required fields passed"


def main():
    passed = 0
    failed = 0

    print("ResumeIQ AI Evaluation")
    print("=" * 35)

    for test in TEST_CASES:
        print(f"\nTesting: {test['name']}")

        result = ai_analyze_resume(
            test["resume"],
            test["job"]
        )

        success, message = validate_analysis(result)

        if success:
            passed += 1
            print("PASS:", message)
        else:
            failed += 1
            print("FAIL:", message)

    total = passed + failed

    print("\nEvaluation Summary")
    print("=" * 35)
    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Schema pass rate: {(passed / total) * 100:.1f}%")


if __name__ == "__main__":
    main()
