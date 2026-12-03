# Intelligent Task Automation and Risk Assessment

This project extends the original Gemini prompt examples with a dataset-driven
workflow and a Streamlit web interface. It ingests CSV or JSON records, cleans
and preprocesses them, classifies criticality with a trained scikit-learn text
model (with explicit levels and transparent keyword rules as safeguards),
requests structured analysis from Gemini through LangChain, calculates a
transparent rule-based risk score, and generates downloadable JSON, CSV, and
Markdown reports.

The project calls a pretrained Gemini model for inference; it does **not** train
or fine-tune Gemini. The criticality classifier trains a local scikit-learn
TF-IDF/logistic-regression model from [the labeled training examples](data/criticality_training.csv).
Numeric risk scoring remains a visible deterministic rule. The incoming-record
simulator replays sample rows; it is not a production message broker or
continuous monitoring service.

## Setup

Create a fresh virtual environment. Bundled virtual environments are
machine-specific and should not be reused or committed.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Add a restricted Gemini API key to `.env`:

```text
GEMINI_API_KEY=your_key_here
```

## Run the web interface

```powershell
streamlit run app.py
```

Choose a bundled sample or upload a UTF-8 CSV/JSON file. Input is limited to
500 records and 5 MB. Optional simulation processes rows sequentially with a
configurable delay. Analysis requires a valid Gemini API key in `.env`.

Completed runs provide JSON, CSV, and Markdown download buttons and save copies
under `reports/` (ignored by Git). CSV/JSON records must be flat objects; CSV
files need a unique header row. You can use a JSON array, a single JSON object,
or an object containing a `records` array.

## Run from the command line

```powershell
python automation.py --input data/ecommerce.csv
python automation.py --input data/monitoring.json --simulate --interval 1
```

Without `--input`, `automation.py` retains the three original research prompts.
The original examples also remain available:

```powershell
python simple_tut.py      # LangChain integration example
python simple_prompt.py   # Google GenAI SDK example
```

## Workflow and safety

1. Read and validate a CSV/JSON dataset.
2. Normalize flat fields and classify criticality using a supplied value,
   a trained scikit-learn text model, or transparent keyword rules.
3. Ask Gemini for a structured summary, pros, cons, risks, and mitigations.
4. Score risk locally from criticality, amount, and sensitive-topic indicators.
5. Require human review at high risk and export the complete results.

Gemini output is advisory and treated as untrusted text. No external actions
are executed. Do not upload personal, confidential, or real medical data; use
synthetic or properly de-identified records. The project is not a clinical
decision-support tool, and medical decisions must remain with qualified
professionals.

## Tests

```powershell
python -m unittest discover -s tests -v
```
