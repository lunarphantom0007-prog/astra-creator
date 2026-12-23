"""Reference-Reel analysis using Gemini's video understanding input."""
import base64
import json
import os
import tempfile
from pathlib import Path
import requests

MAX_REFERENCE_BYTES = 20 * 1024 * 1024


def analyze_reference_video(api_key, video_bytes, mime_type="video/mp4", model=None):
    """Analyze an uploaded short video and return a reusable, non-infringing style blueprint."""
    if not api_key:
        raise ValueError("Gemini API key is required.")
    if not video_bytes:
        raise ValueError("Upload a reference video first.")
    if len(video_bytes) > MAX_REFERENCE_BYTES:
        raise ValueError("Reference video is over 20 MB. Trim or compress it, then upload again.")
    if mime_type not in {"video/mp4", "video/quicktime", "video/webm", "video/mpeg"}:
        raise ValueError("Use an MP4, MOV, WebM or MPEG video.")
    from model_router import PROVIDERS
    chosen_model = model or os.getenv("ASTRA_REFERENCE_MODEL") or PROVIDERS["Gemini"]["default_model"]
    prompt = """You are ASTRA's short-form video reference analyst. Inspect this uploaded reel and return JSON only.
Analyze observable creative techniques, not the creator's identity. Do NOT reproduce the exact script, distinctive catchphrases, logos, watermarks, proprietary character designs, or copyrighted soundtrack. Extract transferable high-level techniques and propose an original implementation.
Return this exact JSON shape:
{
 "format_summary":"one paragraph",
 "hook_pattern":"how first 1-3 seconds win attention",
 "story_structure":["ordered beats"],
 "pacing_and_editing":{"average_shot_feel":"...","cut_rhythm":"...","transitions":"...","zoom_and_camera":"...","visual_change_frequency":"..."},
 "caption_design":{"font_feel":"...","placement":"...","colour_and_highlight":"...","words_per_card":"...","animation":"..."},
 "audio_design":{"music_mood":"...","energy_curve":"...","beat_and_cut_sync":"...","sound_effect_cues":["..."],"voiceover_delivery":"..."},
 "visual_style":{"palette":"...","composition":"...","backgrounds":"...","character_or_subject_continuity":"..."},
 "retention_devices":["..."],
 "ending_and_cta":"...",
 "original_reel_blueprint":[{"time_range":"approximate","visual":"new visual idea","voiceover_purpose":"...","caption":"...","edit_and_sound_cue":"..."}],
 "voice_direction_hindi":"Hindi storyteller delivery guidance: emotion, pace, pauses, emphasis, suspense and pronunciation",
 "music_search_brief":"describe a suitable royalty-cleared/original music bed; do not identify or reproduce protected audio",
 "adaptation_rules":["..."],
 "limitations":["anything unclear from the clip"]
}
Be precise about observable details. If timing cannot be measured, label it approximate. Avoid asserting exact BPM unless clearly measurable."""
    payload = {
      "contents": [{"role":"user","parts":[
        {"text":prompt},
        {"inline_data":{"mime_type":mime_type,"data":base64.b64encode(video_bytes).decode("ascii")}}
      ]}],
      "generationConfig":{"temperature":0.25,"maxOutputTokens":3500,"responseMimeType":"application/json"}
    }
    response=requests.post(
      f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent",
      headers={"x-goog-api-key":api_key,"Content-Type":"application/json"},
      json=payload,timeout=180)
    if response.status_code>=400:
        try: message=response.json().get("error",{}).get("message",response.text)
        except Exception: message=response.text
        raise RuntimeError(f"Gemini reference analysis ({response.status_code}): {message[:450]}")
    data=response.json()
    candidates=data.get("candidates") or []
    parts=(candidates[0].get("content") or {}).get("parts",[]) if candidates else []
    raw="\n".join(p.get("text","") for p in parts if p.get("text")).strip()
    if not raw:
        raise RuntimeError("Gemini returned no reference analysis. Check model access and quota.")
    from astra_agents import parse_json
    return parse_json(raw)



def download_public_reference(url):
    """Download a publicly accessible video with yt-dlp; never use login cookies or bypass access."""
    value=str(url or "").strip()
    from urllib.parse import urlparse
    parsed=urlparse(value)
    host=(parsed.hostname or "").lower()
    allowed=("instagram.com","facebook.com","fb.watch","youtube.com","youtu.be","tiktok.com","x.com","twitter.com","reddit.com","v.redd.it")
    if parsed.scheme!="https" or not any(host==domain or host.endswith("."+domain) for domain in allowed):
        raise ValueError("Use a public HTTPS link from Instagram, Facebook, YouTube, TikTok, X or Reddit. Otherwise upload the video file.")
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("URL analysis needs yt-dlp. Install requirements or upload the video file instead.") from exc
    with tempfile.TemporaryDirectory() as folder:
        options={
          "outtmpl":str(Path(folder)/"reference.%(ext)s"),
          "format":"best[filesize<20M][ext=mp4]/worst[ext=mp4]/best",
          "max_filesize":MAX_REFERENCE_BYTES,
          "noplaylist":True,
          "quiet":True,
          "no_warnings":True,
          "ignoreerrors":False,
          "retries":1,
          "socket_timeout":20,
        }
        try:
            with yt_dlp.YoutubeDL(options) as downloader:
                info=downloader.extract_info(value,download=True)
                path=Path(downloader.prepare_filename(info))
            if not path.exists():
                matches=list(Path(folder).glob("reference.*"))
                path=matches[0] if matches else None
            if not path or not path.exists():
                raise RuntimeError("No downloadable public video stream was found.")
            data=path.read_bytes()
            if not data or len(data)>MAX_REFERENCE_BYTES:
                raise ValueError("Downloaded video is empty or larger than 20 MB. Upload a shorter/compressed clip.")
            ext=path.suffix.lower()
            mime={".mp4":"video/mp4",".mov":"video/quicktime",".webm":"video/webm",".mpeg":"video/mpeg"}.get(ext)
            if not mime:
                raise ValueError("The downloaded video format is not supported. Upload an MP4 instead.")
            return data,mime
        except Exception as exc:
            if isinstance(exc,(ValueError,RuntimeError)):
                raise
            raise RuntimeError("Could not access this public video link. It may require login, be private, or block downloads. Upload the video file instead.") from exc

def reference_style_prompt(blueprint):
    """Compact style brief to inject into the creation pipeline."""
    if not isinstance(blueprint,dict) or not blueprint:
        return ""
    return json.dumps(blueprint,ensure_ascii=False,indent=2)[:12000]
