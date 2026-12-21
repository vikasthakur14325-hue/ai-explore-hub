# AI Explore Hub

[![Live Demo](https://img.shields.io/badge/Live_Demo-ai--explore--hub.onrender.com-4f46e5?style=for-the-badge)](https://ai-explore-hub.onrender.com)
[![Admin Console](https://img.shields.io/badge/Admin_Console-Live_Caller-059669?style=for-the-badge)](https://ai-explore-hub.onrender.com/admin)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

**AI Explore Hub** is a full-stack web application I built to solve two real problems:
1. **For Users:** Most AI tool directories only list links. They don't teach you *how to actually use each tool properly*. In **AI Explore Hub**, users can explore **24 curated AI tools**, read step-by-step **utilization playbooks**, follow recommended **prompt formulas**, copy ready-to-use templates, avoid common mistakes, and leave community reviews.
2. **For Admins:** A real-time **Admin Caller & Analytics Console** that notifies the admin the moment a user opens a tool, signs up, copies a prompt, or posts a review — showing **who the user is, which tool they are exploring, and exactly how much time they spend on it**.

---

## Live Links

| Portal | URL |
| :--- | :--- |
| **User Explorer Portal** | https://ai-explore-hub.onrender.com |
| **Admin Caller Console** | https://ai-explore-hub.onrender.com/admin |
| **GitHub Repository** | https://github.com/vikasthakur14325-hue/ai-explore-hub |

**Admin Account Setup:**
- Open `/admin` for the first time and create your admin account using **your own email & password** (first-time setup locks automatically once created).
- You can also optionally set `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `ADMIN_NAME` as environment variables on Render.

> *Note: Hosted on Render's free tier, so the very first load after being idle may take ~30–60 seconds to wake up.*

---

## One-Click Run Options

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/vikasthakur14325-hue/ai-explore-hub)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/vikasthakur14325-hue/ai-explore-hub)

---

## How It Works (Architecture)

```mermaid
flowchart LR
    U[User Browser /] -->|Explore, Review, Bookmark| API[FastAPI Backend]
    U -->|Active Time Heartbeat + sendBeacon| API
    API -->|Store Users, Tools, Visits, Reviews| DB[(SQLite WAL DB)]
    API -->|Publish Live Events| SSE[Async Event Broker - SSE]
    SSE -->|Real-Time Caller Popup + Chime| A[Admin Console /admin]
    A -->|Inspect Users, Analytics, Export CSV| API
```

### Key Technical Flows
- **Active Time Tracking:** When a signed-in user opens a tool modal, the frontend starts a live timer and sends heartbeats every 5 seconds (only counting time while the browser tab is visible). When the user closes the modal or tab, `navigator.sendBeacon` cleanly flushes the final seconds to `/api/tracking/end`.
- **Real-Time Admin Caller (SSE):** Instead of slow polling, the backend uses an async in-memory pub/sub broker (`backend/events.py`) streaming **Server-Sent Events** to `/api/admin/stream`. Whenever a user joins, opens a tool, copies a prompt, or writes a review, the admin dashboard instantly rings with a caller popup card and an optional Web Audio API chime.
- **Security Basics:** Passwords are hashed using Python's built-in `PBKDF2-HMAC-SHA256` with random per-user salts and constant-time comparison (`hmac.compare_digest`). Admin endpoints are protected by bearer token session checks.

---

## Features

### 1. User Explorer Portal (`/`)
- **Search, Filter & Sort:** Instant search across tool names, descriptions, and use cases; filter by **category** and **pricing** (`Free`, `Freemium`, `Paid`, `Open Source`); sort by featured, rating, most time spent, reviews, or name.
- **Detailed Tool Modal with 4 Tabs:**
  - **Overview:** Summary, ideal use cases, community rating, total time explored, and your personal time on the tool.
  - **How to Utilize Properly:** Recommended **Prompt / Workflow Formula**, numbered **step-by-step guide**, **Pro Tips**, and **Common Mistakes to Avoid**.
  - **Prompt Templates:** Ready-to-use prompts with one-click copy (also logged to the admin feed).
  - **Reviews & Rate:** 1–5 star rating, ease-of-learning score, headline, review comment, and an optional personal tip.
- **Bookmarks & My Activity:** Save favorite tools and view your complete exploration history and time spent per tool.
- **Built-In Live Timer Pill:** Shows the exact active session time while reading a tool's guide.

### 2. Admin Caller & Analytics Console (`/admin`)
- **Incoming Live Caller Popup:** Appears in the bottom-right corner with a pulsing ring indicator, optional Web Audio chime (**Sound ON/OFF** + **Test Ring** button), user details (name, email, role, device), active tool, live ticking timer, and an **Inspect User** button.
- **Overview Dashboard:** KPI cards (active explorers now, total users, total time spent, reviews & average rating, unread alerts) plus visual bar charts for top tools and categories by time spent.
- **Live Explorers Monitor:** Real-time cards for every user currently viewing an AI tool.
- **Users & Time Directory:** Searchable table with a slide-over inspector drawer showing per-tool time bars, full session history, and all reviews written by that user.
- **Caller Alerts Feed:** Filter notifications by `tool_opened`, `user_joined`, `tool_closed`, `review_submitted`, or `prompt_copied`, and mark individual or all alerts as read.
- **Review Moderation:** View and delete community reviews.
- **CSV Export:** One-click download of complete user activity and time-spent logs (`/api/admin/export/activity.csv`).

---

## 24 Curated AI Tools Included

| Category | Tools |
| :--- | :--- |
| **Conversational AI** | ChatGPT, Claude, Google Gemini |
| **Coding & Dev** | Cursor, GitHub Copilot, Ollama, Hugging Face |
| **Research & Knowledge** | Perplexity AI, NotebookLM, Consensus |
| **Image Generation** | Midjourney, Ideogram |
| **Video & Audio** | ElevenLabs, Runway, OpenAI Whisper |
| **Design & UI** | v0 by Vercel, Figma AI, Canva Magic Studio |
| **Productivity & Writing** | Notion AI, Grammarly, Gamma, DeepL |
| **Automation & Agents** | n8n AI Agents, Zapier AI & Agents |

---

## Project Structure

```text
EXPLORE/
├── backend/
│   ├── __init__.py          # Package marker
│   ├── db.py                # SQLite schema (WAL), password hashing, auth & helpers
│   ├── events.py            # Async SSE pub/sub event broker for live admin caller
│   ├── main.py              # FastAPI app, REST API routes, tracking & SSE stream
│   └── seed_data.py         # 24 AI tools + utilization playbooks & sample data
├── static/
│   ├── index.html           # User Explorer Portal UI
│   ├── admin.html           # Admin Caller & Analytics Console UI
│   ├── css/
│   │   ├── styles.css       # Explorer portal styling
│   │   └── admin.css        # Admin dashboard & caller popup styling
│   └── js/
│       ├── app.js           # Catalog filters, modals, reviews & live time tracker
│       └── admin.js         # SSE listener, caller chime, charts & user drawer
├── .devcontainer/
│   └── devcontainer.json    # One-click GitHub Codespaces setup
├── Procfile                 # Start command for PaaS hosting
├── render.yaml              # Render free-tier deployment blueprint
├── requirements.txt         # Python dependencies
├── run.py                   # Local & cloud launcher
└── README.md                # Project documentation
```

---

## Key API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check & total tool count |
| `POST` | `/api/auth/register` | Register a new explorer account |
| `POST` | `/api/auth/login` | Sign in as an explorer |
| `GET` | `/api/tools` | List tools with search, category, pricing & sort filters |
| `GET` | `/api/tools/{slug}` | Full tool details, utilization playbook, prompts & reviews |
| `POST` | `/api/tools/{slug}/reviews` | Submit or update a tool review |
| `POST` | `/api/tools/{slug}/bookmark` | Toggle tool bookmark |
| `POST` | `/api/tracking/start` | Start a timed exploration session & ring admin caller |
| `POST` | `/api/tracking/heartbeat` | Update active exploration time |
| `POST` | `/api/tracking/end` | End session cleanly (also accepts `sendBeacon`) |
| `GET` | `/api/admin/stream` | Real-time Server-Sent Events stream for admin alerts |
| `GET` | `/api/admin/overview` | KPI metrics, top tools, and category time breakdown |
| `GET` | `/api/admin/users` | Searchable user list with total tools & time spent |
| `GET` | `/api/admin/users/{id}` | Detailed per-tool time & session history for a user |
| `GET` | `/api/admin/export/activity.csv` | Download full activity report as CSV |

---

## Tech Stack

- **Backend:** Python 3.12+, FastAPI, Uvicorn, Pydantic
- **Database:** SQLite3 (WAL mode, zero external DB setup needed)
- **Real-Time Layer:** Server-Sent Events (`StreamingResponse` + async queues)
- **Frontend:** Vanilla HTML5, CSS3, ES Modules JavaScript (zero heavy frameworks or CDN dependencies)
- **Audio Alerts:** Browser Web Audio API (synthesized chime, no audio files needed)
- **Deployment:** Render (`render.yaml`), GitHub Codespaces (`.devcontainer/`)

---

## Run Locally

```bash
# 1. Clone the repository
git clone https://github.com/vikasthakur14325-hue/ai-explore-hub.git
cd ai-explore-hub

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the server
python run.py
```

Open in your browser:
- **User Explorer Portal:** `http://127.0.0.1:8000`
- **Admin Caller Console:** `http://127.0.0.1:8000/admin`

---

## Future Improvements
- Move from SQLite to PostgreSQL for persistent cloud storage across free-tier restarts.
- Allow admins to add/edit/delete AI tools directly from the Admin Console UI.
- Add AI-powered tool recommendation ("Tell me your task, I'll pick the best AI tool").
- Add custom admin password configuration via environment variables.

---

## Author

**Vikas Singh**
- GitHub: [@vikasthakur14325-hue](https://github.com/vikasthakur14325-hue)
- Live App: [ai-explore-hub.onrender.com](https://ai-explore-hub.onrender.com)
