ResumeIQ

ResumeIQ is an AI-powered resume analysis web application built with Python and FastAPI. Users can upload a PDF resume and optionally provide a job description to receive resume feedback, keyword matching insights, and a downloadable PDF report.

Features

- PDF resume upload and text extraction using "pypdf"
- Rule-based skill detection
- Job-description keyword matching
- Resume-quality scoring using heuristics
- AI-generated feedback through the Groq API
- Downloadable PDF reports using ReportLab

AI Integration

ResumeIQ uses the Groq Python SDK to connect to the hosted LLM identified as "openai/gpt-oss-120b".

The AI prompt requests structured JSON containing:

- Resume summary
- Strengths and weaknesses
- Suggested improvements
- Rewritten resume bullet
- Interview questions

The application parses the returned JSON and includes the AI feedback in its report.

How It Works

1. The user uploads a PDF resume.
2. FastAPI extracts the text using "pypdf".
3. The application detects skills using predefined keywords.
4. It compares resume keywords with an optional job description.
5. It calculates heuristic resume and matching scores.
6. The extracted text is sent to the Groq API for AI analysis.
7. A downloadable PDF report is generated.

Technologies

- Python
- FastAPI
- Uvicorn
- Groq API
- GPT-OSS 120B
- pypdf
- ReportLab
- HTML, CSS and JavaScript

Installation

Clone the repository:

git clone https://github.com/ayobamiadeluka/ResumeIQ.git
cd ResumeIQ

Install dependencies:

pip install -r requirements.txt

Create a ".env" file and add your Groq API key:

GROQ_API_KEY=your_groq_api_key

Run the application:

uvicorn app.main:app --reload

Open "http://127.0.0.1:8000" in your browser.

Deployment

The project includes a "render.yaml" configuration for deployment on Render. Set "GROQ_API_KEY" as a secret environment variable in the Render dashboard.

Current Limitations

- Resume scores are heuristic indicators, not validated predictions of hiring outcomes.
- Skill detection uses predefined keywords.
- Reports are currently stored in process memory.
- AI feedback depends on the external Groq API.
- The project does not currently implement RAG or vector-based retrieval.

Future Improvements

- Add automated AI evaluation.
- Improve PDF validation and file handling.
- Add persistent report storage.
- Explore embeddings and semantic skill matching.
- AI Evaluation

ResumeIQ includes an evaluation script ("evaluation.py") that checks whether the AI analysis returns the expected JSON structure.

How to run the evaluation

1. Install the project dependencies:

pip install -r requirements.txt

2. Configure your Groq API key as the "GROQ_API_KEY" environment variable.

3. Run the evaluation script:

python evaluation.py

What it tests

- Whether the AI analysis is available.
- Whether the response contains all required fields.
- Whether each field has the expected data type.
- Whether required fields contain values.

The script reports passed and failed test cases and calculates a schema pass rate.

Note: This evaluation checks response structure, not the factual accuracy or overall quality of the AI-generated feedback.
AI Testing and Reliability

ResumeIQ validates AI-generated responses before accepting them.

The evaluation checks:

- Required JSON fields.
- Correct data types.
- Non-empty text responses.
- Valid text items in list fields.

Current limitations

- Evaluation uses a small set of sample inputs.
- It checks response structure, not factual accuracy.
- AI-generated recommendations still require human review.

Future improvements

- Expand the evaluation dataset.
- Measure the relevance and accuracy of recommendations.
- Test consistency across different resume types.
- Add automated tests for PDF parsing and error handling.

Links

Live Website: https://resumeiq-ahqt.onrender.com

GitHub Repository: https://github.com/ayobamiadeluka/ResumeIQ
