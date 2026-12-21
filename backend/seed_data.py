"""Seed data for 24 curated AI tools with deep utilization playbooks, reviews, and admin account."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.db import create_notification, db_session, hash_password, utc_now_iso

TOOLS_CATALOG: list[dict[str, Any]] = [
    {
        "slug": "chatgpt",
        "name": "ChatGPT",
        "tagline": "All-purpose reasoning, drafting, brainstorming, and multimodal assistant.",
        "category": "Conversational AI",
        "pricing": "Freemium",
        "website_url": "https://chatgpt.com",
        "monogram": "CG",
        "accent_color": "#0F766E",
        "secondary_color": "#CCFBF1",
        "difficulty": "Beginner Friendly",
        "featured": True,
        "description": "OpenAI's flagship conversational assistant for writing, analysis, coding, image understanding, voice conversations, and structured problem solving across everyday and professional workflows.",
        "best_for": ["Drafting & editing", "Concept explanations", "Structured brainstorming", "Data interpretation"],
        "utilization_steps": [
            "Assign a clear role and audience before stating the task so the tone and depth match your goal.",
            "Provide concrete context, constraints, length limits, and examples of what good output looks like.",
            "Break complex projects into two passes: ask for an outline or approach first, refine it, then generate the final asset.",
            "Ask ChatGPT to critique its own draft against your rubric to catch blind spots or weak arguments."
        ],
        "prompt_formula": "[Role] + [Goal] + [Audience & Context] + [Constraints/Format] + [Quality Bar]",
        "pro_tips": [
            "Keep Custom Instructions updated with your role, preferred tone, and tech stack to avoid repeating context.",
            "Upload CSVs or PDFs and ask for specific cross-checked tables rather than vague summaries.",
            "Use follow-up prompts like 'Show 3 contrasting options: conservative, bold, and minimal.'"
        ],
        "mistakes_to_avoid": [
            "Using one-line prompts like 'write a report' and accepting generic filler.",
            "Trusting statistics, citations, or legal clauses without verifying against primary sources.",
            "Keeping unrelated topics in the same massive chat thread where context drifts."
        ],
        "sample_prompts": [
            {"label": "Executive Summary", "prompt": "Act as a senior product analyst. Summarize the attached notes into a 1-page executive brief with: 1) Core Problem, 2) 3 Key Insights, 3) Recommended Action Plan with owners and risks. Keep language direct and jargon-free."},
            {"label": "Tough Reviewer", "prompt": "Review my draft below like a skeptical editor. List the 5 weakest claims, explain what evidence is missing, and rewrite only the opening paragraph to be sharper and more concrete."}
        ],
    },
    {
        "slug": "claude",
        "name": "Claude",
        "tagline": "Thoughtful long-context AI built for deep analysis, writing, and clean code.",
        "category": "Conversational AI",
        "pricing": "Freemium",
        "website_url": "https://claude.ai",
        "monogram": "CL",
        "accent_color": "#C2410C",
        "secondary_color": "#FFEDD5",
        "difficulty": "Beginner Friendly",
        "featured": True,
        "description": "Anthropic's AI assistant known for nuanced long-form writing, careful reasoning over large documents, structured code refactoring, and interactive Artifacts.",
        "best_for": ["Long document analysis", "Nuanced writing", "Architecture reviews", "Interactive Artifacts"],
        "utilization_steps": [
            "Put long reference docs inside XML-style tags like <document>...</document> so Claude cleanly separates instructions from source material.",
            "Specify the exact reasoning steps you want before the final recommendation (e.g., list assumptions, pros/cons, then decide).",
            "Use Artifacts for React UI prototypes, diagrams, or formatted specs so you can iterate visually side by side.",
            "Ask Claude to quote exact passages from uploaded files when justifying any finding."
        ],
        "prompt_formula": "<context>[source material]</context> + Task + Thinking Rules + Output Structure",
        "pro_tips": [
            "Provide one short sample of your natural writing style so Claude matches your voice without sounding robotic.",
            "For large codebases or specs, ask for a dependency map and edge-case checklist before editing.",
            "Organize recurring work into Projects with shared reference guides."
        ],
        "mistakes_to_avoid": [
            "Skipping explicit output format instructions when pasting massive documents.",
            "Forgetting to tell it to flag uncertainties instead of guessing missing details."
        ],
        "sample_prompts": [
            {"label": "Policy Diff Analyst", "prompt": "Compare <old_policy> and <new_policy>. Produce a markdown table with columns: Clause, What Changed, Practical Impact, Risk Level (Low/Med/High). Only state facts explicitly present in the text."},
            {"label": "Voice-Matched Draft", "prompt": "Study the tone, sentence rhythm, and vocabulary of <my_sample>. Now write a 250-word announcement about our Q3 launch that sounds indistinguishable from my writing style."}
        ],
    },
    {
        "slug": "gemini",
        "name": "Google Gemini",
        "tagline": "Multimodal AI connected to Google Workspace, search, and massive context.",
        "category": "Conversational AI",
        "pricing": "Freemium",
        "website_url": "https://gemini.google.com",
        "monogram": "GM",
        "accent_color": "#2563EB",
        "secondary_color": "#DBEAFE",
        "difficulty": "Beginner Friendly",
        "featured": True,
        "description": "Google's multimodal model family designed for seamless synthesis across text, images, audio, video, code, and Workspace apps like Docs, Sheets, and Drive.",
        "best_for": ["Multimodal inputs", "Workspace synthesis", "Long video/audio notes", "Fact-checking workflows"],
        "utilization_steps": [
            "Feed mixed inputs together — screenshots, tables, and notes — so Gemini synthesizes them in one pass.",
            "Use Google Workspace extensions to pull context directly from Docs, Gmail, or Drive rather than manual copy-pasting.",
            "Ask for structured comparisons and follow up with double-check verification against live web sources.",
            "Break large research tasks into focused sub-questions to keep synthesis crisp."
        ],
        "prompt_formula": "[Input Type(s)] + [Cross-Reference Task] + [Workspace/Web Scope] + [Table/Checklist Output]",
        "pro_tips": [
            "Upload whiteboard photos or UI screenshots and ask for prioritized action items or usability flaws.",
            "Export tables straight to Google Sheets for immediate filtering and collaboration.",
            "Use Gemini's large context window to audit entire project folders or meeting transcript archives."
        ],
        "mistakes_to_avoid": [
            "Treating search-grounded summaries as infallible without opening cited links.",
            "Giving ambiguous references like 'update that file' when multiple drafts exist in Drive."
        ],
        "sample_prompts": [
            {"label": "Screenshot Audit", "prompt": "Analyze this dashboard screenshot. Identify 5 visual hierarchy or UX issues, rank them by user impact, and suggest concrete CSS/layout fixes for each."},
            {"label": "Meeting Action Tracker", "prompt": "Extract every decision, open question, and assigned action item from these notes into a table with Owner, Deliverable, Deadline, and Dependencies."}
        ],
    },
    {
        "slug": "perplexity",
        "name": "Perplexity AI",
        "tagline": "Answer engine combining live web search with inline, verifiable citations.",
        "category": "Research & Knowledge",
        "pricing": "Freemium",
        "website_url": "https://www.perplexity.ai",
        "monogram": "PX",
        "accent_color": "#0284C7",
        "secondary_color": "#E0F2FE",
        "difficulty": "Beginner Friendly",
        "featured": True,
        "description": "Real-time AI research assistant that searches current web sources, academic papers, and forums, synthesizing answers with clickable numbered citations.",
        "best_for": ["Current events research", "Competitive analysis", "Cited market briefs", "Technical troubleshooting"],
        "utilization_steps": [
            "Select the right Search Focus (Web, Academic, or specific domain constraints) before querying.",
            "Phrase queries as specific research questions including timeframe, region, and comparison criteria.",
            "Click through the top 2–3 numbered citations to confirm primary dates and numbers before publishing.",
            "Use Deep Research / follow-up threads to narrow down conflicting findings."
        ],
        "prompt_formula": "[Topic] + [Timeframe/Geography] + [Comparison Criteria] + [Source Preference]",
        "pro_tips": [
            "Group related research threads into Spaces with custom research instructions.",
            "Ask explicitly for 'disagreements, limitations, and primary sources only' to avoid marketing hype.",
            "Great for rapid vendor shortlists before reading official pricing pages."
        ],
        "mistakes_to_avoid": [
            "Copying cited claims without checking whether the linked article is actually recent or authoritative.",
            "Using it for pure creative fiction where web retrieval adds noise."
        ],
        "sample_prompts": [
            {"label": "Vendor Comparison", "prompt": "Compare the top 5 open-source vector databases as of 2026 across licensing, scaling model, memory footprint, and best use case. Prefer official docs and benchmarks; include citations."},
            {"label": "Market Snapshot", "prompt": "Summarize key regulatory updates affecting AI SaaS startups in the EU and US over the past 12 months. Separate confirmed laws from proposed bills."}
        ],
    },
    {
        "slug": "cursor",
        "name": "Cursor",
        "tagline": "AI-native code editor for multi-file refactoring, debugging, and fast shipping.",
        "category": "Coding & Dev",
        "pricing": "Freemium",
        "website_url": "https://www.cursor.com",
        "monogram": "CR",
        "accent_color": "#4F46E5",
        "secondary_color": "#E0E7FF",
        "difficulty": "Intermediate",
        "featured": True,
        "description": "A VS Code–based editor deeply integrated with codebase indexing, predictive tab completions, inline edits, and agentic multi-file coding workflows.",
        "best_for": ["Multi-file edits", "Legacy refactoring", "Debugging stack traces", "Rapid prototyping"],
        "utilization_steps": [
            "Create a concise project rules file (.cursor/rules) documenting coding conventions, test commands, and architecture boundaries.",
            "Always @-mention the exact files, folders, or docs relevant to the task instead of letting the model guess.",
            "Ask for an implementation plan first on non-trivial changes, approve it, then execute edits.",
            "Run your test suite right after edits and review every diff line-by-line before committing."
        ],
        "prompt_formula": "@relevant_files + [Exact Goal] + [Constraints/Do-Not-Touch] + [Verification Command]",
        "pro_tips": [
            "Keep changes scoped to one logical feature per chat session to avoid tangled diffs.",
            "Use checkpoint rollback if an agentic attempt goes off track rather than stacking patch prompts.",
            "Index official library documentation URLs so completions use current APIs."
        ],
        "mistakes_to_avoid": [
            "Blindly clicking Accept All without inspecting security, edge cases, or dead imports.",
            "Asking for a full-app rewrite in a single prompt instead of incremental milestones."
        ],
        "sample_prompts": [
            {"label": "Safe Refactor", "prompt": "Inspect @auth.py and @routes.py. Extract token verification into a reusable dependency without changing API response shapes. List affected files first, then apply the minimal patch and run pytest."},
            {"label": "Root-Cause Debug", "prompt": "Here is the failing test traceback. Diagnose the root cause by checking @service.py, explain why it happens in 3 lines, propose the minimal fix, and add a regression test."}
        ],
    },
    {
        "slug": "github-copilot",
        "name": "GitHub Copilot",
        "tagline": "Inline coding pair-programmer across VS Code, JetBrains, and GitHub PRs.",
        "category": "Coding & Dev",
        "pricing": "Freemium",
        "website_url": "https://github.com/features/copilot",
        "monogram": "GC",
        "accent_color": "#1E293B",
        "secondary_color": "#E2E8F0",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "AI pair programmer integrated inside popular IDEs and GitHub repositories for autocomplete, inline chat explanations, unit test generation, and PR summaries.",
        "best_for": ["Boilerplate acceleration", "Unit test drafting", "Regex & SQL writing", "PR review summaries"],
        "utilization_steps": [
            "Write clear function signatures, docstrings, and types first — Copilot predicts dramatically better code from clean intent.",
            "Keep related helper files open in editor tabs so Copilot pulls accurate symbols and conventions.",
            "Use /tests, /explain, and /fix slash commands in chat for quick focused tasks.",
            "Review generated edge-case handling, especially error paths and input validation."
        ],
        "prompt_formula": "[Function Signature + Type Hints + Short Docstring] OR /tests [edge cases to cover]",
        "pro_tips": [
            "Write a brief comment listing 3–4 edge cases before generating tests so Copilot covers real failure modes.",
            "Customize repository instructions (.github/copilot-instructions.md) so teams get consistent output.",
            "Use it to translate tricky shell commands or SQL window functions quickly."
        ],
        "mistakes_to_avoid": [
            "Accepting subtly outdated library calls or hardcoded sample secrets.",
            "Leaving vague variable names like 'data' or 'temp' that degrade prediction quality."
        ],
        "sample_prompts": [
            {"label": "Edge-Case Tests", "prompt": "/tests Write pytest unit tests for the selected function covering: empty input, duplicate entries, boundary values, and invalid types. Mock external I/O only."},
            {"label": "SQL Optimization", "prompt": "Explain why this SQL query may be slow on 10M rows and rewrite it with an index recommendation without changing the result set."}
        ],
    },
    {
        "slug": "v0",
        "name": "v0 by Vercel",
        "tagline": "Generate polished, responsive React and Tailwind UI components from prompts.",
        "category": "Design & UI",
        "pricing": "Freemium",
        "website_url": "https://v0.dev",
        "monogram": "V0",
        "accent_color": "#09090B",
        "secondary_color": "#F4F4F5",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "UI generation workspace that transforms text descriptions or wireframes into clean React, Next.js, and Tailwind CSS components with live interactive previews.",
        "best_for": ["Dashboard prototypes", "Landing page sections", "Form layouts", "Design system starters"],
        "utilization_steps": [
            "Describe layout hierarchy first (sidebar, header, KPI grid, table) rather than only adjectives like 'modern'.",
            "Specify exact visual direction: palette, spacing feel, typography hierarchy, and empty/loading states.",
            "Iterate on one section at a time (e.g., refine the filter bar before touching the chart card).",
            "Export clean code and connect real API data, accessibility attributes, and validation states locally."
        ],
        "prompt_formula": "[Component/Page] + [Layout Structure] + [Color/Visual Tokens] + [Interactive States]",
        "pro_tips": [
            "Upload a quick napkin sketch or Figma screenshot to lock in spatial structure immediately.",
            "Ask explicitly for keyboard navigation, mobile responsiveness, and dark/light token support.",
            "Replace placeholder arrays with typed interfaces right after copying into your repo."
        ],
        "mistakes_to_avoid": [
            "Shipping generated mock data or non-functional buttons without auditing handlers.",
            "Requesting an entire multi-page SaaS in a single vague prompt."
        ],
        "sample_prompts": [
            {"label": "Analytics Card Grid", "prompt": "Create a responsive SaaS overview section with 4 KPI cards (value, delta badge, sparkline), a segmented timeframe control (7D/30D/90D), and a clean light-mode palette using slate borders and indigo accents."},
            {"label": "Multi-Step Form", "prompt": "Design a 3-step onboarding wizard with progress indicator, inline validation messages, back/next buttons, and accessible labels on mobile and desktop."}
        ],
    },
    {
        "slug": "midjourney",
        "name": "Midjourney",
        "tagline": "Studio-grade artistic image generation with rich lighting and composition control.",
        "category": "Image Generation",
        "pricing": "Paid",
        "website_url": "https://www.midjourney.com",
        "monogram": "MJ",
        "accent_color": "#7C3AED",
        "secondary_color": "#EDE9FE",
        "difficulty": "Intermediate",
        "featured": True,
        "description": "Leading generative image platform celebrated for cinematic lighting, editorial illustration, concept art, product mockups, and precise stylistic control.",
        "best_for": ["Editorial visuals", "Brand moodboards", "Concept art", "Product photography scenes"],
        "utilization_steps": [
            "Lead with the concrete subject, action, and setting before adding stylistic descriptors.",
            "Control framing and mood intentionally using camera angle, lighting type, color palette, and aspect ratio (--ar).",
            "Use style references (--sref) and character references (--cref) to maintain visual consistency across a series.",
            "Refine winners with Vary (Region) or Inpainting instead of starting over from scratch."
        ],
        "prompt_formula": "[Subject + Action] in [Environment], [Composition/Camera], [Lighting & Palette], [Medium/Style] --ar 16:9",
        "pro_tips": [
            "Short, vivid, specific nouns beat long stacks of buzzwords like 'ultra 8k masterpiece trending'.",
            "Save a small library of 3–4 --sref codes that match your brand aesthetic.",
            "Use --no to exclude distracting artifacts like watermarks or unwanted clutter."
        ],
        "mistakes_to_avoid": [
            "Leaving default square aspect ratio for hero banners or slide decks.",
            "Overloading prompts with contradictory lighting styles (e.g., 'noir neon golden hour')."
        ],
        "sample_prompts": [
            {"label": "Editorial Hero", "prompt": "Minimalist ceramic workspace desk beside a sunlit window, matte sage coffee cup, open sketchbook, soft morning shadows, architectural digest photography, 50mm lens --ar 16:9 --stylize 150"},
            {"label": "Product Concept", "prompt": "Industrial design prototype of a translucent pocket audio recorder on brushed aluminum, soft studio rim light, neutral stone backdrop, clean macro shot --ar 4:3"}
        ],
    },
    {
        "slug": "ideogram",
        "name": "Ideogram",
        "tagline": "AI image generator specializing in crisp, accurate typography and posters.",
        "category": "Image Generation",
        "pricing": "Freemium",
        "website_url": "https://ideogram.ai",
        "monogram": "ID",
        "accent_color": "#DB2777",
        "secondary_color": "#FCE7F3",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "Image generation platform engineered to render legible text accurately inside posters, event flyers, book covers, logo concepts, and social graphics.",
        "best_for": ["Posters & flyers", "YouTube thumbnails", "Logo ideation", "Typography graphics"],
        "utilization_steps": [
            "Wrap exact text strings in double quotes inside your prompt so the model treats them literally.",
            "Keep on-image text short (headline + brief subline) for highest accuracy and visual punch.",
            "Pick an appropriate style tag (Design, Typography, Poster, Realistic) and exact aspect ratio.",
            "Use Canvas/Remix to tweak spelling or layout spacing once the composition clicks."
        ],
        "prompt_formula": "[Format] featuring the exact text \"HEADLINE\" and \"SUBTITLE\", [Typography Style], [Color Palette], [Background]",
        "pro_tips": [
            "Pair exact font moods ('bold geometric sans-serif') with contrast cues ('cream letters on deep navy').",
            "Generate 4 variations and use Magic Prompt off when you need strict literal control.",
            "Use Ideogram for quick logo concepts, then vectorize the final winner in Figma/Illustrator."
        ],
        "mistakes_to_avoid": [
            "Cramming entire paragraphs onto one generated graphic.",
            "Forgetting quotes around exact words or product names."
        ],
        "sample_prompts": [
            {"label": "Event Poster", "prompt": "Modern Swiss minimalist event poster featuring bold text \"AI DESIGN SUMMIT\" at top and \"OCTOBER 2026\" below, geometric orange and charcoal shapes on warm off-white paper texture."},
            {"label": "Badge Concept", "prompt": "Clean flat emblem icon with exact text \"EXPLORE HUB\", indigo and teal gradient mark on pure white background, vector brand style."}
        ],
    },
    {
        "slug": "elevenlabs",
        "name": "ElevenLabs",
        "tagline": "Lifelike AI voice synthesis, narration, dubbing, and sound effects.",
        "category": "Video & Audio",
        "pricing": "Freemium",
        "website_url": "https://elevenlabs.io",
        "monogram": "EL",
        "accent_color": "#059669",
        "secondary_color": "#D1FAE5",
        "difficulty": "Beginner Friendly",
        "featured": True,
        "description": "Audio AI platform delivering natural voiceovers, multilingual dubbing, podcast narration, custom voice cloning, and instant sound effects from text prompts.",
        "best_for": ["Product demos", "Course narration", "Multilingual dubbing", "Podcast intros"],
        "utilization_steps": [
            "Write scripts for the ear: shorter sentences, contractions, and punctuation pauses (em dashes, ellipses).",
            "Spell out tricky acronyms, numbers, or brand names phonetically if mispronounced.",
            "Test Stability and Similarity sliders on a 20-second sample before rendering a full script.",
            "Generate narration in short paragraphs so you can re-roll only one sentence without redoing everything."
        ],
        "prompt_formula": "[Spoken-style Script] + [Voice Profile] + [Stability/Expressiveness Tuning]",
        "pro_tips": [
            "Slightly lower Stability for expressive storytelling; keep it higher for technical tutorials.",
            "Always match background music volume around -18 to -24 dB beneath AI voiceovers.",
            "Only clone voices with explicit written consent from the speaker."
        ],
        "mistakes_to_avoid": [
            "Feeding dense written blog posts full of parentheticals and URLs directly to TTS.",
            "Rendering a 10-minute script before testing pronunciation on key product names."
        ],
        "sample_prompts": [
            {"label": "Demo Voiceover", "prompt": "Welcome to AI Explore Hub. In the next two minutes, you'll discover how to pick the right AI tool — and more importantly, how to prompt it like a pro."},
            {"label": "SFX Prompt", "prompt": "Soft minimalist glass chime notification sound, warm subtle decay, clean studio recording, no background hiss."}
        ],
    },
    {
        "slug": "runway",
        "name": "Runway",
        "tagline": "Generative video studio for cinematic shots, motion control, and editing.",
        "category": "Video & Audio",
        "pricing": "Freemium",
        "website_url": "https://runwayml.com",
        "monogram": "RW",
        "accent_color": "#18181B",
        "secondary_color": "#E4E4E7",
        "difficulty": "Intermediate",
        "featured": False,
        "description": "Creative video AI suite supporting text-to-video, image-to-video, camera motion direction, background removal, and AI-assisted post-production.",
        "best_for": ["B-roll generation", "Storyboard motion tests", "Ad concepts", "Video cleanup"],
        "utilization_steps": [
            "Start from a strong static keyframe image (Image-to-Video) whenever visual consistency matters.",
            "Describe one clear camera movement and one subject motion per 5-second shot.",
            "Sequence short clips together in an editor rather than expecting a single prompt to tell an entire story.",
            "Specify lighting and lens behavior so consecutive shots match seamlessly."
        ],
        "prompt_formula": "[Camera Movement]: [Subject Action] in [Environment], [Lighting & Speed]",
        "pro_tips": [
            "Use subtle motion words like 'gentle breeze', 'slow dolly-in', or 'subtle head turn' for realism.",
            "Storyboard 6 keyframes first so your generated clips edit together cleanly.",
            "Pair Runway B-roll with real screen recordings and crisp ElevenLabs narration."
        ],
        "mistakes_to_avoid": [
            "Describing complex multi-character dialogue scenes in a single shot prompt.",
            "Mixing extreme camera zoom, pan, and tilt instructions simultaneously."
        ],
        "sample_prompts": [
            {"label": "Product Reveal", "prompt": "Slow macro dolly-in across a sleek matte-black smartwatch resting on dark slate, soft cool rim light moving gently over the glass bezel, shallow depth of field."},
            {"label": "Ambient B-Roll", "prompt": "Static wide shot of a quiet modern studio library at dusk, warm desk lamps glowing, subtle movement of tree shadows across the wall outside."}
        ],
    },
    {
        "slug": "notebooklm",
        "name": "NotebookLM",
        "tagline": "Source-grounded AI research partner that turns your files into study guides & podcasts.",
        "category": "Research & Knowledge",
        "pricing": "Free",
        "website_url": "https://notebooklm.google.com",
        "monogram": "NL",
        "accent_color": "#0D9488",
        "secondary_color": "#CCFBF1",
        "difficulty": "Beginner Friendly",
        "featured": True,
        "description": "Google's AI notebook strictly grounded in the PDFs, slides, YouTube videos, and web pages you upload — featuring inline citations and Audio Overviews.",
        "best_for": ["Exam prep & study", "Literature reviews", "Audio summaries", "Onboarding packs"],
        "utilization_steps": [
            "Create one focused notebook per project/topic and curate only high-signal, non-contradictory sources.",
            "Ask NotebookLM for a Briefing Doc, FAQ, and Timeline first to map the big picture.",
            "Click every inline citation number to jump straight to the exact paragraph in your uploaded source.",
            "Customize the Audio Overview focus prompt to steer the podcast discussion toward your goals."
        ],
        "prompt_formula": "[Question strictly from sources] + [Request inline citations] + [Highlight gaps/contradictions]",
        "pro_tips": [
            "Upload your meeting transcripts and spec docs together to spot conflicting commitments immediately.",
            "Use the saved Notes panel to pin key synthesized insights as your study sheet.",
            "Ask: 'What key question do my uploaded sources fail to answer?'"
        ],
        "mistakes_to_avoid": [
            "Dumping 40 unrelated files into a single notebook and expecting sharp synthesis.",
            "Forgetting that outdated uploaded PDFs will bias answers unless removed."
        ],
        "sample_prompts": [
            {"label": "Gap Analysis", "prompt": "Based strictly on my uploaded sources, list every disagreement between the documents and identify 5 critical questions not answered anywhere in these files."},
            {"label": "Study Quiz", "prompt": "Generate 10 scenario-based quiz questions testing deep comprehension of these chapters. Provide answers with exact source citations at the end."}
        ],
    },
    {
        "slug": "notion-ai",
        "name": "Notion AI",
        "tagline": "Workspace-embedded AI for docs, meeting notes, databases, and instant Q&A.",
        "category": "Productivity & Writing",
        "pricing": "Paid",
        "website_url": "https://www.notion.so/product/ai",
        "monogram": "NT",
        "accent_color": "#334155",
        "secondary_color": "#F1F5F9",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "AI built directly inside Notion wikis and project databases to summarize meeting transcripts, autofill database properties, draft docs, and answer workspace questions.",
        "best_for": ["Team wiki Q&A", "Meeting note cleanup", "Database autofill", "SOP drafting"],
        "utilization_steps": [
            "Structure pages with clear headings and clean database properties so AI Q&A retrieves accurate facts.",
            "Use AI Autofill properties in project tables to generate concise 1-line summaries or tags automatically.",
            "Run 'Find action items' immediately after pasting raw meeting notes.",
            "Convert messy brainstorming bullets into reusable SOP templates."
        ],
        "prompt_formula": "[Workspace Question / Doc Transform] + [Target Format] + [Length Cap]",
        "pro_tips": [
            "Archive outdated wiki pages regularly so Notion Q&A doesn't surface last year's policy.",
            "Use custom AI blocks inside templates so every new project doc gets an instant executive brief.",
            "Combine with Notion Calendar/meeting notes for zero-friction weekly status updates."
        ],
        "mistakes_to_avoid": [
            "Asking workspace Q&A about information stored only in unstructured screenshots.",
            "Keeping duplicate contradictory specs without marking one as canonical."
        ],
        "sample_prompts": [
            {"label": "SOP Converter", "prompt": "Turn these rough notes into a clean Standard Operating Procedure with: Purpose, Prerequisites, Numbered Steps, Common Pitfalls, and Owner Checklist."},
            {"label": "Weekly Digest", "prompt": "Summarize updates across our Q4 Launch pages into 3 bullets: Shipped, Blocked (with owner), and Next Week Priorities."}
        ],
    },
    {
        "slug": "grammarly",
        "name": "Grammarly",
        "tagline": "Real-time writing coach for clarity, tone, conciseness, and polish everywhere.",
        "category": "Productivity & Writing",
        "pricing": "Freemium",
        "website_url": "https://www.grammarly.com",
        "monogram": "GR",
        "accent_color": "#15803D",
        "secondary_color": "#DCFCE7",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "Cross-app writing assistant offering real-time grammar correction, tone detection, clarity rewrites, and brand-voice alignment across email, docs, and browsers.",
        "best_for": ["Email polish", "Clarity editing", "Tone alignment", "Non-native fluency"],
        "utilization_steps": [
            "Set your Audience, Formality, and Intent goals for each document so suggestions match the context.",
            "Review Clarity and Engagement suggestions selectively rather than blindly accepting every rewrite.",
            "Add product names, acronyms, and domain jargon to your personal dictionary.",
            "Use the tone detector before sending sensitive client or leadership messages."
        ],
        "prompt_formula": "[Draft Text] -> Set Goal: [Audience + Formality + Intent] -> Review Clarity/Tone",
        "pro_tips": [
            "Treat Grammarly as a ruthless trimmer — cut passive voice and filler openers first.",
            "Keep stylistic voice intact by rejecting robotic rewrites in creative pieces.",
            "Use team style guides so customer emails sound cohesive."
        ],
        "mistakes_to_avoid": [
            "Auto-accepting rewrites that subtly alter technical meaning or contract precision.",
            "Ignoring context differences between casual Slack messages and formal proposals."
        ],
        "sample_prompts": [
            {"label": "Tone Softening", "prompt": "Make this feedback email direct and clear while keeping the tone constructive, collaborative, and under 120 words."},
            {"label": "Clarity Pass", "prompt": "Cut redundant phrases and passive voice from this proposal intro without losing any specific metrics."}
        ],
    },
    {
        "slug": "gamma",
        "name": "Gamma",
        "tagline": "Turn raw notes or outlines into clean, presentation-ready decks in minutes.",
        "category": "Productivity & Writing",
        "pricing": "Freemium",
        "website_url": "https://gamma.app",
        "monogram": "GA",
        "accent_color": "#9333EA",
        "secondary_color": "#F3E8FF",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "AI presentation, document, and webpage builder that automatically designs structured cards, layouts, timelines, and visual hierarchy from your outline.",
        "best_for": ["Pitch decks", "Training slides", "Project proposals", "Interactive briefs"],
        "utilization_steps": [
            "Paste a crisp bullet outline with one core takeaway per slide before clicking Generate.",
            "Choose 'Preserve exact text' when presenting verified metrics or legal wording.",
            "Lock a single custom brand theme (fonts, accent color, logo) for polished consistency.",
            "Replace generic stock imagery with real screenshots, diagrams, or product mockups."
        ],
        "prompt_formula": "[Slide Count] + [Audience] + [Key Story Arc] + [Preserve/Generate Preference]",
        "pro_tips": [
            "Aim for max 30–40 words per card so slides remain scannable during live talks.",
            "Use Smart Layouts (timelines, comparison grids) instead of repetitive bullet walls.",
            "Export to PowerPoint/PDF only after checking final page breaks and fonts."
        ],
        "mistakes_to_avoid": [
            "Leaving AI-invented stats inside pitch slides without verification.",
            "Overstuffing every slide with decorative icons and walls of text."
        ],
        "sample_prompts": [
            {"label": "8-Slide Pitch", "prompt": "Build an 8-slide deck for seed investors covering Problem, Insight, Demo Flow, Market Size (placeholder metrics), Business Model, Roadmap, Team, and Ask. Keep text minimal."},
            {"label": "Workshop Guide", "prompt": "Convert this 1-hour training outline into visual lesson cards with a takeaway box, interactive prompt exercise, and recap checklist."}
        ],
    },
    {
        "slug": "figma-ai",
        "name": "Figma AI",
        "tagline": "In-canvas design assistance for renaming layers, rewriting copy, and rapid prototyping.",
        "category": "Design & UI",
        "pricing": "Freemium",
        "website_url": "https://www.figma.com",
        "monogram": "FG",
        "accent_color": "#E11D48",
        "secondary_color": "#FFE4E6",
        "difficulty": "Intermediate",
        "featured": False,
        "description": "AI capabilities integrated inside Figma to speed up visual search, auto-rename layers, generate realistic UI copy, make quick layout drafts, and connect interactions.",
        "best_for": ["Wireframe exploration", "Realistic microcopy", "Layer cleanup", "Design discovery"],
        "utilization_steps": [
            "Use First Draft strictly for fast layout ideation and stakeholder alignment — then swap in your real design system.",
            "Run Replace Content to swap 'Lorem Ipsum' for realistic edge-case strings (long names, currencies, errors).",
            "Auto-rename messy frame layers right before developer handoff.",
            "Use Visual Search to reuse existing team components before creating duplicates."
        ],
        "prompt_formula": "[Screen Purpose] + [Real Content Examples] + [Target Device] + [Design System Tokens]",
        "pro_tips": [
            "Always test designs with worst-case text lengths to avoid broken truncation in production.",
            "Pair Figma AI drafts with auto-layout constraints early so responsive resizing stays clean.",
            "Keep accessibility contrast checks mandatory after generating color variants."
        ],
        "mistakes_to_avoid": [
            "Handing raw AI draft frames to engineering without mapping shared components/tokens.",
            "Ignoring empty, loading, and error states during fast prototyping."
        ],
        "sample_prompts": [
            {"label": "Microcopy Rewrite", "prompt": "Replace placeholder copy in this checkout card with crisp, reassuring UX microcopy. Include a realistic shipping estimate and clear error helper text."},
            {"label": "Mobile Flow Draft", "prompt": "Draft a clean mobile appointment booking screen with date strip, available time slots, summary bar, and prominent confirm CTA."}
        ],
    },
    {
        "slug": "canva-magic",
        "name": "Canva Magic Studio",
        "tagline": "Effortless brand graphics, resizing, background removal, and social templates.",
        "category": "Design & UI",
        "pricing": "Freemium",
        "website_url": "https://www.canva.com",
        "monogram": "CV",
        "accent_color": "#0891B2",
        "secondary_color": "#CFFAFE",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "Accessible creative suite blending Brand Kits with Magic Eraser, Magic Expand, Magic Resize, and AI drafting for fast marketing and presentation visuals.",
        "best_for": ["Social campaigns", "One-click resizing", "Photo cleanup", "Non-designer teams"],
        "utilization_steps": [
            "Set up your Brand Kit (exact fonts, logo variants, hex colors) before touching any AI tool.",
            "Start with a strong template and use Magic Switch to adapt one master design across Instagram, LinkedIn, and slides.",
            "Use Magic Grab / Eraser to isolate subjects cleanly without switching to heavy photo editors.",
            "Check alignment, padding, and legibility on mobile preview before exporting."
        ],
        "prompt_formula": "[Asset Format] + [Brand Color/Font Tone] + [Single Clear Call-to-Action]",
        "pro_tips": [
            "Use Magic Expand to turn vertical photos into crisp widescreen presentation banners.",
            "Limit each graphic to 2 font families and 1 dominant focal visual.",
            "Export PNG at 2x scale for crisp web headers or PDF Print for handouts."
        ],
        "mistakes_to_avoid": [
            "Letting auto-resize hide text behind graphics on narrower aspect ratios.",
            "Using too many competing colors or decorative stickers."
        ],
        "sample_prompts": [
            {"label": "Social Carousel", "prompt": "Create a clean 5-slide LinkedIn carousel explaining 3 mistakes people make when prompting AI. Keep 1 bold takeaway per slide using high contrast."},
            {"label": "Hero Banner", "prompt": "Adapt this vertical product shot into a 16:9 launch banner with clean left-side negative space for a headline and button."}
        ],
    },
    {
        "slug": "n8n",
        "name": "n8n AI Agents",
        "tagline": "Open-source workflow automation combining APIs, webhooks, and custom AI agents.",
        "category": "Automation & Agents",
        "pricing": "Open Source",
        "website_url": "https://n8n.io",
        "monogram": "N8",
        "accent_color": "#EA580C",
        "secondary_color": "#FFEDD5",
        "difficulty": "Advanced",
        "featured": True,
        "description": "Fair-code visual automation platform letting developers and ops teams chain triggers, APIs, vector databases, human approvals, and LLM agent nodes.",
        "best_for": ["Lead triage agents", "Multi-app pipelines", "Self-hosted automation", "Scheduled digests"],
        "utilization_steps": [
            "Start with deterministic rules (filters, regex, IF nodes) and insert AI only where judgment or summarization is truly needed.",
            "Enforce structured JSON output schemas so downstream nodes never break on chatty text.",
            "Add error-trigger workflows and retry policies for API timeouts or rate limits.",
            "Log inputs/outputs during testing and require human-in-the-loop approval before sending external emails or payments."
        ],
        "prompt_formula": "[Trigger Event] -> [Clean/Filter Data] -> [AI Structured JSON Step] -> [Validation + Action]",
        "pro_tips": [
            "Keep system prompts tightly scoped with explicit enum values for routing decisions.",
            "Pin sample webhook payloads so you can iterate on prompts without re-triggering live systems.",
            "Store API keys in n8n Credentials rather than hardcoding them in HTTP nodes."
        ],
        "mistakes_to_avoid": [
            "Giving an autonomous agent unguarded delete/send permissions on day one.",
            "Building a giant 40-node workflow before validating the core 3-step MVP."
        ],
        "sample_prompts": [
            {"label": "Ticket Router", "prompt": "Classify this support ticket into strictly one JSON object: {category: billing|bug|feature|other, urgency: low|med|high, summary: max 20 words, suggested_owner: string}. No markdown."},
            {"label": "Daily Digest", "prompt": "Group these 15 Slack updates by project, highlight blockers first, and output a crisp HTML email summary under 200 words."}
        ],
    },
    {
        "slug": "zapier-agents",
        "name": "Zapier AI & Agents",
        "tagline": "No-code automation connecting 7,000+ apps with natural-language AI steps.",
        "category": "Automation & Agents",
        "pricing": "Freemium",
        "website_url": "https://zapier.com/ai",
        "monogram": "ZP",
        "accent_color": "#F97316",
        "secondary_color": "#FFEDD5",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "Accessible no-code automation platform that lets non-technical teams trigger cross-app actions, draft replies, extract fields, and orchestrate AI agents.",
        "best_for": ["CRM enrichment", "Inbox triage", "Form-to-Slack workflows", "Ops without code"],
        "utilization_steps": [
            "Map the exact manual process on paper first: Trigger -> Transform -> Guardrail -> Action.",
            "Use 'AI by Zapier' field extraction to turn messy email text into structured CRM columns.",
            "Test with 5 real messy edge cases (empty fields, missing phone, spam) before switching a Zap live.",
            "Set task caps and alerts so runaway loops don't burn credits."
        ],
        "prompt_formula": "[When X happens] -> [Extract/Draft with AI constraints] -> [Create Draft/Alert in Y]",
        "pro_tips": [
            "Have AI create email *drafts* instead of auto-sending until accuracy exceeds 95%.",
            "Name every step clearly so teammates understand why a filter exists six months later.",
            "Add a Filter step early to skip test rows and automated bounces."
        ],
        "mistakes_to_avoid": [
            "Triggering infinite feedback loops where two Zaps update the same sheet or ticket.",
            "Sending sensitive PII to external models without reviewing workspace data controls."
        ],
        "sample_prompts": [
            {"label": "Lead Qualifier", "prompt": "From this inbound inquiry, extract company size, timeline, and core pain point. Score fit 1–5 and write a 1-sentence reason for the sales Slack alert."},
            {"label": "Reply Drafter", "prompt": "Draft a polite 3-sentence reply acknowledging receipt and asking 2 clarifying questions. Do not promise discounts or exact delivery dates."}
        ],
    },
    {
        "slug": "consensus",
        "name": "Consensus",
        "tagline": "AI search engine exclusively querying peer-reviewed scientific research papers.",
        "category": "Research & Knowledge",
        "pricing": "Freemium",
        "website_url": "https://consensus.app",
        "monogram": "CS",
        "accent_color": "#4338CA",
        "secondary_color": "#E0E7FF",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "Evidence-based research engine that extracts direct findings, study types, and consensus meters from millions of peer-reviewed academic papers.",
        "best_for": ["Academic literature", "Evidence checks", "Health & science Q&A", "Citation discovery"],
        "utilization_steps": [
            "Phrase prompts as clear yes/no or causal research questions (e.g., 'Does X improve Y in adults?').",
            "Filter by study design (RCT, meta-analysis, systematic review), sample size, and publication year.",
            "Read the Consensus Meter alongside individual paper methodology rather than only headlines.",
            "Open the underlying PDF/DOI before citing a statistic in formal papers."
        ],
        "prompt_formula": "[Does/How does Intervention X affect Outcome Y in Population Z?]",
        "pro_tips": [
            "Compare recent 5-year meta-analyses against older single studies to avoid outdated claims.",
            "Export BibTeX/RIS references directly to Zotero or Mendeley for clean bibliographies.",
            "Use it to discover opposing viewpoints and limitations sections quickly."
        ],
        "mistakes_to_avoid": [
            "Mistaking correlation in small observational studies for proven causation.",
            "Using it for breaking news or software docs that aren't peer-reviewed."
        ],
        "sample_prompts": [
            {"label": "Causal Question", "prompt": "Does spaced repetition improve long-term coding syntax retention compared to massed practice in university students?"},
            {"label": "Policy Evidence", "prompt": "What are the measured productivity effects of four-day workweeks in peer-reviewed studies published since 2020?"}
        ],
    },
    {
        "slug": "ollama",
        "name": "Ollama",
        "tagline": "Run powerful open-weight LLMs locally with total privacy and zero API fees.",
        "category": "Coding & Dev",
        "pricing": "Open Source",
        "website_url": "https://ollama.com",
        "monogram": "OL",
        "accent_color": "#374151",
        "secondary_color": "#F3F4F6",
        "difficulty": "Intermediate",
        "featured": False,
        "description": "Lightweight local runtime to download, run, and serve open-weight AI models (like Llama, Qwen, Mistral, and DeepSeek) directly on your laptop or server.",
        "best_for": ["Private/offline AI", "Local RAG apps", "Zero-cost experiments", "Air-gapped data"],
        "utilization_steps": [
            "Match model size to your RAM/VRAM: smaller 7B–8B quantized models run fast on laptops; 14B–32B shine on stronger GPUs.",
            "Pull a model with `ollama pull` and test latency and quality on 3 real tasks from your workflow.",
            "Use a custom Modelfile to bake in your system prompt and temperature defaults.",
            "Connect locally via OpenAI-compatible endpoint `http://localhost:11434/v1` inside apps or scripts."
        ],
        "prompt_formula": "ollama run <model> -> Modelfile [SYSTEM + PARAMETER temperature] -> Local API",
        "pro_tips": [
            "Use lower temperature (0.0–0.2) for extraction, classification, and local coding assistants.",
            "Keep context length (num_ctx) sized appropriately so memory stays snappy.",
            "Combine with Open WebUI for a private ChatGPT-style interface on your machine."
        ],
        "mistakes_to_avoid": [
            "Loading massive models that spill onto slow disk swap and freeze responsiveness.",
            "Expecting tiny 3B models to match frontier cloud reasoning without tight task scoping."
        ],
        "sample_prompts": [
            {"label": "Local Modelfile", "prompt": "FROM llama3.1:8b\nPARAMETER temperature 0.2\nSYSTEM You are a concise local data sanitizer. Convert pasted notes to valid JSON only."},
            {"label": "CLI Summary", "prompt": "Pipe a log file into Ollama: ask for the top 3 recurring error patterns, counts, and likely root cause in bullet form."}
        ],
    },
    {
        "slug": "whisper",
        "name": "OpenAI Whisper",
        "tagline": "Highly accurate multilingual speech-to-text transcription and subtitle generation.",
        "category": "Video & Audio",
        "pricing": "Open Source",
        "website_url": "https://github.com/openai/whisper",
        "monogram": "WH",
        "accent_color": "#0369A1",
        "secondary_color": "#E0F2FE",
        "difficulty": "Intermediate",
        "featured": False,
        "description": "Open-source automatic speech recognition model supporting nearly 100 languages, timestamps, subtitles (SRT/VTT), and strong robustness to background noise.",
        "best_for": ["Meeting transcription", "Video subtitles", "Podcast archives", "Voice notes to text"],
        "utilization_steps": [
            "Clean audio with gentle noise reduction or clear mic capture for noticeably lower error rates.",
            "Pass an `initial_prompt` containing domain terms, product names, and speaker vocabulary.",
            "Choose the model tier matching your speed/accuracy tradeoff (`small`/`medium` for speed, `large-v3` for top accuracy).",
            "Export SRT/VTT timestamps and feed the transcript into an LLM for crisp chapter summaries."
        ],
        "prompt_formula": "whisper audio.mp3 --model medium --initial_prompt \"Key terms: ...\" --output_format srt",
        "pro_tips": [
            "Use `faster-whisper` locally for dramatically faster CPU/GPU transcription with identical output quality.",
            "Always proofread proper nouns, numbers, and acronyms before publishing public captions.",
            "For long interviews, pair with speaker diarization tools so speakers are cleanly labeled."
        ],
        "mistakes_to_avoid": [
            "Running transcription on heavily overlapping cross-talk without manual review.",
            "Skipping `initial_prompt`, causing frequent misspellings of brand names."
        ],
        "sample_prompts": [
            {"label": "Domain Prompt Hint", "prompt": "Glossary hint: FastAPI, SQLite, Server-Sent Events, Uvicorn, Pydantic, AI Explore Hub, JSON schema."},
            {"label": "Post-Transcript Cleanup", "prompt": "Clean up filler words ('um', 'uh', false starts) in this Whisper transcript while preserving meaning, timestamps, and technical terminology verbatim."}
        ],
    },
    {
        "slug": "huggingface",
        "name": "Hugging Face",
        "tagline": "The open hub for AI models, datasets, benchmarks, and interactive Spaces.",
        "category": "Coding & Dev",
        "pricing": "Freemium",
        "website_url": "https://huggingface.co",
        "monogram": "HF",
        "accent_color": "#D97706",
        "secondary_color": "#FEF3C7",
        "difficulty": "Intermediate",
        "featured": False,
        "description": "Community platform hosting hundreds of thousands of open-source models, datasets, evaluation leaderboards, and live browser demos (Spaces).",
        "best_for": ["Open model discovery", "Dataset curation", "Prototype demos", "Fine-tuning pipelines"],
        "utilization_steps": [
            "Always inspect the Model Card: license (MIT/Apache vs non-commercial), intended use, and limitations.",
            "Try models interactively inside Hugging Face Spaces before downloading gigabytes locally.",
            "Check benchmark methodology and date — older leaderboards can mislead on real-world coding/chat tasks.",
            "Pin exact commit revisions/hashes when deploying models in production pipelines."
        ],
        "prompt_formula": "Filter by [Task + License + Parameter Size] -> Test in Space -> Read Model Card -> Pin Version",
        "pro_tips": [
            "Filter datasets by task and license first to save hours during fine-tuning experiments.",
            "Use Gradio Spaces to share quick interactive AI prototypes with stakeholders via a single URL.",
            "Read community Discussion tabs for real quantization quirks and inference tips."
        ],
        "mistakes_to_avoid": [
            "Deploying a model with restrictive license terms inside a commercial app by accident.",
            "Picking models solely by total downloads instead of task fit and maintenance recency."
        ],
        "sample_prompts": [
            {"label": "Model Audit Checklist", "prompt": "Before adopting this HF model, verify: 1) Commercial license? 2) Context window? 3) VRAM requirement? 4) Known failure modes in Model Card?"},
            {"label": "Space Demo Brief", "prompt": "Create a minimal Gradio Space accepting text or file upload, displaying latency and confidence score alongside clear example buttons."}
        ],
    },
    {
        "slug": "deepl",
        "name": "DeepL",
        "tagline": "Context-aware neural translation and writing refinement for global teams.",
        "category": "Productivity & Writing",
        "pricing": "Freemium",
        "website_url": "https://www.deepl.com",
        "monogram": "DL",
        "accent_color": "#1D4ED8",
        "secondary_color": "#DBEAFE",
        "difficulty": "Beginner Friendly",
        "featured": False,
        "description": "High-precision AI translation and document localization suite praised for idiomatic phrasing, custom glossaries, formality control, and format preservation.",
        "best_for": ["Business translation", "Document localization", "Glossary consistency", "Multilingual emails"],
        "utilization_steps": [
            "Upload full DOCX/PDF/PPTX documents instead of pasting broken chunks so layout and tone stay intact.",
            "Create a custom Glossary to lock exact translations of brand terms, product labels, and acronyms.",
            "Toggle Formal vs Informal register explicitly to match regional business etiquette.",
            "Use DeepL Write afterward to polish phrasing in your target language."
        ],
        "prompt_formula": "[Full Context Text] + [Target Dialect] + [Formality Setting] + [Custom Glossary]",
        "pro_tips": [
            "Click alternative phrasing suggestions on key headlines to capture natural idioms.",
            "For UI localization, include brief surrounding context so short labels like 'Save' or 'View' translate accurately.",
            "Have a native speaker spot-check customer-facing landing pages and legal text."
        ],
        "mistakes_to_avoid": [
            "Translating isolated words without context (ambiguous nouns/verbs misfire).",
            "Forgetting regional differences like Portuguese (Brazil vs Portugal) or Spanish conventions."
        ],
        "sample_prompts": [
            {"label": "Glossary Setup", "prompt": "Lock these untranslated brand terms: AI Explore Hub, Playbook, Caller Alert, Prompt Formula. Keep UI verbs short and imperative."},
            {"label": "Tone Alignment", "prompt": "Translate this product release note into formal German suitable for enterprise engineering leads, keeping markdown formatting intact."}
        ],
    },
]


def _seed_historical_activity(conn: Any, tool_map: dict[str, int]) -> None:
    """Seed realistic community reviewers, reviews, and past sessions (marked is_demo=1)."""
    existing_reviews = conn.execute("SELECT COUNT(*) AS c FROM reviews").fetchone()["c"]
    if existing_reviews > 0:
        return

    now = datetime.now(timezone.utc)
    demo_users = [
        ("Aarav Mehta", "aarav.mehta@example.com", "Senior Software Engineer", "Nimbus Labs", 18),
        ("Priya Nair", "priya.nair@example.com", "Product Designer", "Studio Grid", 12),
        ("Daniel Brooks", "daniel.brooks@example.com", "Research Lead", "Clarion Analytics", 8),
        ("Sofia Alvarez", "sofia.alvarez@example.com", "Growth Marketer", "Brightline HQ", 4),
    ]

    user_ids: list[int] = []
    for name, email, role_title, org, hours_ago in demo_users:
        created = (now - timedelta(hours=hours_ago + 36)).isoformat()
        last_seen = (now - timedelta(hours=hours_ago)).isoformat()
        conn.execute(
            """
            INSERT OR IGNORE INTO users
                (name, email, password_hash, role_title, organization, is_admin, is_demo, created_at, last_seen_at)
            VALUES (?, ?, ?, ?, ?, 0, 1, ?, ?)
            """,
            (name, email, hash_password("explorer123"), role_title, org, created, last_seen),
        )
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        user_ids.append(row["id"])

    sample_reviews = [
        ("chatgpt", 0, 5, 5, "Best daily thinking partner once you give context", "The two-pass workflow (outline first, then refine) transformed how fast I draft design specs and incident summaries.", "Ask it to critique its own first draft against a checklist."),
        ("claude", 0, 5, 5, "Unmatched clarity on huge specifications", "Feeding architecture docs inside XML tags gave me sharp, grounded feedback without hallucinated filler.", "Always share one short paragraph of your writing voice."),
        ("cursor", 0, 5, 4, "Cuts multi-file refactoring time in half", "Once we added project rules and started @-mentioning exact files, Cursor stopped breaking naming conventions.", "Keep edits scoped to one feature per chat."),
        ("midjourney", 1, 5, 4, "Gorgeous editorial lighting out of the box", "Using consistent --sref codes finally gave our landing pages a cohesive art direction.", "Keep prompts tight — concrete nouns beat buzzwords."),
        ("v0", 1, 4, 5, "Instant interactive UI starting points", "Amazing for aligning stakeholders on layouts before investing hours in polish.", "Swap mock arrays for typed props right away."),
        ("perplexity", 2, 5, 5, "Replaced half of my manual search tabs", "Having clickable inline citations saves massive time during market and vendor reviews.", "Always open the top two linked primary sources."),
        ("notebooklm", 2, 5, 5, "Essential for digesting dense PDF collections", "Strict source grounding plus Audio Overviews makes onboarding onto new domains effortless.", "Ask explicitly what questions your sources fail to answer."),
        ("elevenlabs", 3, 5, 5, "Demo narration sounds genuinely human", "Short conversational sentences with em-dash pauses make all the difference.", "Test pronunciation on a 20-second clip first."),
        ("n8n", 0, 5, 3, "Flexible power tool for real AI automation", "Pairing deterministic IF nodes with structured JSON LLM outputs keeps pipelines rock solid.", "Require human approval before external emails."),
        ("gemini", 1, 4, 5, "Strong multimodal screenshot critique", "Dropping UI screenshots directly in chat yields practical hierarchy fixes fast.", "Combine images with your exact audience goal."),
        ("gamma", 3, 4, 5, "Saved me hours on stakeholder decks", "Start from a clean bullet outline and select Preserve exact text for verified metrics.", "Keep slides under 40 words for readability."),
        ("ideogram", 3, 5, 5, "Typography actually spells words right!", "Finally an image generator that handles poster headlines cleanly without garbled letters.", "Always put exact text inside double quotes."),
    ]

    for slug, u_idx, rating, ease, title, comment, tip in sample_reviews:
        tool_id = tool_map.get(slug)
        if not tool_id:
            continue
        ts = (now - timedelta(hours=u_idx * 3 + 2)).isoformat()
        conn.execute(
            """
            INSERT OR IGNORE INTO reviews
                (tool_id, user_id, rating, ease_rating, title, comment, tip_from_user, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (tool_id, user_ids[u_idx], rating, ease, title, comment, tip, ts, ts),
        )

    historical_visits = [
        (0, "cursor", 420, 14),
        (0, "claude", 315, 13),
        (0, "n8n", 265, 12),
        (0, "ollama", 190, 10),
        (1, "midjourney", 380, 11),
        (1, "figma-ai", 240, 10),
        (1, "v0", 295, 9),
        (2, "perplexity", 340, 7),
        (2, "notebooklm", 455, 6),
        (2, "consensus", 210, 5),
        (3, "gamma", 225, 4),
        (3, "elevenlabs", 310, 3),
        (3, "ideogram", 175, 2),
    ]

    for u_idx, slug, duration, hours_ago in historical_visits:
        tool_id = tool_map.get(slug)
        if not tool_id:
            continue
        started = now - timedelta(hours=hours_ago, seconds=duration)
        ended = started + timedelta(seconds=duration)
        conn.execute(
            """
            INSERT INTO tool_visits
                (user_id, tool_id, started_at, last_heartbeat_at, ended_at, duration_seconds, is_active, source, device_info)
            VALUES (?, ?, ?, ?, ?, ?, 0, 'explorer', 'Desktop Browser')
            """,
            (
                user_ids[u_idx],
                tool_id,
                started.isoformat(),
                ended.isoformat(),
                ended.isoformat(),
                duration,
            ),
        )

    # Seed initial unread notifications so Admin Caller feed starts informative
    seed_alerts = [
        (
            "review_submitted",
            "success",
            user_ids[3],
            tool_map["ideogram"],
            "New 5-star review on Ideogram",
            "Sofia Alvarez reviewed Ideogram: \"Typography actually spells words right!\"",
            {"user_name": "Sofia Alvarez", "user_email": "sofia.alvarez@example.com", "tool_name": "Ideogram", "rating": 5},
        ),
        (
            "tool_closed",
            "info",
            user_ids[2],
            tool_map["notebooklm"],
            "Session finished: NotebookLM",
            "Daniel Brooks spent 7m 35s exploring NotebookLM and its utilization playbook.",
            {"user_name": "Daniel Brooks", "user_email": "daniel.brooks@example.com", "tool_name": "NotebookLM", "duration_seconds": 455},
        ),
        (
            "tool_closed",
            "info",
            user_ids[0],
            tool_map["cursor"],
            "Session finished: Cursor",
            "Aarav Mehta spent 7m 00s exploring Cursor and prompt templates.",
            {"user_name": "Aarav Mehta", "user_email": "aarav.mehta@example.com", "tool_name": "Cursor", "duration_seconds": 420},
        ),
    ]
    for event_type, severity, uid, tid, title, msg, meta in seed_alerts:
        create_notification(
            conn,
            event_type=event_type,
            severity=severity,
            user_id=uid,
            tool_id=tid,
            title=title,
            message=msg,
            meta=meta,
        )


