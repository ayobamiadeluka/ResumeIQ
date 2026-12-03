from evaluation import validate_analysis

def test_valid_analysis():
result = {
"available": True,
"analysis": {
"summary": "A Python developer.",
"strengths": ["Python", "FastAPI"],
"weaknesses": ["Limited experience"],
"improvements": ["Add project metrics"],
"rewritten_bullet": "Built a FastAPI application.",
"interview_questions": ["Explain REST APIs."]
}
}

success, message = validate_analysis(result)
assert success is True

def test_missing_field():
result = {
"available": True,
"analysis": {
"summary": "A Python developer."
}
}

success, message = validate_analysis(result)
assert success is False

def test_invalid_list_item():
result = {
"available": True,
"analysis": {
"summary": "A Python developer.",
"strengths": ["Python", 123],
"weaknesses": ["Limited experience"],
"improvements": ["Add metrics"],
"rewritten_bullet": "Built an API.",
"interview_questions": ["Explain APIs."]
}
}

success, message = validate_analysis(result)
assert success is False
