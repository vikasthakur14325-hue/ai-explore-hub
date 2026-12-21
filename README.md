# AI Explore Hub

A full-stack Python (**FastAPI + SQLite + Server-Sent Events**) web application where users can explore **24 curated AI tools**, learn **how to utilize each tool properly**, copy tested prompt templates, and publish reviews — while **Admins** receive **real-time incoming caller notifications** showing user details, which tools they are exploring, and exact time spent per tool.

## Live Demo

Open **AI Explore Hub** directly in your browser (no setup required):

- **User Explorer Portal:** https://ai-explore-hub.onrender.com
- **Admin Caller Console:** https://ai-explore-hub.onrender.com/admin *(default login: `admin@aiexplore.hub` / `admin123`)*

> Free-tier Render services sleep after inactivity, so the very first load may take ~30–60 seconds to wake up.

## Try It in One Click (No Local Setup)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/vikasthakur14325-hue/ai-explore-hub)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/vikasthakur14325-hue/ai-explore-hub)

- **Open in GitHub Codespaces:** Click the badge above — GitHub automatically installs dependencies, starts the server, and opens **AI Explore Hub** right in your browser (add `/admin` to the forwarded URL for the Admin Caller Console).
- **Deploy Live on Render (Free Public Link):** Click **Deploy to Render** to host a public URL anyone can open directly without signing in to GitHub (uses [`render.yaml`](render.yaml)). After deploying, add your generated URL to **About → Website** on your GitHub repo!

> **Note:** Because this app runs a Python FastAPI backend with SQLite and real-time Server-Sent Events, it runs on **Render / Railway / Codespaces** (static GitHub Pages alone cannot run Python servers).

### Default Admin Credentials
- **Email:** `admin@aiexplore.hub`
- **Password:** `admin123`

## Features

### User Explorer Portal (`/`)
- **24 Curated AI Tools** across 8 categories (Conversational AI, Coding & Dev, Research & Knowledge, Image Generation, Video & Audio, Design & UI, Productivity & Writing, Automation & Agents).
- **How to Utilize Properly Playbook** on every tool:
  - Recommended **Prompt / Workflow Formula**
  - Numbered **Step-by-Step Usage Guide**
  - Actionable **Pro Tips**
  - **Common Mistakes to Avoid**
  - One-click copyable **Prompt Templates**
- **Reviews & Ratings** — Rate overall score (1–5 stars), ease of learning, headline, comment, and share your own utilization tip.
- **Bookmarks & My Activity** — Track your personal exploration history and time spent per tool.
- **Live Active-Tab Time Tracking** — Records active visible time via heartbeats and cleanly flushes on close/switch.

### Admin Caller & Analytics Console (`/admin`)
- **Real-Time Incoming Caller Popup** (via Server-Sent Events):
  - Rings live with an optional Web Audio chime (mute/unmute toggle + "Test Ring" preview).
  - Shows user name, email, role, device, active AI tool, and live ticking duration.
  - One-click **Inspect User** button to open the user's full exploration breakdown.
- **Live Explorers Monitor** — Cards with live ticking timers for every active user session.
- **Users & Time Spent Directory** — Searchable list of users with detailed slide-over drawer (per-tool time bars, session history, reviews).
- **Caller Alerts & Notification Feed** — Filter by event type (`tool_opened`, `user_joined`, `tool_closed`, `review_submitted`, `prompt_copied`) and mark read.
- **Reviews Moderation** — Inspect or remove community reviews.
- **CSV Export** — Download the full activity & time-spent report (`/api/admin/export/activity.csv`).

## Run Locally

```bash
git clone https://github.com/vikasthakur14325-hue/ai-explore-hub.git
cd ai-explore-hub
pip install -r requirements.txt
python run.py
```

Then open:
- **User Explorer Portal:** `http://127.0.0.1:8000`
- **Admin Caller Console:** `http://127.0.0.1:8000/admin`

## Tech Stack
- **Backend:** Python 3.12+, FastAPI, Uvicorn, SQLite3 (WAL mode), Server-Sent Events (`StreamingResponse`), stdlib PBKDF2-HMAC password hashing.
- **Frontend:** Vanilla HTML5, CSS3, ES Modules JavaScript (zero external CDN dependencies).
