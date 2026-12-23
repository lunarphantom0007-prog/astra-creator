import os
import re
import tempfile
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="ASTRA Creator Studio", page_icon="✦", layout="wide")

# ---- Visual system ----
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { --bg:#080b12; --panel:#111725; --line:#263247; --muted:#8b9ab2; --cyan:#73e0d2; --violet:#9b8cff; }
.stApp { background: radial-gradient(ellipse at 15% 0%, #17223a 0%, #080b12 46%); color:#eef3fb; font-family:'DM Sans',sans-serif; }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.04em; }
.block-container { padding-top:2rem; max-width:1440px; }
section[data-testid="stSidebar"] { background:#0d1320; border-right:1px solid var(--line); }
div[data-testid="stMetric"] { background:var(--panel); border:1px solid var(--line); padding:16px 18px; border-radius:16px; }
.stButton>button { border-radius:11px; border:1px solid #3a5268; background:linear-gradient(110deg,#7be2d5,#9b8cff); color:#081018; font-weight:700; min-height:2.7rem; }
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"] { background:#101827 !important; border-color:#2b3a50 !important; border-radius:10px !important; }
.ast-card { background:linear-gradient(145deg,#141d2c,#0e1420); border:1px solid #27364c; border-radius:18px; padding:18px; min-height:120px; }
.eyebrow { color:var(--cyan); font-size:11px; letter-spacing:.18em; font-weight:700; text-transform:uppercase; }
.muted { color:var(--muted); }
.agent { display:flex; justify-content:space-between; gap:10px; padding:10px 0; border-bottom:1px solid #202c3e; }
.pill { border:1px solid #34445b; color:#b8c8dc; padding:3px 8px; border-radius:30px; font-size:11px; white-space:nowrap; }
</style>
""", unsafe_allow_html=True)

AGENTS = [
    ("NOVA SCOUT", "Trend & topic discovery", "Finds promising subjects"),
    ("ECHO WATCH", "Audience & competitor signals", "Maps hooks and formats"),
    ("PULSE STRATEGIST", "Idea selection", "Scores ideas for the audience"),
    ("KATHA WRITER", "Hindi scriptwriting", "Creates the narration"),
    ("FRAME DIRECTOR", "Scene planning", "Breaks scripts into visual beats"),
    ("SUR VOICE", "Voice production", "Creates Hindi narration audio"),
    ("PIXEL MAKER", "Visual preparation", "Builds title and scene cards"),
    ("CUTMASTER", "Video assembly", "Exports vertical MP4"),
    ("SENTINEL QA", "Quality review", "Checks structure and obvious issues"),
    ("COMMANDER", "Chief editor", "Reviews and approves the package"),
    ("LAUNCHPAD", "Publishing desk", "Prepares platform-ready metadata"),
    ("ORBIT ANALYST", "Performance review", "Tracks results after publishing"),
]

def gemini_script(api_key, topic, style, duration, audience):
    import requests
    prompt = f"""Write a compelling Hindi short-video narration for an Indian audience.
Topic: {topic}
Style: {style}
Target duration: {duration} seconds
Audience: {audience}
Requirements: strong first-line hook, natural spoken Hindi, clear story flow, accurate cautious claims, no fabricated quotes or statistics, and a memorable ending. Return ONLY narration text, no headings, timestamps, camera directions, or markdown."""
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    response = requests.post(url, params={"key": api_key}, json={
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8, "maxOutputTokens": 1200}
    }, timeout=45)
    response.raise_for_status()
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()

def fallback_script(topic):
    return f"""क्या आपने कभी सोचा है कि {topic} के पीछे की असली कहानी क्या है?
कई बार किसी घटना या विचार की सबसे दिलचस्प बात वही होती है, जो पहली नज़र में दिखाई नहीं देती।
इसे समझने के लिए हमें इसके संदर्भ, इसके कारण और इससे मिलने वाली सीख—तीनों पर ध्यान देना होगा।
यही वजह है कि {topic} आज भी लोगों की जिज्ञासा जगाता है।
ऐसी कहानियाँ हमें सिर्फ जानकारी नहीं देतीं, बल्कि चीज़ों को नए नज़रिए से देखना भी सिखाती हैं।
आपकी राय में इस कहानी का सबसे दिलचस्प पहलू क्या है?"""

def split_scenes(script, max_scenes=7):
    chunks = [x.strip() for x in re.split(r'(?<=[।!?])\s+', script) if x.strip()]
    if len(chunks) <= max_scenes:
        return chunks
    size = (len(chunks) + max_scenes - 1) // max_scenes
    return [" ".join(chunks[i:i+size]) for i in range(0, len(chunks), size)]

def render_video(script, title):
    from gtts import gTTS
    from PIL import Image, ImageDraw, ImageFont
    from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

    scenes = split_scenes(script)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        audio_path = temp / "voice.mp3"
        gTTS(text=script, lang="hi", slow=False).save(str(audio_path))
        audio = AudioFileClip(str(audio_path))
        duration = max(audio.duration, 1)
        scene_duration = duration / max(len(scenes), 1)
        clips = []
        font_candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"
        ]
        font_path = next((p for p in font_candidates if os.path.exists(p)), None)
        for i, scene in enumerate(scenes):
            canvas = Image.new("RGB", (1080, 1920), (10, 16, 29))
            draw = ImageDraw.Draw(canvas)
            try:
                title_font = ImageFont.truetype(font_path, 54) if font_path else ImageFont.load_default()
                body_font = ImageFont.truetype(font_path, 48) if font_path else ImageFont.load_default()
            except Exception:
                title_font = body_font = ImageFont.load_default()
            draw.rounded_rectangle((70, 90, 1010, 1830), radius=42, outline=(55, 78, 105), width=4)
            draw.text((110, 150), "ASTRA  /  CREATOR STUDIO", font=title_font, fill=(115, 224, 210))
            draw.line((110, 260, 970, 260), fill=(65, 82, 112), width=3)
            draw.text((110, 360), title[:34], font=title_font, fill=(235, 240, 250))
            words = scene.split()
            lines, line = [], ""
            for word in words:
                test = (line + " " + word).strip()
                if draw.textbbox((0, 0), test, font=body_font)[2] > 820:
                    lines.append(line)
                    line = word
                else:
                    line = test
            if line:
                lines.append(line)
            y = 650
            for ln in lines[:12]:
                draw.text((110, y), ln, font=body_font, fill=(215, 225, 240))
                y += 78
            draw.text((110, 1690), f"SCENE {i+1:02d}  •  HINDI STORY", font=title_font, fill=(155, 169, 195))
            img_path = temp / f"scene_{i}.jpg"
            canvas.save(img_path, quality=92)
            clips.append(ImageClip(str(img_path)).set_duration(scene_duration))
        video = concatenate_videoclips(clips, method="compose").set_audio(audio)
        output_path = temp / "astra_reel.mp4"
        video.write_videofile(str(output_path), fps=24, codec="libx264", audio_codec="aac", logger=None)
        result = output_path.read_bytes()
        video.close()
        audio.close()
        for clip in clips:
            clip.close()
        return result

if "script" not in st.session_state:
    st.session_state.script = ""
if "video_bytes" not in st.session_state:
    st.session_state.video_bytes = None

with st.sidebar:
    st.markdown("## ✦ ASTRA")
    st.caption("CREATOR STUDIO  /  MVP")
    page = st.radio("WORKSPACE", ["Command Center", "Create a Reel", "Agent Network", "Publishing Desk"])
    st.divider()
    st.markdown("**System mode**")
    st.markdown('<span class="pill">LOCAL WORKFLOW</span> <span class="pill">HUMAN APPROVAL</span>', unsafe_allow_html=True)
    st.caption("Free-tier tools can have usage limits.")

if page == "Command Center":
    st.markdown('<div class="eyebrow">AUTONOMOUS CREATOR WORKFLOW</div>', unsafe_allow_html=True)
    st.title("Your content command center.")
    st.markdown('<p class="muted">One workspace to shape an idea, write a Hindi story, produce narration and assemble a vertical reel.</p>', unsafe_allow_html=True)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Specialist roles", "12")
    c2.metric("Current pipeline", "MVP")
    c3.metric("Export format", "9:16 MP4")
    c4.metric("Publishing", "Manual")
    st.write("")
    left,right = st.columns([1.35,1])
    with left:
        st.markdown('<div class="ast-card"><div class="eyebrow">COMMANDER BRIEF</div><h3>From idea to ready-to-review reel</h3><p class="muted">Create a script, generate Hindi voiceover and assemble a simple text-scene video. COMMANDER is the review gate before anything is published.</p></div>', unsafe_allow_html=True)
        st.markdown("### Start a production")
        topic = st.text_input("What should the next reel be about?", placeholder="e.g. The forgotten story of Nalanda")
        if st.button("Open reel studio", use_container_width=True):
            st.session_state.topic = topic
            st.session_state.page_jump = True
            st.info("Open **Create a Reel** from the left menu to continue.")
    with right:
        st.markdown("### Pipeline")
        for name, role, desc in AGENTS[:6]:
            st.markdown(f'<div class="agent"><div><b>{name}</b><br><span class="muted">{role}</span></div><span class="pill">ROLE READY</span></div>', unsafe_allow_html=True)
        st.caption("The specialist roster is defined; real multi-agent automation and live research integrations are future build stages.")

elif page == "Create a Reel":
    st.markdown('<div class="eyebrow">PRODUCTION WORKSPACE</div>', unsafe_allow_html=True)
    st.title("Create your next reel")
    st.caption("Hindi-first • 60–90 seconds • vertical 9:16")
    with st.form("reel_form"):
        topic = st.text_input("Topic / story", value=st.session_state.get("topic",""), placeholder="e.g. Why the Konark wheel is so remarkable")
        a,b = st.columns(2)
        with a:
            style = st.selectbox("Story style", ["Mystery & curiosity", "Indian history", "Mythology", "Business & money", "Facts & explainers"])
            duration = st.select_slider("Target duration", options=[45,60,75,90], value=75)
        with b:
            audience = st.selectbox("Audience", ["Indian audience, 18–45", "Indian audience, 35+", "Students & curious learners"])
            api_key = st.text_input("Gemini API key (optional)", type="password", help="Use your own Google AI Studio key. Free-tier limits and availability are controlled by Google.")
        submitted = st.form_submit_button("Generate Hindi script", use_container_width=True)
    if submitted:
        if not topic.strip():
            st.error("Pehle topic likho.")
        else:
            with st.spinner("KATHA WRITER is drafting. COMMANDER review is next..."):
                try:
                    st.session_state.script = gemini_script(api_key.strip(), topic, style, duration, audience) if api_key.strip() else fallback_script(topic)
                    st.session_state.video_bytes = None
                    st.success("Script ready. Check it, edit if needed, then create the reel.")
                except Exception as e:
                    st.error(f"Script generation failed: {e}")
    if st.session_state.script:
        st.markdown("### Script editor")
        st.session_state.script = st.text_area("Hindi narration", value=st.session_state.script, height=280)
        st.markdown("### COMMANDER review")
        approved = st.checkbox("I have reviewed this script and approve it for video assembly.")
        if st.button("Build vertical reel", disabled=not approved, use_container_width=True):
            try:
                with st.spinner("SUR VOICE + CUTMASTER are assembling your reel..."):
                    st.session_state.video_bytes = render_video(st.session_state.script, st.session_state.get("topic","ASTRA Reel"))
                st.success("Video assembled. Preview and download below.")
            except Exception as e:
                st.error(f"Video creation failed: {e}. Try a shorter script or redeploy the app.")
        if st.session_state.video_bytes:
            st.video(st.session_state.video_bytes)
            st.download_button("Download MP4", data=st.session_state.video_bytes, file_name="astra_reel.mp4", mime="video/mp4", use_container_width=True)

elif page == "Agent Network":
    st.markdown('<div class="eyebrow">SPECIALIST NETWORK</div>', unsafe_allow_html=True)
    st.title("12 roles. One COMMANDER.")
    st.caption("This first release defines the team and workflow. These are role modules, not yet independently running AI agents.")
    for i in range(0, len(AGENTS), 3):
        cols = st.columns(3)
        for col, item in zip(cols, AGENTS[i:i+3]):
            name, role, desc = item
            with col:
                st.markdown(f'<div class="ast-card"><div class="eyebrow">SPECIALIST {i + 1}</div><h3>{name}</h3><b>{role}</b><p class="muted">{desc}</p><span class="pill">WORKFLOW ROLE</span></div>', unsafe_allow_html=True)
        st.write("")
    st.info("COMMANDER is the approval authority. Automatic agent-to-agent task execution, web research and persistent memory are planned for later stages.")

else:
    st.markdown('<div class="eyebrow">DISTRIBUTION</div>', unsafe_allow_html=True)
    st.title("Publishing desk")
    st.markdown("### Platform checklist")
    for item in ["YouTube Shorts — title, description and hashtags", "Instagram Reels — caption and cover", "Facebook Reels — caption and audience"]:
        st.checkbox(item, value=False, disabled=True)
    st.warning("Direct publishing is not connected in this MVP. Nothing is posted automatically. Review and upload the exported MP4 manually.")
    st.markdown("### Next integrations")
    st.write("- YouTube Data API (OAuth and channel permissions)")
    st.write("- Meta publishing API (eligible Facebook Pages / Instagram professional accounts)")
    st.write("- Analytics ingestion and ORBIT performance reports")

st.divider()
st.caption("ASTRA Creator Studio • Early MVP • Free services may have quotas, availability limits or usage restrictions.")
