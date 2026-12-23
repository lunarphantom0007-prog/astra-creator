"""Keep edited narration and scene cards synchronized without another AI request."""
import re


def sync_storyboard_narration(storyboard, script):
    """Redistribute the edited script across existing scene slots, preserving visual metadata."""
    text = re.sub(r"\s+", " ", str(script or "").strip())
    if not text:
        return {"scenes": []}
    original = (storyboard or {}).get("scenes", []) if isinstance(storyboard, dict) else []
    scenes = [dict(scene) for scene in original if isinstance(scene, dict)]
    if not scenes:
        scenes = [{}]
    sentences = [part.strip() for part in re.split(r"(?<=[।.!?])\s+", text) if part.strip()]
    if not sentences:
        sentences = [text]
    count = min(len(scenes), len(sentences))
    scenes = scenes[:count]
    groups = []
    cursor = 0
    for index in range(count):
        remaining_groups = count - index
        remaining_sentences = len(sentences) - cursor
        if remaining_groups == 1:
            take = remaining_sentences
        else:
            remaining_words = sum(max(len(s.split()), 1) for s in sentences[cursor:])
            target = remaining_words / remaining_groups
            take = 1
            current = max(len(sentences[cursor].split()), 1)
            while cursor + take < len(sentences) - (remaining_groups - 1):
                next_words = max(len(sentences[cursor + take].split()), 1)
                if abs(current + next_words - target) > abs(current - target):
                    break
                current += next_words
                take += 1
        groups.append(" ".join(sentences[cursor:cursor + take]))
        cursor += take
    for scene, narration in zip(scenes, groups):
        scene["voiceover"] = narration
    return {"scenes": scenes}
