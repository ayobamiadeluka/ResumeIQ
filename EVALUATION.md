ResumeIQ – AI Evaluation Report

1. Overview

ResumeIQ is an AI-powered resume analysis platform built with Python, FastAPI and the Groq API.

This evaluation documents how the AI response structure is tested and identifies areas for future improvement.

2. AI Model

- AI provider: Groq API
- Model: "openai/gpt-oss-120b"
- Integration: Groq Python SDK
- Response format: JSON
- Temperature: 0.3

3. Evaluation Objectives

The evaluation checks whether the AI:

- Returns a valid analysis object.
- Includes all required response fields.
- Uses the expected data types.
- Provides non-empty text responses.
- Returns valid text items in list fields.

4. Required Response Fields

Field| Expected type
summary| String
strengths| List
weaknesses| List
improvements| List
rewritten_bullet| String
interview_questions| List

5. Automated Testing

The project includes:

- "evaluation.py" – evaluates AI response structure.
- "test_evaluation.py" – tests valid responses, missing fields and invalid list items.
- GitHub Actions – automatically runs the automated tests on pushes and pull requests.

6. Test Results

The automated validation tests completed successfully in GitHub Actions.

The successful workflow confirms that the implemented validation tests passed.

Note: This does not establish the factual accuracy or quality of the AI-generated recommendations.

7. Current Limitations

- The evaluation dataset is small.
- Response structure is tested, but factual accuracy is not yet measured.
- Recommendation relevance has not been evaluated by human reviewers.
- AI output may vary between requests.

8. Future Improvements

- Expand the evaluation dataset.
- Measure recommendation relevance and factual accuracy.
- Test different resume formats.
- Evaluate consistency across repeated requests.
- Add PDF parsing and upload validation tests.

9. Conclusion

ResumeIQ demonstrates practical integration of a large language model through an API, structured prompting, JSON response validation and automated software testing.

Future evaluation will focus on improving the accuracy, consistency and usefulness of AI-generated feedback.
