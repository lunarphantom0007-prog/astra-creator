# ASTRA Creator Studio — test and deploy

## Fast local test (Windows)

1. Install Python 3.11.
2. Download/clone this repository.
3. Open a terminal in the repository folder.
4. Run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501).

The dashboard and CSV analytics can be explored without an AI key. To run the creative pipeline, add an API key for one supported provider in the sidebar. API access and billing are separate from ChatGPT/Claude consumer subscriptions.

## Docker

```bash
docker build -t astra-creator .
docker run --rm -p 8501:8501 astra-creator
```

Open http://localhost:8501. Add provider keys inside the app session or through your deployment's secret manager. Do not bake API keys into the Docker image.

## Try the social analytics learning loop

Open **Publishing & Analytics**, upload `sample_data/social_analytics_demo.csv`, click **Analyse uploaded performance**, then click **Ask AI Council to learn from these results** after connecting a provider.

The CSV is synthetic demo data, not real account performance. Upload an export from your own creator dashboard for useful recommendations.

## Streamlit Community Cloud

1. Open https://share.streamlit.io/ and sign in with GitHub.
2. Create an app from `lunarphantom0007-prog/astra-creator`, branch `main`, entry file `app.py`.
3. In the app's **Settings → Secrets**, add the key(s) you intend to use, for example:

```toml
GEMINI_API_KEY = "your-key"
OPENAI_API_KEY = "your-key"
ANTHROPIC_API_KEY = "your-key"
```

4. Save secrets and reboot the app.

You can also enter a key in the app sidebar for the current session. Never commit `.streamlit/secrets.toml` or expose keys in screenshots.

## What is and isn't live

- GitHub Actions runs compile/import/media smoke tests and offline unit tests on every push.
- The System Check page reports local runtime dependencies without exposing secrets.
- AI provider requests, video downloads, TTS, and social APIs require live external services and cannot be proven by offline CI.
- ASTRA does not auto-publish to Instagram, Facebook or YouTube. Uploads remain manual until official platform OAuth/API access is separately approved and configured.
- The current renderer assembles still images, captions, voiceover and camera motion. It is not a full AI character-animation generator.
