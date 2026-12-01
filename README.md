# Plain-Language Multilingual Vedic Astrology & Muhurtham

A full-stack web application that combines deterministic Sidereal Vedic astronomical calculations (Swiss Ephemeris — Lahiri Ayanamsa & Whole Sign houses) with plain-language, non-fear-mongering multilingual guidance powered by Gemini.

Supported languages: **English, Telugu (తెలుగు), Hindi (हिन्दी), Tamil (தமிழ்), Kannada (ಕನ್ನಡ), and Malayalam (മലയാളം)**.

## Architecture

```text
vedic-astrology-app/
├── backend/              # Python + FastAPI (deterministic math + Gemini explainer)
│   ├── engine.py         # pyswisseph (Sidereal Lahiri), Panchangam, Muhurtham scanner, natal/transit chart
│   ├── explainer.py      # Gemini Structured Outputs + 6-language local fallback
│   ├── main.py           # FastAPI app (/api/v1/muhurtham, /api/v1/daily-guidance)
│   ├── requirements.txt
│   └── .env.example
├── frontend/             # Next.js App Router + TypeScript + Tailwind CSS + lucide-react
│   ├── app/              # Layout (Noto Sans regional fonts) & responsive two-column UI
│   ├── lib/              # Versioned FastAPI client
│   └── types/            # Shared TypeScript API contracts
└── .gitignore
```

## Quick Start

### 1. Backend (FastAPI on `http://localhost:8000`)

```bash
cd backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Add your GEMINI_API_KEY (optional: works in local fallback mode without it)
uvicorn main:app --reload --port 8000
```

### 2. Frontend (Next.js on `http://localhost:3000`)

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Push to GitHub

1. Create an empty private repository named `vedic-astrology-app` at `https://github.com/new`.
2. Connect and push from the root folder:

```bash
git remote add origin https://github.com/YOUR_USERNAME/vedic-astrology-app.git
git push -u origin main
```
