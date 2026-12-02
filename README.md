# Gemini prompt automation

Small command-line examples for calling Gemini directly and through LangChain.

## Setup

Create a fresh virtual environment. The bundled `venv` is machine-specific and
should not be reused or committed.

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

## Run

```powershell
python simple_tut.py      # LangChain integration example
python simple_prompt.py   # Google GenAI SDK example
python automation.py      # Produces results.txt after all tasks succeed
```

API keys, virtual environments, and temporary files are excluded from version
control. Generated results, reports, and rendered output captures are included.
The images in `screenshots/` are rendered from the saved outputs; they are not
raw screenshots of the VS Code desktop. All Gemini requests use a 30-second
timeout and at most three total attempts.
