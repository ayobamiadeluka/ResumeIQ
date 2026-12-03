from evaluation import validate_analysis


def test_valid_analysis():
    result = {
        "available": True,
        "analysis": {
            "summary": "A Python developer.",
            "strengths": ["Python", "FastAPI", "REST APIs"],
            "weaknesses": ["Limited experience"],
            "improvements": ["Add project metrics"],
            "rewritten_bullets": ["Built and maintained a FastAPI application."],
            "interview_questions": ["Explain REST APIs.", "How do you test APIs?", "Describe a project."],
        },
    }
    assert validate_analysis(result["analysis"]) is True


def test_missing_field():
    assert validate_analysis({"summary": "A Python developer."}) is False


def test_invalid_list_item():
    result = {
        "summary": "A Python developer.",
        "strengths": ["Python", 123, "FastAPI"],
        "weaknesses": [],
        "improvements": ["Add metrics"],
        "rewritten_bullets": ["Built an API."],
        "interview_questions": ["Explain APIs.", "What did you build?", "How do you test?"],
    }
    assert validate_analysis(result) is False
