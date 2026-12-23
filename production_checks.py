"""Deterministic pre-export checks for an ASTRA short-form production."""
import re


def _words(text):
    return re.findall(r"[\w]+", str(text or ""), flags=re.UNICODE)


def validate_production(script, storyboard, images=None, sources=None,
                        commander_approved=False, video=None, approved_script=None):
    """Return actionable deterministic checks; this does not claim factual verification."""
    scenes = (storyboard or {}).get("scenes", [])
    images = images or []
    sources = sources or []
    checks = []

    def add(level, name, detail):
        checks.append({"level": level, "name": name, "detail": detail})

    script_words = _words(script)
    if len(script_words) < 80:
        add("warning", "Narration length", f"Only {len(script_words)} words detected; check whether the reel fills its selected duration.")
    elif len(script_words) > 330:
        add("warning", "Narration length", f"{len(script_words)} words detected; narration may be too dense for a short reel.")
    else:
        add("pass", "Narration length", f"{len(script_words)} words detected.")

    if not scenes:
        add("error", "Storyboard scenes", "No scenes found. Run the storyboard stage again.")
    else:
        add("pass", "Storyboard scenes", f"{len(scenes)} scenes available.")
        missing_visual = [str(i + 1) for i, scene in enumerate(scenes) if not scene.get("visual_prompt", "").strip()]
        missing_motion = [str(i + 1) for i, scene in enumerate(scenes) if not scene.get("motion_prompt", "").strip()]
        missing_voice = [str(i + 1) for i, scene in enumerate(scenes) if not scene.get("voiceover", "").strip()]
        if missing_voice:
            add("error", "Scene narration", "Missing voiceover in scene(s): " + ", ".join(missing_voice))
        else:
            add("pass", "Scene narration", "Every scene has narration.")
        if missing_visual:
            add("warning", "Visual prompts", "Missing image prompt in scene(s): " + ", ".join(missing_visual))
        else:
            add("pass", "Visual prompts", "Every scene has an image-generation prompt.")
        if missing_motion:
            add("warning", "Motion prompts", "Missing motion prompt in scene(s): " + ", ".join(missing_motion))
        else:
            add("pass", "Motion prompts", "Every scene has a motion direction.")

        scene_words = sum(len(_words(scene.get("voiceover", ""))) for scene in scenes)
        if script_words and scene_words:
            coverage = min(scene_words, len(script_words)) / max(scene_words, len(script_words))
            if coverage < 0.65:
                add("warning", "Script/storyboard alignment", f"Scene narration word count differs from edited script (approx. {coverage:.0%} alignment). Recheck scene coverage.")
            else:
                add("pass", "Script/storyboard alignment", "Scene narration length is broadly consistent with the edited script.")
        else:
            add("warning", "Script/storyboard alignment", "Could not compare script and scene narration.")

    valid_sources = [source for source in sources if str(source.get("href", "")).startswith(("https://", "http://"))]
    if not valid_sources:
        add("warning", "Research sources", "No usable source URLs attached. Verify key claims from reliable primary sources.")
    else:
        add("pass", "Research sources", f"{len(valid_sources)} source URL(s) attached; links still require manual verification.")

    if scenes:
        missing = [str(i + 1) for i in range(len(scenes)) if i >= len(images) or not images[i]]
        if missing:
            add("warning", "Scene visuals", "No image selected for scene(s): " + ", ".join(missing))
        else:
            add("pass", "Scene visuals", f"{len(scenes)} scene image(s) selected.")
    if images:
        no_license = [str(i + 1) for i, asset in enumerate(images) if asset and not asset.get("license")]
        if no_license:
            add("warning", "Image licensing", "License details missing for scene image(s): " + ", ".join(no_license) + ". Check each source page before use.")
        else:
            add("pass", "Image licensing", "License metadata is present for selected images; confirm attribution and permitted use on each source page.")

    approval_is_current = bool(commander_approved and (approved_script is None or approved_script == script))
    if approval_is_current:
        add("pass", "COMMANDER approval", "Human approval recorded for the current narration text.")
    else:
        detail = "Narration changed after approval. Review it and approve again." if commander_approved else "Review the script and COMMANDER report, then approve before rendering."
        add("error", "COMMANDER approval", detail)
    if video:
        add("pass", "Rendered MP4", "A rendered video is available.")
    else:
        add("warning", "Rendered MP4", "No MP4 has been rendered yet.")
    return checks
