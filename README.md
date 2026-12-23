# ASTRA Creator Studio

A free-first Hindi short-form content workflow for research, story development, narration, storyboard planning, video assembly and publishing preparation.

## Implemented in this build

- 12 named specialist roles coordinated through a sequential Gemini prompt pipeline.
- Public-web discovery via DuckDuckGo search with a Wikipedia API fallback.
- Research brief, audience insight, angle selection and Hindi narration.
- JSON storyboard with per-scene visual search terms.
- QA report and COMMANDER approval gate.
- Wikimedia Commons image discovery with source-page/license metadata.
- Hindi gTTS voiceover and 1080×1920 MP4 export.
- Platform captions, hashtags and analytics measurement plan.

## Free-tier requirements

The app itself is open-source. To run AI agent calls, provide a Google Gemini API key in the sidebar. Google controls free-tier eligibility, rate limits, model availability and quotas. Public search, Wikimedia Commons and gTTS are external services and may be rate-limited or unavailable. There is no promise of unlimited free usage.

## Deploy

1. Open Streamlit Community Cloud and sign in with GitHub.
2. Create an app from this repository, branch `main`, main file `app.py`.
3. Deploy. No secrets are needed to load the dashboard; add your Gemini key in the app sidebar to run AI stages.

## Honest limitations

This is an orchestrated workflow using one Gemini model for different specialist roles, not 12 separately trained models or autonomous background agents. Research snippets are leads and do not constitute independent fact verification. Image results are discovered from Wikimedia Commons; check the source page and license before use. The video uses still images/text cards plus Hindi TTS, not generated cinematic footage. Direct Instagram, Facebook and YouTube publishing is not connected; upload manually after approval.

## Local run

```bash
pip install -r requirements.txt
streamlit run app.py
```
