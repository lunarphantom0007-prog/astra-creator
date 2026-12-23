"""Hindi TTS, Wikimedia Commons image discovery and vertical MP4 rendering."""
import os, re, tempfile, html
from pathlib import Path
import requests

def find_images(query, limit=5):
    params={"action":"query","generator":"search","gsrsearch":f"filetype:bitmap {query}",
      "gsrnamespace":6,"gsrlimit":limit,"prop":"imageinfo","iiprop":"url|extmetadata",
      "iiurlwidth":1200,"format":"json"}
    try:
        r=requests.get("https://commons.wikimedia.org/w/api.php",params=params,
          headers={"User-Agent":"ASTRA-Creator-Studio/0.4 (image discovery)"},timeout=20)
        r.raise_for_status()
        pages=r.json().get("query",{}).get("pages",{})
        found=[]
        for p in pages.values():
            info=(p.get("imageinfo") or [{}])[0]; meta=info.get("extmetadata",{})
            raw_license=(meta.get("LicenseShortName") or {}).get("value","Check source page")
            raw_artist=(meta.get("Artist") or {}).get("value","")
            license_name=html.unescape(re.sub(r"<[^>]+>"," ",str(raw_license))).strip()
            artist=html.unescape(re.sub(r"<[^>]+>"," ",str(raw_artist))).strip()
            found.append({"title":p.get("title","Image"),"url":info.get("thumburl") or info.get("url",""),
              "page":info.get("descriptionurl","https://commons.wikimedia.org/"),
              "license":license_name or "Check source page","artist":artist})
        return found
    except Exception: return []

def allocate_scene_durations(total_duration, scenes):
    """Allocate the full narration duration in proportion to scene word counts."""
    if not scenes:
        return []
    total=max(float(total_duration),0.1)
    weights=[max(len(str(scene.get("voiceover","")).split()),1) for scene in scenes]
    weight_total=sum(weights)
    durations=[total*(weight/weight_total) for weight in weights]
    # Correct floating-point drift so the final cut ends exactly with the narration.
    durations[-1]=max(total-sum(durations[:-1]),0.001)
    return durations

