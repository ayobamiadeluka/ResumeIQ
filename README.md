# ResumeIQ

ResumeIQ is a FastAPI resume-review application. It extracts text from PDFs, reports a transparent resume-structure score, compares catalogued skills with an optional job description, and can request structured feedback from Groq.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

Set `GROQ_API_KEY` in your environment (or a local `.env` file) for AI feedback. The app still provides rule-based metrics and recommendations without the key. Start it with:

```bash
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. Tests run with `python -m pytest -q`. The optional live-provider schema check is `python evaluation.py` and requires a working Groq key.

## Deploy to Render

`render.yaml` uses the requested startup command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set `GROQ_API_KEY` as a secret environment variable in the Render dashboard; do not commit `.env` files. `GROQ_MODEL` is optional and defaults to the existing `openai/gpt-oss-120b` model.

## Privacy and limitations

- PDF uploads are size/page limited, extracted in memory, and never written to disk or returned by a public endpoint. If AI feedback is enabled, extracted resume text and the optional job description are sent to Groq for analysis.
- Reports are generated in memory. Their metadata is kept in a bounded, process-local cache for up to two hours. They are lost on process restart and are not shared across multiple instances; durable report storage would require persistent storage infrastructure, which this project does not provision.
- Scanned/image-only PDFs need OCR and are rejected when no text can be extracted.
- Skill detection uses a built-in keyword catalog. The compatibility indicator is a limited heuristic based on detected skill coverage and experience-section evidence; it is not a measure of candidate suitability or a hiring prediction. Resume quality indicators are also heuristics.
