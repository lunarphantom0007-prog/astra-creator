# ASTRA Creator Studio

ASTRA is a Hindi-first short-form content production workspace.

## Current MVP

- A dashboard with a 12-role specialist roster and a central COMMANDER review gate.
- Optional Hindi script drafting with Google's Gemini API (bring your own API key; free-tier quotas and availability are controlled by Google).
- A manual script editor and approval checkbox.
- Hindi text-to-speech using gTTS.
- A simple 9:16 text-scene MP4 exporter.
- A publishing desk checklist.

## Important limitations

This is an early MVP, not yet a fully autonomous multi-agent system. The specialist names currently define workflow roles in the interface; independent agent execution, live trend research, fact-checking integrations, generated cinematic visuals, social account connections, automatic publishing and analytics ingestion are not implemented yet.

The video exporter creates a simple text-card reel with Hindi narration. It does not generate cinematic AI footage or original AI images. Free services can have quotas, rate limits, regional restrictions or change their terms.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Sign in to Streamlit Community Cloud with GitHub.
2. Create a new app and select this repository.
3. Set the main file path to `app.py`.
4. Deploy.

No API key is required to open the dashboard. A Gemini API key is optional for AI-assisted script drafting.