def _font(size):
    from PIL import ImageFont
    candidates=["/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
      "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf",
      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in candidates:
        if os.path.exists(p):
            try: return ImageFont.truetype(p,size)
            except Exception: pass
    try:
        p=Path(tempfile.gettempdir())/"NotoSansDevanagari-Regular.ttf"
        if not p.exists():
            u="https://github.com/google/fonts/raw/main/ofl/notosansdevanagari/NotoSansDevanagari%5Bwght%5D.ttf"
            r=requests.get(u,timeout=25); r.raise_for_status(); p.write_bytes(r.content)
        return ImageFont.truetype(str(p),size)
    except Exception: return ImageFont.load_default()

def _wrap(draw, txt, font, width):
    words=txt.split(); lines=[]; line=""
    for w in words:
        test=(line+" "+w).strip()
        if draw.textbbox((0,0),test,font=font)[2]>width and line:
            lines.append(line); line=w
        else: line=test
    if line: lines.append(line)
    return lines


def make_voiceover_mp3(script, voice="hi-IN-MadhurNeural", rate="-8%", pitch="-2Hz"):
    """Generate a reusable Hindi neural storyteller MP3, with gTTS fallback."""
    text=str(script or "").strip()
    if not text:
        raise ValueError("Narration is empty.")
    from io import BytesIO
    try:
        import asyncio
        import edge_tts
        async def synthesize():
            communicate=edge_tts.Communicate(text=text,voice=voice,rate=rate,pitch=pitch)
            output=BytesIO()
            async for chunk in communicate.stream():
                if chunk.get("type")=="audio":
                    output.write(chunk["data"])
            return output.getvalue()
        data=asyncio.run(synthesize())
        if data:
            return data
    except Exception:
        pass
    from gtts import gTTS
    output=BytesIO()
    gTTS(text=text,lang="hi",slow=False).write_to_fp(output)
    data=output.getvalue()
    if not data:
        raise RuntimeError("Hindi text-to-speech returned an empty audio file.")
    return data


def make_original_music_bed(duration, mood="cinematic mystery", scene_count=7):
    """Synthesize a royalty-safe original ambient bed and subtle transition whooshes."""
    import io, wave
    import numpy as np
    seconds=max(float(duration),1.0)
    sample_rate=22050
    count=int(seconds*sample_rate)
    t=np.arange(count,dtype=np.float32)/sample_rate
    mood_text=str(mood or "").lower()
    if any(word in mood_text for word in ("devotional","spiritual","sacred")):
        notes=[110.0,164.81,220.0,329.63]
    elif any(word in mood_text for word in ("uplift","hope","inspiring","victory")):
        notes=[130.81,164.81,196.0,261.63]
    elif any(word in mood_text for word in ("emotional","sad","reflective")):
        notes=[110.0,130.81,164.81,196.0]
    else:
        notes=[73.42,110.0,146.83,220.0]
    bed=np.zeros(count,dtype=np.float32)
    for index,freq in enumerate(notes):
        slow=0.62+0.24*np.sin(2*np.pi*(0.025+index*0.006)*t+index*1.3)
        bed+=(0.10/(index+1)**0.45)*np.sin(2*np.pi*freq*t+0.08*np.sin(2*np.pi*0.07*t))*slow
        bed+=(0.025/(index+1))*np.sin(2*np.pi*freq*2.01*t)
    # Gentle low-frequency pulse to create forward movement without competing with speech.
    beat_period=1.8 if any(w in mood_text for w in ("suspense","mystery","tense")) else 2.4
    for start in np.arange(0,seconds,beat_period):
        left=int(start*sample_rate)
        length=min(int(0.34*sample_rate),count-left)
        if length>0:
            pulse_t=np.arange(length,dtype=np.float32)/sample_rate
            envelope=np.exp(-pulse_t*9)
            bed[left:left+length]+=0.12*np.sin(2*np.pi*55*pulse_t)*envelope
    # Soft original transition swells at scene boundaries.
    transitions=max(int(scene_count),1)
    for scene in range(1,transitions):
        start=seconds*scene/transitions
        left=max(int((start-0.22)*sample_rate),0)
        length=min(int(0.5*sample_rate),count-left)
        if length>0:
            swell_t=np.arange(length,dtype=np.float32)/sample_rate
            envelope=np.sin(np.pi*np.clip(swell_t/0.5,0,1))**2
            noise=np.sin(2*np.pi*(180+420*swell_t)*swell_t)
            bed[left:left+length]+=0.025*noise*envelope
    fade=min(int(1.2*sample_rate),count//3)
    if fade>0:
        bed[:fade]*=np.linspace(0,1,fade,dtype=np.float32)
        bed[-fade:]*=np.linspace(1,0,fade,dtype=np.float32)
    peak=float(np.max(np.abs(bed))) if count else 1.0
    bed=np.clip(bed/(max(peak,0.001))*0.72,-1,1)
    pcm=(bed*32767).astype("<i2")
    output=io.BytesIO()
    with wave.open(output,"wb") as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())
    return output.getvalue()


def audio_duration_seconds(audio_bytes):
    """Read the exact duration of a generated audio file using MoviePy/FFmpeg."""
    from moviepy.editor import AudioFileClip
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"voiceover.mp3"
        path.write_bytes(audio_bytes)
        clip=AudioFileClip(str(path))
        try:
            return float(clip.duration)
        finally:
            clip.close()


def ken_burns_scale(elapsed, duration, zoom=0.045):
    """Return a subtle deterministic zoom factor for a still-image scene."""
    span=max(float(duration),0.001)
    progress=min(max(float(elapsed)/span,0.0),1.0)
    return 1.0 + max(0.0,min(float(zoom),0.12))*progress

def make_reel(script, title, storyboard, image_assets, voice_direction="", voiceover_audio=None, background_music=None, reference_style=None):
    if not str(script).strip():
        raise ValueError("Narration is empty. Generate or enter a script before rendering.")
    from PIL import Image, ImageDraw, ImageFilter
    from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
    scenes=storyboard.get("scenes",[]) if isinstance(storyboard,dict) else []
    if not scenes:
        scenes=[{"voiceover":s,"visual_query":title,"on_screen_text":""}
          for s in re.split(r"(?<=[।!?])\s+",script) if s.strip()]
    if not scenes:
        raise ValueError("No storyboard scenes are available to render.")
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); audio_path=root/"voice.mp3"
        audio_path.write_bytes(voiceover_audio if voiceover_audio else make_voiceover_mp3(script))
        audio=AudioFileClip(str(audio_path))
        total=max(audio.duration,0.1)
        music_path=root/"original_music.wav"
        if background_music is None:
            background_music=make_original_music_bed(total,scene_count=len(scenes))
        music_path.write_bytes(background_music)
        music=AudioFileClip(str(music_path)).volumex(0.13).set_duration(total)
        from moviepy.audio.AudioClip import CompositeAudioClip
        mixed_audio=CompositeAudioClip([audio,music]).set_duration(total)
        scene_durations=allocate_scene_durations(total,scenes)
        clips=[]; font=_font(48); small=_font(30); title_font=_font(58)
        reference_style=reference_style if isinstance(reference_style,dict) else {}
        caption_design=reference_style.get("caption_design",{}) if isinstance(reference_style.get("caption_design",{}),dict) else {}
        visual_style=reference_style.get("visual_style",{}) if isinstance(reference_style.get("visual_style",{}),dict) else {}
        colour_hint=(str(caption_design.get("colour_and_highlight",""))+" "+str(visual_style.get("palette",""))).lower()
        accent=(255,220,75) if "yellow" in colour_hint or "gold" in colour_hint else (255,105,105) if "red" in colour_hint else (120,210,255) if "blue" in colour_hint else (115,224,210)
        caption_position=str(caption_design.get("placement","")).lower()
        if "top" in caption_position:
            text_y=420
        elif "center" in caption_position or "middle" in caption_position:
            text_y=850
        else:
            text_y=1160
        for i,scene in enumerate(scenes):
            canvas=Image.new("RGB",(1080,1920),(9,14,26))
            draw=ImageDraw.Draw(canvas)
            asset=image_assets[i] if i<len(image_assets) else None
            if asset and asset.get("url"):
                try:
                    from io import BytesIO
                    rr=requests.get(asset["url"],timeout=20); rr.raise_for_status()
                    bg=Image.open(BytesIO(rr.content)).convert("RGB")
                    ratio=max(1080/bg.width,1920/bg.height)
                    bg=bg.resize((int(bg.width*ratio),int(bg.height*ratio)))
                    x=(bg.width-1080)//2; y=(bg.height-1920)//2
                    bg=bg.crop((x,y,x+1080,y+1920)).filter(ImageFilter.GaussianBlur(1))
                    canvas.paste(bg)
                    shade=Image.new("RGBA",(1080,1920),(0,0,0,125)); canvas=Image.alpha_composite(canvas.convert("RGBA"),shade).convert("RGB")
                    draw=ImageDraw.Draw(canvas)
                except Exception: pass
            draw.rounded_rectangle((55,65,1025,1855),radius=38,outline=accent,width=3)
            draw.text((100,115),"ASTRA  •  CREATOR STUDIO",font=small,fill=(115,224,210))
            draw.line((100,180,980,180),fill=(100,125,155),width=2)
            if i==0:
                for j,line in enumerate(_wrap(draw,title,title_font,850)[:2]):
                    draw.text((100,300+j*82),line,font=title_font,fill=(255,255,255),stroke_width=2,stroke_fill=(10,12,18))
            body=scene.get("voiceover","")
            onscreen=scene.get("on_screen_text","")
            if onscreen:
                draw.rounded_rectangle((90,620,990,770),radius=24,fill=(12,24,39))
                for j,line in enumerate(_wrap(draw,onscreen,title_font,820)[:2]):
                    draw.text((125,650+j*70),line,font=title_font,fill=accent)
            lines=_wrap(draw,body,font,840)
            y=text_y if onscreen else max(text_y-130,500)
            for line in lines[:9]:
                draw.text((110,y),line,font=font,fill=(250,250,250),stroke_width=1,stroke_fill=(5,8,14)); y+=76
            draw.text((100,1740),f"STORY  {i+1:02d} / {len(scenes):02d}",font=small,fill=(210,220,235))
            p=root/f"scene_{i:02d}.jpg"; canvas.save(p,quality=90)
            scene_duration=scene_durations[i]
            still=ImageClip(str(p)).set_duration(scene_duration)
            # Gentle Ken Burns zoom keeps still-image reels from feeling static.
            animated=still.resize(lambda t,d=scene_duration: ken_burns_scale(t,d))
            animated=animated.crop(x_center=animated.w/2,y_center=animated.h/2,width=1080,height=1920)
            clips.append(animated)
        video=concatenate_videoclips(clips,method="compose").set_audio(mixed_audio)
        out=root/"astra_reel.mp4"
        video.write_videofile(str(out),fps=24,codec="libx264",audio_codec="aac",logger=None)
        data=out.read_bytes()
        video.close(); mixed_audio.close(); music.close(); audio.close()
        for c in clips: c.close()
        return data


