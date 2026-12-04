"""Short-reel planning guardrails shared by AI and template mode."""
import re
from pathlib import Path

VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}

def is_end_card(name):
    return Path(name).suffix.lower() not in VIDEO and bool(re.search(
        r"(?:^|[\W_])(?:end[\W_]*card|outro|closing[\W_]*card|end[\W_]*slate)(?:$|[\W_])",
        Path(name).stem, re.I,
    ))

def split_media(paths, explicit=""):
    named_cards = [p for p in paths if is_end_card(p)]
    card = next((p for p in paths if Path(p).name == explicit), None)
    if not card:
        card = next(iter(named_cards), None)
    return [p for p in paths if p != card and p not in named_cards], card

def tight_copy(text, limit):
    return " ".join(str(text or "").split()[:limit]).strip(" ,:;—-").strip()

def draft_plan(brief, paths, brand):
    """Deliberately modest template; narrative text only, never meta instructions."""
    # A question supplied as an audience-facing hook is preserved.
    questions = re.findall(r"(?:^|[.:!?]\s+)([^.!?:]{8,100}\?)", brief.strip())
    hook = next((tight_copy(q, 12) for q in questions
                 if len(q.split()) <= 12 and not re.match(r"^(could|can|would) you\b", q, re.I)), "")
    if not hook:
        hook = "What comes next?"
    if paths:
        title = tight_copy(hook, 12)
    else:
        title = tight_copy(brand.get("channel_name") or "Brand reveal", 8)
    # Prefer short user-provided audience-facing sentences; discard instructions.
    beats = []
    for part in re.split(r"[.!?;]+", brief):
        part = part.strip()
        if not part or not 3 <= len(part.split()) <= 16:
            continue
        if re.match(r"^(make|create|show|use|describe|write|produce|add|include|start|end|finish|keep|turn|edit|open|close)\b", part, re.I):
            continue
        if re.search(r"\b(reel|teaser|vertical|voiceover|caption|end card|opening|logo|mp4|footage)\b", part, re.I):
            continue
        if tight_copy(part, 12).casefold() != hook.rstrip("?").casefold():
            beats.append(part)
    segments = []
    for i, path in enumerate(paths[:6]):
        name = Path(path).name
        if i == 0:
            narration = hook
            caption = hook
        else:
            narration = beats[i - 1] if i - 1 < len(beats) else ""
            caption = tight_copy(re.split(r"[,;]", narration, maxsplit=1)[0], 7)
        segments.append({"segment_id": i + 1, "media_ref": name,
                         "estimated_duration_seconds": 5, "voiceover_text": narration,
                         "on_screen_text": caption})
    return {"title": title, "description": "", "tags": ["reels"], "script_segments": segments}

def clean_plan(plan, brief, names, short=True):
    """Validate filenames and reject literal brief echoes before rendering."""
    if not isinstance(plan, dict) or not isinstance(plan.get("script_segments"), list):
        raise ValueError("The script planner returned no usable scenes.")
    brief_norm = " ".join(brief.casefold().split())
    def public_text(text, cap):
        value = " ".join(str(text or "").split())
        if len(value.split()) >= 7 and (value.casefold() == brief_norm or value.casefold() in brief_norm and
                re.match(r"^(make|create|write|produce|add|edit)\b", value, re.I)):
            return ""
        return tight_copy(value, cap)
    clean = []
    for source in plan["script_segments"][:(6 if short else 36)]:
        if not isinstance(source, dict):
            continue
        seg = dict(source)
        ref = str(seg.get("media_ref") or "")
        index = seg.get("media_index")
        if ref not in names and ref != "AI_GENERATE":
            ref = names[index] if type(index) is int and 0 <= index < len(names) else ""
        if not ref:
            continue
        seg["media_ref"] = ref
        seg["segment_id"] = len(clean) + 1
        seg["on_screen_text"] = public_text(seg.get("on_screen_text"), 12 if not clean else 7)
        seg["voiceover_text"] = public_text(seg.get("voiceover_text"), 15)
        if short:
            try:
                seconds = float(seg.get("estimated_duration_seconds") or 4)
            except (ValueError, TypeError):
                seconds = 4
            seg["estimated_duration_seconds"] = max(2.5, min(6.0, seconds))
        clean.append(seg)
    if not clean and names:
        raise ValueError("The script planner could not match scenes to the uploaded files.")
    return {**plan, "title": public_text(plan.get("title"), 12) or "Your reel", "script_segments": clean}
