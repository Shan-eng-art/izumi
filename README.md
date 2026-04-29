# StudyMind AI — Setup Guide

## Project Structure

```
study_planner/
├── app.py                  ← Main Flask application
├── requirements.txt        ← Python dependencies
├── database.db             ← Auto-created on first run
├── templates/
│   ├── base.html           ← Base layout (flash messages, fonts)
│   ├── login.html          ← Login page
│   ├── signup.html         ← Signup page
│   └── index.html          ← Main dashboard / chat UI
└── static/
    ├── style.css           ← Full stylesheet (dark editorial theme)
    └── script.js           ← Chat logic, char counter, modals
```

## Quick Start

### 1. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## Connect Claude AI

In `app.py`, find the `generate_response()` function and:

1. Install the Anthropic SDK:
   ```bash
   pip install anthropic
   ```
2. Set your API key:
   ```bash
   export ANTHROPIC_API_KEY="sk-ant-..."
   ```
3. Uncomment the Claude API block inside `generate_response()`.

---

## Production Deployment

- Change `app.secret_key` to a strong random value via environment variable
- Use `gunicorn` instead of Flask's dev server:
  ```bash
  pip install gunicorn
  gunicorn app:app
  ```
- Consider switching SQLite → PostgreSQL for multi-user scale