def build_srt_captions(storyboard, words_per_minute=145, script=None, total_duration=None):
    """Build SRT captions; use exact audio duration when it is available."""
    if script is not None:
        narration=str(script).strip()
        scenes=[{"voiceover":part.strip()} for part in re.split(r"(?<=[।.!?])\s+",narration) if part.strip()]
    else:
        scenes=storyboard.get("scenes",[]) if isinstance(storyboard,dict) else []
        scenes=[s for s in scenes if isinstance(s,dict) and str(s.get("voiceover","")).strip()]
    if not scenes:
        return ""
    wpm=max(int(words_per_minute),80)
    def stamp(seconds):
        ms=max(0,int(round(seconds*1000)))
        hours,ms=divmod(ms,3600000)
        minutes,ms=divmod(ms,60000)
        seconds,ms=divmod(ms,1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{ms:03d}"
    parts=[]
    for scene in scenes:
        text=str(scene.get("voiceover","")).strip()
        sentences=re.split(r"(?<=[।!?])\s+",text)
        parts.extend(part.strip() for part in sentences if part.strip())
    if not parts:
        return ""
    weights=[max(len(part.split()),1) for part in parts]
    if total_duration is not None and float(total_duration)>0:
        duration=float(total_duration)
        durations=[duration*weight/sum(weights) for weight in weights]
        durations[-1]=max(duration-sum(durations[:-1]),0.001)
    else:
        durations=[max(weight*60/wpm,1.0) for weight in weights]
    chunks=[]
    cursor=0.0
    for part,part_duration in zip(parts,durations):
        chunks.append(f"{len(chunks)+1}\n{stamp(cursor)} --> {stamp(cursor+part_duration)}\n{part}")
        cursor+=part_duration
    return "\n\n".join(chunks)+"\n"


def make_thumbnail(title, image_asset=None):
    """Create a vertical 1080x1920 cover image using an optional Commons visual."""
    from PIL import Image, ImageDraw, ImageFilter
    from io import BytesIO
    canvas=Image.new("RGB",(1080,1920),(10,17,31))
    if image_asset and image_asset.get("url"):
        try:
            response=requests.get(image_asset["url"],timeout=20)
            response.raise_for_status()
            bg=Image.open(BytesIO(response.content)).convert("RGB")
            scale=max(1080/bg.width,1920/bg.height)
            bg=bg.resize((int(bg.width*scale),int(bg.height*scale)))
            left=(bg.width-1080)//2; top=(bg.height-1920)//2
            canvas=bg.crop((left,top,left+1080,top+1920)).filter(ImageFilter.GaussianBlur(1))
        except Exception:
            pass
    overlay=Image.new("RGBA",(1080,1920),(4,9,18,135))
    canvas=Image.alpha_composite(canvas.convert("RGBA"),overlay).convert("RGB")
    draw=ImageDraw.Draw(canvas)
    draw.rounded_rectangle((62,75,1018,1845),radius=42,outline=(118,227,212),width=4)
    draw.rounded_rectangle((100,230,580,310),radius=28,fill=(118,227,212))
    draw.text((135,248),"ASTRA  •  STORY",font=_font(32),fill=(5,18,28))
    font=_font(82)
    lines=_wrap(draw,str(title or "एक अनसुनी कहानी"),font,850)
    y=650
    for line in lines[:5]:
        draw.text((105,y),line,font=font,fill=(255,255,255),stroke_width=3,stroke_fill=(5,9,16))
        y+=112
    draw.line((105,1460,975,1460),fill=(118,227,212),width=5)
    draw.text((105,1505),"इतिहास • रहस्य • अनकही कहानियाँ",font=_font(34),fill=(220,232,244))
    output=BytesIO()
    canvas.save(output,format="JPEG",quality=92,optimize=True)
    return output.getvalue()
