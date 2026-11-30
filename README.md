# BhashaSathi 2.0

## Setup on Windows PowerShell
```powershell
cd BhashaSathi2
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m streamlit run app.py
```

## Optional Gemini AI
Get an API key from Google AI Studio, put it in `.env` as `GEMINI_API_KEY=your_key`, then restart Streamlit. Without a key, the app still works with local TF-IDF scheme retrieval and template guidance.

## Important
This is a hackathon prototype, not an official government service. The included scheme data is a starter knowledge base; verify current eligibility, deadlines and documents on official portals. The pre-check is not an official eligibility decision. Translation and speech output require internet access. The current version supports typed questions and spoken answers; microphone speech-to-text is not yet implemented.
