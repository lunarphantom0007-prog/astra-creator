# ASTRA Creator Studio

A free-first Hindi short-form content workflow for research, story development, narration, storyboard planning, video assembly and publishing preparation.

## Implemented in this build

- 12 named workflow roles: 10 sequential AI text stages through a provider-neutral gateway plus local visual planning and media assembly operations.
- AI Model Hub: choose Gemini, OpenAI/ChatGPT, Claude (Anthropic), DeepSeek, Groq, OpenRouter or Mistral, then select an available model from the built-in list. Multi-AI Council mode sends each creative/review stage to up to three connected providers in parallel and keeps their opinions labelled for comparison. JSON-structured storyboard/topic selection stays on the primary model. Each provider uses its official API and its own key; no model weights or proprietary systems are copied.
- Live Google Trends India RSS discovery plus niche-specific DuckDuckGo search with a Wikipedia API fallback.
- Research brief, audience insight, angle selection and Hindi narration.
- JSON storyboard with Commons search terms plus consistent 2D illustration and image-to-video motion prompts for downstream animation tools.
- QA report and COMMANDER approval gate.
- Wikimedia Commons image discovery with source-page/license metadata.
- Quick Start discovers topics, researches, writes the script, creates a storyboard and finds scene visuals. The user reviews COMMANDER before rendering a 1080×1920 MP4 with Hindi gTTS and subtle Ken Burns zoom motion.
- Reusable Hindi TTS voiceover MP3 export; the same generated audio is reused in the rendered MP4.
- Neural Indian Hindi storyteller voice choices (Madhur male and Swara female), with standard Hindi TTS fallback when the neural service is unavailable.
- Automatically generated original ambient background score with subtle transition swells; the music is mixed beneath the narration and exported separately.
- SRT subtitle export aligned to the measured narration duration when available.
- Vertical 1080×1920 cover-thumbnail generation and JPG export.
- Platform captions, hashtags and analytics measurement plan.
- Social performance learning loop: upload an Instagram/Facebook/YouTube analytics CSV (up to 5 MB), calculate engagement/share/save rates, average watch time, retention and top posts locally, ask the connected AI model team for evidence-aware growth experiments, and feed those learnings into future scripts and social plans. CSV data is session-only; no live account access is claimed.
- Runtime System Check page with dependency/key-presence diagnostics and an in-app offline unit-test runner; synthetic sample analytics CSV for safe first-run testing.
- Dockerfile with a non-root runtime user and health check.
- Downloadable ZIP production pack with script, storyboard, research, QA, captions, sources, Hindi voiceover MP3, selected Commons scene images when available, rendered MP4 and cover thumbnail.
- Deterministic pre-export checks for narration length, storyboard completeness/alignment, source links, scene visuals, image-license metadata, COMMANDER approval and rendered output. Results are included in the ZIP.
- Editing narration in either the Pipeline or Video Studio automatically redistributes the new text across the existing scene cards while preserving each scene's visual and motion prompts.
- Reference Reel Lab: upload an MP4/MOV/WebM clip or provide a publicly accessible video URL; Gemini analyzes hook structure, editing rhythm, captions, audio mood, storyteller delivery, visual language and retention devices, then applies a high-level original style blueprint to the next pipeline run.
- Defensive storyboard parsing/normalization, tested scene-to-audio timing allocation and tested Google Trends RSS parsing.

## Free-tier requirements

The app itself is open-source. To run AI agent calls, choose a provider and provide that provider's API key in the sidebar. ASTRA includes model choices for Gemini, OpenAI/ChatGPT, Claude, DeepSeek, Groq, OpenRouter and Mistral. Provider access, free tiers, pricing, rate limits, model availability and quotas are controlled by each vendor; there is no promise of unlimited free usage. Reference video analysis currently uses Gemini and therefore needs a Gemini API key. Public search, Wikimedia Commons and TTS are external services and may be rate-limited or unavailable.

## Test and deploy

See [TEST_AND_DEPLOY.md](TEST_AND_DEPLOY.md) for Windows setup, local testing, Docker deployment, synthetic CSV test data, and Streamlit Community Cloud instructions. A `System Check` page is included in the app for runtime diagnostics and running the offline unit suite.

A Dockerfile is included for container deployment; do not bake API keys into the image.

## Deploy free on Streamlit Community Cloud

[Open Streamlit Community Cloud](https://share.streamlit.io/) — sign in with GitHub, choose **Create app**, select this repository (`lunarphantom0007-prog/astra-creator`), branch `main`, and file path `app.py`, then deploy. The dashboard loads without an API key. Add the selected provider's API key in Streamlit app secrets (using that provider's environment-variable name) or enter it in the sidebar to run the AI stages. Streamlit Community Cloud controls availability, sleep and resource limits.

## Honest limitations

This is an orchestrated workflow using the selected provider/model for 11 sequential text stages, not 12 separately trained models or autonomous background agents. The app connects to official provider APIs; it does not clone, reproduce or bundle ChatGPT, Claude or other proprietary model weights. Multi-AI Council requires separate provider keys, makes multiple API calls per stage, and respects each provider's billing, rate limits, quotas and outages; it cannot grant unlimited use or bypass limits. The social growth agent prepares platform-specific copy, a 7-day idea calendar, community prompts and measurement experiments. The CSV learning loop is manual-upload and session-only; it does not automatically fetch private account analytics. Direct social publishing still requires official platform OAuth/API approval and user authorization. Pixel Maker and Cutmaster are local visual-planning and media-assembly operations, not separate Gemini calls. Research snippets are leads and do not constitute independent fact verification. Image results are discovered from Wikimedia Commons; check the source page and license before use. The video uses still images/text cards plus Hindi TTS and subtle Ken Burns camera motion; it is not generated cinematic footage or true character animation. Reference Reel Lab analyzes public/uploaded reference clips but does not download private or login-gated content, clone a creator's voice, or reuse copyrighted music. Use licensed or original audio. Direct Instagram, Facebook and YouTube publishing is not connected; upload manually after approval.

## Local run

```bash
pip install -r requirements.txt
streamlit run app.py
```


### Hindi subtitle export
Video Studio can export scene-based Hindi captions as an `.srt` file, and the same subtitle file is included in the downloadable production ZIP. Captions follow the latest edited narration text. When a generated Hindi MP3 is available, SRT cue timing is scaled to its measured duration; individual sentence timing remains approximate, so review it against the final voice track before publishing.