def seed_database() -> None:
    """Idempotently seed optional env-configured Admin account, 24 AI tools, and initial community records."""
    now = utc_now_iso()
    env_admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    env_admin_password = os.environ.get("ADMIN_PASSWORD", "")
    env_admin_name = os.environ.get("ADMIN_NAME", "Administrator").strip() or "Administrator"

    with db_session() as conn:
        # Remove the legacy hardcoded demo admin if no env override explicitly matches it
        if env_admin_email != "admin@aiexplore.hub":
            conn.execute("DELETE FROM users WHERE email = ? AND is_admin = 1", ("admin@aiexplore.hub",))

        # Optionally seed an admin from environment variables (otherwise first-time setup via /admin UI)
        if env_admin_email and env_admin_password:
            conn.execute(
                """
                INSERT OR IGNORE INTO users
                    (name, email, password_hash, role_title, organization, is_admin, is_demo, created_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?, 1, 0, ?, ?)
                """,
                (
                    env_admin_name,
                    env_admin_email,
                    hash_password(env_admin_password),
                    "Administrator",
                    "AI Explore Hub",
                    now,
                    now,
                ),
            )

        # Upsert all 24 curated AI tools
        for tool in TOOLS_CATALOG:
            conn.execute(
                """
                INSERT INTO tools (
                    slug, name, tagline, category, pricing, website_url,
                    monogram, accent_color, secondary_color, description,
                    best_for_json, utilization_steps_json, prompt_formula,
                    pro_tips_json, mistakes_to_avoid_json, sample_prompts_json,
                    difficulty, featured
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    name = excluded.name,
                    tagline = excluded.tagline,
                    category = excluded.category,
                    pricing = excluded.pricing,
                    website_url = excluded.website_url,
                    monogram = excluded.monogram,
                    accent_color = excluded.accent_color,
                    secondary_color = excluded.secondary_color,
                    description = excluded.description,
                    best_for_json = excluded.best_for_json,
                    utilization_steps_json = excluded.utilization_steps_json,
                    prompt_formula = excluded.prompt_formula,
                    pro_tips_json = excluded.pro_tips_json,
                    mistakes_to_avoid_json = excluded.mistakes_to_avoid_json,
                    sample_prompts_json = excluded.sample_prompts_json,
                    difficulty = excluded.difficulty,
                    featured = excluded.featured
                """,
                (
                    tool["slug"],
                    tool["name"],
                    tool["tagline"],
                    tool["category"],
                    tool["pricing"],
                    tool["website_url"],
                    tool["monogram"],
                    tool["accent_color"],
                    tool["secondary_color"],
                    tool["description"],
                    json.dumps(tool["best_for"], ensure_ascii=False),
                    json.dumps(tool["utilization_steps"], ensure_ascii=False),
                    tool["prompt_formula"],
                    json.dumps(tool["pro_tips"], ensure_ascii=False),
                    json.dumps(tool["mistakes_to_avoid"], ensure_ascii=False),
                    json.dumps(tool["sample_prompts"], ensure_ascii=False),
                    tool["difficulty"],
                    1 if tool.get("featured") else 0,
                ),
            )

        rows = conn.execute("SELECT id, slug FROM tools").fetchall()
        tool_map = {row["slug"]: row["id"] for row in rows}
        _seed_historical_activity(conn, tool_map)
